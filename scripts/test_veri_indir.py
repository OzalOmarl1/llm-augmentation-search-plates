# -*- coding: utf-8 -*-
"""veri_indir.py birim testleri — data/raw'a DOKUNMAZ; her şey geçici dizinde.
Koşum: python -I scripts/test_veri_indir.py [--ag]   (--ag: ağ testleri: Range-devam, 3 kaynak eşitliği)
"""
import hashlib
import importlib.util
import io
import json
import os
import sys
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("veri_indir", HERE / "veri_indir.py")
vi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vi)

SONUC = []


def kontrol(ad, kosul, detay=""):
    SONUC.append((ad, bool(kosul)))
    print(("GEÇTİ " if kosul else "KALDI ") + ad + (f" — {detay}" if detay else ""))


def sentetik_arsiv(yol: Path, uzun_ad: str):
    """CCPD2019/ccpd_base/<uzun_ad>.jpg + iki kötü üye (yol aşımı, sembolik bağ)."""
    with tarfile.open(yol, "w:xz") as tf:
        def ekle(ad, veri: bytes):
            ti = tarfile.TarInfo(ad)
            ti.size = len(veri)
            tf.addfile(ti, io.BytesIO(veri))
        d = tarfile.TarInfo("CCPD2019"); d.type = tarfile.DIRTYPE; tf.addfile(d)
        d = tarfile.TarInfo("CCPD2019/ccpd_base"); d.type = tarfile.DIRTYPE; tf.addfile(d)
        ekle(f"CCPD2019/ccpd_base/{uzun_ad}", b"\xff\xd8sahte-jpeg" * 100)
        ekle("CCPD2019/ccpd_weather/0-1_2-3&4_5&6-1&1_2&2_3&3_4&4-0_0_0_0_0_0_0-10-20.jpg", b"\xff\xd8x" * 10)
        ekle("CCPD2019/../kacak.txt", b"kotu")
        s = tarfile.TarInfo("CCPD2019/ccpd_base/baglanti.jpg"); s.type = tarfile.SYMTYPE; s.linkname = "C:/Windows/win.ini"
        tf.addfile(s)


def test_yerel():
    tmp = Path(tempfile.mkdtemp(prefix="ccpd_test_"))
    # MAX_PATH'i aşacak derin hedef (>260 karakter)
    derin = tmp / ("d" * 60) / ("e" * 60) / ("f" * 60)
    os.makedirs(vi.uzun(derin), exist_ok=True)
    uzun_ad = "0421922892721-100_74-107&492_386&643-391&653_118&601_105&496_378&548-10_10_14_21_25_31_29-112-112.jpg"
    arsiv = tmp / "CCPD2019.tar.xz"
    sentetik_arsiv(arsiv, uzun_ad)
    g = vi.Gunluk(tmp / "test.log")

    ist = vi.ac(arsiv, derin, g)
    hedef_dosya = derin / "CCPD2019" / "ccpd_base" / uzun_ad
    kontrol("ac: uzun yol (>260) yazıldı", os.path.exists(vi.uzun(hedef_dosya)), f"uzunluk={len(str(hedef_dosya))}")
    kontrol("ac: yol-aşımı ve symlink reddedildi", ist["reddedilen"] == 2 and not (derin / "kacak.txt").exists()
            and not (tmp / "kacak.txt").exists(), str(ist))
    kontrol("ac: 2 dosya yazıldı", ist["yazilan"] == 2, str(ist))
    ist2 = vi.ac(arsiv, derin, g)
    kontrol("ac: ikinci çağrı devam/atlama", ist2["yazilan"] == 0 and ist2["atlanan"] == 2, str(ist2))
    say = vi.sayim(derin / "CCPD2019")
    kontrol("sayim: alt küme sayıları", say.get("ccpd_base", {}).get("jpg") == 1 and say.get("ccpd_weather", {}).get("jpg") == 1, str(say))

    beklenen = hashlib.sha256(arsiv.read_bytes()).hexdigest()
    kontrol("sha256_dosya = hashlib", vi.sha256_dosya(arsiv, g) == beklenen)

    # main() akışı: arşiv önceden var (şefin gdown'u gibi) → indirme atlanır, hash, açma, damga, metrics
    hedef = tmp / "raw"
    hedef.mkdir()
    import shutil
    shutil.copy(arsiv, hedef / vi.ARSIV_ADI)
    vi.BEKLENEN_BOYUT = arsiv.stat().st_size
    vi.BEKLENEN_SHA256 = beklenen
    metr = tmp / "run" / "metrics.json"
    sys.argv = ["veri_indir.py", "--hedef", str(hedef), "--ac", "--metrics-out", str(metr), "--kaynak", "hf"]
    rc = vi.main()
    damga = json.loads((hedef / ".indirme_tamam").read_text(encoding="utf-8"))
    kontrol("main: rc=0 + damga + metrics", rc == 0 and damga["sha256_eslesme"] and damga["acildi"]
            and damga["toplam_dosya"] == 2 and metr.exists(), f"rc={rc} damga={ {k: damga[k] for k in ('boyut','kaynak','toplam_dosya')} }")
    kontrol("main: kilit temizlendi", not (hedef / ".indir.lock").exists())
    rc = vi.main()
    kontrol("main: ikinci çağrı damgadan atlar (rc=0)", rc == 0)

    # yanlış boyutlu arşiv → rc=6, dosyaya dokunulmaz
    hedef2 = tmp / "raw2"; hedef2.mkdir()
    (hedef2 / vi.ARSIV_ADI).write_bytes(b"yarim")
    sys.argv = ["veri_indir.py", "--hedef", str(hedef2), "--kaynak", "hf"]
    rc = vi.main()
    kontrol("main: yanlış boyut → rc=6, dosya korunur", rc == 6 and (hedef2 / vi.ARSIV_ADI).read_bytes() == b"yarim")

    # hash uyuşmazlığı → rc=3, .bozuk
    hedef3 = tmp / "raw3"; hedef3.mkdir()
    shutil.copy(arsiv, hedef3 / vi.ARSIV_ADI)
    vi.BEKLENEN_SHA256 = "0" * 64
    sys.argv = ["veri_indir.py", "--hedef", str(hedef3), "--kaynak", "hf"]
    rc = vi.main()
    kontrol("main: hash uyuşmaz → rc=3 + .bozuk", rc == 3 and (hedef3 / (vi.ARSIV_ADI + ".bozuk")).exists())
    vi.BEKLENEN_BOYUT, vi.BEKLENEN_SHA256 = 13_164_924_944, "e4fd23c9f289c9e5404d9b25da6b2453714150c71b8804c7e96b9d94debcb44e"
    print(f"(geçici dizin: {tmp})")


