# -*- coding: utf-8 -*-
"""
ek_aug_bozulum.py — `rakip_kos.py --ek-aug varyantlar/_ortak/ek_aug_bozulum.py` eklentisi (yol 2: uygula(trainer)).

Ortak arama uzayının (arama_uzayi.py) ek bozulumlarını albumentations 2.0.8 ile TRAIN zincirine ekler:
  dusuk_isik_gama → RandomGamma          (I^g, g>1 karartır)
  motion_blur     → MotionBlur           (çekirdek U{3..k_max}, açı U(0,360), direction=0, allow_shifted=False)
  gauss_blur      → GaussianBlur         (sigma U[sigma_max/2, sigma_max], çekirdek sigma'dan)
  gurultu         → GaussNoise           (std U[std_max/2, std_max] × 255, kanal başına, ortalama 0)
  jpeg            → ImageCompression     (kalite U{kalite_alt..95})
Sıra fiziksel çekim sırasıdır (aydınlatma → bulanıklık → sensör gürültüsü → kodlama). Her bozulum kendi p'siyle
BAĞIMSIZ uygulanır. Hepsi FOTOMETRİK/bulanıklık: geometri değişmez → bbox'lar olduğu gibi kalır (MotionBlur
simetrik ve merkezli çekirdekle; kaydırmalı/yön-yanlı çekirdek içeriği öteleyip bbox'u bozardı).

arama_uzayi/2 (politika dosyasında `_surum: arama_uzayi/2`) üç işlem ekler; zincir ZINCIR_SIRASI_2:
  dikey_olcek     → DikeyOlcek           (yalnız dikey ölçek, görüntü merkezine göre; GEOMETRİK: bbox/segment/
                                          keypoint dönüştürülür, kırpılır, ultralytics box_candidates ölçütüyle süzülür)
  sis             → SisKoschmieder       (I = J·t + A·(1−t), t = 1 − y·m(x); piksel-yerel → bbox aynen)
  alt_ornek_buyut → AltOrnekBuyut        (s U[oran, (1+oran)/2], INTER_AREA küçült + INTER_LINEAR büyüt, tamsayı
                                          dsize ile → içerik kaymaz, bbox aynen; albumentations Downscale DEĞİL)
uzay/1 gruplarının birbirine göre sırası ve RNG tüketimi değişmez: uzay/1 politikası bit-bit eski çıktıyı verir
(test_uzay2.py parmak izi). p=0 olan işlem zincire hiç kurulmaz.

Konum: `format_oncesi` (ek_aug_yardim.donusum_ekle) → ultralytics zincirinde RandomHSV ve flip'lerden SONRA,
Format'tan hemen önce. Yalnız augment=True (train) dataset'ine eklenir; val/dilim değerlendirmesine ASLA
(ek_aug_yardim sınıf-düzeyi sarma augment=False'ta zinciri değiştirmez — test_ortak.py bunu gerçek
ultralytics YOLODataset'iyle sınar).

Rastgelelik: EkBozulum KENDİ random.Random akışını kullanır (tohum = "ek_aug:" + torch.initial_seed(); işçide
DataLoader'ın işçi-tohumu, ana süreçte ultralytics init_seeds(seed)) → (i) deterministic=True koşumlarında
tekrarlanabilir, (ii) global random/np.random akışını TÜKETMEZ: aynı eğitim seed'inde mosaic/perspektif/HSV/flip
örnekleri B0 ile birebir aynı kalır; kollar arasındaki tek fark ek bozulumdur (M2, test_ortak.py D).

PARAMETRE KAYNAĞI (öncelik sırasıyla):
  1) ortam değişkeni EK_AUG_JSON: JSON dizgesi ya da dosya yolu. Dosya ya düz ek_aug sözlüğüdür
     ({"motion_blur": {"p": .3, "k_max": 11}, ...}) ya da `_ek_aug` anahtarlı politika dosyası.
  2) rakip_kos.py'ye verilen `--aug-json <dosya>` içindeki `_ek_aug` anahtarı (sys.argv'den okunur).
     rakip_kos `_` önekli anahtarları yok saydığı için TEK politika dosyası iki yere de hizmet eder —
     kuyruk.py/kosum.py satır başına ortam değişkeni taşımadığından KUYRUK YOLU BUDUR.
  Hiçbiri yoksa: SystemExit (sessizce bozulumsuz koşmak yok).
Bütün p'ler 0 ise zincire hiçbir şey eklenmez (B0 ile aynı veri yolu, RNG akışı dahil).
Denetim kaydı: {RUN_DIR}/ek_aug.json (ek_aug_yardim.kayit_yaz) — parametreler, kaynak, eklenen dönüşüm.
"""
from __future__ import annotations

