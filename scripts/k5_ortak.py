# -*- coding: utf-8 -*-
"""
k5_ortak.py — Ek D (K5 test açılışı + CCPD2020 val B1g) araçlarının ORTAK kısmı.
(makale için sonradan eklendi — deney-gelistirici, 2026-10-11)

Kullananlar: scripts/b1g_ccpd2020_val.py, scripts/k5_test_degerlendir.py.
Tek kaynak: hipotezler/K4-protokol-ek-D-K5.md (sha256 .sha256 dosyasından okunur, SABİT KODLANMAZ) + Ek D §5 / Ek E.

İçerik
  * ek_d_dogrula()          Ek D dosyasının sha256'sını yanındaki .sha256 dosyasıyla karşılaştırır (uyuşmazlık → DUR).
  * CALISMALAR / model_plani()
                            §1 model listesi: T-tam (sabit run id'ler) + her çalışma için dondurma kaydından B0
                            ve finalist(ler) s1–s5. Dondurma dosyaları argümanla değiştirilebilir; Ç3 (T-Ç3) opsiyonel.
                            Liste SONUÇTAN BAĞIMSIZDIR: rol → varyant eşlemesi dondurma kaydının `finalistler` alanından,
                            seed'ler 1–5 sabit; seed seçimi yok. Eksik run uydurulmaz → `eksik` listesine yazılır.
  * t_tam_sha_kaydi()       T-tam modellerinin dondurma kaydı yoktur (Ek D §1: "run dizinindeki best.pt ile"). İlk
                            çağrıda (kuru koşu) best.pt sha256 + mtime bir kez sonuclar/k5_t_tam_sha.json'a O_EXCL ile
                            yazılır; sonraki her çağrı (B1g, K5) aynı değeri ister. best.pt, .done'dan SONRA
                            değiştirilmişse DUR.
  * sha_denetle()           her modelin best.pt sha256'sı = beklenen (uyuşmazlık/eksik dosya → DUR).
  * StatYakalayici          Ultralytics DetMetrics.update_stats'ı geçici sarar ve görüntü başına istatistikleri
                            (tp, conf, pred_cls, target_cls, target_img, im_name) toplar. Değerlendirme ÇAĞRISI ve
                            ayarları değişmez. alt_kume_metrikleri() aynı DetMetrics.process (ap_per_class) yolunu
                            görüntü alt kümelerine uygular → CCPD2019 test alt kümeleri ayrı geçiş YAPILMADAN, tek
                            geçişin (her görüntü bir kez) istatistiklerinden hesaplanır (bkz. k5_test_degerlendir.py).
  * kilit_al() / tek_sefer() / muhur_dogrula()
                            onay_degerlendir.py desenini genelleştirir: O_EXCL kilit, ikinci çağrı reddedilir; teknik
                            arızada (kilit BASLADI + mühür yok) YALNIZ bir kez --ariza-yeniden; arıza yeniden denemesinde
                            tamamlanmış modeller (ara kayıt + sha eşleşmesi) YENİDEN DEĞERLENDİRİLMEZ (her model her
                            kümede bir kez). Mühür: çıktı sha256 + zaman, dosyalar salt-okunur.
  * aile_analizi() / betimsel_*
                            Ek D §3: eşleştirilmiş t (df = n−1), Holm, iki yönlü (k4_karar.holm / eslestirilmis_t ile
                            AYNI fonksiyonlar).
Hiçbir karar kuralı / eşik burada tanımlanmaz; yalnız Ek D'nin aile tanımları uygulanır.
"""
from __future__ import annotations

import gzip
import json
import math
import os
import re
import shutil
import stat
import statistics as st
import sys
import time
from pathlib import Path

BURASI = Path(__file__).resolve().parent
if str(BURASI) not in sys.path:
    sys.path.insert(0, str(BURASI))
import k4_ortak as O  # noqa: E402

WS = O.WS
RUNS = O.RUNS
SONUCLAR = O.SONUCLAR
EK_D = WS / "hipotezler" / "K4-protokol-ek-D-K5.md"
EK_E = WS / "hipotezler" / "K4-protokol-ek-E-calisma3.md"
T_TAM_SHA_KAYDI = SONUCLAR / "k5_t_tam_sha.json"
YAML_DIZINI = WS / "data" / "yolo" / "yaml"
METRIKLER = ("mAP50", "mAP50_95", "precision", "recall")
BIRINCIL = "mAP50_95"
IKINCIL = "mAP50"
SEEDLER = (1, 2, 3, 4, 5)
HIZ_IMG_SN = 170.0          # şef tahmini (onay d2k: 16 model × 11 658 görüntü / 1134 s ≈ 165 img/s, ek yükler dahil)
HIZ_IMG_SN_TEMKINLI = 150.0  # onay proxy: 19 × 11 658 / 1485 s ≈ 149 img/s
MODEL_EK_YUK_SN = 15.0      # model yükleme + veri kümesi kurma (küme başına, kaba)

