#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
veri_indir_ccpd2020.py — CCPD2020 (CCPD-Green, yeni enerji araçları, 8 karakterli yeşil plaka) arşivini
PROGRAMATİK indirir, SHA256 doğrular, güvenli biçimde açar ve damga bırakır. CCPD2019'un veri_indir.py'sine
dokunmaz (ayrı betik, ayrı hedef dizin).

Kaynaklar (öncelik sırası):
  gdown: Resmî Google Drive (README detectRecog/CCPD @ 02aaea15…, "UPdate on 16/09/2020 … CCPD-Green"),
         id 1m8w1kFxnCEiqz_-t2vTcgrgqNIv986PR, dosya adı CCPD2020.zip
  hf   : HuggingFace aynası htkien95/ccpd2020 (commit be503e89…), LFS sha256 = BEKLENEN_SHA256 (yedek)
  Resmî kaynak hash YAYINLAMAZ. Beklenen hash = HF aynasının LFS oid'i (aynı yükleyicinin CCPD2019 aynası
  resmî GD arşiviyle bayt-özdeş çıkmıştı). Boyut GD Content-Range ile aynıdır (907 711 344 B).

Çıktılar (varsayılan --hedef = <WS>/data/raw/ccpd2020):
  <hedef>/CCPD2020.zip       indirilen + hash doğrulanan arşiv
  <hedef>/CCPD2020/...       açılmış görüntüler (--ac ile)
  <hedef>/indir.log          günlük
  <hedef>/.indirme_tamam     JSON damga (boyut, sha256, kaynak, bölüm sayıları)

Kullanım:
  python -I scripts/veri_indir_ccpd2020.py --ac [--kaynak gdown,hf]
Çıkış kodları: 0 tamam · 2 indirme başarısız · 3 hash uyuşmazlığı · 4 açma hatası
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
import sys
import time
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    pass

ARSIV_ADI = "CCPD2020.zip"
BEKLENEN_BOYUT = 907_711_344
BEKLENEN_SHA256 = "7ce77266d2fa216e1903df47be800b25fa1f408b985920dbb5e15bc6cfd72271"
GD_ID = "1m8w1kFxnCEiqz_-t2vTcgrgqNIv986PR"
HF_URL = ("https://huggingface.co/datasets/htkien95/ccpd2020/resolve/"
          "be503e89159f5e92a5306260b76b82a324d15a34/CCPD2020.zip")
KOK_ON_EK = "CCPD2020"
PARCA = 1 << 20
WS = Path(__file__).resolve().parent.parent


def simdi():
    return datetime.now().isoformat(timespec="seconds")


def uzun(p) -> str:
    s = os.path.abspath(str(p))
    if platform.system() == "Windows" and not s.startswith("\\\\?\\"):
        s = "\\\\?\\" + s
    return s


class Gunluk:
    def __init__(self, yol: Path):
        self.yol = yol
        yol.parent.mkdir(parents=True, exist_ok=True)

    def yaz(self, msj: str):
        satir = f"[{simdi()}] {msj}"
        print(satir, flush=True)
        with open(self.yol, "a", encoding="utf-8") as f:
            f.write(satir + "\n")


def atomik_json(yol: Path, veri: dict):
    tmp = yol.with_name(yol.name + ".tmp")
    tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, yol)


def sha256_dosya(yol: Path) -> str:
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for b in iter(lambda: f.read(8 * PARCA), b""):
            h.update(b)
    return h.hexdigest()


def indir_gdown(arsiv: Path, g: Gunluk, deneme: int = 3):
    import gdown
    for i in range(1, deneme + 1):
        try:
            g.yaz(f"GDOWN deneme {i}/{deneme} id={GD_ID} → {arsiv}")
            gdown.download(id=GD_ID, output=str(arsiv), resume=True, quiet=True)
            if arsiv.exists() and arsiv.stat().st_size == BEKLENEN_BOYUT:
                return
            raise IOError(f"gdown bitti ama boyut {arsiv.stat().st_size if arsiv.exists() else 0}")
        except Exception as e:
            g.yaz(f"GDOWN HATA: {type(e).__name__}: {str(e)[:300]}")
            time.sleep(15 * i)
    raise IOError("gdown başarısız")


def indir_hf(arsiv: Path, g: Gunluk):
    part = arsiv.with_name(arsiv.name + ".part")
    g.yaz(f"HF indirme {HF_URL}")
    req = urllib.request.Request(HF_URL, headers={"User-Agent": "veri_indir_ccpd2020.py"})
    with urllib.request.urlopen(req, timeout=60) as r, open(part, "wb") as f:
        shutil.copyfileobj(r, f, PARCA)
    if part.stat().st_size != BEKLENEN_BOYUT:
        raise IOError(f"HF boyut {part.stat().st_size} != {BEKLENEN_BOYUT}")
    os.replace(part, arsiv)


def guvenli_ad(ad: str) -> bool:
    parcalar = ad.replace("\\", "/").split("/")
    return (not ad.startswith(("/", "\\")) and ":" not in ad and ".." not in parcalar
            and parcalar[0] == KOK_ON_EK)