import json
import os
import random
import sys
from pathlib import Path

import numpy as np

_BURASI = Path(__file__).resolve().parent
_WS = _BURASI.parents[1]
for _k in (str(_BURASI), str(_WS / "scripts")):
    if _k not in sys.path:
        sys.path.insert(0, _k)

ZINCIR_SIRASI = ("dusuk_isik_gama", "motion_blur", "gauss_blur", "gurultu", "jpeg")  # arama_uzayi/1
# arama_uzayi/2 (arama_uzayi.ZINCIR_SIRASI_2 ile aynı; test edilir). uzay/1 gruplarının göreli sırası korunur.
ZINCIR_SIRASI_2 = ("dikey_olcek", "sis", "dusuk_isik_gama", "motion_blur", "gauss_blur", "alt_ornek_buyut",
                   "gurultu", "jpeg")
GEOMETRIK = frozenset({"dikey_olcek"})  # labels (bbox) üzerinde çalışır; diğerleri yalnız görüntü
JPEG_UST_KALITE = 95


def _kutu_aday(once: np.ndarray, sonra: np.ndarray, wh_thr=2.0, area_thr=0.1, ar_thr=100.0, eps=1e-16):
    """ultralytics RandomPerspective.box_candidates ölçütünün aynısı (xyxy, satır başına kutu):
    kırpma sonrası genişlik ve yükseklik > wh_thr px, alan oranı > area_thr, en-boy < ar_thr."""
    w1, h1 = once[:, 2] - once[:, 0], once[:, 3] - once[:, 1]
    w2, h2 = sonra[:, 2] - sonra[:, 0], sonra[:, 3] - sonra[:, 1]
    ar = np.maximum(w2 / (h2 + eps), h2 / (w2 + eps))
    return (w2 > wh_thr) & (h2 > wh_thr) & (w2 * h2 / (w1 * h1 + eps) > area_thr) & (ar < ar_thr)


