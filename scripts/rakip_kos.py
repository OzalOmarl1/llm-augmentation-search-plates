# -*- coding: utf-8 -*-
"""
rakip_kos.py — K3 metrik köprüsü: rakip = Ultralytics YOLOv8 (pip `ultralytics==8.4.174`, varsayılan
augmentation). Rakip koduna DOKUNMAZ (R2): yalnız resmî Python API'si (YOLO().train / .val) ve resmî
callback'ler kullanılır. kosum.py ile sarılarak koşulur:

  python SK/kosum.py --kok WS --varyant baseline --seed 1 --gpu-zorunlu -- \
      WS/env/.venv/Scripts/python.exe WS/scripts/rakip_kos.py --data <data.yaml> --seed 1 \
      --run-dir {RUN_DIR} [--epochs 100 --imgsz 640 --batch 16] [--fraction 20000] \
      [--aug-json '{"degrees":5}' | --aug-json varyantlar/h01.json] [--ek-aug varyantlar/h02_motion.py] \
      [--eval-listeler "val_blur=data/splits/dev/val_blur.txt,weather=data/splits/dev/weather.txt"]

Çıktılar ({RUN_DIR} altında):
  ul/train/…               ultralytics'in kendi çıktısı (args.yaml, results.csv, weights/best.pt, last.pt)
  ul/dilim_<ad>/…          her değerlendirme dilimi için ayrı model.val çıktısı
  metrics.json             DÜZ sözlük (best.pt): mAP50, mAP50_95, precision, recall (+ val_* eşanlamlıları,
                           deney-sozlesmesi.md standart sözleşmesi), <dilim>_mAP50, <dilim>_mAP50_95, egitim_sn,
                           egitim_sure_sn, epoch, best_epoch, gpu, cihaz, vram_tepe_mb, train_img_s, ...
                           ASLA `test_` önekli anahtar yok (test kilidi; K5'e kadar).
  progress.json            her epoch sonunda {"adim","loss","val_mAP50_95","val_mAP50",...} — kosum.py --kural
  preds_<dilim>.json.gz    dilim tahminleri (görüntü başı en iyi 5 kutu, conf>=0.01) — K3.5 hata analizi
  rakip_cfg.json           sürüm, ağırlık sha256, etkin train argümanları, default.yaml.snapshot'tan farklar
  data_kos.yaml            koşumun fiilen kullandığı (mutlak yollu, test anahtarı silinmiş) veri tanımı
  train_alt_kume.txt       --fraction verildiyse seed'li rastgele alt küme listesi (+ alt_kume.json)

Kesin kurallar: cihaz sessizce CPU'ya düşmez (CUDA yoksa çıkış 97; CPU yalnız --cihaz cpu ile);
deterministic=True; seed her koşumda verilen; test listesi değerlendirmesi --test-kilidi-ac olmadan reddedilir.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import importlib
import json
import math
import os
import random
import re
import sys
import time
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

WS = Path(__file__).resolve().parents[1]
VARSAYILAN_AGIRLIK = WS / "rakip" / "weights" / "yolov8n.pt"
SNAPSHOT = WS / "rakip" / "default.yaml.snapshot"

# --aug-json ile değiştirilebilen anahtarlar (yalnız augmentation; lr/epoch vb. buradan DEĞİŞTİRİLEMEZ → tek değişken)
AUG_ANAHTARLARI = {
    "hsv_h", "hsv_s", "hsv_v", "degrees", "translate", "scale", "shear", "perspective", "flipud", "fliplr",
    "bgr", "mosaic", "mixup", "cutmix", "copy_paste", "copy_paste_mode", "close_mosaic", "multi_scale",
}
# CCPD resmî test alt kümeleri (split/test.txt = bunların birleşimi) — K5'e kadar kilitli
TEST_ADLARI = {"test", "ccpd_blur", "ccpd_challenge", "ccpd_db", "ccpd_fn", "ccpd_rotate", "ccpd_tilt",
               "ccpd2020_test"}  # CCPD2020 resmî test (Ek B) — K5'e kadar kilitli
# Ç4 HARİCİ test (CRPD; veri-hazırlayıcı 2026-10-12, data/splits/harici_crpd.json). CCPD testlerinden AYRI kilit:
# --test-kilidi-ac bunu AÇMAZ; rakip_kos HARİCİ'yi HİÇBİR bayrakla değerlendirmez (açılış yalnız harici_degerlendir.py, Ek F §11.3).
HARICI_ADLARI = {"harici", "crpd_test", "crpd_test_single", "crpd_test_double", "crpd_test_multi"}
_HARICI_RE = re.compile(r"(^|/)(test__crpd_|kilitli_(crpd|harici))|(^|/)crpd_[^/]*test", re.IGNORECASE)  # yol "/" ile normalize edilir
TEST_KLASORLERI = ("ccpd_blur", "ccpd_challenge", "ccpd_db", "ccpd_fn", "ccpd_rotate", "ccpd_tilt")
IMG_UZANTI = {"bmp", "dng", "jpeg", "jpg", "mpo", "png", "tif", "tiff", "webp", "pfm", "heic"}


def simdi():
    return datetime.now().isoformat(timespec="seconds")


def sha256(p: Path, n=1 << 20) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(n), b""):
            h.update(b)
    return h.hexdigest()


def atomik_json(p: Path, veri):
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, p)


def sayi_ya_da(x: str):
    try:
        return int(x)
    except ValueError:
        return float(x)


# ───────────────────────── veri tanımı ─────────────────────────
def yaml_oku(p: Path) -> dict:
    import yaml

    return yaml.safe_load(p.read_text(encoding="utf-8")) or {}


def yaml_yaz(p: Path, d: dict):
    import yaml

    p.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False), encoding="utf-8")


def kok_coz(data_yaml: Path, d: dict) -> Path:
    """data.yaml 'path' alanını MUTLAK yola çevirir. Ultralytics göreli 'path'i önce CWD'ye, sonra
    DATASETS_DIR'e göre çözer (yaml klasörüne göre DEĞİL) — bu tuzak burada kapatılır."""
    p = d.get("path")
    if not p:
        return data_yaml.parent.resolve()
    p = Path(p)
    if p.is_absolute():
        return p
    aday = (data_yaml.parent / p).resolve()
    if aday.exists():
        return aday
    raise SystemExit(f"HATA: data.yaml 'path: {p}' göreli ve yaml klasörüne göre bulunamadı ({aday}). "
                     "Mutlak yol ya da yaml'a göre göreli yol yazın.")