# §1 T-tam (Ç1 K3 tam rejim B0 s1–s3 + Ek A3 B2 m04 tam s1) — Ek D §1 tablo, sabit.
T_TAM = (
    {"run": "20261007-191756_baseline_s1", "varyant": "baseline", "rol": "B0", "seed": 1},
    {"run": "20261008-012926_baseline_s2", "varyant": "baseline", "rol": "B0", "seed": 2},
    {"run": "20261008-072544_baseline_s3", "varyant": "baseline", "rol": "B0", "seed": 3},
    {"run": "20261010-084543_B2_tune_m04_s1", "varyant": "B2_tune_m04", "rol": "B2", "seed": 1},
)

# Çalışmalar. roller: dondurma kaydının `finalistler` alanından okunacak roller (B0 her zaman dahil).
# k5_ciftler: K5 test ailesi (Ek D §3 + Ek E §5.3); b1g_ciftler: B1g ailesi (Ek D §3 + §5). (x, y) → Δ = x − y.
# İki tarafı aynı varyanta çözülen çift ATLANIR (Ek D §0/§3: "finalist B0 → ajan-vs-B0 atlanır"; Ek E §5.1).
CALISMALAR = {
    "C1": {"grup": "T-Ç1", "dondurma": SONUCLAR / "k4-dondurma-proxy.json", "zorunlu": True, "roller": ("B2",),
           "k5_ciftler": (("B2", "B0"),), "b1g_ciftler": (("B2", "B0"),),
           "aciklama": "Ç1 proxy: B0 proxy s1–5 + B2 finalisti (m04) s1–5"},
    "C2": {"grup": "T-Ç2", "dondurma": SONUCLAR / "k4-d2k-dondurma.json", "zorunlu": True, "roller": ("B2",),
           "k5_ciftler": (("B2", "B0"),), "b1g_ciftler": (("B2", "B0"),),
           "aciklama": "Ç2 D2k: B0 d2k s1–5 + B2 finalisti (d2k m02) s1–5"},
    "C3": {"grup": "T-Ç3", "dondurma": SONUCLAR / "k4-d2kb-dondurma.json", "zorunlu": False, "roller": ("A3", "B2"),
           "k5_ciftler": (("A3", "B0"), ("A3", "B2")), "b1g_ciftler": (("A3", "B0"), ("A3", "B2")),
           "aciklama": "Ç3 D2k-b (Ek D §5 / Ek E): B0 d2kb s1–5 + A3 finalisti s1–5 + B2 finalisti s1–5 "
                       "(finalist B0 ise yinelenmez)"},
}
RUN_RE = re.compile(r"^\d{8}-\d{6}_(?P<v>.+)_s(?P<s>\d+)$")
B0_RE = re.compile(r"^baseline(_|$)")


class K5Hatasi(RuntimeError):
    pass


# ───────────── Ek D bütünlüğü ─────────────
def ek_d_dogrula(ek_d: Path = EK_D) -> str:
    """Ek D sha256'sı = yanındaki <ad>.sha256 dosyasındaki değer (ilk sözcük). Değilse DUR. → sha."""
    ek_d = Path(ek_d)
    sp = ek_d.with_name(ek_d.name + ".sha256")
    if not ek_d.exists() or not sp.exists():
        raise K5Hatasi(f"Ek D ya da sha256 dosyası yok: {ek_d} / {sp}")
    beklenen = sp.read_text(encoding="utf-8").split()[0].strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", beklenen):
        raise K5Hatasi(f"{sp} geçerli bir sha256 içermiyor")
    sha = O.sha256_dosya(ek_d)
    if sha != beklenen:
        raise K5Hatasi(f"Ek D sha256 {sha} ≠ {sp.name} {beklenen} — ön-kayıt değişmiş; DUR")
    return sha


def ek_e_sha(ek_e: Path = EK_E) -> str | None:
    return O.sha256_dosya(ek_e) if Path(ek_e).exists() else None


# ───────────── model planı ─────────────
def run_coz(run: str):
    m = RUN_RE.match(run)
    return (m.group("v"), int(m.group("s"))) if m else (None, None)


def best_pt(runs: Path, run: str) -> Path:
    return Path(runs) / run / "ul" / "train" / "weights" / "best.pt"