def ac(arsiv: Path, hedef: Path, g: Gunluk) -> dict:
    """Yalnız CCPD2020/ altındaki düz dosyalar; zip-slip/symlink reddedilir; CRC zipfile tarafından
    okuma sonunda denetlenir (BadZipFile → çıkış 4). Aynı boyutlu mevcut dosya atlanır."""
    n_yaz = n_atla = n_red = 0
    bayt = 0
    with zipfile.ZipFile(arsiv) as zf:
        bozuk = zf.testzip()       # tüm üyelerin CRC'si
        if bozuk is not None:
            raise zipfile.BadZipFile(f"CRC hatalı üye: {bozuk}")
        for m in zf.infolist():
            ad = m.filename
            simge = (m.external_attr >> 16) & 0o170000 == 0o120000
            if not guvenli_ad(ad) or simge:
                n_red += 1
                g.yaz(f"AÇMA-RED: {ad!r}")
                continue
            hedef_yol = hedef / ad
            if m.is_dir():
                os.makedirs(uzun(hedef_yol), exist_ok=True)
                continue
            os.makedirs(uzun(hedef_yol.parent), exist_ok=True)
            u = uzun(hedef_yol)
            if os.path.exists(u) and os.path.getsize(u) == m.file_size:
                n_atla += 1
            else:
                with zf.open(m) as src, open(u + ".tmp", "wb") as out:
                    shutil.copyfileobj(src, out, PARCA)
                os.replace(u + ".tmp", u)
                n_yaz += 1
            bayt += m.file_size
    g.yaz(f"AÇMA BİTTİ yazılan={n_yaz} atlanan={n_atla} reddedilen={n_red} bayt={bayt}")
    return {"yazilan": n_yaz, "atlanan": n_atla, "reddedilen": n_red, "bayt": bayt}


def sayim(kok: Path) -> dict:
    """Her alt dizin (göreli yol) için dosya/jpg sayısı ve bayt."""
    out = {}
    k = uzun(kok)
    for dp, dn, fn in os.walk(k):
        if not fn:
            continue
        rel = os.path.relpath(dp, k).replace("\\", "/")
        b = sum(os.path.getsize(os.path.join(dp, f)) for f in fn)
        out[rel] = {"dosya": len(fn), "jpg": sum(f.lower().endswith(".jpg") for f in fn), "bayt": b}
    return dict(sorted(out.items()))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--hedef", default=str(WS / "data" / "raw" / "ccpd2020"))
    p.add_argument("--kaynak", default="gdown,hf")
    p.add_argument("--ac", action="store_true")
    a = p.parse_args()
    hedef = Path(a.hedef)
    hedef.mkdir(parents=True, exist_ok=True)
    g = Gunluk(hedef / "indir.log")
    arsiv = hedef / ARSIV_ADI
    damga = hedef / ".indirme_tamam"
    t0 = time.time()
    g.yaz(f"BAŞLA hedef={hedef} beklenen={BEKLENEN_BOYUT} B sha256={BEKLENEN_SHA256}")
    bilgi = json.loads(damga.read_text(encoding="utf-8")) if damga.exists() else {}
    if arsiv.exists() and arsiv.stat().st_size == BEKLENEN_BOYUT and bilgi.get("sha256") == BEKLENEN_SHA256:
        g.yaz("Arşiv zaten doğrulanmış (damga) — indirme atlandı")
    else:
        kaynak = None
        for k in [x.strip() for x in a.kaynak.split(",") if x.strip()]:
            try:
                (indir_gdown if k == "gdown" else indir_hf)(arsiv, g)
                kaynak = k
                break
            except Exception as e:
                g.yaz(f"KAYNAK {k} başarısız: {type(e).__name__}: {e}")
        if kaynak is None:
            g.yaz("VAZGEÇ: tüm kaynaklar başarısız")
            return 2
        g.yaz(f"İNDİRME BİTTİ kaynak={kaynak} {arsiv.stat().st_size} B {time.time()-t0:.0f} sn; SHA256")
        sha = sha256_dosya(arsiv)
        if sha != BEKLENEN_SHA256:
            os.replace(arsiv, arsiv.with_name(arsiv.name + ".bozuk"))
            g.yaz(f"HASH UYUŞMAZ ölçülen={sha} beklenen={BEKLENEN_SHA256}")
            return 3
        g.yaz(f"SHA256 EŞLEŞTİ {sha}")
        bilgi = {"arsiv": ARSIV_ADI, "boyut": arsiv.stat().st_size, "sha256": sha, "sha256_eslesme": True,
                 "sha256_beklenen_kaynak": "HF htkien95/ccpd2020@be503e89 LFS oid",
                 "kaynak": kaynak, "url": f"gdown id={GD_ID}" if kaynak == "gdown" else HF_URL,
                 "indirme_bitis": simdi(), "acildi": False}
        atomik_json(damga, bilgi)
    if a.ac:
        try:
            ist = ac(arsiv, hedef, g)
        except Exception as e:
            g.yaz(f"AÇMA HATASI: {type(e).__name__}: {e}")
            return 4
        say = sayim(hedef / KOK_ON_EK)
        for alt, v in say.items():
            g.yaz(f"SAYIM {alt}: {v['dosya']} dosya ({v['jpg']} jpg) {v['bayt']} B")
        bilgi.update({"acildi": True, "acma_bitis": simdi(), "acma": ist, "alt_dizinler": say,
                      "toplam_dosya": sum(v["dosya"] for v in say.values()),
                      "toplam_bayt_acik": sum(v["bayt"] for v in say.values())})
    bilgi["sure_sn"] = round(time.time() - t0, 1)
    atomik_json(damga, bilgi)
    g.yaz(f"TAMAM damga={damga}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