def yol_coz(kok: Path, x):
    if isinstance(x, list):
        return [yol_coz(kok, y) for y in x]
    p = Path(x)
    return str(p if p.is_absolute() else (kok / p).resolve())


_TEST_RE = re.compile(r"ccpd_(blur|challenge|db|fn|rotate|tilt)(__|[/\\]|$)", re.IGNORECASE)  # ccpd_blur__x.jpg, ccpd_blur/x
_SON_BILESEN = 4  # yalnız yolun SON 4 bileşeni incelenir (WS kökündeki ör. 'testler' gibi adlar yanlış alarm vermesin)


def _yol_test_mi(yol: str) -> str | None:
    """Tek bir yol/dosya adı için test-kilidi nedeni (yoksa None)."""
    s = str(yol).strip().replace("\\", "/")
    if not s:
        return None
    if _TEST_RE.search(s):
        return f"ccpd_<test-alt-küme> deseni: {s}"
    parcalar = [x for x in s.lower().split("/") if x and x != "."][-_SON_BILESEN:]
    for x in parcalar:
        kok = x.rsplit(".", 1)[0]
        if x.startswith("test") or x.startswith("kilitli_") or kok in TEST_ADLARI:
            return f"'{x}' bileşeni (test*/KILITLI_*/resmî test adı): {s}"
    return None


def _kaynak_ornek(p: Path, n=500) -> list[str]:
    """Liste dosyasının TÜM satırları ya da dizinin ilk n görüntü yolu (içerik denetimi)."""
    if p.is_dir():
        out = []
        for q in p.rglob("*.*"):
            if q.suffix[1:].lower() in IMG_UZANTI:
                out.append(str(q))
                if len(out) >= n:
                    break
        return out
    if p.is_file() and p.suffix.lower() == ".txt":
        return p.read_text(encoding="utf-8", errors="replace").splitlines()  # TÜM satırlar (100k ≈ <1 s)
    return []


def test_nedeni(ad: str, kaynak) -> str | None:
    """Test kilidi: dilim adı, liste/yaml yolu, yaml'ın val/train hedefleri ve liste İÇERİĞİ (tüm satırlar)
    denetlenir. Reddedilenler: ad ya da yolun son 4 bileşeninden biri 'test' veya 'KILITLI_' ile başlıyorsa,
    resmî test adıysa (test, ccpd_blur, …) ya da yol/satırda 'ccpd_<blur|challenge|db|fn|rotate|tilt>__' veya
    '/ccpd_<alt>/' geçiyorsa."""
    if ad and (ad.lower().startswith("test") or ad.lower().startswith("kilitli")):
        return f"dilim adı '{ad}'"
    if kaynak is None:
        return None
    for k in (kaynak if isinstance(kaynak, list) else [kaynak]):
        k = Path(k)
        n = _yol_test_mi(str(k))
        if n:
            return n
        if k.suffix.lower() in {".yaml", ".yml"} and k.is_file():
            d = yaml_oku(k)
            try:
                kk = kok_coz(k, d)
            except SystemExit:
                kk = k.parent
            for alan in ("val", "train"):
                if alan in d:
                    hedef = yol_coz(kk, d[alan])
                    hedef = hedef if isinstance(hedef, list) else [hedef]
                    n = test_nedeni("", [Path(x) for x in hedef])
                    if n:
                        return f"{k.name} → {alan}: {n}"
            continue
        for satir in _kaynak_ornek(k):
            n = _yol_test_mi(satir)
            if n:
                return f"{k.name} içeriği: {n}"
    return None


