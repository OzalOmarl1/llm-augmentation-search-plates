#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
veri_indir.py — CCPD2019.tar.xz'yi programatik indirir (kaldığı yerden devam), SHA256 doğrular,
güvenli biçimde açar ve damga bırakır. YALNIZ standart kütüphane (urllib, hashlib, tarfile, lzma).

Kaynaklar (hepsi bayt-düzeyinde aynı dosya; K2 hazırlıkta doğrulandı, bkz. data_manifest.md):
  gdown: Resmî Google Drive, gdown.download(id=..., resume=True) — şefin 2026-10-07 başlattığı yol.
         Geçici dosya <hedef>/CCPD2019.tar.xz<rastgele>.part; bitince CCPD2019.tar.xz'ye taşınır.
  hf   : HuggingFace aynası htkien95/ccpd2019 (commit 298e2743…), LFS sha256 = BEKLENEN_SHA256
  hf2  : HuggingFace aynası JorgeLlorente/CCPD-Dataset (commit df6ea44c…), aynı LFS sha256
  gd   : Resmî Google Drive (README, detectRecog/CCPD @ 02aaea15…), id 1rdEsCUcIUaYOVRkx5IMTRNA7PcGMmSgc
  Resmî kaynak hash yayınlamaz. Beklenen hash iki bağımsız HF aynasının ortak LFS oid'idir; boyut
  Google Drive Content-Range ile birebir aynıdır (13 164 924 944 B) ve 3 ayrı 1 MiB aralık
  (baş/orta/son) GD ile HF arasında bayt-bayt eşittir.