class DikeyOlcek:
    """Anizotropik (YALNIZ dikey) ölçek — ultralytics `scale`ından (izotropik) ayrı boyut.

    Görüntü merkezine göre: kutu kenarı koordinatında y' = s·y + (1−s)·H/2, x' = x. Görüntü cv2.warpAffine ile
    (piksel-merkezi kuralında merkez (H−1)/2 → iki kural birebir tutarlı), INTER_LINEAR, boş bant 114 gri
    (ultralytics dolgu değeri). Boyut (H, W) değişmez. bbox/segment/keypoint aynı dönüşümle taşınır, görüntüye
    kırpılır, ultralytics box_candidates ölçütüyle (alan oranı eşiği segment varsa 0.01, yoksa 0.10) süzülür ve
    düşen kutunun cls satırı da silinir. Kutunun biçimi (xyxy/xywh) ve normalize durumu çağrı öncesine döndürülür.
    s örneklemesi: |ln s| U[ln(oran_max)/2, ln(oran_max)], işaret ±1 eşit olasılıklı."""

    DOLGU = (114, 114, 114)

    def __init__(self, oran_max: float):
        self.oran_max = float(oran_max)
        if not self.oran_max > 1.0:
            raise ValueError(f"dikey_olcek.oran_max > 1 olmalı ({oran_max})")
        self.son_olcek = None  # son uygulanan s (yalnız teşhis/test)

    def olcek_ornekle(self, rng: np.random.Generator) -> float:
        lr = float(np.log(self.oran_max))
        m = float(rng.uniform(lr / 2.0, lr))
        return float(np.exp(m if rng.random() < 0.5 else -m))

    def uygula(self, labels: dict, rng: np.random.Generator) -> dict:
        return self.olcekle(labels, self.olcek_ornekle(rng))

    def olcekle(self, labels: dict, s: float) -> dict:
        """Deterministik çekirdek: verilen s ile ölçekler (testler doğrudan çağırır)."""
        import cv2

        img = labels["img"]
        h, w = img.shape[:2]
        M = np.array([[1.0, 0.0, 0.0], [0.0, s, (1.0 - s) * (h - 1) / 2.0]], dtype=np.float64)
        dolgu = self.DOLGU if img.ndim == 3 else self.DOLGU[0]
        labels["img"] = cv2.warpAffine(np.ascontiguousarray(img), M, (w, h), flags=cv2.INTER_LINEAR,
                                       borderMode=cv2.BORDER_CONSTANT, borderValue=dolgu)
        inst = labels.get("instances")
        if inst is not None and len(inst):
            bicim, norm = inst._bboxes.format, inst.normalized
            inst.convert_bbox(format="xyxy")
            inst.denormalize(w, h)
            inst.scale(scale_w=1.0, scale_h=s, bbox_only=False)
            inst.add_padding(0, (1.0 - s) * h / 2.0)
            ham = inst.bboxes.copy()
            segment_var = inst.segments is not None and len(inst.segments) > 0
            inst.clip(w, h)
            tut = _kutu_aday(ham, inst.bboxes, area_thr=0.01 if segment_var else 0.10)
            if not tut.all():
                inst = inst[tut]
                if "cls" in labels and labels["cls"] is not None:
                    labels["cls"] = labels["cls"][tut]
            inst.convert_bbox(format=bicim)
            if norm:
                inst.normalize(w, h)
            labels["instances"] = inst
        self.son_olcek = float(s)
        return labels

    def __repr__(self):
        return f"DikeyOlcek(oran_max={self.oran_max:g})"


class AltOrnekBuyut:
    """Alt-örnekle-büyüt (düşük çözünürlük): s U[oran, (1+oran)/2]; küçültme INTER_AREA (piksel tümlemesi),
    geri büyütme INTER_LINEAR. Ara boyut TAMSAYI dsize (round(H·s), round(W·s)) ile verilir → iki yönde de eşleme
    dsize oranıyla yapılır, içerik ötelenmez (doğrusal ağırlık merkezi kayması ≤ 0.04 px, test_uzay2.py).
    albumentations 2.0.8 Downscale KULLANILMADI: cv2.resize(fx=s) ile küçültür, ama geri büyütmede gerçek ara boyut
    oranını kullanır; kesirli 640·s'de içerik orijine göre ölçeklenir (bu oturumda ölçüldü: s=0.2537'de x=560'taki
    nesne 1.36 px kayıyor) → bbox etiketi bozulurdu. Rastgelelik YALNIZ set_random_state üreticisinden."""

    def __init__(self, oran: float):
        self.oran = float(oran)
        if not 0.0 < self.oran < 1.0:
            raise ValueError(f"alt_ornek_buyut.oran (0, 1) içinde olmalı ({oran})")
        self._gen = None
        self.son_olcek = None  # son s (yalnız teşhis/test)

    @property
    def scale_range(self) -> tuple[float, float]:
        return (self.oran, (1.0 + self.oran) / 2.0)

    def __getstate__(self):
        d = dict(self.__dict__)
        d["_gen"] = None
        return d

    def set_random_state(self, random_generator, py_random=None):
        self._gen = random_generator

    def __call__(self, image: np.ndarray) -> dict:
        import cv2

        if self._gen is None:
            raise RuntimeError("AltOrnekBuyut: set_random_state çağrılmadı (sessiz global RNG kullanımı yok)")
        s = float(self._gen.uniform(*self.scale_range))
        h, w = image.shape[:2]
        kucuk = cv2.resize(image, (max(1, round(w * s)), max(1, round(h * s))), interpolation=cv2.INTER_AREA)
        out = cv2.resize(kucuk, (w, h), interpolation=cv2.INTER_LINEAR)
        if image.ndim == 3 and out.ndim == 2:  # tek kanallı girişte cv2 kanal eksenini düşürür
            out = out[..., None]
        self.son_olcek = s
        return {"image": out}

    def __repr__(self):
        return f"AltOrnekBuyut(oran={self.oran:g})"