def harici_nedeni(ad: str, kaynak) -> str | None:
    """Ç4 HARİCİ kilidi: dilim adı, yol (son 4 bileşen), yaml val/train hedefleri ve liste İÇERİĞİ (tüm satırlar)."""
    if ad and ad.lower() in HARICI_ADLARI:
        return f"dilim adı '{ad}'"
    for k in ([] if kaynak is None else (kaynak if isinstance(kaynak, list) else [kaynak])):
        k = Path(k)
        s = "/".join(str(k).replace("\\", "/").split("/")[-_SON_BILESEN:])
        if _HARICI_RE.search(s) or k.stem.lower() in HARICI_ADLARI:
            return f"HARİCİ deseni: {k}"
        if k.suffix.lower() in {".yaml", ".yml"} and k.is_file():
            d = yaml_oku(k)
            try:
                kk = kok_coz(k, d)
            except SystemExit:
                kk = k.parent
            for alan in ("val", "train"):
                if alan in d:
                    h = yol_coz(kk, d[alan])
                    n = harici_nedeni("", [Path(x) for x in (h if isinstance(h, list) else [h])])
                    if n:
                        return f"{k.name} → {alan}: {n}"
            continue
        for satir in _kaynak_ornek(k):
            if _HARICI_RE.search(satir.replace("\\", "/")):
                return f"{k.name} içeriği: HARİCİ satırı {satir}"
    return None


def test_mi(ad: str, liste) -> bool:
    return test_nedeni(ad, liste) is not None


def goruntu_listesi(kaynak) -> list[str]:
    """Ultralytics'in get_img_files mantığıyla (dizin → özyinelemeli, .txt → satırlar) görüntü yolları."""
    out = []
    for p in kaynak if isinstance(kaynak, list) else [kaynak]:
        p = Path(p)
        if p.is_dir():
            out += [str(q) for q in p.rglob("*.*") if q.suffix[1:].lower() in IMG_UZANTI]
        elif p.is_file():
            par = str(p.parent) + os.sep
            for x in p.read_text(encoding="utf-8").strip().splitlines():
                x = x.strip()
                if x:
                    out.append(x.replace("./", par, 1) if x.startswith("./") else x)
        else:
            raise SystemExit(f"HATA: train kaynağı yok: {p}")
    return sorted(x for x in out if x.rpartition(".")[-1].lower() in IMG_UZANTI)


def veri_hazirla(a, rd: Path):
    data_yaml = Path(a.data).resolve()
    if not data_yaml.exists():
        raise SystemExit(f"HATA: data.yaml yok: {data_yaml}")
    d = yaml_oku(data_yaml)
    kok = kok_coz(data_yaml, d)
    for k in ("train", "val"):
        if k not in d:
            raise SystemExit(f"HATA: data.yaml '{k}' anahtarı yok")
    yeni = {k: v for k, v in d.items() if k not in {"test", "download", "path"}}
    yeni["path"] = str(kok)
    yeni["train"] = yol_coz(kok, d["train"])
    yeni["val"] = yol_coz(kok, d["val"])
    if a.val_liste:  # eğitim-içi val (best.pt seçimi + final_eval) için data.yaml val'i yerine sabit liste
        vp = Path(a.val_liste)
        vp = vp if vp.is_absolute() else (WS / vp if (WS / vp).exists() else Path.cwd() / vp)
        if not vp.resolve().exists():
            raise SystemExit(f"HATA: --val-liste yok: {vp}")
        yeni["val"] = str(vp.resolve())
        if vp.suffix.lower() in {".yaml", ".yml"}:
            raise SystemExit("HATA: --val-liste bir .txt liste ya da dizin olmalı (yaml değil)")
    for alan, hedef in (("data.yaml", data_yaml), ("val", yeni["val"]), ("train", yeni["train"])):
        hedefler = [Path(x) for x in hedef] if isinstance(hedef, list) else [Path(hedef)]
        n = harici_nedeni("", hedefler) or test_nedeni("", hedefler)
        if n:
            raise SystemExit(f"HATA (test kilidi): {alan} bir TEST kaynağına işaret ediyor — {n}. "
                             "Eğitim/val asla test kaynağı olamaz (--test-kilidi-ac yalnız --eval-listeler içindir).")
    alt = None
    if a.fraction is not None and not (isinstance(a.fraction, float) and a.fraction >= 1.0):
        # Ultralytics `fraction` SIRALI listenin İLK N'ini alır; CCPD dosya adı alan-oranıyla başladığı için
        # bu, küçük plakalara yanlı bir alt küme verir. Bu yüzden seed'li RASTGELE alt küme listesi yazılır.
        hepsi = goruntu_listesi(yeni["train"])
        n = a.fraction if isinstance(a.fraction, int) else max(1, round(len(hepsi) * a.fraction))
        n = min(n, len(hepsi))
        secim = sorted(random.Random(a.alt_kume_seed).sample(hepsi, n))
        lp = rd / "train_alt_kume.txt"
        lp.write_text("\n".join(secim) + "\n", encoding="utf-8")
        alt = {"kaynak_n": len(hepsi), "n": n, "alt_kume_seed": a.alt_kume_seed, "liste": str(lp),
               "sha256": sha256(lp), "not": "seed'li rastgele örnek; ultralytics fraction (ilk-N) KULLANILMADI"}
        atomik_json(rd / "alt_kume.json", alt)
        yeni["train"] = str(lp)
    out = rd / "data_kos.yaml"
    yaml_yaz(out, yeni)
    return out, yeni, {"orijinal": str(data_yaml), "sha256": sha256(data_yaml), "kok": str(kok), "alt_kume": alt}