Çıktılar (varsayılan --hedef = <WS>/data/raw):
  <hedef>/CCPD2019.tar.xz.part     indirme sürerken (Range ile devam)
  <hedef>/CCPD2019.tar.xz          tamamlanan + hash doğrulanan arşiv
  <hedef>/CCPD2019/ccpd_*/...      açılmış görüntüler (--ac ile)
  <hedef>/indir.log                ilerleme günlüğü (≈30 sn'de bir satır)
  <hedef>/.indirme_tamam           JSON damga: boyut, sha256, kaynak, alt klasör dosya sayıları
  <hedef>/.indir.lock              eşzamanlı ikinci kopyayı engeller
  --metrics-out PATH               kosum.py uyumu için düz JSON metrik (kuyruk ile koşulursa)

Kullanım:
  python -I scripts/veri_indir.py --ac [--kaynak gdown,hf,hf2,gd] [--metrics-out {RUN_DIR}/metrics.json]
  (Arşiv başka yolla — ör. şefin gdown komutuyla — zaten indirildiyse: indirme atlanır,
   yalnız boyut + SHA256 doğrulanır, açılır ve damga yazılır.)
  python -I scripts/veri_indir.py --duman 4194304     # yalnız ilk N bayt: erişim/Range/imza testi
Çıkış kodları: 0 tamam · 2 indirme başarısız (tüm kaynaklar) · 3 hash uyuşmazlığı · 4 açma hatası
               · 5 kilit (başka kopya koşuyor) · 6 arşiv var ama boyutu yanlış (indirme sürüyor olabilir)
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
import sys
import tarfile
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    pass

ARSIV_ADI = "CCPD2019.tar.xz"
BEKLENEN_BOYUT = 13_164_924_944
BEKLENEN_SHA256 = "e4fd23c9f289c9e5404d9b25da6b2453714150c71b8804c7e96b9d94debcb44e"
KAYNAKLAR = {
    "hf": "https://huggingface.co/datasets/htkien95/ccpd2019/resolve/"
          "298e2743422e2403b985be61f94de04abdb5225c/CCPD2019.tar.xz",
    "hf2": "https://huggingface.co/datasets/JorgeLlorente/CCPD-Dataset/resolve/"
           "df6ea44c21ed22e53eeb6ac6599be171e54e9abd/CCPD2019.tar.xz",
    "gd": "https://drive.usercontent.google.com/download?id=1rdEsCUcIUaYOVRkx5IMTRNA7PcGMmSgc"
          "&export=download&confirm=t",
}
GD_ID = "1rdEsCUcIUaYOVRkx5IMTRNA7PcGMmSgc"
PARCA = 1 << 20          # 1 MiB okuma bloğu
LOG_ARALIK_SN = 30
UA = "Mozilla/5.0 (veri_indir.py; CCPD2019 K2)"

WS = Path(__file__).resolve().parent.parent


def simdi():
    return datetime.now().isoformat(timespec="seconds")


def uzun(p: Path) -> str:
    """Windows'ta MAX_PATH (260) sınırını aşmak için \\\\?\\ önekli mutlak yol."""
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


def insan(b: float) -> str:
    for u in ("B", "KiB", "MiB", "GiB"):
        if abs(b) < 1024:
            return f"{b:.1f} {u}"
        b /= 1024
    return f"{b:.2f} TiB"


# ───────────────────────── indirme ─────────────────────────
def istek(url: str, bas: int, son: int | None = None, zaman_asimi: int = 60):
    rng = f"bytes={bas}-" if son is None else f"bytes={bas}-{son}"
    req = urllib.request.Request(url, headers={"Range": rng, "User-Agent": UA})
    return urllib.request.urlopen(req, timeout=zaman_asimi)


def yanit_dogrula(r, bas: int):
    """206 + Content-Range toplamı = BEKLENEN_BOYUT ve HTML olmayan içerik (GD kota sayfası)."""
    kod = r.status
    ctype = (r.headers.get("Content-Type") or "").lower()
    if "text/html" in ctype:
        raise IOError(f"HTML yanıt (muhtemel Google Drive kota/uyarı sayfası), Content-Type={ctype}")
    if kod == 206:
        cr = r.headers.get("Content-Range") or ""
        try:
            aralik, toplam = cr.split(" ", 1)[1].split("/")
            ilk = int(aralik.split("-")[0])
            toplam = int(toplam)
        except Exception:
            raise IOError(f"Content-Range ayrıştırılamadı: {cr!r}")
        if toplam != BEKLENEN_BOYUT:
            raise IOError(f"Uzak boyut {toplam} != beklenen {BEKLENEN_BOYUT}")
        if ilk != bas:
            raise IOError(f"Sunucu {ilk}'den başladı, istenen {bas}")
    elif kod == 200:
        if bas != 0:
            raise IOError("Sunucu Range desteklemedi (200) — devam edilemez bu kaynakta")
        cl = int(r.headers.get("Content-Length") or -1)
        if cl not in (-1, BEKLENEN_BOYUT):
            raise IOError(f"Content-Length {cl} != beklenen {BEKLENEN_BOYUT}")
    else:
        raise IOError(f"Beklenmeyen HTTP {kod}")


def indir(part: Path, kaynaklar: list[str], g: Gunluk, max_hata: int = 60) -> str:
    """part dosyasını BEKLENEN_BOYUT'a tamamlar. Son başarılı kaynağın adını döndürür."""
    hata_say = 0
    ardisik = 0
    ki = 0
    son_kaynak = None
    while True:
        mevcut = part.stat().st_size if part.exists() else 0
        if mevcut == BEKLENEN_BOYUT:
            return son_kaynak or "onceden-tamam"
        if mevcut > BEKLENEN_BOYUT:
            raise SystemExit(f"HATA: .part ({mevcut}) beklenenden büyük; dosyayı inceleyin: {part}")
        ad = kaynaklar[ki % len(kaynaklar)]
        url = KAYNAKLAR[ad]
        try:
            g.yaz(f"BAĞLAN kaynak={ad} başlangıç={mevcut} ({100*mevcut/BEKLENEN_BOYUT:.2f}%)")
            with istek(url, mevcut) as r:
                yanit_dogrula(r, mevcut)
                son_kaynak = ad
                ardisik = 0
                t0 = t_log = time.time()
                b0 = mevcut
                with open(part, "ab") as f:
                    while True:
                        blok = r.read(PARCA)
                        if not blok:
                            break
                        f.write(blok)
                        mevcut += len(blok)
                        t = time.time()
                        if t - t_log >= LOG_ARALIK_SN:
                            f.flush()
                            hiz = (mevcut - b0) / max(t - t0, 1e-6)
                            kalan = (BEKLENEN_BOYUT - mevcut) / max(hiz, 1)
                            g.yaz(f"İLERLEME {insan(mevcut)}/{insan(BEKLENEN_BOYUT)} "
                                  f"{100*mevcut/BEKLENEN_BOYUT:.2f}% hız={insan(hiz)}/s "
                                  f"kalan≈{kalan/60:.0f} dk kaynak={ad}")
                            t_log = t
                        if mevcut > BEKLENEN_BOYUT:
                            raise IOError("beklenenden fazla bayt alındı")
            if mevcut < BEKLENEN_BOYUT:
                raise IOError(f"bağlantı erken kapandı ({mevcut}/{BEKLENEN_BOYUT})")
        except (urllib.error.URLError, IOError, OSError, TimeoutError) as e:
            hata_say += 1
            ardisik += 1
            g.yaz(f"HATA #{hata_say} kaynak={ad}: {type(e).__name__}: {e}")
            if hata_say >= max_hata:
                g.yaz("VAZGEÇ: azami hata sayısına ulaşıldı")
                raise SystemExit(2)
            if ardisik >= 3:
                ki += 1
                ardisik = 0
                g.yaz(f"KAYNAK DEĞİŞ → {kaynaklar[ki % len(kaynaklar)]}")
            time.sleep(min(300, 5 * 2 ** min(ardisik, 6)))


def indir_gdown(arsiv: Path, g: Gunluk, deneme: int = 5) -> None:
    """gdown ile resmî Google Drive'dan, gdown'un kendi .part dosyasıyla devam ederek indirir."""
    import gdown  # venv'de kurulu; yoksa ImportError → çağıran sonraki kaynağa geçer
    son_hata = None
    for i in range(1, deneme + 1):
        try:
            g.yaz(f"GDOWN deneme {i}/{deneme} id={GD_ID} → {arsiv}")
            gdown.download(id=GD_ID, output=str(arsiv), resume=True, quiet=True, retries=3)
            if arsiv.exists() and arsiv.stat().st_size == BEKLENEN_BOYUT:
                return
            raise IOError(f"gdown bitti ama boyut {arsiv.stat().st_size if arsiv.exists() else 0}")
        except Exception as e:  # kota sayfası, bağlantı vb.
            son_hata = e
            g.yaz(f"GDOWN HATA: {type(e).__name__}: {str(e)[:300]}")
            time.sleep(min(300, 15 * 2 ** i))
    raise IOError(f"gdown başarısız: {son_hata}")


def sha256_dosya(yol: Path, g: Gunluk) -> str:
    h = hashlib.sha256()
    boy = yol.stat().st_size
    oku = 0
    t_log = time.time()
    with open(yol, "rb") as f:
        while True:
            b = f.read(8 * PARCA)
            if not b:
                break
            h.update(b)
            oku += len(b)
            if time.time() - t_log >= LOG_ARALIK_SN:
                g.yaz(f"SHA256 {100*oku/boy:.1f}%")
                t_log = time.time()
    return h.hexdigest()


# ───────────────────────── açma ─────────────────────────
def guvenli_ad(ad: str) -> bool:
    parcalar = ad.replace("\\", "/").split("/")
    return (not ad.startswith(("/", "\\")) and ":" not in ad and ".." not in parcalar
            and parcalar[0] == "CCPD2019")


def ac(arsiv: Path, hedef: Path, g: Gunluk) -> dict:
    """Akış kipinde (r|xz) sırayla açar; yalnız düz dosya/dizin; mevcut aynı boyutlu dosyayı atlar.
    Yazma \\\\?\\ önekiyle yapılır (MAX_PATH)."""
    n_dosya = n_atla = n_red = 0
    bayt = 0
    t_log = time.time()
    with tarfile.open(uzun(arsiv), mode="r|xz") as tf:
        for m in tf:
            if not guvenli_ad(m.name) or not (m.isfile() or m.isdir()):
                n_red += 1
                g.yaz(f"AÇMA-RED (güvensiz/desteklenmeyen üye): {m.name!r} tip={m.type!r}")
                continue
            hedef_yol = hedef / m.name
            if m.isdir():
                os.makedirs(uzun(hedef_yol), exist_ok=True)
                continue
            os.makedirs(uzun(hedef_yol.parent), exist_ok=True)
            u = uzun(hedef_yol)
            if os.path.exists(u) and os.path.getsize(u) == m.size:
                n_atla += 1
            else:
                src = tf.extractfile(m)
                tmp = u + ".tmp"
                with open(tmp, "wb") as out:
                    shutil.copyfileobj(src, out, PARCA)
                os.replace(tmp, u)
                n_dosya += 1
            bayt += m.size
            if time.time() - t_log >= LOG_ARALIK_SN:
                g.yaz(f"AÇMA yazılan={n_dosya} atlanan={n_atla} {insan(bayt)} son={m.name[:60]}")
                t_log = time.time()
    g.yaz(f"AÇMA BİTTİ yazılan={n_dosya} atlanan(mevcut)={n_atla} reddedilen={n_red} toplam={insan(bayt)}")
    return {"yazilan": n_dosya, "atlanan": n_atla, "reddedilen": n_red, "bayt": bayt}


def sayim(kok: Path) -> dict:
    """CCPD2019/<alt>/ altındaki dosya sayısı ve boyutu (\\\\?\\ ile)."""
    sonuc = {}
    k = uzun(kok)
    if not os.path.isdir(k):
        return sonuc
    for alt in sorted(os.listdir(k)):
        ak = os.path.join(k, alt)
        if not os.path.isdir(ak):
            continue
        n = b = njpg = 0
        with os.scandir(ak) as it:
            for e in it:
                if e.is_file():
                    n += 1
                    b += e.stat().st_size
                    njpg += e.name.lower().endswith(".jpg")
        sonuc[alt] = {"dosya": n, "jpg": njpg, "bayt": b}
    return sonuc


# ───────────────────────── ana ─────────────────────────
def kilit_al(yol: Path, g: Gunluk) -> bool:
    if yol.exists():
        try:
            pid = int(json.loads(yol.read_text(encoding="utf-8")).get("pid", -1))
        except Exception:
            pid = -1
        canli = False
        if pid > 0:
            if platform.system() == "Windows":
                import subprocess
                o = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True)
                canli = str(pid) in o.stdout
            else:
                try:
                    os.kill(pid, 0)
                    canli = True
                except OSError:
                    canli = False
        if canli:
            g.yaz(f"KİLİT: başka kopya koşuyor pid={pid} ({yol}); çıkılıyor")
            return False
        g.yaz(f"Bayat kilit (pid={pid} ölü) kaldırılıyor")
    atomik_json(yol, {"pid": os.getpid(), "baslangic": simdi(), "makine": platform.node()})
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--hedef", default=str(WS / "data" / "raw"))
    p.add_argument("--kaynak", default="gdown,hf,hf2,gd", help="virgüllü öncelik sırası: gdown,hf,hf2,gd")
    p.add_argument("--ac", action="store_true", help="hash doğrulandıktan sonra arşivi aç")
    p.add_argument("--arsivi-sil", action="store_true", help="açma + sayım başarılıysa arşivi sil (önerilmez)")
    p.add_argument("--duman", type=int, default=0, help="yalnız ilk N baytı indir/doğrula (erişim testi)")
    p.add_argument("--metrics-out", default=os.environ.get("RUN_DIR") and
                   str(Path(os.environ["RUN_DIR"]) / "metrics.json"))
    a = p.parse_args()

    hedef = Path(a.hedef)
    hedef.mkdir(parents=True, exist_ok=True)
    g = Gunluk(hedef / "indir.log")
    kaynaklar = [k.strip() for k in a.kaynak.split(",") if k.strip()]
    for k in kaynaklar:
        if k not in KAYNAKLAR and k != "gdown":
            raise SystemExit(f"bilinmeyen kaynak: {k}")

    if a.duman:
        # Erişim testi: her kaynaktan ilk N bayt; imza + Content-Range + kaynaklar arası eşitlik
        sonuc = {}
        for k in [k for k in kaynaklar if k != "gdown"]:
            t0 = time.time()
            try:
                with istek(KAYNAKLAR[k], 0, a.duman - 1) as r:
                    yanit_dogrula(r, 0)
                    veri = r.read()
                dt = time.time() - t0
                sonuc[k] = {"bayt": len(veri), "sha256_ilkN": hashlib.sha256(veri).hexdigest(),
                            "xz_imza": veri[:6] == b"\xfd7zXZ\x00", "sure_sn": round(dt, 2),
                            "hiz_Bps": round(len(veri) / max(dt, 1e-6))}
            except Exception as e:
                sonuc[k] = {"hata": f"{type(e).__name__}: {e}"}
            g.yaz(f"DUMAN {k}: {sonuc[k]}")
        hashler = {v.get("sha256_ilkN") for v in sonuc.values() if "sha256_ilkN" in v}
        print(json.dumps({"duman": sonuc, "kaynaklar_ayni": len(hashler) == 1}, ensure_ascii=False, indent=2))
        return 0 if hashler and len(hashler) == 1 and all("hata" not in v for v in sonuc.values()) else 2

    kilit = hedef / ".indir.lock"
    if not kilit_al(kilit, g):
        return 5
    try:
        damga = hedef / ".indirme_tamam"
        arsiv = hedef / ARSIV_ADI
        part = hedef / (ARSIV_ADI + ".part")
        t_bas = time.time()
        g.yaz(f"BAŞLA hedef={hedef} kaynaklar={kaynaklar} beklenen={BEKLENEN_BOYUT} B sha256={BEKLENEN_SHA256}")
        bilgi = json.loads(damga.read_text(encoding="utf-8")) if damga.exists() else {}

        kaynak_ad = bilgi.get("kaynak")
        if arsiv.exists() and arsiv.stat().st_size == BEKLENEN_BOYUT and bilgi.get("sha256") == BEKLENEN_SHA256:
            g.yaz("Arşiv zaten indirilmiş ve doğrulanmış (damga) — indirme atlandı")
            sha = bilgi["sha256"]
        else:
            if arsiv.exists() and arsiv.stat().st_size != BEKLENEN_BOYUT:
                g.yaz(f"DUR: {arsiv.name} var ama boyutu {arsiv.stat().st_size} != {BEKLENEN_BOYUT}; "
                      "başka bir indirme yazıyor olabilir. Dosyaya dokunulmadı.")
                return 6
            if not arsiv.exists():
                # Başka bir süreç (ör. şefin gdown'u) hâlâ yazıyorsa ona dokunma
                taze = [q.name for q in hedef.glob(ARSIV_ADI + "*.part")
                        if q != part and time.time() - q.stat().st_mtime < 180]
                if taze:
                    g.yaz(f"DUR: başka bir indirme sürüyor gibi (son 3 dk'da değişen: {taze}); "
                          "o bitince bu betiği --ac ile yeniden çalıştırın (indirme atlanır).")
                    return 5
                kaynak_ad = None
                urllib_k = [k for k in kaynaklar if k != "gdown"]
                if "gdown" in kaynaklar:
                    try:
                        indir_gdown(arsiv, g)
                        kaynak_ad = "gdown"
                    except Exception as e:
                        g.yaz(f"gdown kullanılamadı ({type(e).__name__}); urllib kaynaklarına geçiliyor: {urllib_k}")
                if kaynak_ad is None:
                    if not urllib_k:
                        return 2
                    kaynak_ad = indir(part, urllib_k, g)
                    os.replace(part, arsiv)
            g.yaz(f"İNDİRME BİTTİ {insan(arsiv.stat().st_size)} süre={(time.time()-t_bas)/60:.1f} dk; SHA256 hesaplanıyor")
            sha = sha256_dosya(arsiv, g)
            if sha != BEKLENEN_SHA256:
                bozuk = arsiv.with_name(arsiv.name + ".bozuk")
                os.replace(arsiv, bozuk)
                g.yaz(f"HASH UYUŞMAZ: ölçülen={sha} beklenen={BEKLENEN_SHA256}; dosya → {bozuk.name}")
                return 3
            g.yaz(f"SHA256 EŞLEŞTİ {sha}")
            bilgi = {"arsiv": ARSIV_ADI, "boyut": arsiv.stat().st_size, "sha256": sha,
                     "sha256_eslesme": True, "kaynak": kaynak_ad or "onceden-indirilmis",
                     "url": (f"gdown id={GD_ID}" if kaynak_ad in (None, "gdown") else KAYNAKLAR.get(kaynak_ad, "")),
                     "indirme_bitis": simdi(), "acildi": False}
            atomik_json(damga, bilgi)

        if a.ac:
            g.yaz("AÇMA başlıyor (r|xz akış)")
            try:
                ist = ac(arsiv, hedef, g)
            except Exception as e:
                g.yaz(f"AÇMA HATASI: {type(e).__name__}: {e}")
                return 4
            say = sayim(hedef / "CCPD2019")
            toplam = sum(v["dosya"] for v in say.values())
            for alt, v in say.items():
                g.yaz(f"SAYIM {alt}: {v['dosya']} dosya ({v['jpg']} jpg), {insan(v['bayt'])}")
            bilgi.update({"acildi": True, "acma_bitis": simdi(), "acma": ist, "alt_kumeler": say,
                          "toplam_dosya": toplam,
                          "toplam_bayt_acik": sum(v["bayt"] for v in say.values())})
            atomik_json(damga, bilgi)
            if a.arsivi_sil:
                arsiv.unlink()
                g.yaz("Arşiv silindi (--arsivi-sil)")

        bilgi["sure_sn"] = round(time.time() - t_bas, 1)
        atomik_json(damga, bilgi)
        g.yaz(f"TAMAM damga={damga}")
        if a.metrics_out:
            m = {"arsiv_boyut": bilgi["boyut"], "sha256_eslesme": 1, "acildi": int(bool(bilgi.get("acildi"))),
                 "toplam_dosya": bilgi.get("toplam_dosya", 0), "sure_sn": bilgi["sure_sn"]}
            Path(a.metrics_out).parent.mkdir(parents=True, exist_ok=True)
            Path(a.metrics_out).write_text(json.dumps(m), encoding="utf-8")
        return 0
    finally:
        try:
            kilit.unlink()
        except OSError:
            pass


if __name__ == "__main__":
    sys.exit(main())
