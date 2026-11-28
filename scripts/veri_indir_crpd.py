#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
veri_indir_crpd.py — CRPD (Chinese Road Plate Dataset; Gong ve ark., JVCIR 86:103541, 2022; arXiv 2205.03582)
alt-küme zip'lerinden YALNIZ İSTENEN BÖLÜMÜN (varsayılan: test) üyelerini, resmî Google Drive bağlantılarından
HTTP Range ile PROGRAMATİK indirir. Arşivin tamamı (single 13.9 GB, double 4.3 GB, multi 1.1 GB) indirilmez:
zip merkez dizini uzaktan okunur, seçilen üyelerin kapsadığı bayt aralığı parça parça (devam ettirilebilir)
çekilir, her üye yerelde CRC32 doğrulanarak açılır. Var olan CCPD betiklerine dokunmaz.

Kaynak (README github.com/yxgong0/CRPD @ 0999f83dc9c13bac55bb573f710ff5fbdd45d6f7):
  CRPD-single GD id 1IBBHlg4VXXYSzq6TJR5S-6i_hTyh-6dD (CRPD_single.zip)
  CRPD-double GD id 14zZ8FG0dnjzAO84Rl4v76GuhYN22bY4C (CRPD_double.zip)
  CRPD-multi  GD id 1Ud1QB-y9kXCWf1J9pegpMUnW5wkPgvis (CRPD_multi.zip)
Resmî kaynak hash YAYINLAMAZ. Pin = (Content-Length, Last-Modified, merkez dizin sha256); üye bütünlüğü = zip CRC32;
açılan her dosyanın sha256'sı <hedef>/<alt>_<bolum>_sha256.tsv'ye yazılır.

Alt komutlar:
  listele  [--alt single,double,multi]            merkez dizin → <hedef>/uyeler_<alt>.json (+ yerleşim özeti)
  indir    --alt single [--bolum test] [--sure 480] aralığı parça parça indir (süre sınırı; yeniden çağrı kaldığı
                                                   yerden devam eder) → tamamlanınca üyeleri aç + doğrula
  durum                                            her alt küme için indirme/açma durumu