def test_ag():
    """Range ile devam: .part'a 1 MiB önceden yaz, 2 MiB sonra bağlantıyı kopar, baytları bağımsız
    bir Range isteğiyle karşılaştır. Ayrıca --duman: 3 kaynağın ilk 1 MiB'ı eşit mi."""
    tmp = Path(tempfile.mkdtemp(prefix="ccpd_ag_"))
    g = vi.Gunluk(tmp / "ag.log")
    url = vi.KAYNAKLAR["hf"]
    with vi.istek(url, 0, (1 << 20) - 1) as r:
        bas = r.read()
    part = tmp / "x.part"
    part.write_bytes(bas)
    asil = vi.istek
    sinir = 2 << 20

    class Kesik:
        def __init__(self, r):
            self.r, self.n = r, 0
            self.status, self.headers = r.status, r.headers
        def read(self, k):
            if self.n >= sinir:
                return b""
            b = self.r.read(min(k, sinir - self.n)); self.n += len(b); return b
        def __enter__(self): return self
        def __exit__(self, *a): self.r.close()

    vi.istek = lambda u, b, s=None, zaman_asimi=60: Kesik(asil(u, b, s, zaman_asimi))
    try:
        vi.indir(part, ["hf"], g, max_hata=1)
    except SystemExit as e:
        pass
    finally:
        vi.istek = asil
    boy = part.stat().st_size
    with vi.istek(vi.KAYNAKLAR["gd"], 0, boy - 1) as r:
        ref = r.read()
    kontrol("indir: Range-devam baytları GD referansıyla eşit", boy == 3 << 20 and part.read_bytes() == ref,
            f"boy={boy}")
    sys.argv = ["veri_indir.py", "--hedef", str(tmp / "duman"), "--duman", str(1 << 20), "--kaynak", "hf,hf2,gd"]
    rc = vi.main()
    kontrol("duman: hf/hf2/gd ilk 1 MiB eşit + xz imzası", rc == 0)


if __name__ == "__main__":
    test_yerel()
    if "--ag" in sys.argv[1:] or os.environ.get("AG") == "1":
        test_ag()
    n_ok = sum(ok for _, ok in SONUC)
    print(f"\nÖZET: {n_ok}/{len(SONUC)} geçti")
    sys.exit(0 if n_ok == len(SONUC) else 1)