class SisKoschmieder:
    """Sis/pus — Koschmieder atmosferik saçılma modeli: I = J·t + A·(1−t), t(x) = 1 − y·m(x).

    y U[yogunluk_max/2, yogunluk_max] (pus oranı), m(x) ∈ [M_ALT, 1] düşük frekanslı rastgele alan (IZGARA x IZGARA
    düzgün örnek, bikübik büyütme, kırpma) → homojen olmayan sis, A U[A_ALT, A_UST] gri-beyaz hava ışığı (kanal-eşit).
    Piksel-yerel (komşu pikseller karışmaz) → geometri ve bbox değişmez. albumentations RandomFog yerine: o dönüşüm
    her çağrıda min(H,W)/30 px Gauss bulanıklığı ekler (sis ile bulanıklık ailesini karıştırır) ve 640x640'ta
    ≈0.75-1.9 s/görüntü sürer. Rastgelelik YALNIZ set_random_state ile verilen üreticiden gelir."""

    IZGARA = 4
    M_ALT = 0.6
    A_ALT, A_UST = 200.0, 240.0

    def __init__(self, yogunluk_max: float):
        self.yogunluk_max = float(yogunluk_max)
        if not 0.0 < self.yogunluk_max < 1.0:
            raise ValueError(f"sis.yogunluk_max (0, 1) içinde olmalı ({yogunluk_max})")
        self._gen = None
        self.son = None  # son (y, A) (yalnız teşhis/test)

    def __getstate__(self):
        d = dict(self.__dict__)
        d["_gen"] = None
        return d

    def set_random_state(self, random_generator, py_random=None):
        self._gen = random_generator

    def alan(self, gen: np.random.Generator, h: int, w: int) -> np.ndarray:
        import cv2

        izg = gen.uniform(self.M_ALT, 1.0, size=(self.IZGARA, self.IZGARA)).astype(np.float32)
        m = cv2.resize(izg, (w, h), interpolation=cv2.INTER_CUBIC)
        return np.clip(m, self.M_ALT, 1.0, out=m)

    def __call__(self, image: np.ndarray) -> dict:
        if self._gen is None:
            raise RuntimeError("SisKoschmieder: set_random_state çağrılmadı (sessiz global RNG kullanımı yok)")
        g = self._gen
        h, w = image.shape[:2]
        y = float(g.uniform(self.yogunluk_max / 2.0, self.yogunluk_max))
        A = float(g.uniform(self.A_ALT, self.A_UST))
        import cv2

        pus = y * self.alan(g, h, w)  # 1 − t
        if image.ndim == 3:
            pus = cv2.merge([pus] * image.shape[2])
        f = image.astype(np.float32)
        out = f + (A - f) * pus  # = J·t + A·(1−t)
        self.son = (y, A)
        return {"image": cv2.convertScaleAbs(out)}  # yuvarla + [0,255] doyur → uint8

    def __repr__(self):
        return f"SisKoschmieder(yogunluk_max={self.yogunluk_max:g})"