Çıkış kodları: 0 tamam · 5 süre doldu (yeniden çağır) · 2 ağ/kaynak hatası · 3 bütünlük hatası
"""
import argparse
import hashlib
import json
import os
import struct
import sys
import time
import urllib.request
import zlib
import zipfile
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    pass

WS = Path(__file__).resolve().parent.parent
REPO_PIN = "github.com/yxgong0/CRPD@0999f83dc9c13bac55bb573f710ff5fbdd45d6f7"
KAYNAK = {
    "single": {"gd": "1IBBHlg4VXXYSzq6TJR5S-6i_hTyh-6dD", "ad": "CRPD_single.zip", "boyut": 13_947_768_531},
    "double": {"gd": "14zZ8FG0dnjzAO84Rl4v76GuhYN22bY4C", "ad": "CRPD_double.zip", "boyut": 4_264_198_895},
    "multi": {"gd": "1Ud1QB-y9kXCWf1J9pegpMUnW5wkPgvis", "ad": "CRPD_multi.zip", "boyut": 1_106_543_684},
}
PARCA = 8 << 20  # tek Range isteği (8 MiB)


def url(gd: str) -> str:
    return f"https://drive.usercontent.google.com/download?id={gd}&export=download&confirm=t"


def simdi():
    return datetime.now().isoformat(timespec="seconds")


def atomik_json(p: Path, veri):
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, p)


def gunluk(hedef: Path, msj: str):
    s = f"[{simdi()}] {msj}"
    print(s, flush=True)
    with open(hedef / "indir.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")


def aralik_oku(u: str, bas: int, son: int, deneme: int = 5) -> tuple[bytes, dict]:
    """[bas, son] (dahil) bayt aralığı. 206 + doğru Content-Range zorunlu."""
    for i in range(1, deneme + 1):
        try:
            req = urllib.request.Request(u, headers={"Range": f"bytes={bas}-{son}", "User-Agent": "veri_indir_crpd.py"})
            with urllib.request.urlopen(req, timeout=120) as r:
                if r.status != 206:
                    raise IOError(f"HTTP {r.status} (206 bekleniyordu)")
                cr = r.headers.get("Content-Range", "")
                if not cr.startswith(f"bytes {bas}-{son}/"):
                    raise IOError(f"Content-Range uyumsuz: {cr!r}")
                veri = r.read()
                if len(veri) != son - bas + 1:
                    raise IOError(f"kısa okuma {len(veri)} != {son - bas + 1}")
                return veri, {"content_range": cr, "last_modified": r.headers.get("Last-Modified"),
                              "disposition": r.headers.get("Content-Disposition")}
        except Exception as e:  # noqa: BLE001
            if i == deneme:
                raise
            print(f"  aralık {bas}-{son} deneme {i}: {type(e).__name__}: {e}", flush=True)
            time.sleep(5 * i)
    raise IOError("ulaşılamaz")


class UzakDosya:
    """zipfile için salt-okur, önbellekli HTTP Range dosya nesnesi (yalnız merkez dizin okuma)."""

    def __init__(self, u: str, boyut: int):
        self.u, self.boyut, self.konum = u, boyut, 0
        self.bloklar: dict[int, bytes] = {}
        self.blok = 1 << 20
        self.istek = 0

    def seekable(self):
        return True

    def tell(self):
        return self.konum

    def seek(self, ofs, nereden=0):
        self.konum = ofs if nereden == 0 else (self.konum + ofs if nereden == 1 else self.boyut + ofs)
        return self.konum

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.boyut - self.konum
        n = max(0, min(n, self.boyut - self.konum))
        out = bytearray()
        while n > 0:
            bno = self.konum // self.blok
            if bno not in self.bloklar:
                bas = bno * self.blok
                son = min(self.boyut, bas + self.blok) - 1
                self.bloklar[bno], _ = aralik_oku(self.u, bas, son)
                self.istek += 1
            b = self.bloklar[bno]
            i = self.konum - bno * self.blok
            al = min(n, len(b) - i)
            out += b[i:i + al]
            self.konum += al
            n -= al
        return bytes(out)


def guvenli(ad: str) -> bool:
    p = ad.replace("\\", "/").split("/")
    return not ad.startswith(("/", "\\")) and ":" not in ad and ".." not in p and "" not in p[:-1]


def bolum_mu(ad: str, bolum: str) -> bool:
    return bolum in [x.lower() for x in ad.replace("\\", "/").split("/")[:-1]]


def cmd_listele(a, hedef: Path):
    for alt in a.alt.split(","):
        k = KAYNAK[alt]
        u = url(k["gd"])
        _, bas = aralik_oku(u, 0, 0)
        toplam = int(bas["content_range"].rsplit("/", 1)[1])
        if toplam != k["boyut"]:
            gunluk(hedef, f"UYARI {alt}: boyut {toplam} != beklenen {k['boyut']}")
        f = UzakDosya(u, toplam)
        with zipfile.ZipFile(f) as zf:
            uyeler = [{"ad": m.filename, "ofs": m.header_offset, "csize": m.compress_size, "size": m.file_size,
                       "crc": m.CRC, "ctype": m.compress_type, "dizin": m.is_dir()} for m in zf.infolist()]
            cd_bas = zf.start_dir
        cd, _ = aralik_oku(u, cd_bas, toplam - 1)
        ozet = {}
        for m in uyeler:
            if m["dizin"]:
                continue
            p = m["ad"].split("/")
            anahtar = "/".join(p[:-1])
            o = ozet.setdefault(anahtar, {"n": 0, "bayt": 0, "ofs_min": None, "ofs_max": None})
            o["n"] += 1
            o["bayt"] += m["csize"]
            o["ofs_min"] = m["ofs"] if o["ofs_min"] is None else min(o["ofs_min"], m["ofs"])
            o["ofs_max"] = m["ofs"] if o["ofs_max"] is None else max(o["ofs_max"], m["ofs"])
        veri = {"alt": alt, "kaynak": REPO_PIN, "gd_id": k["gd"], "url": u, "arsiv": k["ad"], "boyut": toplam,
                "last_modified": bas["last_modified"], "disposition": bas["disposition"],
                "merkez_dizin_ofs": cd_bas, "merkez_dizin_sha256": hashlib.sha256(cd).hexdigest(),
                "uye_sayisi": len(uyeler), "guvensiz_ad": [m["ad"] for m in uyeler if not guvenli(m["ad"])],
                "dizin_ozeti": ozet, "uyeler": uyeler, "zaman": simdi(), "range_istek": f.istek + 2}
        atomik_json(hedef / f"uyeler_{alt}.json", veri)
        gunluk(hedef, f"LİSTELE {alt}: {len(uyeler)} üye, boyut {toplam}, LM {bas['last_modified']}, "
                      f"CD sha256 {veri['merkez_dizin_sha256'][:16]}…, güvensiz ad {len(veri['guvensiz_ad'])}")
        for d, o in sorted(ozet.items()):
            gunluk(hedef, f"   {d}: n={o['n']} bayt={o['bayt']} ofs=[{o['ofs_min']},{o['ofs_max']}]")
    return 0


def secim(liste: dict, bolum: str):
    ms = [m for m in liste["uyeler"] if not m["dizin"] and bolum_mu(m["ad"], bolum)]
    ms.sort(key=lambda m: m["ofs"])
    return ms


def kapsam(liste: dict, ms: list) -> tuple[int, int]:
    """Seçilen üyelerin yerel başlık+veri kapsamı: [ilk ofs, son üyenin ardından gelen üyenin ofs'u)."""
    tum = sorted({m["ofs"] for m in liste["uyeler"]} | {liste["merkez_dizin_ofs"]})
    son = ms[-1]["ofs"]
    sonraki = next(x for x in tum if x > son)
    return ms[0]["ofs"], sonraki


def cmd_indir(a, hedef: Path):
    alt, bolum = a.alt, a.bolum
    lp = hedef / f"uyeler_{alt}.json"
    if not lp.exists():
        raise SystemExit(f"önce: listele --alt {alt}")
    liste = json.loads(lp.read_text(encoding="utf-8"))
    ms = secim(liste, bolum)
    if not ms:
        raise SystemExit(f"{alt}: '{bolum}' bölümünde üye yok")
    if any(not guvenli(m["ad"]) for m in ms):
        raise SystemExit(f"{alt}: güvensiz üye adı var — DUR")
    bas, son = kapsam(liste, ms)
    # bölüm dışı üye kapsam içinde mi? (bitişiklik denetimi)
    secili = {m["ofs"] for m in ms}
    yabanci = [m for m in liste["uyeler"] if bas <= m["ofs"] < son and m["ofs"] not in secili]
    span = son - bas
    gunluk(hedef, f"İNDİR {alt}/{bolum}: {len(ms)} üye, kapsam [{bas},{son}) = {span} B, kapsamdaki yabancı üye "
                  f"{len(yabanci)}")
    if len(yabanci) > 0.05 * len(ms) and not a.yabanci_kabul:
        raise SystemExit(f"bölüm bitişik değil ({len(yabanci)} yabancı üye) — --yabanci-kabul ya da üye-bazlı indirme")
    part = hedef / f"_aralik_{alt}_{bolum}.part"
    meta = hedef / f"_aralik_{alt}_{bolum}.json"
    m0 = {"alt": alt, "bolum": bolum, "bas": bas, "son": son, "lm": liste["last_modified"],
          "cd_sha256": liste["merkez_dizin_sha256"]}
    if meta.exists() and json.loads(meta.read_text(encoding="utf-8")) != m0:
        raise SystemExit("aralık meta uyuşmuyor (kaynak değişmiş?) — .part'ı elle silin")
    atomik_json(meta, m0)
    u = url(liste["gd_id"])
    t0 = time.time()
    mevcut = part.stat().st_size if part.exists() else 0
    mevcut0 = mevcut
    with open(part, "ab") as f:
        while mevcut < span:
            if time.time() - t0 > a.sure:
                gunluk(hedef, f"SÜRE DOLDU {alt}/{bolum}: {mevcut}/{span} B ({100*mevcut/span:.1f}%) — yeniden çağırın")
                return 5
            b = bas + mevcut
            e = min(bas + span, b + PARCA) - 1
            veri, inf = aralik_oku(u, b, e)
            if inf["last_modified"] != liste["last_modified"]:
                raise SystemExit(f"Last-Modified değişti: {inf['last_modified']} != {liste['last_modified']}")
            f.write(veri)
            f.flush()
            mevcut += len(veri)
    hiz = (mevcut - mevcut0) / max(1e-9, time.time() - t0)
    gunluk(hedef, f"ARALIK TAMAM {alt}/{bolum}: {span} B ({hiz/1e6:.2f} MB/s bu çağrıda)")
    return ac(alt, bolum, ms, bas, part, hedef)


def ac(alt, bolum, ms, bas, part: Path, hedef: Path):
    kok = hedef  # üye adları zaten CRPD_<alt>/ ile başlar
    satirlar = []
    n_yaz = n_atla = 0
    with open(part, "rb") as f:
        for m in ms:
            f.seek(m["ofs"] - bas)
            lh = f.read(30)
            sig, _, _, ctype, _, _, _, _, _, nlen, xlen = struct.unpack("<IHHHHHIIIHH", lh)
            if sig != 0x04034B50:
                raise SystemExit(f"yerel başlık imzası bozuk: {m['ad']}")
            f.read(nlen + xlen)  # yerel ad + ek alan (ad merkez dizinden alınır)
            ham = f.read(m["csize"])
            if m["ctype"] == zipfile.ZIP_STORED:
                veri = ham
            elif m["ctype"] == zipfile.ZIP_DEFLATED:
                veri = zlib.decompress(ham, -15)
            else:
                raise SystemExit(f"desteklenmeyen sıkıştırma {m['ctype']}: {m['ad']}")
            if len(veri) != m["size"] or (zlib.crc32(veri) & 0xFFFFFFFF) != m["crc"]:
                raise SystemExit(f"CRC/boyut HATASI: {m['ad']} — DUR (çıkış 3)")
            hedef_yol = kok / m["ad"]
            hedef_yol.parent.mkdir(parents=True, exist_ok=True)
            if hedef_yol.exists() and hedef_yol.stat().st_size == m["size"] and \
                    hashlib.sha256(hedef_yol.read_bytes()).hexdigest() == hashlib.sha256(veri).hexdigest():
                n_atla += 1
            else:
                tmp = hedef_yol.with_name(hedef_yol.name + ".tmp")
                tmp.write_bytes(veri)
                os.replace(tmp, hedef_yol)
                n_yaz += 1
            satirlar.append(f"{hashlib.sha256(veri).hexdigest()}\t{m['size']}\t{m['ad']}")
    tsv = hedef / f"{alt}_{bolum}_sha256.tsv"
    tsv.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    ozet_sha = hashlib.sha256(tsv.read_bytes()).hexdigest()
    damga = hedef / f".tamam_{alt}_{bolum}"
    atomik_json(damga, {"alt": alt, "bolum": bolum, "uye": len(ms), "yazilan": n_yaz, "atlanan": n_atla,
                        "crc_hata": 0, "sha256_listesi": tsv.name, "sha256_listesi_sha256": ozet_sha,
                        "aralik_bayt": part.stat().st_size, "zaman": simdi()})
    gunluk(hedef, f"AÇ {alt}/{bolum}: {len(ms)} üye CRC ✓, yazılan {n_yaz}, atlanan {n_atla}; "
                  f"{tsv.name} sha256 {ozet_sha}")
    part.unlink()
    gunluk(hedef, f"aralık dosyası silindi ({part.name})")
    return 0


def cmd_durum(a, hedef: Path):
    for alt in KAYNAK:
        for p in sorted(hedef.glob(f".tamam_{alt}_*")) + sorted(hedef.glob(f"_aralik_{alt}_*.part")):
            print(p.name, p.stat().st_size if p.suffix == ".part" else p.read_text(encoding="utf-8")[:300])
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("komut", choices=["listele", "indir", "durum"])
    p.add_argument("--hedef", default=str(WS / "data" / "raw" / "crpd"))
    p.add_argument("--alt", default="single,double,multi")
    p.add_argument("--bolum", default="test")
    p.add_argument("--sure", type=float, default=480.0, help="tek çağrıda en fazla indirme süresi (sn)")
    p.add_argument("--yabanci-kabul", action="store_true")
    a = p.parse_args()
    hedef = Path(a.hedef)
    hedef.mkdir(parents=True, exist_ok=True)
    return {"listele": cmd_listele, "indir": cmd_indir, "durum": cmd_durum}[a.komut](a, hedef)


if __name__ == "__main__":
    sys.exit(main())