def calisma_modelleri(ad: str, dondurma: Path, runs: Path = RUNS) -> dict:
    """Bir çalışmanın dondurma kaydından B0 + finalist(ler) s1–s5. → {"modeller", "eksik", "roller", ...}."""
    cfg = CALISMALAR[ad]
    D = json.loads(Path(dondurma).read_text(encoding="utf-8"))
    kayit = D.get("modeller") or {}
    b0_varyantlar = sorted({run_coz(r)[0] for r in kayit if run_coz(r)[0] and B0_RE.match(run_coz(r)[0])})
    if len(b0_varyantlar) != 1:
        raise K5Hatasi(f"{ad}: dondurma kaydında B0 (baseline*) varyantı tek değil: {b0_varyantlar}")
    b0 = b0_varyantlar[0]
    fin = dict(D.get("finalistler") or {})
    # k4_karar dondurması ajan kolunu "ajan" anahtarıyla yazar; Ç3'te ajan kolu = A3 (Ek E §3.2) → takma ad
    if ad == "C3" and "A3" not in fin and "ajan" in fin:
        fin["A3"] = fin["ajan"]
    roller = {"B0": b0}
    eksik = []
    for rol in cfg["roller"]:
        if rol not in fin:
            eksik.append({"calisma": ad, "rol": rol, "neden": "dondurma 'finalistler' alanında rol yok"})
            continue
        roller[rol] = b0 if fin[rol] == "B0" else fin[rol]
    modeller, gorulen = [], set()
    for rol, v in roller.items():
        if v in gorulen:
            continue  # finalist = B0 → yinelenmez (Ek D §5)
        gorulen.add(v)
        for s in SEEDLER:
            adaylar = [r for r in kayit if run_coz(r) == (v, s)]
            if len(adaylar) != 1:
                eksik.append({"calisma": ad, "rol": rol, "varyant": v, "seed": s,
                              "neden": f"dondurma kaydında {len(adaylar)} eşleşen run (1 olmalı): {adaylar}"})
                continue
            r = adaylar[0]
            modeller.append({"run": r, "grup": cfg["grup"], "calisma": ad, "varyant": v, "seed": s,
                             "roller": sorted(k for k, x in roller.items() if x == v),
                             "best_pt": O._p(best_pt(runs, r)), "beklenen_sha": kayit[r].get("best_pt_sha256"),
                             "sha_kaynak": O._p(dondurma)})
    return {"calisma": ad, "grup": cfg["grup"], "dondurma": O._p(dondurma), "dondurma_sha256": O.sha256_dosya(dondurma),
            "dondurma_zaman": D.get("zaman"), "finalistler": fin, "rol_varyant": roller, "modeller": modeller,
            "eksik": eksik}


def t_tam_sha_kaydi(runs: Path = RUNS, kayit: Path = T_TAM_SHA_KAYDI, olustur: bool = True) -> dict:
    """T-tam best.pt sha256 referansı (bir kez yazılır). Var ise okunur; yoksa ve olustur → O_EXCL ile yazılır."""
    kayit = Path(kayit)
    if kayit.exists():
        return json.loads(kayit.read_text(encoding="utf-8"))
    if not olustur:
        return {}
    veri = {"zaman": O.simdi(), "not": "Ek D §1: T-tam modellerinin dondurma kaydı yok; referans, ilk planlamada "
                                       "run dizinindeki best.pt'den BİR KEZ alınır ve sonraki her değerlendirmede aranır.",
            "modeller": {}}
    for m in T_TAM:
        pt = best_pt(runs, m["run"])
        done = Path(runs) / m["run"] / ".done"
        if not pt.exists() or not done.exists():
            continue
        if pt.stat().st_mtime > done.stat().st_mtime + 1.0:
            raise K5Hatasi(f"{m['run']}: best.pt .done'dan SONRA değiştirilmiş — T-tam referansı alınamaz; DUR")
        veri["modeller"][m["run"]] = {"best_pt_sha256": O.sha256_dosya(pt), "best_pt_mtime": pt.stat().st_mtime,
                                      "done_mtime": done.stat().st_mtime}
    if not veri["modeller"]:
        return veri  # hiçbir T-tam best.pt bulunamadı → referans YAZILMAZ (eksik plan tarafından raporlanır)
    kayit.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(kayit, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return json.loads(kayit.read_text(encoding="utf-8"))
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)
    return veri


def model_plani(calismalar=("C1", "C2", "C3"), dondurma: dict | None = None, runs: Path = RUNS,
                t_tam: bool = True, t_tam_kayit: Path = T_TAM_SHA_KAYDI, t_tam_olustur: bool = True) -> dict:
    """§1 planı. dondurma: {"C3": Path} gibi geçersiz kılmalar. Opsiyonel çalışmanın dondurma dosyası yoksa
    `atlanan_calismalar`a girer (karar çağıranındır); zorunlu çalışmanınki yoksa `eksik`e girer."""
    dondurma = dict(dondurma or {})
    if Path(runs).resolve() != RUNS.resolve() and Path(t_tam_kayit) == T_TAM_SHA_KAYDI:
        t_tam_kayit = Path(runs).parent / "sonuclar" / T_TAM_SHA_KAYDI.name  # geçici WS (test) gerçek kaydı ezmez
    plan = {"zaman": O.simdi(), "modeller": [], "eksik": [], "calismalar": {}, "atlanan_calismalar": {}}
    if t_tam:
        ref = t_tam_sha_kaydi(runs, t_tam_kayit, olustur=t_tam_olustur).get("modeller", {})
        for m in T_TAM:
            pt = best_pt(runs, m["run"])
            if not pt.exists():
                plan["eksik"].append({"calisma": "T-tam", "run": m["run"], "neden": "best.pt yok"})
                continue
            plan["modeller"].append({"run": m["run"], "grup": "T-tam", "calisma": "T", "varyant": m["varyant"],
                                     "seed": m["seed"], "roller": [m["rol"]], "best_pt": O._p(pt),
                                     "beklenen_sha": (ref.get(m["run"]) or {}).get("best_pt_sha256"),
                                     "sha_kaynak": O._p(t_tam_kayit)})
    for ad in calismalar:
        if ad not in CALISMALAR:
            raise K5Hatasi(f"bilinmeyen çalışma {ad} (izinli: {sorted(CALISMALAR)})")
        dz = Path(dondurma.get(ad) or CALISMALAR[ad]["dondurma"])
        if not dz.exists():
            if CALISMALAR[ad]["zorunlu"]:
                plan["eksik"].append({"calisma": ad, "neden": f"dondurma kaydı yok: {O._p(dz)}"})
            else:
                plan["atlanan_calismalar"][ad] = f"dondurma kaydı yok: {O._p(dz)}"
            continue
        c = calisma_modelleri(ad, dz, runs)
        plan["calismalar"][ad] = {k: v for k, v in c.items() if k != "modeller"}
        plan["eksik"] += c["eksik"]
        plan["modeller"] += c["modeller"]
    tekrar = [r for r in {m["run"] for m in plan["modeller"]} if sum(x["run"] == r for x in plan["modeller"]) > 1]
    if tekrar:
        raise K5Hatasi(f"aynı run planda birden çok kez: {tekrar}")
    return plan