class EkBozulum:
    """ultralytics dönüşüm imzası: __call__(labels: dict) -> dict. labels["img"] uint8 BGR HxWx3."""

    def __init__(self, ek_aug: dict):
        gruplar = {g for g in ek_aug if not str(g).startswith("_")}
        if gruplar not in (set(ZINCIR_SIRASI), set(ZINCIR_SIRASI_2)):  # tam uzay/1 ya da tam uzay/2 sözlüğü
            raise ValueError(f"EkBozulum: grup kümesi ne uzay/1 ne uzay/2: {sorted(gruplar)} "
                             f"(arama_uzayi.ek_aug_dogrula çıktısı verilmeli)")
        self.zincir = ZINCIR_SIRASI if gruplar == set(ZINCIR_SIRASI) else ZINCIR_SIRASI_2
        self.ek_aug = {g: dict(ek_aug[g]) for g in self.zincir}
        self._ops = None  # işçi sürecinde tembel kurulur (pickle'a girmez)
        self._rng = None  # özel RNG; işçide tembel tohumlanır (pickle'a girmez)
        self.sayac = {g: 0 for g in self.zincir}  # süreç-yerel uygulama sayacı (test/teşhis)

    def __getstate__(self):
        d = dict(self.__dict__)
        d["_ops"] = None
        d["_rng"] = None
        return d

    def _rng_kur(self):
        try:
            import torch

            t = torch.initial_seed()
        except Exception:  # pragma: no cover — torch yoksa (yalnız birim test dışı kullanım)
            t = random.getrandbits(63)
        self._rng = random.Random(f"ek_aug:{t}")

    def _kur(self):
        import albumentations as A

        ops = []
        for g in self.zincir:
            d = self.ek_aug[g]
            p = float(d["p"])
            if p <= 0:
                continue
            if g == "dusuk_isik_gama":
                gm = float(d["gama_max"])
                t = A.RandomGamma(gamma_limit=(100.0 * (1.0 + gm) / 2.0, 100.0 * gm), p=1.0)
            elif g == "motion_blur":
                t = A.MotionBlur(blur_limit=(3, int(d["k_max"])), allow_shifted=False, angle_range=(0.0, 360.0),
                                 direction_range=(0.0, 0.0), p=1.0)
            elif g == "gauss_blur":
                s = float(d["sigma_max"])
                t = A.GaussianBlur(blur_limit=0, sigma_limit=(s / 2.0, s), p=1.0)
            elif g == "gurultu":
                s = float(d["std_max"])
                t = A.GaussNoise(std_range=(s / 2.0, s), mean_range=(0.0, 0.0), per_channel=True, p=1.0)
            elif g == "jpeg":
                t = A.ImageCompression(compression_type="jpeg",
                                       quality_range=(int(d["kalite_alt"]), JPEG_UST_KALITE), p=1.0)
            elif g == "dikey_olcek":
                t = DikeyOlcek(float(d["oran_max"]))
            elif g == "sis":
                t = SisKoschmieder(float(d["yogunluk_max"]))
            elif g == "alt_ornek_buyut":
                t = AltOrnekBuyut(float(d["oran"]))
            else:  # pragma: no cover
                raise ValueError(g)
            ops.append((g, p, t))
        self._ops = ops

    def __call__(self, labels: dict) -> dict:
        if self._ops is None:
            self._kur()
        img = labels.get("img")
        if img is None or not self._ops:
            return labels
        if self._rng is None:
            self._rng_kur()
        for g, p, t in self._ops:
            if self._rng.random() < p:
                s = self._rng.getrandbits(32)
                if g in GEOMETRIK:  # bbox'u da dönüştürür (labels üzerinde)
                    labels["img"] = img
                    labels = t.uygula(labels, np.random.default_rng(s))
                    img = labels["img"]
                else:
                    t.set_random_state(np.random.default_rng(s), random.Random(s))
                    # ImageCompression cv2.imencode'u doğrudan çağırır → BGR girdi doğru kodlanır;
                    # diğer işlemler kanal-simetriktir (BGR/RGB farkı yok; sis hava ışığı kanal-eşit).
                    img = t(image=np.ascontiguousarray(img))["image"]
                self.sayac[g] += 1
        labels["img"] = img
        return labels

    def __repr__(self):
        etkin = {g: v for g, v in self.ek_aug.items() if float(v["p"]) > 0}
        return f"EkBozulum({json.dumps(etkin, ensure_ascii=False, sort_keys=True)})"


# ───────────────────────── parametre okuma ─────────────────────────
def _yol_coz(s: str) -> Path:
    p = Path(s)
    if p.is_absolute():
        return p
    for kok in (_WS, Path.cwd()):
        if (kok / p).exists():
            return (kok / p).resolve()
    return p


def _sozlukten(d: dict) -> dict:
    return d["_ek_aug"] if "_ek_aug" in d else d