def dilimleri_coz(a):
    dilimler = []
    if not a.eval_listeler:
        return dilimler
    for parca in a.eval_listeler.split(","):
        parca = parca.strip()
        if not parca:
            continue
        if "=" not in parca:
            raise SystemExit(f"HATA: --eval-listeler biçimi isim=liste.txt olmalı: {parca}")
        ad, yol = (s.strip() for s in parca.split("=", 1))
        if not ad.replace("_", "").isalnum():
            raise SystemExit(f"HATA: dilim adı yalnız harf/rakam/_ olabilir: {ad}")
        p = Path(yol)
        p = p if p.is_absolute() else (WS / p if (WS / p).exists() else Path.cwd() / p)
        p = p.resolve()
        if not p.exists():
            raise SystemExit(f"HATA: dilim listesi yok: {p}")
        if p.suffix.lower() in {".yaml", ".yml"}:
            # veri ajanının dev yaml'ı (model.val(data=..., split='val') biçimi) → 'val' alanının listesi
            dy = yaml_oku(p)
            if "val" not in dy or not isinstance(dy["val"], str):
                raise SystemExit(f"HATA: dilim yaml'ında tekil 'val' yok: {p}")
            p = Path(yol_coz(kok_coz(p, dy), dy["val"]))
            if not p.exists():
                raise SystemExit(f"HATA: dilim yaml'ının val listesi yok: {p}")
        h = harici_nedeni(ad, p)
        if h:  # bayraktan BAĞIMSIZ: --test-kilidi-ac HARİCİ'yi açmaz
            raise SystemExit(f"HATA (HARİCİ kilit, Ç4): '{ad}' ({p}) — {h}. rakip_kos HARİCİ'yi değerlendirmez; "
                             "açılış yalnız harici_degerlendir.py --ac (Ek F §11.3).")
        neden = test_nedeni(ad, p)
        if neden and not a.test_kilidi_ac:
            raise SystemExit(f"HATA (test kilidi): '{ad}' ({p}) TEST dilimi — {neden}. K5'e kadar kilitli "
                             "(--test-kilidi-ac yalnız K5'te; sonuç test_kilitli.json'a gider).")
        if p.suffix.lower() in {".yaml", ".yml"}:  # dilim yaml'ı → val hedefini mutlak yola çöz
            d = yaml_oku(p)
            if "val" not in d:
                raise SystemExit(f"HATA: dilim yaml'ında 'val' yok: {p}")
            p = Path(yol_coz(kok_coz(p, d), d["val"]))
            if not p.exists():
                raise SystemExit(f"HATA: dilim yaml'ının val hedefi yok: {p}")
        dilimler.append((ad, p, bool(neden)))
    return dilimler


# ───────────────────────── augmentation ─────────────────────────
def aug_oku(a) -> dict:
    if not a.aug_json:
        return {}
    s = a.aug_json.strip()
    if s.startswith("{"):
        d = json.loads(s)
    else:
        p = Path(s)
        p = p if p.is_absolute() else (WS / p if (WS / p).exists() else Path.cwd() / p)
        d = json.loads(p.read_text(encoding="utf-8"))
    d = {k: v for k, v in d.items() if not k.startswith("_")}  # _aciklama vb. yorum anahtarları
    bilinmeyen = set(d) - AUG_ANAHTARLARI
    if bilinmeyen:
        raise SystemExit(f"HATA: --aug-json yalnız augmentation anahtarları alır; bilinmeyen: {sorted(bilinmeyen)} "
                         f"(izinli: {sorted(AUG_ANAHTARLARI)})")
    return d


