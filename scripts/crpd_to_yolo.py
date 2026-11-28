#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
crpd_to_yolo.py — CRPD (Chinese Road Plate Dataset) TEST bölümü → Ultralytics YOLO (tek sınıf "plate"),
Ç4 HARİCİ, KİLİTLİ test seti. Görüntü KOPYALANMAZ (hardlink). Var olan ccpd_to_yolo.py'ye DOKUNMAZ; etiket
kuralını ondan İMPORT eder (etiket_kutusu "kose_zarfi" + yolo_satiri kırpması) → CCPD ile birebir aynı tanım.

CRPD etiket satırı (README, github.com/yxgong0/CRPD @ 0999f83d): "x1 y1 x2 y2 x3 y3 x4 y4 type content"
  8 sayı = plakanın 4 köşesi; type 0 mavi, 1 sarı tek satır, 2 sarı çift satır, 3 beyaz; content = plaka dizisi.
Etiket kutusu = 4 köşenin eksen-hizalı ZARFI (min/max), görüntüye kırpılır (ccpd_to_yolo.yolo_satiri), satır
"0 cx cy w h". Görüntü başına birden çok plaka olabilir (double/multi) → her plaka bir satır.

Alt komutlar (sıra: resmi → dogrula → sizinti → kur --test → istatistik):
  resmi       zip üye listesinden (data/raw/crpd/uyeler_<alt>.json) resmî test listeleri
              → data/splits/crpd_official/<alt>_test.txt (bir kez; --zorla)
  dogrula     görüntü↔etiket eşleşmesi, başlık boyutu (EXIF), satır ayrıştırma, köşe sırası, görüntü dışı köşe,
              tip/içerik dağılımı → data/splits/crpd_dogrulama.json
  sizinti     CRPD test ↔ CCPD2019 (355 013) + CCPD2020 (11 776): sha1, dHash64 (ccpd_to_yolo ile AYNI tanım;
              önbellek data/hash/ccpd20{19,20}_sha1_dhash.tsv), aynı plaka dizisi, adaylar için dHash256 (tam çözünürlük
              gri 17×16) doğrulaması; CRPD içi tekrar → data/splits/crpd_sizinti.json (+ 'cikarilacak' listesi)
              KOPYA KURALI: sha1 eş  ∨  dHash64 ≤ 4  ∨  (dHash64 ≤ 8 ∧ dHash256 ≤ 32)
              (v1, ilk koşumdan önce: sha1 ∨ (d64≤8 ∧ d256≤32). v2, 2026-10-12 16:05: Ek F taslağı §11.1'in
              'sha1 / dHash ≤ 4 → çıkar' ölçütüyle uyum için 'dHash64 ≤ 4' birleşime EKLENDİ — yalnız daha muhafazakâr;
              hiçbir model sonucu yokken, yalnız hash sayıları biliniyorken yapıldı.)
  kur --test  yolo/crpd_test{,_single,_double,_multi}/images/test__crpd_<alt>__<ad>.jpg (hardlink) + labels/
              + lists/crpd_test*.txt + yaml/KILITLI_crpd_test*.yaml; sizinti 'cikarilacak' ve CRPD içi sha1
              tekrarları (birleşik listede ilk kalır) DIŞLANIR. --test olmadan REDDEDER.
  istatistik  yalnız ETİKETLERDEN (model yok): plaka/görüntü, göreli alan, 640 girişte piksel boyutu, COCO kovaları,
              çözünürlük; CCPD2019 train/test alt kümeleri + CCPD2020 test ile kıyas (CCPD tarafı dosya adından)
              → data/splits/crpd_istatistik.json