def _ek_ve_surum(d: dict) -> tuple[dict, str | None]:
    """→ (ek_aug, sürüm). Sürüm: `_ek_aug._surum` → üst düzey `_surum` (politika dosyası) → None (= uzay/1).
    İkisi birden varsa ve farklıysa HATA."""
    ek = _sozlukten(d)
    ic = ek.get("_surum")
    dis = d.get("_surum") if ek is not d else None
    if ic is not None and dis is not None and ic != dis:
        raise SystemExit(f"[ek_aug_bozulum] HATA: sürüm uyuşmazlığı: `_surum`={dis!r}, `_ek_aug._surum`={ic!r}")
    return ek, (ic if ic is not None else dis)


def _argv_aug_json(argv=None):
    argv = sys.argv if argv is None else argv
    for i, x in enumerate(argv):
        if x == "--aug-json" and i + 1 < len(argv):
            return argv[i + 1]
        if x.startswith("--aug-json="):
            return x.split("=", 1)[1]
    return None


def param_oku(argv=None) -> tuple[dict, str]:
    """→ (doğrulanmış tam ek_aug, kaynak açıklaması)."""
    from arama_uzayi import ek_aug_dogrula

    s = os.environ.get("EK_AUG_JSON", "").strip()
    if s:
        if s.startswith("{"):
            ek, sr = _ek_ve_surum(json.loads(s))
            return ek_aug_dogrula(ek, sr), "env:EK_AUG_JSON(dizge)"
        p = _yol_coz(s)
        if not p.exists():
            raise SystemExit(f"[ek_aug_bozulum] HATA: EK_AUG_JSON dosyası yok: {p}")
        ek, sr = _ek_ve_surum(json.loads(p.read_text(encoding="utf-8")))
        return ek_aug_dogrula(ek, sr), f"env:EK_AUG_JSON={p}"
    a = _argv_aug_json(argv)
    if a:
        a = a.strip()
        d = json.loads(a) if a.startswith("{") else json.loads(_yol_coz(a).read_text(encoding="utf-8"))
        if "_ek_aug" not in d:
            raise SystemExit("[ek_aug_bozulum] HATA: --aug-json içinde `_ek_aug` anahtarı yok ve EK_AUG_JSON "
                             "tanımsız — bozulum parametresi verilmedi (sessizce bozulumsuz koşulmaz).")
        ek, sr = _ek_ve_surum(d)
        return ek_aug_dogrula(ek, sr), f"--aug-json:{a if a.startswith('{') else _yol_coz(a)}#_ek_aug"
    raise SystemExit("[ek_aug_bozulum] HATA: parametre yok — EK_AUG_JSON ya da `_ek_aug` içeren --aug-json gerekli.")


def uygula(trainer):
    """rakip_kos.py on_pretrain_routine_start kancası (dataloader'lar kurulmadan önce)."""
    import ek_aug_yardim
    from ek_aug_yardim import donusum_ekle, kayit_yaz

    ek, kaynak = param_oku()
    zincir = ZINCIR_SIRASI if set(ek) == set(ZINCIR_SIRASI) else ZINCIR_SIRASI_2
    etkin = [g for g in zincir if float(ek[g]["p"]) > 0]
    kayit = {"tur": "ek_aug_param", "modul": "ek_aug_bozulum", "kaynak": kaynak, "ek_aug": ek,
             "etkin": etkin, "konum": "format_oncesi", "zincir_sirasi": list(zincir)}
    if zincir is ZINCIR_SIRASI_2:  # uzay/1 kaydı bit-bit eskisi gibi kalsın diye yalnız uzay/2'de eklenir
        kayit["uzay_surum"] = "arama_uzayi/2"
    kayit_yaz(trainer, kayit)
    if not etkin:
        print(f"[ek_aug_bozulum] bütün p=0 → zincire dönüşüm EKLENMEDİ (kaynak: {kaynak})", flush=True)
        return
    if any(isinstance(d, EkBozulum) for d, _ in ek_aug_yardim._KAYIT):
        print("[ek_aug_bozulum] EkBozulum zaten kayıtlı → ikinci kez eklenmedi", flush=True)
        return
    donusum_ekle(trainer, EkBozulum(ek), konum="format_oncesi")
    print(f"[ek_aug_bozulum] train zincirine eklendi (format_oncesi): {etkin} · kaynak: {kaynak}", flush=True)