def ek_aug_yukle(a):
    if not a.ek_aug:
        return None
    p = Path(a.ek_aug)
    p = p if p.is_absolute() else (WS / p if (WS / p).exists() else Path.cwd() / p)
    p = p.resolve()
    if not p.exists():
        raise SystemExit(f"HATA: --ek-aug modülü yok: {p}")
    # İşçi süreçleri (Windows spawn) dönüşüm sınıflarını modül adıyla import edebilsin diye klasör sys.path'e
    for k in (str(p.parent), str(Path(__file__).resolve().parent)):
        if k not in sys.path:
            sys.path.insert(0, k)
    mod = importlib.import_module(p.stem)
    if not (hasattr(mod, "uygula") or hasattr(mod, "albu_listesi")):
        raise SystemExit(f"HATA: {p} ne uygula(trainer) ne albu_listesi() tanımlıyor")
    return mod


# ───────────────────────── metrikler ─────────────────────────
def det_metrik(d: dict) -> dict:
    g = lambda k: float(d.get(k, float("nan")))  # noqa: E731
    return {"mAP50": g("metrics/mAP50(B)"), "mAP50_95": g("metrics/mAP50-95(B)"),
            "precision": g("metrics/precision(B)"), "recall": g("metrics/recall(B)")}


def preds_sikistir(kaynak: Path, hedef: Path, k=5, conf=0.01) -> int:
    if not kaynak.exists():
        return -1
    jd = json.loads(kaynak.read_text(encoding="utf-8"))
    by = {}
    for r in jd:
        if r.get("score", 0) >= conf:
            by.setdefault(str(r["image_id"]), []).append(r)
    out = []
    for iid, rs in by.items():
        rs.sort(key=lambda r: -r["score"])
        for r in rs[:k]:
            out.append({"image_id": iid, "bbox_xywh": [round(v, 2) for v in r["bbox"]],
                        "score": round(r["score"], 5), "cls": int(r.get("category_id", 1)) - 1})
    with gzip.open(hedef, "wt", encoding="utf-8") as f:
        json.dump({"bicim": "COCO bbox [x,y,w,h] piksel (orijinal görüntü), görüntü başı en iyi "
                   f"{k} kutu, score>={conf}; cls 0-tabanlı (ultralytics category_id-1, COCO dışı veri)", "n_goruntu_tahminli": len(by), "tahminler": out}, f)
    kaynak.unlink()
    return len(out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", required=True, help="YOLO data.yaml (veri ajanının ürettiği)")
    p.add_argument("--model", default=str(VARSAYILAN_AGIRLIK), help="ağırlık (.pt) ya da model yaml")
    p.add_argument("--epochs", type=int, default=100, help="ultralytics varsayılanı 100")
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--batch", type=sayi_ya_da, default=16, help="int; -1 AutoBatch; (0,1) VRAM oranı")
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--fraction", type=sayi_ya_da, default=None,
                   help="train alt kümesi: (0,1) oran ya da >1 görüntü sayısı — seed'li RASTGELE (ilk-N değil)")
    p.add_argument("--alt-kume-seed", type=int, default=0, help="alt küme örnekleme seed'i (kollar arasında SABİT)")
    p.add_argument("--val-liste", default=None,
                   help="eğitim-içi val listesi (data.yaml val'ini geçersiz kılar; ör. val'in seed'li 2k/5k alt örneği)")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--aug-json", default=None, help="augmentation override: JSON dizgesi ya da dosya yolu")
    p.add_argument("--ek-aug", default=None, help="eklenti modülü (.py): albu_listesi() ve/veya uygula(trainer)")
    p.add_argument("--eval-listeler", default=None,
                   help="isim=liste.txt|dev.yaml,... (best.pt her dilimde ayrı model.val; yaml ise 'val' listesi)")
    p.add_argument("--optimizer", default="MuSGD",
                   help="SABİT (şef kararı 2026-10-07): MuSGD. optimizer=auto iterasyon sayısına göre AdamW/MuSGD seçtiği "
                        "için proxy (AdamW) ve tam rejim (MuSGD) tutarsız olurdu; auto'nun >10000 iterasyon seçimine eşdeğer")
    p.add_argument("--lr0", type=float, default=0.01, help="auto→MuSGD'nin lr0'ı (0.01)")
    p.add_argument("--warmup-bias-lr", type=float, default=0.0, help="auto'nun ayarladığı 0.0")
    p.add_argument("--workers", type=int, default=8, help="ultralytics varsayılanı 8")
    p.add_argument("--cihaz", default="0", help="'0' (GPU, varsayılan) ya da 'cpu' (yalnız açıkça)")
    p.add_argument("--val-batch", type=int, default=None, help="dilim değerlendirme batch'i (vars. 2×batch)")
    p.add_argument("--preds", choices=["dilimler", "hepsi", "yok"], default="dilimler",
                   help="tahmin kaydı: dilimler (vars.), hepsi (+ana val, ek bir val geçişi), yok")
    p.add_argument("--plots", action="store_true", help="ultralytics grafikleri (vars. kapalı: hız/disk)")
    p.add_argument("--test-kilidi-ac", action="store_true", help="YALNIZ K5: test dilimleri → test_kilitli.json")
    a = p.parse_args()

    t_bas = time.time()
    rd = Path(a.run_dir).resolve()
    rd.mkdir(parents=True, exist_ok=True)
    os.environ["RUN_DIR"] = str(rd)
    # Pinli ortam (env/requirements.lock) koşum içinde DEĞİŞMEZ: ultralytics'in otomatik pip kurulumu kapalı
    os.environ["YOLO_AUTOINSTALL"] = "False"
    import torch

    # ── cihaz: sessiz CPU düşüşü YOK (hesaplama-kaynagi.md §3b)
    if a.cihaz != "cpu":
        if not torch.cuda.is_available():
            print("[rakip_kos] HATA: CUDA yok ama GPU istendi — CPU'ya düşülmüyor.", flush=True)
            sys.exit(97)
        gpu = torch.cuda.get_device_name(int(a.cihaz.split(",")[0]))
        cihaz = f"cuda:{a.cihaz} / {gpu}"
    else:
        gpu, cihaz = "YOK", "cpu (açıkça istendi)"
    print(f"[rakip_kos] cihaz={cihaz} torch={torch.__version__}", flush=True)

    import ultralytics
    from ultralytics import YOLO

    data_kos, veri, veri_kayit = veri_hazirla(a, rd)
    dilimler = dilimleri_coz(a)
    aug = aug_oku(a)
    mod = ek_aug_yukle(a)

    model_p = Path(a.model)
    if not model_p.is_absolute() and (WS / model_p).exists():
        model_p = WS / model_p
    model_p = model_p.resolve() if model_p.exists() else model_p
    # ultralytics yardımcı varlıkları (AMP kontrolü için yolo26n.pt vb.) WS köküne değil rakip/weights'e insin
    (WS / "rakip" / "weights").mkdir(parents=True, exist_ok=True)
    os.chdir(WS / "rakip" / "weights")

    train_kw = dict(data=str(data_kos), epochs=a.epochs, imgsz=a.imgsz, batch=a.batch, seed=a.seed,
                    deterministic=True, device=a.cihaz, workers=a.workers, project=str(rd / "ul"), name="train",
                    exist_ok=True, plots=a.plots, verbose=True, fraction=1.0,
                    optimizer=a.optimizer, lr0=a.lr0, warmup_bias_lr=a.warmup_bias_lr)
    train_kw.update(aug)
    ek_albu = []
    if mod is not None and hasattr(mod, "albu_listesi"):
        import albumentations as A
        from ek_aug_yardim import kayit_yaz, varsayilan_albu_listesi

        ek_albu = list(mod.albu_listesi())
        train_kw["augmentations"] = varsayilan_albu_listesi() + ek_albu  # varsayılanlar KORUNUR, ekler sona
        for t in ek_albu:
            kayit_yaz(None, {"tur": "albu", "dict": A.to_dict(t)})

    # ── etkin ayarların denetim kaydı (default.yaml.snapshot'tan farklar)
    fark = {}
    if SNAPSHOT.exists():
        snap = yaml_oku(SNAPSHOT)
        for k, v in train_kw.items():
            if k in snap and snap[k] != v and k not in {"data", "project", "name", "exist_ok", "device"}:
                fark[k] = {"varsayilan": snap[k], "kosum": v}
    model_sha = sha256(model_p) if Path(model_p).exists() else None
    cfg = {"zaman": simdi(), "ultralytics": ultralytics.__version__, "torch": torch.__version__,
           "cihaz": cihaz, "model": str(model_p), "model_sha256": model_sha, "seed": a.seed,
           "train_kw": {k: (v if k != "augmentations" else [repr(t) for t in v]) for k, v in train_kw.items()},
           "aug_override": aug, "ek_aug": str(a.ek_aug) if a.ek_aug else None,
           "default_snapshot_farki": fark, "veri": veri_kayit,
           "dilimler": [{"ad": d, "liste": str(lp), "test": t} for d, lp, t in dilimler]}
    atomik_json(rd / "rakip_cfg.json", cfg)
    print(f"[rakip_kos] default.yaml'dan farklar: {json.dumps(fark, ensure_ascii=False, default=str)}", flush=True)

    model = YOLO(str(model_p))
    zam = {"epoch_bas": None, "train_sn": [], "val_sn": [], "train_bitis": None}

    def cb_epoch_bas(tr):
        zam["epoch_bas"] = time.time()

    def cb_train_epoch_son(tr):
        zam["train_bitis"] = time.time()
        if zam["epoch_bas"]:
            zam["train_sn"].append(zam["train_bitis"] - zam["epoch_bas"])

    def cb_fit_epoch_son(tr):
        son = time.time()
        final = tr.epoch + 1 > tr.epochs  # final_eval çağrısı (best.pt)
        if not final and zam["train_bitis"]:
            zam["val_sn"].append(son - zam["train_bitis"])
        tl = tr.tloss
        if isinstance(tl, dict):
            loss = float(sum(float(v) for v in tl.values()))
        elif tl is not None:
            loss = float(tl.sum())
        else:
            loss = float("nan")
        m = tr.metrics or {}
        pr = {"adim": int(tr.epoch + 1), "loss": loss,
              "val_mAP50_95": float(m.get("metrics/mAP50-95(B)", float("nan"))),
              "val_mAP50": float(m.get("metrics/mAP50(B)", float("nan"))),
              "toplam_epoch": int(tr.epochs), "epoch_sn": round(zam["train_sn"][-1], 1) if zam["train_sn"] else None,
              "zaman": simdi()}
        if final:
            pr["final_eval_best"] = 1
        if torch.cuda.is_available():
            pr["vram_tepe_mb"] = round(torch.cuda.max_memory_reserved() / 2**20)
        atomik_json(rd / "progress.json", pr)

    model.add_callback("on_train_epoch_start", cb_epoch_bas)
    model.add_callback("on_train_epoch_end", cb_train_epoch_son)
    model.add_callback("on_fit_epoch_end", cb_fit_epoch_son)
    if mod is not None and hasattr(mod, "uygula"):
        model.add_callback("on_pretrain_routine_start", lambda tr: mod.uygula(tr))

    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    model.train(**train_kw)
    egitim_sn = time.time() - t0
    tr = model.trainer
    vram_train = round(torch.cuda.max_memory_reserved() / 2**20) if torch.cuda.is_available() else None
    vram_alloc = round(torch.cuda.max_memory_allocated() / 2**20) if torch.cuda.is_available() else None

    best = Path(tr.best)
    if not best.exists():
        raise SystemExit(f"HATA: best.pt yok: {best}")
    fe = det_metrik(tr.metrics or {})  # ultralytics final_eval (best.pt) — yalnız bilgi amaçlı
    n_train = len(tr.train_loader.dataset)
    met = {}

    # best_epoch: results.csv'de fitness (0.1·mAP50 + 0.9·mAP50-95) en yüksek satır
    best_epoch = None
    rc_csv = Path(tr.save_dir) / "results.csv"
    if rc_csv.exists():
        import csv

        with open(rc_csv, encoding="utf-8") as f:
            rows = [{k.strip(): v for k, v in r.items()} for r in csv.DictReader(f)]
        sk = [(0.1 * float(r["metrics/mAP50(B)"]) + 0.9 * float(r["metrics/mAP50-95(B)"]), int(float(r["epoch"])))
              for r in rows if r.get("metrics/mAP50-95(B)")]
        if sk:
            best_epoch = max(sk)[1]

    # ── dilim değerlendirmeleri (best.pt, ayrı model.val)
    import importlib.util as _iu
    if a.preds != "yok" and _iu.find_spec("faster_coco_eval") is not None:
        # save_json=True iken ultralytics 8.4.174 faster-coco-eval varsa dilim mAP'ini COCO-eval ile DEĞİŞTİRİR →
        # ana val (dahili metrik) ile tutarsızlık. Pinli ortamda paket yok; varsa tahmin kaydı kapatılır.
        print("[rakip_kos] UYARI: faster_coco_eval kurulu — metrik tutarlılığı için --preds yok'a düşüldü", flush=True)
        a.preds = "yok"
    # final_eval (ana val) trainer'ın validator'ıyla AMP açıkken FP16 (quantize=16) ve rect=True (trainer val dataset'i)
    # çıkarım yapar; bağımsız model.val varsayılanı ise FP32 + rect=False (kare letterbox). Dilimler ana val ile AYNI
    # ayarlarla değerlendirilir ki sayılar karşılaştırılabilir olsun (duman testinde 0.1772 vs 0.1754 farkı görüldü).
    q = 16 if (a.cihaz != "cpu" and bool(getattr(tr, "amp", False))) else None
    vb = a.val_batch or (a.batch * 2 if isinstance(a.batch, int) and a.batch > 0 else 32)
    bm = YOLO(str(best))
    kilitli = {}
    alt_grup = {}
    t_eval = time.time()
    # Ana val de dilimlerle AYNI kod yoluyla (bağımsız model.val, aynı ayarlar) değerlendirilir → sayılar birebir
    # karşılaştırılabilir. ultralytics final_eval değeri fe_* anahtarlarında bilgi olarak kalır (küçük FP16 farkı olabilir).
    hedefler = [("val", Path(veri["val"]) if isinstance(veri["val"], str) else None, False)] + list(dilimler)
    for ad, lp, test in hedefler:
        dy = rd / f"data_dilim_{ad}.yaml"
        dd = {k: v for k, v in veri.items() if k not in {"train", "val"}}
        dd.update({"train": veri["train"], "val": str(lp) if lp is not None else veri["val"]})
        yaml_yaz(dy, dd)
        r = bm.val(data=str(dy), split="val", imgsz=a.imgsz, batch=vb, device=a.cihaz, workers=a.workers,
                   project=str(rd / "ul"), name=f"dilim_{ad}", exist_ok=True, plots=False,
                   save_json=(a.preds == "hepsi" or (a.preds == "dilimler" and ad != "val")), verbose=False,
                   quantize=q, rect=True)
        rm = det_metrik(r.results_dict)
        if a.preds == "hepsi" or (a.preds == "dilimler" and ad != "val"):
            preds_sikistir(Path(r.save_dir) / "predictions.json", rd / f"preds_{ad}.json.gz")
        if test:
            kilitli[f"test_{ad}_mAP50"] = rm["mAP50"]
            kilitli[f"test_{ad}_mAP50_95"] = rm["mAP50_95"]
            continue
        if ad == "val":
            met = {**rm, "val_mAP50": rm["mAP50"], "val_mAP50_95": rm["mAP50_95"],
                   "val_precision": rm["precision"], "val_recall": rm["recall"],
                   "fe_mAP50": fe["mAP50"], "fe_mAP50_95": fe["mAP50_95"], **met}
            continue
        met[f"{ad}_mAP50"] = rm["mAP50"]
        met[f"{ad}_mAP50_95"] = rm["mAP50_95"]
        met[f"{ad}_precision"] = rm["precision"]
        met[f"{ad}_recall"] = rm["recall"]
        alt_grup[f"{ad}_mAP50_95"] = rm["mAP50_95"]
        print(f"[rakip_kos] dilim {ad}: mAP50={rm['mAP50']:.4f} mAP50-95={rm['mAP50_95']:.4f}", flush=True)
    eval_sn = time.time() - t_eval

    ep_sayisi = len(zam["train_sn"])
    met.update({
        "egitim_sn": round(egitim_sn, 1), "egitim_sure_sn": round(egitim_sn, 1),
        "dilim_eval_sn": round(eval_sn, 1), "toplam_sn": round(time.time() - t_bas, 1),
        "epoch": ep_sayisi, "epoch_istenen": a.epochs, "best_epoch": best_epoch,
        "n_train": n_train, "seed": a.seed, "imgsz": a.imgsz,
        "batch": int(tr.batch_size) if tr.batch_size else None,
        "train_epoch_sn_ort": round(sum(zam["train_sn"]) / ep_sayisi, 2) if ep_sayisi else None,
        "val_epoch_sn_ort": round(sum(zam["val_sn"]) / len(zam["val_sn"]), 2) if zam["val_sn"] else None,
        "train_img_s": round(n_train * ep_sayisi / sum(zam["train_sn"]), 1) if ep_sayisi and sum(zam["train_sn"]) else None,
        # kararlı hız: ilk epoch (işçi başlatma/ısınma) hariç
        "train_img_s_kararli": (round(n_train * (ep_sayisi - 1) / sum(zam["train_sn"][1:]), 1)
                                if ep_sayisi > 1 and sum(zam["train_sn"][1:]) else None),
        "vram_tepe_mb": vram_train, "vram_tepe_alloc_mb": vram_alloc,
        "param_sayisi": int(sum(x.numel() for x in bm.model.parameters())),
        "gpu": gpu, "cihaz": cihaz, "val_fp16": int(q == 16),
        "optimizer": type(tr.optimizer).__name__ if getattr(tr, "optimizer", None) is not None else str(tr.args.optimizer),
        "optimizer_arg": str(a.optimizer), "lr0": float(tr.args.lr0), "warmup_bias_lr": float(tr.args.warmup_bias_lr),
        "momentum": float(tr.args.momentum),
    })
    if alt_grup:
        met["alt_grup"] = alt_grup
    # TEST KİLİDİ: metrics.json'da test_ önekli anahtar olamaz
    sizinti = [k for k in met if k.lower().startswith(("test", "harici"))]
    if sizinti:
        raise SystemExit(f"HATA (test kilidi): metrics.json'a test anahtarı yazılmak üzereydi: {sizinti}")
    for k, v in list(met.items()):
        if isinstance(v, float) and not math.isfinite(v):
            print(f"[rakip_kos] UYARI: {k}={v} (sonlu değil)", flush=True)
    if kilitli:
        atomik_json(rd / "test_kilitli.json", {"zaman": simdi(), **kilitli})
    atomik_json(rd / "metrics.json", met)
    print(f"[rakip_kos] metrics.json yazıldı: mAP50={met['mAP50']:.4f} mAP50_95={met['mAP50_95']:.4f} "
          f"egitim_sn={met['egitim_sn']} epoch={ep_sayisi} vram_tepe_mb={vram_train}", flush=True)


if __name__ == "__main__":
    main()