Test görüntülerine yalnız istatistik (başlık, hash, etiket metni) için dokunulur; görselleştirme/değerlendirme YOK.
"""
import argparse
import concurrent.futures as cf
import hashlib
import importlib.util
import json
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    pass

HERE = Path(__file__).resolve().parent
WS = HERE.parent


def _yukle(ad):
    spec = importlib.util.spec_from_file_location(ad, HERE / f"{ad}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


cy = _yukle("ccpd_to_yolo")      # etiket_kutusu, yolo_satiri, goruntu_boyutu, dhash64_bayt, min_hamming, ...

ALTLAR = ("single", "double", "multi")
TIP_ADI = {0: "mavi", 1: "sari_tek", 2: "sari_cift", 3: "beyaz"}
KOPYA_D64 = 8          # aday eşiği (dHash256 doğrulamasıyla)
KOPYA_D64_TEK = 4      # tek başına yeterli (Ek F §11.1 ile uyum)
KOPYA_D256 = 32
ON_EK = "test__crpd_"           # hardlink adı öneki → rakip_kos._yol_test_mi ('test' ile başlayan bileşen) RED
simdi = cy.simdi


# ───────────────────────── ayrıştırma + etiket kuralı ─────────────────────────
def satir_ayristir(satir: str):
    """'x1 y1 x2 y2 x3 y3 x4 y4 type content' → {'kose': [(x,y)*4], 'tip': int, 'icerik': str} ya da None."""
    p = satir.strip().split()
    if len(p) < 10:
        return None
    try:
        v = [float(x) for x in p[:8]]
        tip = int(p[8])
    except ValueError:
        return None
    return {"kose": [(v[0], v[1]), (v[2], v[3]), (v[4], v[5]), (v[6], v[7])], "tip": tip, "icerik": " ".join(p[9:])}


def etiket_oku(yol: Path):
    """→ (plakalar, hatali_satir_sayisi)."""
    metin = yol.read_bytes().decode("utf-8-sig")
    out, hatali = [], 0
    for s in metin.splitlines():
        if not s.strip():
            continue
        m = satir_ayristir(s)
        if m is None:
            hatali += 1
        else:
            out.append(m)
    return out, hatali


def zarf(kose):
    """CCPD ile AYNI kural: ccpd_to_yolo.etiket_kutusu(..., 'kose_zarfi') (4 köşenin eksen-hizalı min/max)."""
    return cy.etiket_kutusu({"kose": kose}, "kose_zarfi")


def yolo_satirlari(plakalar, W: int, H: int):
    """→ (satırlar, geçersiz_kutu_sayısı). Kırpma ccpd_to_yolo.yolo_satiri ile (görüntü sınırına)."""
    out, ges = [], 0
    for m in plakalar:
        s = cy.yolo_satiri(zarf(m["kose"]), W, H)
        if s is None:
            ges += 1
        else:
            out.append(s)
    return out, ges


def kose_sirasi_ok(k) -> bool:
    """README örneklerindeki sıra: sol-üst, sağ-üst, sağ-alt, sol-alt (görüntü koordinatı)."""
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = k
    return x2 > x1 and x3 > x4 and y4 > y1 and y3 > y2


# ───────────────────────── yollar ─────────────────────────
class Ortam:
    def __init__(self, a):
        veri = Path(a.veri) if a.veri else WS / "data"
        self.veri = cy.kisa_yol(veri) if not a.uzun_yol else veri
        self.ham = Path(a.ham) if a.ham else self.veri / "raw" / "crpd"
        self.splits = (Path(a.veri) if a.veri else WS / "data") / "splits"
        self.hash = (Path(a.veri) if a.veri else WS / "data") / "hash"
        self.yolo = self.veri / "yolo"
        self.ham19 = Path(a.ham19) if getattr(a, "ham19", None) else self.veri / "raw" / "CCPD2019"
        self.ham20 = Path(a.ham20) if getattr(a, "ham20", None) else self.veri / "raw" / "ccpd2020" / "CCPD2020"

    def resmi(self, alt):
        return self.splits / "crpd_official" / f"{alt}_test.txt"

    def liste(self, alt):
        p = self.resmi(alt)
        if not p.exists():
            raise SystemExit(f"HATA: {p} yok; önce 'resmi'")
        return [x for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]

    def goruntu(self, rel):          # rel = 'CRPD_<alt>/test/images/<ad>.jpg'
        return self.ham / rel

    def etiket(self, rel):
        r = rel.replace("/images/", "/labels/")
        return self.ham / (r.rsplit(".", 1)[0] + ".txt")


# ───────────────────────── resmi ─────────────────────────
def cmd_resmi(a, o: Ortam):
    (o.splits / "crpd_official").mkdir(parents=True, exist_ok=True)
    out = {}
    for alt in ALTLAR:
        lp = o.ham / f"uyeler_{alt}.json"
        u = json.loads(lp.read_text(encoding="utf-8"))
        ims = sorted(m["ad"] for m in u["uyeler"] if not m["dizin"] and m["ad"].startswith(f"CRPD_{alt}/test/images/"))
        labs = {m["ad"] for m in u["uyeler"] if not m["dizin"] and m["ad"].startswith(f"CRPD_{alt}/test/labels/")}
        eksik_etiket = [x for x in ims if (x.replace("/images/", "/labels/").rsplit(".", 1)[0] + ".txt") not in labs]
        p = o.resmi(alt)
        metin = "\n".join(ims) + "\n"
        if p.exists() and p.read_text(encoding="utf-8") != metin and not a.zorla:
            raise SystemExit(f"HATA: {p} farklı içerikle var (bir kez yazılır; --zorla)")
        p.write_text(metin, encoding="utf-8")
        disk = sorted(f"CRPD_{alt}/test/images/{f}" for f in os.listdir(o.ham / f"CRPD_{alt}" / "test" / "images"))
        out[alt] = {"goruntu": len(ims), "etiket": len(labs), "etiketsiz_goruntu": len(eksik_etiket),
                    "disk_eslesme": disk == ims, "liste": str(p), "sha256": cy.dosya_sha256(p),
                    "zip_merkez_dizin_sha256": u["merkez_dizin_sha256"], "zip_boyut": u["boyut"],
                    "zip_last_modified": u["last_modified"]}
        print(f"[{simdi()}] resmi {alt}: {out[alt]}")
    cy.atomik_json(o.splits / "crpd_official" / "ozet.json", out)
    return 0


# ───────────────────────── dogrula ─────────────────────────
def _dogrula_tek(o: Ortam, rel):
    W, H = cy.goruntu_boyutu(str(o.goruntu(rel)))
    plakalar, hatali = etiket_oku(o.etiket(rel))
    return rel, W, H, plakalar, hatali


def cmd_dogrula(a, o: Ortam):
    t0 = time.time()
    rapor = {"zaman": simdi(), "altlar": {}}
    goruntuler = {}
    for alt in ALTLAR:
        L = o.liste(alt)
        im_d = o.ham / f"CRPD_{alt}" / "test" / "images"
        lb_d = o.ham / f"CRPD_{alt}" / "test" / "labels"
        im = {p.stem for p in im_d.iterdir()}
        lb = {p.stem for p in lb_d.iterdir()}
        say = Counter()
        tip, coz, ilk = Counter(), Counter(), Counter()
        icerik_uzunluk = Counter()
        with cf.ThreadPoolExecutor(max(1, a.isci)) as ex:
            for rel, W, H, plakalar, hatali in ex.map(lambda r: _dogrula_tek(o, r), L):
                say["goruntu"] += 1
                say["plaka"] += len(plakalar)
                say["hatali_satir"] += hatali
                coz[f"{W}x{H}"] += 1
                say["plakasiz_goruntu"] += not plakalar
                kayit = []
                for m in plakalar:
                    tip[m["tip"]] += 1
                    icerik_uzunluk[len(m["icerik"])] += 1
                    ilk[m["icerik"][:1]] += 1
                    xs, ys = [c[0] for c in m["kose"]], [c[1] for c in m["kose"]]
                    if min(xs) < 0 or min(ys) < 0 or max(xs) > W or max(ys) > H:
                        say["goruntu_disi_koseli_plaka"] += 1
                    if not kose_sirasi_ok(m["kose"]):
                        say["readme_sirasi_disi"] += 1
                    if any(x != int(x) for x in xs + ys):
                        say["kesirli_koordinat"] += 1
                    z = zarf(m["kose"])
                    if (z[2] - z[0]) < 1 or (z[3] - z[1]) < 1:
                        say["dejenere_zarf"] += 1
                    kayit.append({"kose": m["kose"], "tip": m["tip"], "icerik": m["icerik"]})
                _, ges = yolo_satirlari(plakalar, W, H)
                say["kirpma_sonrasi_gecersiz"] += ges
                goruntuler[rel] = {"W": W, "H": H, "plakalar": kayit}
        rapor["altlar"][alt] = {
            "liste": len(L), "disk_goruntu": len(im), "disk_etiket": len(lb), "eslesmeyen_ad": len(im ^ lb),
            **dict(say), "plaka_per_goruntu": dict(sorted(Counter(len(goruntuler[r]["plakalar"]) for r in L).items())),
            "tip": {TIP_ADI.get(k, str(k)): v for k, v in sorted(tip.items())},
            "icerik_uzunluk": dict(sorted(icerik_uzunluk.items())), "il_ilk_karakter": dict(ilk.most_common()),
            "cozunurluk": dict(coz.most_common())}
        print(f"[{simdi()}] dogrula {alt}: {rapor['altlar'][alt]}")
    rapor["sure_sn"] = round(time.time() - t0, 1)
    rapor["goruntuler"] = goruntuler
    cy.atomik_json(o.splits / (a.cikti or "crpd_dogrulama.json"), rapor)
    return 0


# ───────────────────────── sizinti ─────────────────────────
def dhash256_bayt(veri: bytes):
    """Doğrulama hash'i: tam çözünürlük gri → 17×16 INTER_AREA → yatay fark (256 bit)."""
    import cv2
    import numpy as np
    im = cv2.imdecode(np.frombuffer(veri, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if im is None:
        return None
    k = cv2.resize(im, (17, 16), interpolation=cv2.INTER_AREA)
    return int("".join("1" if b else "0" for b in (k[:, 1:] > k[:, :-1]).flatten()), 2)


def ham256(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def onbellek_oku(p: Path):
    """'rel\tsha1,dhash' satırları → [(rel, sha1, dhash|None)]."""
    out = []
    for s in p.read_text(encoding="utf-8").splitlines():
        if not s.strip():
            continue
        rel, v = s.split("\t", 1)
        sha1, dh = v.split(",", 1)
        out.append((rel, sha1, int(dh, 16) if dh else None))
    return out


def ccpd_plaka(rel: str):
    m = cy.ayristir(os.path.basename(rel))
    return cy.plaka_coz(m["plaka"]) if m else None


def cmd_sizinti(a, o: Ortam):
    import numpy as np
    t0 = time.time()
    rels = [r for alt in ALTLAR for r in o.liste(alt)]
    dg = json.loads((o.splits / "crpd_dogrulama.json").read_text(encoding="utf-8"))["goruntuler"]

    def hesapla(rel):
        b = o.goruntu(rel).read_bytes()
        d = cy.dhash64_bayt(b)
        return rel, hashlib.sha1(b).hexdigest(), d, dhash256_bayt(b)

    with cf.ThreadPoolExecutor(max(1, a.isci)) as ex:
        crpd = list(ex.map(hesapla, rels))
    # önbellek (yeniden üretilebilir): data/hash/crpd_test_sha1_dhash.tsv
    (o.hash / "crpd_test_sha1_dhash.tsv").write_text(
        "".join(f"{r}\t{s},{'' if d is None else format(d, '016x')}\n" for r, s, d, _ in crpd), encoding="utf-8")
    ref = []   # (kaynak, rel, sha1, dhash, plaka)
    for kaynak, dosya in (("ccpd2019", a.onbellek19), ("ccpd2020", a.onbellek20)):
        p = Path(dosya) if dosya else o.hash / f"{kaynak}_sha1_dhash.tsv"
        for rel, s, d in onbellek_oku(p):
            ref.append((kaynak, rel, s, d, ccpd_plaka(rel)))
    n_ref = Counter(k for k, *_ in ref)
    print(f"[{simdi()}] sizinti: CRPD {len(crpd)} görüntü; referans {dict(n_ref)}")
    # (a) sha1
    ref_sha = defaultdict(list)
    for i, (k, rel, s, d, pl) in enumerate(ref):
        ref_sha[s].append(i)
    sha_es = {rel: [ref[i][0] + ":" + ref[i][1] for i in ref_sha[s]] for rel, s, _, _ in crpd if s in ref_sha}
    # (b) dHash64: tüm referansla min Hamming + Hamming ≤ KOPYA_D64 olan TÜM çiftler (aday)
    gecerli = [i for i, r in enumerate(ref) if r[3] is not None]
    R = np.array([ref[i][3] for i in gecerli], dtype=np.uint64)
    q_idx = [i for i, c in enumerate(crpd) if c[2] is not None]
    Q = np.array([crpd[i][2] for i in q_idx], dtype=np.uint64)
    dmin = np.full(len(crpd), 99, dtype=np.int64)
    aday = []   # (crpd_i, ref_i, d64)
    for j in range(0, len(Q), 16):
        x = np.bitwise_count(np.bitwise_xor(Q[j:j + 16, None], R[None, :]))
        for t in range(x.shape[0]):
            qi = q_idx[j + t]
            dmin[qi] = int(x[t].min())
            for ri in np.nonzero(x[t] <= KOPYA_D64)[0]:
                aday.append((qi, gecerli[int(ri)], int(x[t, ri])))
    hist = {}
    for kaynak in ("ccpd2019", "ccpd2020"):
        sec = np.array([i for i in gecerli if ref[i][0] == kaynak])
        Rk = np.array([ref[i][3] for i in sec], dtype=np.uint64)
        dm, _ = cy.min_hamming(Q, Rk)
        hist[kaynak] = cy.hamming_hist(dm)
    # (c) aynı plaka dizisi (yalnız tam okunabilir CRPD içerikleri; CCPD çözülmüş dizisi)
    ref_plaka = defaultdict(list)
    for i, r in enumerate(ref):
        if r[4]:
            ref_plaka[r[4]].append(i)
    ayni_plaka = []      # (crpd_i, ref_i)
    crpd_plaka_n = 0
    for ci, (rel, *_r) in enumerate(crpd):
        for m in dg[rel]["plakalar"]:
            crpd_plaka_n += 1
            for ri in ref_plaka.get(m["icerik"], []):
                ayni_plaka.append((ci, ri))
    # (d) doğrulama: aday + aynı-plaka çiftleri için dHash256 (referans görüntü diskten okunur)
    def ref_yol(ri):
        k, rel = ref[ri][0], ref[ri][1]
        return (o.ham19 if k == "ccpd2019" else o.ham20) / rel

    ciftler = {(ci, ri) for ci, ri, _ in aday} | set(ayni_plaka)
    d256 = {}
    for ci, ri in sorted(ciftler):
        try:
            rb = ref_yol(ri).read_bytes()
        except OSError:
            d256[(ci, ri)] = None
            continue
        h = dhash256_bayt(rb)
        d256[(ci, ri)] = None if (h is None or crpd[ci][3] is None) else ham256(h, crpd[ci][3])
    d64_cift = {(ci, ri): d for ci, ri, d in aday}
    kopya = {}
    for rel in sha_es:
        kopya[rel] = {"neden": "sha1", "esler": sha_es[rel]}
    for (ci, ri), d in d64_cift.items():
        e = d256.get((ci, ri))
        if d <= KOPYA_D64_TEK or (e is not None and e <= KOPYA_D256):
            rel = crpd[ci][0]
            neden = "dhash64<=4" if d <= KOPYA_D64_TEK and not (e is not None and e <= KOPYA_D256) else (
                "dhash64+dhash256" if d > KOPYA_D64_TEK else "dhash64<=4+dhash256")
            kopya.setdefault(rel, {"neden": neden, "esler": []})
            kopya[rel]["esler"].append(f"{ref[ri][0]}:{ref[ri][1]} d64={d} d256={e}")
    aday_kayit = [{"crpd": crpd[ci][0], "ref": f"{ref[ri][0]}:{ref[ri][1]}", "d64": d, "d256": d256.get((ci, ri))}
                  for ci, ri, d in sorted(aday, key=lambda x: (x[2], x[0]))]
    ayni_plaka_kayit = [{"crpd": crpd[ci][0], "ref": f"{ref[ri][0]}:{ref[ri][1]}", "plaka": ref[ri][4],
                         "d64": int(bin(crpd[ci][2] ^ ref[ri][3]).count("1")) if crpd[ci][2] is not None and ref[ri][3] is not None else None,
                         "d256": d256.get((ci, ri))} for ci, ri in ayni_plaka]
    # (e) CRPD içi: sha1 tekrarları ve dHash64 ≤ 4 çiftleri (bilgi)
    ic_sha = defaultdict(list)
    for rel, s, _, _ in crpd:
        ic_sha[s].append(rel)
    ic_tekrar = [v for v in ic_sha.values() if len(v) > 1]
    ic_d4 = 0
    ic_d4_ornek = []
    for j in range(len(Q)):
        x = np.bitwise_count(np.bitwise_xor(Q[j], Q[j + 1:]))
        for t in np.nonzero(x <= 4)[0]:
            ic_d4 += 1
            if len(ic_d4_ornek) < 50:
                ic_d4_ornek.append([crpd[q_idx[j]][0], crpd[q_idx[j + 1 + int(t)]][0], int(x[t])])
    rapor = {
        "zaman": simdi(), "kural": {"kopya": f"sha1 eş ∨ dHash64 ≤ {KOPYA_D64_TEK} ∨ (dHash64 ≤ {KOPYA_D64} ∧ dHash256 ≤ {KOPYA_D256})",
                                    "surum": "v2 (v1 + dHash64 ≤ 4; Ek F §11.1 uyumu)",
                                    "dHash64": "ccpd_to_yolo.dhash64_bayt (1/8 gri, 9×8)",
                                    "dHash256": "tam çözünürlük gri, 17×16 INTER_AREA, yatay fark"},
        "crpd_goruntu": len(crpd), "crpd_dhash_okunamayan": len(crpd) - len(q_idx),
        "referans": dict(n_ref), "referans_dhash_gecerli": len(gecerli),
        "sha1_es": len(sha_es), "sha1_es_ayrinti": sha_es,
        "dhash64_min_hist": {k: v for k, v in hist.items()},
        "dhash64_min_hist_tum": cy.hamming_hist(dmin[q_idx]),
        "aday_cift_d64_le8": len(aday), "aday_crpd_goruntu": len({c for c, _, _ in aday}),
        "aday_d256_dagilim": dict(sorted(Counter(
            ("yok" if v is None else "≤32" if v <= 32 else "33-64" if v <= 64 else "65-96" if v <= 96 else ">96")
            for (c, r), v in d256.items() if (c, r) in d64_cift).items())),
        "adaylar": aday_kayit[:500],
        "crpd_plaka": crpd_plaka_n, "ayni_plaka_cift": len(ayni_plaka),
        "ayni_plaka_crpd_goruntu": len({c for c, _ in ayni_plaka}),
        "ayni_plaka": ayni_plaka_kayit[:500],
        "kopya_goruntu": len(kopya), "kopya": kopya, "cikarilacak": sorted(kopya),
        "crpd_ici_sha1_tekrar_grup": len(ic_tekrar), "crpd_ici_sha1_tekrar": ic_tekrar,
        "crpd_ici_dhash64_le4_cift": ic_d4, "crpd_ici_dhash64_le4_ornek": ic_d4_ornek,
        "crpd_ozdes_720x1160": sum(1 for r in rels if (dg[r]["W"], dg[r]["H"]) == (720, 1160)),
        "sure_sn": round(time.time() - t0, 1)}
    cy.atomik_json(o.splits / (a.cikti or "crpd_sizinti.json"), rapor)
    print(f"[{simdi()}] sizinti: sha1_es={len(sha_es)} aday(d64≤8)={len(aday)} ayni_plaka={len(ayni_plaka)} "
          f"kopya={len(kopya)} ic_sha1_grup={len(ic_tekrar)} ic_d64≤4={ic_d4} hist={rapor['dhash64_min_hist']}")
    return 0


# ───────────────────────── kur ─────────────────────────
def bolum_kur(o: Ortam, ad: str, rels, dg: dict, rapor: dict, isci: int = 4):
    t0 = time.time()
    img_d, lab_d = o.yolo / ad / "images", o.yolo / ad / "labels"
    img_d.mkdir(parents=True, exist_ok=True)
    lab_d.mkdir(parents=True, exist_ok=True)

    def isle(rel):
        alt = rel.split("/", 1)[0].split("_", 1)[1]
        taban = os.path.basename(rel)
        src = o.goruntu(rel)
        hedef_ad = f"{ON_EK}{alt}__{taban}"
        dst, lab = img_d / hedef_ad, lab_d / (hedef_ad.rsplit(".", 1)[0] + ".txt")
        cy.yol_denetle(str(dst)); cy.yol_denetle(str(lab))
        if not src.exists():
            return None, "kaynak_yok", 0, 0, 0
        W, H = cy.goruntu_boyutu(str(src))
        if (W, H) != (dg[rel]["W"], dg[rel]["H"]):
            return None, "boyut_degisti", 0, 0, 0
        plakalar, _ = etiket_oku(o.etiket(rel))
        satirlar, ges = yolo_satirlari(plakalar, W, H)
        if not satirlar:
            return None, "plakasiz", 0, 0, ges
        metin = "\n".join(satirlar) + "\n"
        yeni = yeni_et = 0
        if not dst.exists():
            os.link(src, dst)
            yeni = 1
        if not lab.exists() or lab.read_text(encoding="ascii") != metin:
            lab.write_text(metin, encoding="ascii")
            yeni_et = 1
        return str(dst), None, yeni, yeni_et, ges

    satir, atlanan, n_yeni, n_et, n_ges, n_kutu = [], Counter(), 0, 0, 0, 0
    with cf.ThreadPoolExecutor(max(1, isci)) as ex:
        for dst, neden, yeni, yeni_et, ges in ex.map(isle, rels):
            n_ges += ges
            if dst is None:
                atlanan[neden] += 1
                continue
            satir.append(dst)
            n_yeni += yeni
            n_et += yeni_et
    beklenen = {Path(x).name for x in satir}
    n_artik = 0
    for f in list(img_d.iterdir()):
        if f.name not in beklenen:
            f.unlink(); n_artik += 1
    beklenen_et = {n.rsplit(".", 1)[0] + ".txt" for n in beklenen}
    for f in list(lab_d.iterdir()):
        if f.suffix == ".txt" and f.name not in beklenen_et:
            f.unlink(); n_artik += 1
        elif f.suffix == ".txt":
            n_kutu += sum(1 for s in f.read_text(encoding="ascii").splitlines() if s.strip())
    onb = o.yolo / ad / "labels.cache"
    if onb.exists() and (n_yeni or n_et or n_artik):
        onb.unlink()
    (o.yolo / "lists").mkdir(parents=True, exist_ok=True)
    lst = o.yolo / "lists" / f"{ad}.txt"
    lst.write_text("\n".join(satir) + "\n", encoding="utf-8")
    rapor[ad] = {"giris": len(rels), "yazilan": len(satir), "kutu": n_kutu, "gecersiz_kutu_atilan": n_ges,
                 "yeni_hardlink": n_yeni, "yazilan_etiket": n_et, "silinen_artik": n_artik, "atlanan": dict(atlanan),
                 "etiket_tanimi": "kose_zarfi (ccpd_to_yolo.etiket_kutusu) + yolo_satiri kırpma",
                 "liste_dosyasi": str(lst), "liste_sha256": cy.dosya_sha256(lst),
                 "sure_sn": round(time.time() - t0, 1), "zaman": simdi()}
    print(f"[{simdi()}] {ad}: {rapor[ad]}")


def yaml_yaz(yol: Path, kok: Path, train: str, val: str, not_: str):
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(f"# {not_}\n# crpd_to_yolo.py tarafından üretildi {simdi()}\n"
                   f"path: '{kok}'\ntrain: 'lists/{train}.txt'\nval: 'lists/{val}.txt'\n"
                   f"nc: 1\nnames:\n  0: {cy.SINIF_ADI}\n", encoding="utf-8")


def cmd_kur(a, o: Ortam):
    if not a.test:
        raise SystemExit("CRPD yalnız TEST (Ç4 harici, kilitli) olarak kurulur: --test gerekli")
    sz_p = o.splits / "crpd_sizinti.json"
    if not sz_p.exists():
        raise SystemExit("HATA: önce 'sizinti' (çıkarılacak kopyalar bilinmeden kurulmaz)")
    sz = json.loads(sz_p.read_text(encoding="utf-8"))
    dg = json.loads((o.splits / "crpd_dogrulama.json").read_text(encoding="utf-8"))["goruntuler"]
    cikar = set(sz["cikarilacak"])
    egitim = next((n for n in ("proxy_train_s0", "train") if (o.yolo / "lists" / f"{n}.txt").exists()), None)
    if egitim is None:
        raise SystemExit("HATA: yaml 'train' alanı için CCPD2019 proxy_train_s0/train listesi yok")
    ic_ikinci = set()   # CRPD içi sha1 tekrarlarında (sıralı) ilk dışındakiler — yalnız birleşik listeden
    for grup in sz["crpd_ici_sha1_tekrar"]:
        ic_ikinci |= set(sorted(grup)[1:])
    rapor, kumeler = {}, {}
    hepsi = []
    for alt in ALTLAR:
        L = [r for r in o.liste(alt) if r not in cikar]
        kumeler[f"crpd_test_{alt}"] = L
        hepsi += L
    kumeler["crpd_test"] = [r for r in hepsi if r not in ic_ikinci]
    for ad, rels in kumeler.items():
        bolum_kur(o, ad, rels, dg, rapor, isci=a.isci)
        yaml_yaz(o.yolo / "yaml" / f"KILITLI_{ad}.yaml", o.yolo, egitim, ad,
                 f"TEST KİLİDİ (Ç4 HARİCİ): CRPD {ad} — yalnız Ç4 sonunda bir kez — model.val(data=..., split='val'); "
                 f"train alanı = CCPD2019 {egitim} (şema gereği; eğitim YOK)")
    ozet = {"zaman": simdi(), "cikarilan_kopya": sorted(cikar), "crpd_ici_sha1_dislanan": sorted(ic_ikinci),
            "sizinti_json_sha256": cy.dosya_sha256(sz_p),
            "ccpd_to_yolo_sha256": cy.dosya_sha256(HERE / "ccpd_to_yolo.py"),
            "crpd_to_yolo_sha256": cy.dosya_sha256(Path(__file__)), "bolumler": rapor,
            "yaml": {ad: {"yol": str(o.yolo / "yaml" / f"KILITLI_{ad}.yaml"),
                          "sha256": cy.dosya_sha256(o.yolo / "yaml" / f"KILITLI_{ad}.yaml")} for ad in kumeler}}
    cy.atomik_json(o.yolo / "crpd_kurulum_raporu.json", ozet)
    return 0 if all(not v["atlanan"] for v in rapor.values()) else 1


# ───────────────────────── istatistik ─────────────────────────
def kutu_ozet(kutular, olcek_640=True):
    """kutular: [(w_px, h_px, W, H)] → göreli alan / 640 girişte boyut nicelikleri + COCO kovaları (640'ta)."""
    if not kutular:
        return {"n": 0}
    rel = sorted(w * h / (W * H) for w, h, W, H in kutular)
    s640 = [640 / max(W, H) for _, _, W, H in kutular]
    w640 = sorted(w * s for (w, _, _, _), s in zip(kutular, s640))
    h640 = sorted(h * s for (_, h, _, _), s in zip(kutular, s640))
    a640 = [w * s * h * s for (w, h, _, _), s in zip(kutular, s640)]
    q = (0.01, 0.10, 0.25, 0.50, 0.75, 0.90, 0.99)
    n = len(kutular)
    return {"n": n,
            "goreli_alan": {f"p{int(x*100)}": round(cy.nicelik(rel, x), 6) for x in q},
            "w640_px": {f"p{int(x*100)}": round(cy.nicelik(w640, x), 2) for x in q},
            "h640_px": {f"p{int(x*100)}": round(cy.nicelik(h640, x), 2) for x in q},
            "coco640": {"kucuk_lt32kare": sum(a < 32 ** 2 for a in a640),
                        "orta": sum(32 ** 2 <= a < 96 ** 2 for a in a640),
                        "buyuk_ge96kare": sum(a >= 96 ** 2 for a in a640)},
            "coco640_oran": {"kucuk": round(sum(a < 32 ** 2 for a in a640) / n, 4),
                             "orta": round(sum(32 ** 2 <= a < 96 ** 2 for a in a640) / n, 4),
                             "buyuk": round(sum(a >= 96 ** 2 for a in a640) / n, 4)},
            "h640_lt8px": sum(h < 8 for h in h640), "h640_lt8px_oran": round(sum(h < 8 for h in h640) / n, 4)}


def yolo_kutulari(lab_d: Path, img_d: Path, dg_boyut: dict):
    out = []
    for f in sorted(lab_d.glob("*.txt")):
        W, H = dg_boyut[f.stem]
        for s in f.read_text(encoding="ascii").splitlines():
            if s.strip():
                _, cx, cyy, w, h = s.split()
                out.append((float(w) * W, float(h) * H, W, H))
    return out


def ccpd_kutulari(liste: Path, W=720, H=1160):
    out = []
    for s in liste.read_text(encoding="utf-8").splitlines():
        m = cy.ayristir(os.path.basename(s.strip())) if s.strip() else None
        if m is None:
            continue
        x1, y1, x2, y2 = cy.etiket_kutusu(m, "kose_zarfi")
        x1, x2 = sorted((min(max(x1, 0), W), min(max(x2, 0), W)))
        y1, y2 = sorted((min(max(y1, 0), H), min(max(y2, 0), H)))
        if x2 - x1 >= 1 and y2 - y1 >= 1:
            out.append((x2 - x1, y2 - y1, W, H))
    return out


def cmd_istatistik(a, o: Ortam):
    dg = json.loads((o.splits / "crpd_dogrulama.json").read_text(encoding="utf-8"))["goruntuler"]
    kr = json.loads((o.yolo / "crpd_kurulum_raporu.json").read_text(encoding="utf-8"))
    boyut = {}
    for rel, v in dg.items():
        alt = rel.split("/", 1)[0].split("_", 1)[1]
        boyut[f"{ON_EK}{alt}__{os.path.basename(rel).rsplit('.', 1)[0]}"] = (v["W"], v["H"])
    out = {"zaman": simdi(), "kaynak": "yalnız etiket dosyaları + başlık boyutu; model tahmini YOK", "crpd": {}, "ccpd": {}}
    for ad in kr["bolumler"]:
        k = yolo_kutulari(o.yolo / ad / "labels", o.yolo / ad / "images", boyut)
        imgs = [x.stem for x in (o.yolo / ad / "labels").glob("*.txt")]
        coz = Counter(f"{boyut[s][0]}x{boyut[s][1]}" for s in imgs)
        out["crpd"][ad] = {"goruntu": len(imgs), "plaka": len(k), "plaka_per_goruntu": round(len(k) / max(1, len(imgs)), 3),
                           "cozunurluk": dict(coz.most_common(10)), "cozunurluk_cesit": len(coz), **kutu_ozet(k)}
    L19 = o.splits / "ccpd_official"
    ref = {"ccpd2019_train": L19 / "train.txt"}
    for t in cy.TEST_ALT:
        ref[f"ccpd2019_{t[5:]}"] = L19 / f"{t}.txt"
    ref["ccpd2020_test"] = o.splits / "ccpd2020_official" / "test.txt"
    out["ccpd_eksik_liste"] = sorted(ad for ad, p in ref.items() if not p.exists())
    ref = {ad: p for ad, p in ref.items() if p.exists()}
    if "ccpd2019_train" not in ref:
        raise SystemExit("HATA: splits/ccpd_official/train.txt yok (uç eşikleri için gerekli)")
    for ad, p in ref.items():
        out["ccpd"][ad] = {"kaynak": str(p), **kutu_ozet(ccpd_kutulari(p))}
    # CCPD2019 train göreli alan p5/p95 eşikleri → "fn benzeri" küçük/büyük uç oranları
    tr = sorted(w * h / (W * H) for w, h, W, H in ccpd_kutulari(ref["ccpd2019_train"]))
    e5, e95 = cy.nicelik(tr, 0.05), cy.nicelik(tr, 0.95)
    out["uc_esik_ccpd2019_train"] = {"p5": e5, "p95": e95}

    def uc(kutular):
        r = [w * h / (W * H) for w, h, W, H in kutular]
        return {"kucuk_lt_p5": round(sum(x < e5 for x in r) / max(1, len(r)), 4),
                "buyuk_gt_p95": round(sum(x > e95 for x in r) / max(1, len(r)), 4)}

    for ad in out["crpd"]:
        out["crpd"][ad]["uc_oran"] = uc(yolo_kutulari(o.yolo / ad / "labels", o.yolo / ad / "images", boyut))
    for ad, p in ref.items():
        out["ccpd"][ad]["uc_oran"] = uc(ccpd_kutulari(p))
    cy.atomik_json(o.splits / "crpd_istatistik.json", out)
    for ad, v in {**out["crpd"], **out["ccpd"]}.items():
        print(f"{ad:<22} n={v['n']:>7} rel_p50={v['goreli_alan']['p50']:.5f} h640_p50={v['h640_px']['p50']:>6} "
              f"coco640={v['coco640_oran']} uç={v['uc_oran']}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--veri", default=None)
    p.add_argument("--ham", default=None, help="CRPD ham kökü (varsayılan <veri>/raw/crpd)")
    p.add_argument("--ham19", default=None)
    p.add_argument("--ham20", default=None)
    p.add_argument("--uzun-yol", action="store_true")
    sp = p.add_subparsers(dest="komut", required=True)
    r = sp.add_parser("resmi"); r.add_argument("--zorla", action="store_true")
    d = sp.add_parser("dogrula"); d.add_argument("--isci", type=int, default=4); d.add_argument("--cikti", default=None)
    z = sp.add_parser("sizinti"); z.add_argument("--isci", type=int, default=4); z.add_argument("--cikti", default=None)
    z.add_argument("--onbellek19", default=None); z.add_argument("--onbellek20", default=None)
    k = sp.add_parser("kur"); k.add_argument("--test", action="store_true"); k.add_argument("--isci", type=int, default=4)
    sp.add_parser("istatistik")
    a = p.parse_args(argv)
    o = Ortam(a)
    print(f"veri kökü = {o.veri} | CRPD ham = {o.ham}")
    return {"resmi": cmd_resmi, "dogrula": cmd_dogrula, "sizinti": cmd_sizinti, "kur": cmd_kur,
            "istatistik": cmd_istatistik}[a.komut](a, o)


if __name__ == "__main__":
    sys.exit(main())