def plan_sha(plan: dict) -> str:
    return O.sha256_metin(json.dumps([[m["run"], m["beklenen_sha"]] for m in plan["modeller"]], sort_keys=True))


def sha_denetle(plan: dict, kati: bool = True) -> list[dict]:
    """Her model: best.pt var + sha256 = beklenen. → satırlar; kati ve sorun varsa K5Hatasi."""
    out, sorun = [], []
    for m in plan["modeller"]:
        pt = Path(m["best_pt"])
        if not pt.exists():
            s = {"run": m["run"], "durum": "best.pt YOK"}
        elif not m.get("beklenen_sha"):
            s = {"run": m["run"], "durum": "beklenen sha YOK", "gercek": O.sha256_dosya(pt)}
        else:
            g = O.sha256_dosya(pt)
            s = {"run": m["run"], "durum": "OK" if g == m["beklenen_sha"] else "UYUSMAZ", "gercek": g,
                 "beklenen": m["beklenen_sha"]}
        out.append(s)
        if s["durum"] != "OK":
            sorun.append(s)
    if kati and sorun:
        raise K5Hatasi(f"best.pt sha256 denetimi KALDI ({len(sorun)} model): {sorun[:3]} — DUR, kilit alınmadı")
    return out


# ───────────── küme / liste yardımcıları ─────────────
def yaml_liste(yaml_yolu: Path) -> Path:
    """data yaml → val listesinin mutlak yolu (rakip_kos kok_coz/yol_coz; onay_degerlendir.dev_liste ile aynı)."""
    import yaml
    import rakip_kos as RK

    d = yaml.safe_load(Path(yaml_yolu).read_text(encoding="utf-8"))
    return Path(RK.yol_coz(RK.kok_coz(Path(yaml_yolu), d), d["val"]))


def liste_satirlari(p: Path) -> list[str]:
    return [x.strip() for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def sure_tahmini(n_goruntu_model: int, n_kume: int, n_model: int) -> dict:
    out = {}
    for ad, hiz in (("170_img_sn", HIZ_IMG_SN), ("150_img_sn_temkinli", HIZ_IMG_SN_TEMKINLI)):
        sn = n_model * (n_goruntu_model / hiz + n_kume * MODEL_EK_YUK_SN)
        out[ad] = {"model_basi_sn": round(n_goruntu_model / hiz + n_kume * MODEL_EK_YUK_SN, 1),
                   "toplam_sa": round(sn / 3600, 2)}
    out["varsayim"] = (f"görüntü/model={n_goruntu_model}, küme/model={n_kume}, model={n_model}, küme başına "
                       f"+{MODEL_EK_YUK_SN:.0f} s yükleme; ilk geçişte labels.cache taraması ek süre getirebilir")
    return out


# ───────────── görüntü başına istatistik yakalama ─────────────
class StatYakalayici:
    """with StatYakalayici() as y: model.val(...)  → y.kayitlar = [{tp, conf, pred_cls, target_cls, target_img,
    im_name}, ...] (görüntü başına, Ultralytics'in DetMetrics.update_stats'a verdiği değerlerin kopyası).
    Değerlendirme çağrısının argümanları ve hesap yolu DEĞİŞMEZ; yalnız kayıt tutulur."""

    ANAHTARLAR = ("tp", "conf", "pred_cls", "target_cls", "target_img", "im_name")

    def __enter__(self):
        from ultralytics.utils import metrics as UM

        self._sinif = UM.DetMetrics
        self._asil = UM.DetMetrics.update_stats
        self.kayitlar = []
        kayitlar, asil = self.kayitlar, self._asil

        def sarili(obj, stat_):
            kayitlar.append({k: stat_[k] for k in StatYakalayici.ANAHTARLAR})
            return asil(obj, stat_)

        UM.DetMetrics.update_stats = sarili
        return self

    def __exit__(self, *a):
        self._sinif.update_stats = self._asil
        return False


def alt_kume_metrikleri(kayitlar: list[dict], anahtar_fn, names: dict) -> dict:
    """Görüntü başına kayıtları anahtar_fn(im_name) ile gruplar; her grup için TAZE DetMetrics'e aynı sırayla
    update_stats + process (ap_per_class) uygular. → {grup: {mAP50, mAP50_95, precision, recall, n_goruntu}}."""
    from ultralytics.utils.metrics import DetMetrics

    gruplar: dict[str, list] = {}
    for k in kayitlar:
        gruplar.setdefault(anahtar_fn(k["im_name"]), []).append(k)
    out = {}
    for g, ks in sorted(gruplar.items()):
        dm = DetMetrics(names=dict(names))
        for k in ks:
            dm.update_stats(dict(k))
        dm.process()
        d = dm.results_dict
        out[g] = {"mAP50": float(d["metrics/mAP50(B)"]), "mAP50_95": float(d["metrics/mAP50-95(B)"]),
                  "precision": float(d["metrics/precision(B)"]), "recall": float(d["metrics/recall(B)"]),
                  "n_goruntu": len(ks)}
    return out


def onek_anahtari(im_name: str) -> str:
    """'ccpd_blur__xxx.jpg' → 'ccpd_blur'; 'test__ccpd_green__x.jpg' → 'test'."""
    return Path(im_name).name.split("__")[0]


# ───────────── kilit / mühür / tek sefer ─────────────
def kilit_al(dizin: Path, kilit_adi: str, bilgi: dict, ariza_gerekce: str | None) -> Path:
    dizin.mkdir(parents=True, exist_ok=True)
    kp = dizin / kilit_adi
    try:
        fd = os.open(kp, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({**bilgi, "durum": "BASLADI", "denemeler": [{"zaman": O.simdi(), "pid": os.getpid()}]}, f,
                      ensure_ascii=False, indent=2)
        return kp
    except FileExistsError:
        k = json.loads(kp.read_text(encoding="utf-8"))
        muhur = dizin / "MUHUR.json"
        if k.get("durum") == "BASLADI" and not muhur.exists() and ariza_gerekce and len(k.get("denemeler", [])) == 1:
            if k.get("plan_sha256") != bilgi.get("plan_sha256"):
                raise K5Hatasi("arıza yeniden denemesi AYNI model planıyla (plan_sha256) yapılmalı")
            if k.get("kumeler_sha256") != bilgi.get("kumeler_sha256"):
                raise K5Hatasi("arıza yeniden denemesi AYNI küme listeleriyle yapılmalı")
            k["denemeler"].append({"zaman": O.simdi(), "pid": os.getpid(), "ariza_gerekce": ariza_gerekce})
            O.atomik_json(kp, k)
            return kp
        raise K5Hatasi(f"{kp.name}: değerlendirme zaten yapıldı/başladı (durum {k.get('durum')}, "
                       f"{len(k.get('denemeler', []))} deneme). Ek D §2: BİR KEZ (teknik arızada tek sefer "
                       f"--ariza-yeniden; mühür varsa asla)")


def _salt_okunur(p: Path):
    os.chmod(p, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)


def _gz_kopya(kaynak: Path, hedef: Path):
    with open(kaynak, "rb") as fi, gzip.open(hedef, "wb") as fo:
        shutil.copyfileobj(fi, fo, 1 << 20)


def tek_sefer(*, dizin: Path, kilit_adi: str, sonuc_adi: str, plan: dict, kumeler: dict, degerlendir_fn,
              on_ucus_fn, bilgi: dict, ariza_gerekce: str | None = None, runs: Path = RUNS,
              ayar_fn=None, ilerleme_yolu: Path | None = None) -> dict:
    """Ön-uçuş → KİLİT → her model × her küme BİR kez → ara kayıt → sonuç → MÜHÜR.
    degerlendir_fn(model_pt, liste, data_kos, ayar, cikti, ad) → {mAP50, mAP50_95, precision, recall,
    [n_degerlendirilen], [alt_kumeler], [predictions | predictions_dosyasi], [turetme_fark]}."""
    import onay_degerlendir as OD

    ayar_fn = ayar_fn or OD.ayarlar_kosumdan
    t0 = time.time()
    sha_denetle(plan, kati=True)
    ou = on_ucus_fn()
    if not ou.get("gecti"):
        raise K5Hatasi(f"ön-uçuş KALDI: |fark|={ou.get('fark')} — kilit alınmadı, hedef veriye dokunulmadı")
    bilgi = {**bilgi, "plan_sha256": plan_sha(plan),
             "kumeler_sha256": O.sha256_metin(json.dumps({k: v["sha256"] for k, v in kumeler.items()}, sort_keys=True)),
             "modeller": [m["run"] for m in plan["modeller"]]}
    kp = kilit_al(dizin, kilit_adi, bilgi, ariza_gerekce)
    ara = dizin / "_ara"
    ara.mkdir(parents=True, exist_ok=True)
    sonuclar, dosyalar, yeniden = {}, {}, []

    def ilerleme(adim, run):  # kuyruk/kosum.py --kural için; SONUÇ DEĞERİ YAZILMAZ (yalnız sayaç)
        if ilerleme_yolu:
            O.atomik_json(Path(ilerleme_yolu), {"adim": adim, "toplam": len(plan["modeller"]), "son_model": run,
                                                "gecen_sn": round(time.time() - t0, 1)})
    ilerleme(0, None)
    for m in plan["modeller"]:
        run = m["run"]
        ap = ara / f"{run}.json"
        md = dizin / run
        if ap.exists():  # yalnız arıza yeniden denemesinde olabilir: tamamlanmış model tekrar DEĞERLENDİRİLMEZ
            A = json.loads(ap.read_text(encoding="utf-8"))
            if A.get("best_pt_sha256") == m["beklenen_sha"] and set(A.get("kumeler", {})) == set(kumeler):
                sonuclar[run] = A
                yeniden.append(run)
                for pp in md.glob("preds_*.json.gz"):
                    dosyalar[f"{run}/{pp.name}"] = pp
                ilerleme(len(sonuclar), run)
                continue
            raise K5Hatasi(f"{run}: ara kayıt plana uymuyor (sha/küme) — elle incele")
        if md.exists():
            shutil.rmtree(md)  # yarım kalmış (ara kaydı yazılmamış) model artığı
        md.mkdir(parents=True)
        pt = Path(m["best_pt"])
        if O.sha256_dosya(pt) != m["beklenen_sha"]:  # yüklemeden hemen önce yeniden
            raise K5Hatasi(f"{run}: best.pt sha256 değerlendirme sırasında değişti — DUR")
        rd = Path(runs) / run
        ay = ayar_fn(rd)
        km = {}
        for kad, kb in kumeler.items():
            r = degerlendir_fn(pt, Path(kb["liste"]), rd / "data_kos.yaml", ay, md, kad)
            pp = md / f"preds_{kad}.json.gz"
            if r.get("predictions_dosyasi") and Path(r["predictions_dosyasi"]).exists():
                _gz_kopya(Path(r["predictions_dosyasi"]), pp)
            elif r.get("predictions") is not None:
                with gzip.open(pp, "wt", encoding="utf-8") as f:
                    json.dump(r["predictions"], f)
            if pp.exists():
                dosyalar[f"{run}/{pp.name}"] = pp
            km[kad] = {**{k: float(r[k]) for k in METRIKLER}, "n_liste": kb["n"],
                       "n_degerlendirilen": r.get("n_degerlendirilen"),
                       "alt_kumeler": r.get("alt_kumeler") or {}, "turetme_fark": r.get("turetme_fark")}
        shutil.rmtree(md / "_ul", ignore_errors=True)
        for y in md.glob("data_*.yaml"):
            y.unlink()
        A = {"run": run, "grup": m["grup"], "calisma": m["calisma"], "varyant": m["varyant"], "seed": m["seed"],
             "roller": m["roller"], "best_pt_sha256": m["beklenen_sha"], "ayarlar": ay, "kumeler": km,
             "zaman": O.simdi()}
        O.atomik_json(ap, A)
        sonuclar[run] = A
        ilerleme(len(sonuclar), run)
    uyari = [f"{r}/{k}: liste {v['n_liste']} ≠ değerlendirilen {v['n_degerlendirilen']}"
             for r, A in sonuclar.items() for k, v in A["kumeler"].items()
             if v.get("n_degerlendirilen") is not None and v["n_degerlendirilen"] != v["n_liste"]]
    sp = dizin / sonuc_adi
    O.atomik_json(sp, {"zaman": O.simdi(), "kumeler": kumeler, "on_ucus": ou, "plan": plan,
                       "arizada_yeniden_kullanilan": yeniden, "sayim_uyarilari": uyari, "modeller": sonuclar})
    dosyalar[sp.name] = sp
    for p in sorted(ara.glob("*.json")):
        dosyalar[f"_ara/{p.name}"] = p
    muhur = {"zaman": O.simdi(), "sure_sn": round(time.time() - t0, 1), **bilgi,
             "dosyalar": {k: O.sha256_dosya(v) for k, v in sorted(dosyalar.items())}}
    mp = dizin / "MUHUR.json"
    O.atomik_json(mp, muhur)
    for p in list(dosyalar.values()) + [mp]:
        _salt_okunur(p)
    k = json.loads(kp.read_text(encoding="utf-8"))
    k.update({"durum": "BITTI", "bitis": O.simdi(), "muhur_sha256": O.sha256_dosya(mp)})
    O.atomik_json(kp, k)
    return {"muhur": O._p(mp), "n_model": len(sonuclar), "sure_sn": muhur["sure_sn"], "sayim_uyarilari": uyari,
            "arizada_yeniden_kullanilan": yeniden}


def muhur_dogrula(dizin: Path) -> dict:
    mp = Path(dizin) / "MUHUR.json"
    if not mp.exists():
        raise K5Hatasi(f"mühür yok: {mp}")
    M = json.loads(mp.read_text(encoding="utf-8"))
    bozuk = [k for k, h in M["dosyalar"].items() if not (Path(dizin) / k).exists()
             or O.sha256_dosya(Path(dizin) / k) != h]
    return {"gecti": not bozuk, "bozuk": bozuk, "zaman": M["zaman"]}


# ───────────── istatistik (Ek D §3) ─────────────
def _k4_karar():
    import k4_karar as KK  # holm / eslestirilmis_t: Ç1/Ç2 kararlarıyla AYNI uygulama
    return KK


def holm(pvals: dict) -> dict:
    return _k4_karar().holm(pvals)


def eslestirilmis_t(D: list[float]) -> dict:
    return _k4_karar().eslestirilmis_t(D)


def _deger(A: dict, kume: str, metrik: str, alt: str | None = None):
    k = A["kumeler"].get(kume)
    if k is None:
        return None
    if alt is None:
        return k.get(metrik)
    a = (k.get("alt_kumeler") or {}).get(alt)
    return None if a is None else a.get(metrik)


def _cift_deltalari(modeller: dict, rol_varyant: dict, calisma: str, x: str, y: str, kume: str, metrik: str,
                    alt: str | None = None):
    vx, vy = rol_varyant.get(x), rol_varyant.get(y)
    idx = {(A["calisma"], A["varyant"], A["seed"]): A for A in modeller.values()}
    D, satir, eksik = [], [], []
    for s in SEEDLER:
        ax, ay = idx.get((calisma, vx, s)), idx.get((calisma, vy, s))
        if ax is None or ay is None:
            eksik.append(s)
            continue
        dx, dy = _deger(ax, kume, metrik, alt), _deger(ay, kume, metrik, alt)
        if dx is None or dy is None:
            eksik.append(s)
            continue
        D.append(dx - dy)
        satir.append({"seed": s, "x": dx, "y": dy, "delta": dx - dy})
    return vx, vy, D, satir, eksik


def aile_analizi(sonuc: dict, ciftler_anahtari: str, kumeler: list[str], metrik: str, aile_adi: str) -> dict:
    """Bir Holm ailesi: her çalışma × her (x, y) çifti × her küme için eşleştirilmiş t (n=5, df 4), iki yönlü.
    İki tarafı aynı varyanta çözülen çift atlanır (kayda geçer)."""
    plan = sonuc["plan"]
    testler, atlanan = {}, []
    for c, info in plan["calismalar"].items():
        for x, y in CALISMALAR[c][ciftler_anahtari]:
            for kume in kumeler:
                ad = f"{c}:{x}_vs_{y}:{kume}"
                vx, vy = info["rol_varyant"].get(x), info["rol_varyant"].get(y)
                if vx is None or vy is None:
                    atlanan.append({"test": ad, "neden": f"rol çözülemedi ({x}→{vx}, {y}→{vy})"})
                    continue
                if vx == vy:
                    atlanan.append({"test": ad, "neden": f"iki taraf aynı varyant ({vx}) — Ek D §3 / Ek E §5.1"})
                    continue
                vx, vy, D, satir, eksik = _cift_deltalari(sonuc["modeller"], info["rol_varyant"], c, x, y, kume, metrik)
                if eksik:
                    raise K5Hatasi(f"{ad}: eksik seed {eksik} — eşleştirilmiş test kurulamaz (uydurulmaz)")
                t = eslestirilmis_t(D)
                testler[ad] = {"calisma": c, "x": f"{x}={vx}", "y": f"{y}={vy}", "kume": kume, "metrik": metrik,
                               "seedler": satir, **t}
    hp = holm({k: v["p"] for k, v in testler.items()}) if testler else {}
    for k, v in testler.items():
        v["p_holm"] = hp[k]
        v["anlamli_holm_005"] = hp[k] < 0.05
    return {"aile": aile_adi, "metrik": metrik, "duzeltme": "Holm–Bonferroni, iki yönlü, aile α=0.05",
            "m": len(testler), "testler": testler, "atlanan": atlanan}


def betimsel(degerler: list[float]) -> dict:
    n = len(degerler)
    return {"n": n, "ort": st.mean(degerler) if n else None, "sd": st.stdev(degerler) if n >= 2 else None,
            "min": min(degerler) if n else None, "max": max(degerler) if n else None}


def grup_betimsel(sonuc: dict, kume: str, metrik: str, alt: str | None = None) -> dict:
    """Her (grup, varyant) için betimsel: T-tam B0 n=3 ort ± SD, m04 n=1; çalışma grupları n=5."""
    g: dict[str, list] = {}
    for A in sonuc["modeller"].values():
        v = _deger(A, kume, metrik, alt)
        if v is not None:
            g.setdefault(f"{A['grup']}|{A['varyant']}", []).append(v)
    return {k: betimsel(v) for k, v in sorted(g.items())}


def betimsel_cift_analizi(sonuc: dict, ciftler_anahtari: str, kume: str, metrik: str, alt: str) -> dict:
    """Alt küme (betimsel, DÜZELTİLMEMİŞ) eşleştirilmiş farklar."""
    out = {}
    for c, info in sonuc["plan"]["calismalar"].items():
        for x, y in CALISMALAR[c][ciftler_anahtari]:
            vx, vy = info["rol_varyant"].get(x), info["rol_varyant"].get(y)
            if vx is None or vy is None or vx == vy:
                continue
            _, _, D, satir, eksik = _cift_deltalari(sonuc["modeller"], info["rol_varyant"], c, x, y, kume, metrik, alt)
            if eksik or len(D) < 2:
                out[f"{c}:{x}_vs_{y}"] = {"eksik_seed": eksik}
                continue
            out[f"{c}:{x}_vs_{y}"] = {"seedler": satir, **eslestirilmis_t(D), "duzeltme": "YOK (betimsel)"}
    return out


def nan_yok(x) -> bool:
    return isinstance(x, (int, float)) and math.isfinite(x)


# ───────────── CLI yardımcıları (iki betik ortak) ─────────────
def cli_ortak_argumanlar(p):
    p.add_argument("--calismalar", default="C1,C2,C3",
                   help="virgüllü; C1 (Ç1 proxy), C2 (Ç2 d2k) zorunlu, C3 (Ç3 d2kb, Ek D §5) opsiyonel")
    p.add_argument("--dondurma", action="append", default=[], metavar="CALISMA=YOL",
                   help="dondurma kaydı geçersiz kılma, ör. --dondurma C3=sonuclar/k4-d2kb-dondurma.json")
    p.add_argument("--eksik-calisma-gerekce", default=None,
                   help="opsiyonel bir çalışmanın (C3) dondurma kaydı YOKSA değerlendirmeyi onsuz yapmak için ZORUNLU "
                        "açık gerekçe (ör. 'Ç3 futility DUR'); kilide yazılır")
    p.add_argument("--kuru", action="store_true", help="model YÜKLEMEDEN plan + sha + küme + süre; kilit alınmaz")
    p.add_argument("--ariza-yeniden", default=None, help="kilit BASLADI + mühür yok ise tek sefer yeniden (gerekçe)")
    p.add_argument("--metrics-out", default=None, help="kuyruk için düz metrics.json ({RUN_DIR}/metrics.json); "
                   "YALNIZ mekanik alanlar (n_model, süre, mühür sha) — sonuç değeri YAZILMAZ")
    p.add_argument("--progress-out", default=None, help="{RUN_DIR}/progress.json (model sayacı)")


def metrics_yaz(yol, r: dict, muhur_yolu: Path):
    """Kuyruk sözleşmesi: koşum metrics.json yazmalı. Körleme: mAP vb. değer YAZILMAZ."""
    if not yol:
        return
    O.atomik_json(Path(yol), {"n_model": r["n_model"], "sure_sn": r["sure_sn"],
                              "sayim_uyari_n": len(r.get("sayim_uyarilari", [])),
                              "arizada_yeniden_kullanilan_n": len(r.get("arizada_yeniden_kullanilan", [])),
                              "muhur_sha256": O.sha256_dosya(muhur_yolu), "toplam_sn": r["sure_sn"]})


def cli_plan(a, runs: Path = RUNS, kuru: bool = False, t_tam: bool = True) -> dict:
    dz = {}
    for x in a.dondurma:
        if "=" not in x:
            raise K5Hatasi(f"--dondurma biçimi CALISMA=YOL olmalı: {x}")
        k, v = x.split("=", 1)
        v = Path(v)
        dz[k.strip()] = v if v.is_absolute() else WS / v
    cal = [c.strip() for c in a.calismalar.split(",") if c.strip()]
    plan = model_plani(cal, dz, runs, t_tam=t_tam)
    if not kuru:
        if plan["eksik"]:
            raise K5Hatasi(f"planda EKSİK model/kayıt var ({len(plan['eksik'])}): {plan['eksik'][:3]} — DUR")
        if plan["atlanan_calismalar"]:
            if not a.eksik_calisma_gerekce:
                raise K5Hatasi(f"opsiyonel çalışma(lar)ın dondurma kaydı yok: {plan['atlanan_calismalar']}. Ek D §5: "
                               "test açılışı Ç3 bitene kadar ertelendi. Ç3 olmadan yapılacaksa açık "
                               "--eksik-calisma-gerekce \"...\" ver; yoksa Ç3 dondurmasını bekle.")
            plan["eksik_calisma_gerekce"] = a.eksik_calisma_gerekce
    return plan


def plan_ozeti(plan: dict, sha: list[dict] | None = None) -> dict:
    sd = {s["run"]: s["durum"] for s in (sha or [])}
    return {"n_model": len(plan["modeller"]),
            "gruplar": {g: sum(m["grup"] == g for m in plan["modeller"]) for g in
                        sorted({m["grup"] for m in plan["modeller"]})},
            "modeller": [{"run": m["run"], "grup": m["grup"], "varyant": m["varyant"], "seed": m["seed"],
                          "roller": m["roller"], "sha": sd.get(m["run"])} for m in plan["modeller"]],
            "rol_varyant": {c: v["rol_varyant"] for c, v in plan["calismalar"].items()},
            "eksik": plan["eksik"], "atlanan_calismalar": plan["atlanan_calismalar"]}
