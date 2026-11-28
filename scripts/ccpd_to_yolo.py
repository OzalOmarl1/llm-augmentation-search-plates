#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
ccpd_to_yolo.py — CCPD2019 → Ultralytics YOLO (tek sınıf "plate"), görüntü KOPYALAMADAN.

Alt komutlar (sıra: dogrula → proxy → valalt → dilimle → kur → sizinti):
  dogrula : resmî split listelerindeki her görüntü diskte var mı + ad ayrıştırma + bbox/köşe tutarlılığı
            → data/splits/ccpd_dogrulama.json                               (görüntü başlığı okur)
  proxy   : resmî train/val'den seed'li örneklemler (yalnız dosya adları; görüntü gerekmez)
            proxy_train_s{k} (N), val_sec_s{k} (V), proxy_val_s{k} (M ⊂ val_sec)
            → data/splits/ccpd_proxy_seed{k}.json   (bir kez yazılır; --zorla olmadan üzerine yazmaz)
  temizle : val türevleri + weather dilimlerinden testle BAYT-ÖZDEŞ (sha1) görüntüleri çıkarır, aynı seed
            sırasıyla N'yi korur (train'e dokunmaz) → data/splits/ccpd_temiz_seed{k}.json (kur öncelikli okur)
  valalt  : ek seed'li val alt-örneği (ör. --m 5000 --ad val5k; tam rejim eğitim-içi val), proxy ile aynı
            sıralama → proxy_val ⊂ val5k ⊂ val_sec   → data/splits/ccpd_valalt_<ad>_seed{k}.json
  dilimle : SEÇİM için val'den bozulum dilimleri (test'e DOKUNMAZ) + ccpd_weather geliştirme dilimi
            val_tilt / val_blur (yönü val üzerinde Laplace varyansıyla kalibre edilir) / val_db
            → data/splits/ccpd_dilimler_seed{k}.json                         (görüntü gerekir)
  kur     : seçilen bölümler için  yolo/<bölüm>/images/<alt>__<ad>.jpg  (HARDLINK → raw, 0 ek bayt)
                                   yolo/<bölüm>/labels/<alt>__<ad>.txt  ("0 cx cy w h", normalize;
                                     kutu = 4 köşe zarfı, --etiket bbox ile ad alanı 3 — bkz. etiket_kutusu)
                                   yolo/lists/<bölüm>.txt               (kısa mutlak yollar)
                                   yolo/yaml/*.yaml                     (test yaml'ları KILITLI_ önekli)
            Test bölümleri yalnız --test ile kurulur (test kilidi; K5'te).
  sizinti : train/val/test/weather arası (a) bayt-özdeş görüntü (sha1), (b) aynı plaka dizisi,
            (c) aynı plaka + dHash Hamming (yakın-kopya; Laroca 2023) → data/splits/ccpd_sizinti.json
            Test görüntülerine yalnız İSTATİSTİK (hash) için dokunulur.
  ccpd2020-dogrula / ccpd2020-sizinti / ccpd2020-kur (EK, 2026-10-08): CCPD2020 (CCPD-Green, 8 karakter plaka)
            klasör bölmesi → splits/ccpd2020_official, IoU raporu, CCPD2019'a karşı sızıntı, val (+ --test ile KILITLI
            test) kurulumu → yolo/ccpd2020_{val,test}/, yaml/ccpd2020_val.yaml, yaml/KILITLI_ccpd2020_test.yaml.

Neden bölüm başına ayrı dizin: Ultralytics etiket yolunu görüntü yolundaki son "/images/" → "/labels/"
değişimiyle türetir ve önbelleği Path(label_files[0]).parent.with_suffix(".cache") yoluna yazar
(8.4.174: ultralytics/data/utils.py img2label_paths, data/dataset.py get_labels). train/val/proxy aynı
etiket dizinini paylaşsaydı labels.cache dosyaları birbirini ezer ve her koşumda yeniden taranırdı.

Neden kısa (8.3) kök: kullanıcı yolu "SİLİCON" (ASCII dışı) içerir ve LongPathsEnabled=0; WS yolu
(145 krk) + CCPD adı (≤111 krk) MAX_PATH'e (260) dayanır. Varsayılan --veri, WS/data'nın
GetShortPathNameW karşılığıdır (ör. C:\\Users\\SLCONV~1\\...\\2-5-AG~1\\data). Liste dosyalarına bu
kısa yollar yazılır; Ultralytics liste İÇERİĞİNİ resolve etmez (yalnız liste dosyasının kendi yolunu).

Ad alanları (README): alan-eğim(h_v)-bbox(x1&y1_x2&y2)-dört köşe-plaka-parlaklık-bulanıklık
"""
import argparse
import concurrent.futures as cf
import hashlib
import json
import math
import os
import platform
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    pass

WS = Path(__file__).resolve().parent.parent
TEST_ALT = ["ccpd_blur", "ccpd_challenge", "ccpd_db", "ccpd_fn", "ccpd_rotate", "ccpd_tilt"]
YOL_SINIRI = 250          # MAX_PATH=260; pay bırak
SINIF_ADI = "plate"


def simdi():
    return datetime.now().isoformat(timespec="seconds")


# ───────────────────────── yol yardımcıları ─────────────────────────
def kisa_yol(p: Path) -> Path:
    """Windows 8.3 kısa yol (ASCII, kısa). Diğer OS'larda aynen döner."""
    p = Path(os.path.abspath(p))
    if platform.system() != "Windows":
        return p
    import ctypes
    from ctypes import wintypes
    f = ctypes.windll.kernel32.GetShortPathNameW
    f.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD]
    f.restype = wintypes.DWORD
    buf = ctypes.create_unicode_buffer(1024)
    n = f(str(p), buf, 1024)
    if n == 0 or n > 1024:
        raise OSError(f"GetShortPathNameW başarısız: {p}")
    return Path(buf.value)


def yol_denetle(s: str):
    if len(s) >= YOL_SINIRI:
        raise SystemExit(f"HATA: yol {len(s)} karakter (≥{YOL_SINIRI}); kısa kök kullanın: {s}")


def atomik_json(yol: Path, veri, zorla=True):
    if yol.exists() and not zorla:
        raise SystemExit(f"HATA: {yol} zaten var (split dosyaları bir kez yazılır). Bilerek yenilemek için --zorla.")
    yol.parent.mkdir(parents=True, exist_ok=True)
    tmp = yol.with_name(yol.name + ".tmp")
    tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, yol)


def dosya_sha256(yol: Path) -> str:
    return hashlib.sha256(yol.read_bytes()).hexdigest()


# ───────────────────────── ad ayrıştırma ─────────────────────────
def ayristir(ad: str):
    """CCPD dosya adı → dict; 7 alan değilse (ör. ccpd_np) None."""
    taban = os.path.basename(ad)
    if taban.lower().endswith(".jpg"):
        taban = taban[:-4]
    p = taban.split("-")
    if len(p) != 7:
        return None
    try:
        th, tv = (int(x) for x in p[1].split("_"))
        (x1, y1), (x2, y2) = (tuple(int(v) for v in q.split("&")) for q in p[2].split("_"))
        kose = [tuple(int(v) for v in q.split("&")) for q in p[3].split("_")]
        if len(kose) != 4:
            return None
        return {"alan": p[0], "egim_h": th, "egim_v": tv, "bbox": (x1, y1, x2, y2), "kose": kose,
                "plaka": p[4], "parlaklik": int(p[5]), "bulaniklik": int(p[6])}
    except (ValueError, IndexError):
        return None


def yolo_satiri(bbox, W: int, H: int):
    """bbox (piksel, x1,y1,x2,y2) → '0 cx cy w h' (normalize, görüntüye kırpılmış) ya da None."""
    x1, y1, x2, y2 = bbox
    x1, x2 = sorted((min(max(x1, 0), W), min(max(x2, 0), W)))
    y1, y2 = sorted((min(max(y1, 0), H), min(max(y2, 0), H)))
    if x2 - x1 < 1 or y2 - y1 < 1:
        return None
    cx, cy, w, h = (x1 + x2) / 2 / W, (y1 + y2) / 2 / H, (x2 - x1) / W, (y2 - y1) / H
    return f"0 {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}"


ETIKET_MODLARI = ("kose_zarfi", "bbox")


def etiket_kutusu(m, mod: str = "kose_zarfi"):
    """Etiket kutusu tanımı (K2 aşama 2 kararı, 2026-10-07):
    kose_zarfi = 4 köşe noktasının eksen-hizalı zarfı (min/max). CCPD2019'da resmî test alt kümeleri
    (blur/challenge/db/fn/rotate/tilt) ve ccpd_weather'da bbox alanı bu zarfla BİREBİR aynıdır; ccpd_base
    (train/val) adlarında ise bbox alanı zarftan sapar (medyan IoU 0.838). Tutarlı tanım için varsayılan budur.
    bbox = ad içindeki 3. alan (literatürdeki çoğu dönüştürücünün kullandığı)."""
    if mod == "bbox":
        return m["bbox"]
    xs, ys = [c[0] for c in m["kose"]], [c[1] for c in m["kose"]]
    return (min(xs), min(ys), max(xs), max(ys))


def egim_sapma(m) -> int:
    """Base'de eğim alanı 90 merkezli (val medyanı h=90, v=87): sapma = max(|h-90|, |v-90|)."""
    return max(abs(m["egim_h"] - 90), abs(m["egim_v"] - 90))


def goruntu_boyutu(yol: str):
    """(W, H) — Ultralytics exif_size ile aynı mantık (EXIF yönü 6/8 ise yer değiştir)."""
    from PIL import Image
    with Image.open(yol) as im:
        W, H = im.size
        try:
            o = im.getexif().get(0x0112, 1)
            if o in (6, 8):
                W, H = H, W
        except Exception:
            pass
    return W, H


# ───────────────────────── seed'li örnekleme ─────────────────────────
def sirala_seedli(adlar, seed: int):
    """Python sürümünden bağımsız deterministik permütasyon: sha256(f'{seed}:{ad}') sırası."""
    return sorted(adlar, key=lambda a: hashlib.sha256(f"{seed}:{a}".encode("utf-8")).hexdigest())


def liste_oku(yol: Path):
    return [s.strip() for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]


class Ortam:
    def __init__(self, a):
        veri = Path(a.veri) if a.veri else WS / "data"
        self.veri_uzun = veri
        self.veri = kisa_yol(veri) if not a.uzun_yol else veri
        self.ham = Path(a.ham) if a.ham else self.veri / "raw" / "CCPD2019"
        self.splits = WS / "data" / "splits" if not a.veri else Path(a.veri) / "splits"
        self.resmi = self.splits / "ccpd_official"
        self.yolo = self.veri / "yolo"
        self.seed = a.seed

    def resmi_listeler(self):
        d = {k: liste_oku(self.resmi / f"{k}.txt") for k in ["train", "val", "test"] + TEST_ALT}
        return d


# ───────────────────────── dogrula ─────────────────────────
def cmd_dogrula(a, o: Ortam):
    L = o.resmi_listeler()
    rapor = {"zaman": simdi(), "ham_kok": str(o.ham), "bolumler": {}}
    t_bas = time.time()
    for k in ["train", "val"] + TEST_ALT:
        eksik, bozuk_ad, bbox_dis, kose_uyumsuz, boyutlar = [], [], 0, 0, Counter()
        boyut_yollari = []
        for i, rel in enumerate(L[k]):
            p = o.ham / rel
            if not p.exists():
                eksik.append(rel)
                continue
            m = ayristir(rel)
            if m is None:
                bozuk_ad.append(rel)
                continue
            if i % a.boyut_adim == 0:     # başlık okuma örneklemi (hepsi için --boyut-adim 1)
                boyut_yollari.append(str(p))
            x1, y1, x2, y2 = m["bbox"]
            xs, ys = [c[0] for c in m["kose"]], [c[1] for c in m["kose"]]
            if max(abs(min(xs) - x1), abs(min(ys) - y1), abs(max(xs) - x2), abs(max(ys) - y2)) > 3:
                kose_uyumsuz += 1
            if x1 < 0 or y1 < 0 or x2 > 720 or y2 > 1160:
                bbox_dis += 1
        with cf.ThreadPoolExecutor(max(1, a.isci)) as ex:
            for wh in ex.map(goruntu_boyutu, boyut_yollari, chunksize=64):
                boyutlar[wh] += 1
        ornek_boyut_n = len(boyut_yollari)
        rapor["bolumler"][k] = {"liste": len(L[k]), "diskte": len(L[k]) - len(eksik), "eksik": len(eksik),
                                "eksik_ornek": eksik[:5], "ayristirilamayan": len(bozuk_ad),
                                "bbox_720x1160_disi": bbox_dis, "bbox_kose_farki_gt3px": kose_uyumsuz,
                                "boyut_dagilimi": {f"{w}x{h}": n for (w, h), n in boyutlar.items()},
                                "boyut_ornek_n": ornek_boyut_n}
        print(k, json.dumps(rapor["bolumler"][k], ensure_ascii=False))
    # diskteki tüm alt klasörler (weather/np dahil) ve listelerde olmayanlar
    disk = {}
    if o.ham.exists():
        for alt in sorted(os.listdir(o.ham)):
            ak = o.ham / alt
            if ak.is_dir():
                adlar = [f for f in os.listdir(ak) if f.lower().endswith(".jpg")]
                disk[alt] = {"jpg": len(adlar), "ayristirilamayan": sum(ayristir(f) is None for f in adlar)}
    rapor["disk_alt_kumeler"] = disk
    listedeki = set(L["train"]) | set(L["val"]) | set(L["test"])
    base_disk = set(f"ccpd_base/{f}" for f in os.listdir(o.ham / "ccpd_base")) if (o.ham / "ccpd_base").exists() else set()
    rapor["ccpd_base_listede_olmayan"] = sorted(base_disk - listedeki)[:20]
    rapor["ccpd_base_listede_olmayan_n"] = len(base_disk - listedeki)
    rapor["boyut_adim"] = a.boyut_adim
    rapor["sure_sn"] = round(time.time() - t_bas, 1)
    atomik_json(o.splits / (a.cikti or "ccpd_dogrulama.json"), rapor)
    toplam_eksik = sum(v["eksik"] for v in rapor["bolumler"].values())
    if a.metrics_out:   # kosum.py uyumu: düz sayısal sözlük
        mo = {"toplam_eksik": toplam_eksik, "boyut_adim": a.boyut_adim, "dogrula_sure_sn": rapor["sure_sn"],
              "ccpd_base_listede_olmayan_n": rapor["ccpd_base_listede_olmayan_n"]}
        for k, v in rapor["bolumler"].items():
            mo[f"{k}_liste"] = v["liste"]
            mo[f"{k}_eksik"] = v["eksik"]
            mo[f"{k}_ayristirilamayan"] = v["ayristirilamayan"]
            mo[f"{k}_boyut_okunan"] = v["boyut_ornek_n"]
            mo[f"{k}_boyut_720x1160_disi"] = v["boyut_ornek_n"] - v["boyut_dagilimi"].get("720x1160", 0)
            mo[f"{k}_bbox_kose_farki_gt3px"] = v["bbox_kose_farki_gt3px"]
        mo["toplam_boyut_okunan"] = sum(v["boyut_ornek_n"] for v in rapor["bolumler"].values())
        mo["toplam_boyut_720x1160_disi"] = sum(mo[f"{k}_boyut_720x1160_disi"] for k in rapor["bolumler"])
        # ortak kapı metriği (k2-veri.beklenti.json): eksik + ayrıştırılamayan + 720x1160 dışı boyut
        mo["veri_hata_sayisi"] = toplam_eksik + sum(v["ayristirilamayan"] for v in rapor["bolumler"].values())             + mo["toplam_boyut_720x1160_disi"]
        Path(a.metrics_out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.metrics_out).write_text(json.dumps(mo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"disk: {json.dumps(disk, ensure_ascii=False)}\nToplam eksik: {toplam_eksik} → {o.splits / 'ccpd_dogrulama.json'}")
    return 0 if toplam_eksik == 0 else 1


# ───────────────────────── proxy ─────────────────────────
def proxy_uret(L, seed: int, N: int, V: int, M: int):
    tr = sirala_seedli(L["train"], seed)
    va = sirala_seedli(L["val"], seed)
    if N > len(tr) or V > len(va) or M > V:
        raise SystemExit(f"HATA: N={N} ≤ {len(tr)}, V={V} ≤ {len(va)}, M={M} ≤ V olmalı")
    return {
        f"proxy_train_s{seed}": sorted(tr[:N]),
        f"val_sec_s{seed}": sorted(va[:V]),
        f"proxy_val_s{seed}": sorted(va[:M]),      # iç içe: proxy_val ⊂ val_sec
    }


def cmd_proxy(a, o: Ortam):
    L = o.resmi_listeler()
    B = proxy_uret(L, o.seed, a.n, a.v, a.m)
    hedef = o.splits / f"ccpd_proxy_seed{o.seed}.json"
    veri = {"olusturma": simdi(), "seed": o.seed,
            "yontem": "sha256(f'{seed}:{yol}') sırasına göre ilk-k (Python sürümünden bağımsız); proxy_val ⊂ val_sec",
            "kaynak": {k: {"dosya": f"ccpd_official/{k}.txt", "sha256": dosya_sha256(o.resmi / f'{k}.txt'),
                           "satir": len(L[k])} for k in ("train", "val")},
            "oranlar": {f"proxy_train_s{o.seed}": f"{a.n}/{len(L['train'])} = {a.n/len(L['train']):.4f} (train'den)",
                        f"val_sec_s{o.seed}": f"{a.v}/{len(L['val'])} = {a.v/len(L['val']):.4f} (val'den)",
                        f"proxy_val_s{o.seed}": f"{a.m}/{len(L['val'])} = {a.m/len(L['val']):.4f} (val_sec'in ilk M'i)"},
            "bolumler": B, "sayilar": {k: len(v) for k, v in B.items()}}
    atomik_json(hedef, veri, zorla=a.zorla)
    print(json.dumps({"dosya": str(hedef), "sayilar": veri["sayilar"], "sha256": dosya_sha256(hedef)}, ensure_ascii=False))
    return 0


def cmd_valalt(a, o: Ortam):
    """Ek val alt-örneği (ör. tam rejim eğitim-içi val 5k). proxy ile AYNI sıralama → iç içe:
    proxy_val (M) ⊂ <ad> (K) ⊂ val_sec (V) — K, M ile V arasındaysa."""
    L = o.resmi_listeler()
    va = sirala_seedli(L["val"], o.seed)
    if a.m > len(va):
        raise SystemExit(f"HATA: m={a.m} > val {len(va)}")
    ad = f"{a.ad}_s{o.seed}"
    secim = sorted(va[:a.m])
    ic_ice = {}
    pj = o.splits / f"ccpd_proxy_seed{o.seed}.json"
    if pj.exists():
        P = json.loads(pj.read_text(encoding="utf-8"))["bolumler"]
        s = set(secim)
        for k, v in P.items():
            if k.startswith("val_sec") or k.startswith("proxy_val"):
                ic_ice[k] = {"boyut": len(v), "alt_kume_mi(k⊂ad)": set(v) <= s, "ust_kume_mi(ad⊂k)": s <= set(v)}
    hedef = o.splits / f"ccpd_valalt_{a.ad}_seed{o.seed}.json"
    veri = {"olusturma": simdi(), "seed": o.seed,
            "yontem": "sha256(f'{seed}:{yol}') sırasına göre val'in ilk-m'i (ccpd_proxy ile aynı sıralama)",
            "kaynak": {"dosya": "ccpd_official/val.txt", "sha256": dosya_sha256(o.resmi / "val.txt"), "satir": len(L["val"])},
            "oran": f"{a.m}/{len(L['val'])} = {a.m/len(L['val']):.4f} (val'den)",
            "ic_ice_denetim": ic_ice, "bolumler": {ad: secim}, "sayilar": {ad: len(secim)}}
    atomik_json(hedef, veri, zorla=a.zorla)
    print(json.dumps({"dosya": str(hedef), "sayilar": veri["sayilar"], "ic_ice": ic_ice,
                      "sha256": dosya_sha256(hedef)}, ensure_ascii=False))
    return 0


# ───────────────────────── dilimle ─────────────────────────
def laplace_varyans(yol: str, bbox, pay: float = 0.1):
    import cv2
    import numpy as np
    im = cv2.imdecode(np.fromfile(yol, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if im is None:
        return None
    H, W = im.shape
    x1, y1, x2, y2 = bbox
    dx, dy = int((x2 - x1) * pay), int((y2 - y1) * pay)
    kr = im[max(0, y1 - dy):min(H, y2 + dy), max(0, x1 - dx):min(W, x2 + dx)]
    if kr.size < 16:
        return None
    kr = cv2.resize(kr, (192, 64), interpolation=cv2.INTER_AREA)   # boyut etkisini sabitle
    return float(cv2.Laplacian(kr, cv2.CV_64F).var())


def spearman(x, y):
    def rank(v):
        s = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(s):
            j = i
            while j + 1 < len(s) and v[s[j + 1]] == v[s[i]]:
                j += 1
            for k in range(i, j + 1):
                r[s[k]] = (i + j) / 2
            i = j + 1
        return r
    rx, ry = rank(x), rank(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    sy = math.sqrt(sum((b - my) ** 2 for b in ry))
    return cov / (sx * sy) if sx and sy else float("nan")


def nicelik(v, q):
    s = sorted(v)
    return s[min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))]


def cmd_dilimle(a, o: Ortam):
    L = o.resmi_listeler()
    seed = o.seed
    val = [(r, ayristir(r)) for r in L["val"]]
    val = [(r, m) for r, m in val if m is not None]
    # 1) eğim: val'in üst %q'su (sapma ≥ eşik)
    sap = [egim_sapma(m) for _, m in val]
    t_esik = nicelik(sap, 1 - a.oran)
    val_tilt = [r for (r, m), s in zip(val, sap) if s >= t_esik]
    # 2) bulanıklık: alanın YÖNÜ belgelenmemiş → val'den seed'li örneklemde Laplace varyansı ile kalibre
    ornek = sirala_seedli([r for r, _ in val], seed)[:a.kalibre_n]
    mmap = dict(val)
    xs, ys = [], []
    with cf.ThreadPoolExecutor(8) as ex:
        sonuc = list(ex.map(lambda r: laplace_varyans(str(o.ham / r), mmap[r]["bbox"]), ornek))
    for r, lv in zip(ornek, sonuc):
        if lv is not None:
            xs.append(mmap[r]["bulaniklik"])
            ys.append(math.log1p(lv))
    rho = spearman(xs, ys)
    if not (abs(rho) >= 0.1):
        raise SystemExit(f"HATA: bulanıklık alanı ile keskinlik arasında anlamlı ilişki yok (rho={rho:.3f}); "
                         "val_blur dilimi tanımlanamadı — elle inceleyin")
    yuksek_bulanik = rho < 0      # alan arttıkça keskinlik düşüyorsa yüksek değer = bulanık
    bl = [m["bulaniklik"] for _, m in val]
    if yuksek_bulanik:
        b_esik = nicelik(bl, 1 - a.oran)
        val_blur = [r for r, m in val if m["bulaniklik"] >= b_esik]
    else:
        b_esik = nicelik(bl, a.oran)
        val_blur = [r for r, m in val if m["bulaniklik"] <= b_esik]
    # 3) parlaklık uçları (DB benzeri): alt ve üst %q/2
    pr = [m["parlaklik"] for _, m in val]
    p_alt, p_ust = nicelik(pr, a.oran / 2), nicelik(pr, 1 - a.oran / 2)
    val_db = [r for r, m in val if m["parlaklik"] <= p_alt or m["parlaklik"] >= p_ust]
    # 4) ccpd_weather (resmî test.txt'de YOK) → geliştirme dilimi
    wd = o.ham / "ccpd_weather"
    weather = sorted(f"ccpd_weather/{f}" for f in os.listdir(wd) if f.lower().endswith(".jpg")) if wd.exists() else []
    weather_ok = [r for r in weather if ayristir(r) is not None]
    test_set = set(L["test"]) | set(L["train"]) | set(L["val"])
    assert not (set(weather_ok) & test_set), "weather resmî listelerle çakışıyor"

    def alt(liste):
        return sorted(sirala_seedli(liste, seed)[:a.m]) if len(liste) > a.m else sorted(liste)

    B = {f"val_tilt": sorted(val_tilt), f"val_blur": sorted(val_blur), f"val_db": sorted(val_db),
         f"weather_dev": weather_ok,
         f"val_tilt_s{seed}": alt(val_tilt), f"val_blur_s{seed}": alt(val_blur),
         f"val_db_s{seed}": alt(val_db), f"weather_dev_s{seed}": alt(weather_ok)}
    veri = {"olusturma": simdi(), "seed": seed, "oran": a.oran,
            "kurallar": {
                "val_tilt": f"val içinde max(|egim_h-90|,|egim_v-90|) ≥ {t_esik} (val'in üst %{100*a.oran:.0f}'u)",
                "val_blur": (f"val içinde bulaniklik {'≥' if yuksek_bulanik else '≤'} {b_esik} "
                             f"(bulanık uç %{100*a.oran:.0f}); yön kalibrasyonu: Spearman(bulaniklik, log1p LaplaceVar "
                             f"plaka kırpığı 192x64) = {rho:.4f}, n={len(xs)} seed'li val örneği → "
                             f"{'yüksek değer = bulanık' if yuksek_bulanik else 'düşük değer = bulanık'}"),
                "val_db": f"val içinde parlaklik ≤ {p_alt} veya ≥ {p_ust} (uçlar, toplam %{100*a.oran:.0f})",
                "weather_dev": "ccpd_weather tümü (resmî test.txt'de yok; seçim/geliştirme dilimi, test DEĞİL)",
                "*_s{seed}": f"her dilimden sha256-seed sırasına göre en çok M={a.m} örnek (proxy değerlendirme)"},
            "kalibrasyon": {"spearman_rho": rho, "n": len(xs), "yuksek_deger_bulanik": yuksek_bulanik},
            "weather_ayristirilamayan": len(weather) - len(weather_ok),
            "bolumler": B, "sayilar": {k: len(v) for k, v in B.items()}}
    hedef = o.splits / f"ccpd_dilimler_seed{seed}.json"
    atomik_json(hedef, veri, zorla=a.zorla)
    print(json.dumps({"dosya": str(hedef), "sayilar": veri["sayilar"], "kalibrasyon": veri["kalibrasyon"],
                      "kurallar": veri["kurallar"]}, ensure_ascii=False, indent=1))
    return 0


# ───────────────────────── kur ─────────────────────────
def bolum_kur(o: Ortam, ad: str, rel_liste, rapor: dict, etiket: str = "kose_zarfi", isci: int = 8):
    """Hardlink + etiket + liste. Var olanları atlar (devam edilebilir). Öğe başına iş (başlık okuma,
    hardlink, etiket yazma) iş parçacığı havuzunda; liste sırası korunur."""
    t0 = time.time()
    img_d = o.yolo / ad / "images"
    lab_d = o.yolo / ad / "labels"
    img_d.mkdir(parents=True, exist_ok=True)
    lab_d.mkdir(parents=True, exist_ok=True)

    def isle(rel):
        alt, taban = rel.replace("\\", "/").split("/", 1)
        m = ayristir(taban)
        if m is None:
            return None, "ayristirilamayan", 0, 0
        src = o.ham / alt / taban
        hedef_ad = f"{alt}__{taban}"
        dst = img_d / hedef_ad
        lab = lab_d / (hedef_ad[:-4] + ".txt")
        yol_denetle(str(dst)); yol_denetle(str(lab))
        if not src.exists():
            return None, "kaynak_yok", 0, 0
        W, H = goruntu_boyutu(str(src))
        s = yolo_satiri(etiket_kutusu(m, etiket), W, H)
        if s is None:
            return None, "gecersiz_bbox", 0, 0
        yeni = yeni_et = 0
        if not dst.exists():
            os.link(src, dst)          # aynı birim; kopya YOK (farklı birimde OSError → durur)
            yeni = 1
        if not lab.exists() or lab.read_text(encoding="ascii").strip() != s:
            lab.write_text(s + "\n", encoding="ascii")
            yeni_et = 1
        return str(dst), None, yeni, yeni_et

    satirlar, atlanan, n_yeni, n_et = [], Counter(), 0, 0
    with cf.ThreadPoolExecutor(max(1, isci)) as ex:
        for dst, neden, yeni, yeni_et in ex.map(isle, rel_liste, chunksize=64):
            if dst is None:
                atlanan[neden] += 1
                continue
            satirlar.append(dst)
            n_yeni += yeni
            n_et += yeni_et
    # listede artık olmayan eski hardlink/etiketleri sil (yalnız bu bölümün dizini; raw'daki asıl dosya etkilenmez)
    beklenen = {Path(x).name for x in satirlar}
    n_artik = 0
    for f in list(img_d.iterdir()):
        if f.name not in beklenen:
            f.unlink(); n_artik += 1
    beklenen_et = {n[:-4] + ".txt" for n in beklenen}
    for f in list(lab_d.iterdir()):
        if f.suffix == ".txt" and f.name not in beklenen_et:
            f.unlink(); n_artik += 1
    onbellek = o.yolo / ad / "labels.cache"
    onbellek_silindi = False
    if onbellek.exists() and (n_yeni or n_et or n_artik):
        onbellek.unlink(); onbellek_silindi = True     # ultralytics yeniden tarasın
    (o.yolo / "lists").mkdir(parents=True, exist_ok=True)
    lst = o.yolo / "lists" / f"{ad}.txt"
    lst.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    rapor[ad] = {"liste": len(rel_liste), "yazilan": len(satirlar), "yeni_hardlink": n_yeni,
                 "yazilan_etiket": n_et, "silinen_artik": n_artik, "labels_cache_silindi": onbellek_silindi,
                 "etiket_tanimi": etiket, "atlanan": dict(atlanan),
                 "liste_dosyasi": str(lst), "liste_sha256": dosya_sha256(lst),
                 "sure_sn": round(time.time() - t0, 1), "zaman": simdi()}
    print(f"[{simdi()}] {ad}: {rapor[ad]}")


def yaml_yaz(yol: Path, kok: Path, train: str, val: str, not_: str):
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(
        f"# {not_}\n# ccpd_to_yolo.py tarafından üretildi {simdi()}\n"
        f"path: '{kok}'\ntrain: 'lists/{train}.txt'\nval: 'lists/{val}.txt'\n"
        f"nc: 1\nnames:\n  0: {SINIF_ADI}\n", encoding="utf-8")


def cmd_kur(a, o: Ortam):
    L = o.resmi_listeler()
    seed = o.seed
    bolumler = {"train": L["train"], "val": L["val"]}
    pj = o.splits / f"ccpd_proxy_seed{seed}.json"
    if pj.exists():
        bolumler.update(json.loads(pj.read_text(encoding="utf-8"))["bolumler"])
    dj = o.splits / f"ccpd_dilimler_seed{seed}.json"
    if dj.exists():
        bolumler.update(json.loads(dj.read_text(encoding="utf-8"))["bolumler"])
    for vj in sorted(o.splits.glob(f"ccpd_valalt_*_seed{seed}.json")):
        bolumler.update(json.loads(vj.read_text(encoding="utf-8"))["bolumler"])
    tj = o.splits / f"ccpd_temiz_seed{seed}.json"     # temizle: testle bayt-özdeşleri çıkarılmış dev listeleri
    if tj.exists():                                    # AYNI bölüm adları → yaml adları değişmez, içerik temizlenir
        bolumler.update(json.loads(tj.read_text(encoding="utf-8"))["bolumler"])
    if a.test:
        bolumler["test"] = L["test"]
        for t in TEST_ALT:
            bolumler[f"test_{t[5:]}"] = L[t]
    secili = [b.strip() for b in a.bolumler.split(",")] if a.bolumler else list(bolumler)
    for b in secili:
        if b not in bolumler:
            raise SystemExit(f"bilinmeyen/erişilemeyen bölüm: {b} (test için --test; dilimler için önce dilimle)")
        if b.startswith("test") and not a.test:
            raise SystemExit("test bölümleri yalnız --test ile (K5 test kilidi)")
    rapor = {}
    for b in secili:
        bolum_kur(o, b, bolumler[b], rapor, etiket=a.etiket, isci=a.isci)
    # yaml'lar
    yd = o.yolo / "yaml"
    if (o.yolo / "lists" / f"proxy_train_s{seed}.txt").exists() and (o.yolo / "lists" / f"proxy_val_s{seed}.txt").exists():
        yaml_yaz(yd / f"proxy_s{seed}.yaml", o.yolo, f"proxy_train_s{seed}", f"proxy_val_s{seed}",
                 "ARAMA (proxy): seçim yalnız val türevleri üzerinde")
        for d in ("val_tilt", "val_blur", "val_db", "weather_dev"):
            if (o.yolo / "lists" / f"{d}_s{seed}.txt").exists():
                yaml_yaz(yd / f"dev_{d}_s{seed}.yaml", o.yolo, f"proxy_train_s{seed}", f"{d}_s{seed}",
                         f"GELİŞTİRME dilimi {d} (val/weather türevi; test DEĞİL) — model.val(data=..., split='val')")
    if (o.yolo / "lists" / "train.txt").exists():
        if (o.yolo / "lists" / f"val5k_s{seed}.txt").exists():   # konu.md rejim kararı: tam rejim eğitim-içi val 5k
            yaml_yaz(yd / f"full_s{seed}.yaml", o.yolo, "train", f"val5k_s{seed}",
                     "FİNAL eğitim: tam train (100k); epoch-içi seçim val5k (val_sec'in ilk 5k'sı) üzerinde")
        elif (o.yolo / "lists" / f"val_sec_s{seed}.txt").exists():
            yaml_yaz(yd / f"full_s{seed}.yaml", o.yolo, "train", f"val_sec_s{seed}",
                     "FİNAL eğitim: tam train; epoch-içi seçim val_sec (10k) üzerinde")
    if a.test:
        for t in ["test"] + [f"test_{x[5:]}" for x in TEST_ALT]:
            if (o.yolo / "lists" / f"{t}.txt").exists():
                yaml_yaz(yd / f"KILITLI_{t}.yaml", o.yolo, "train", t,
                         "TEST KİLİDİ: yalnız K5'te bir kez — model.val(data=..., split='val')")
    eski = {}
    rp = o.yolo / "kurulum_raporu.json"
    if rp.exists():
        eski = json.loads(rp.read_text(encoding="utf-8"))
    eski.update(rapor)
    atomik_json(rp, eski)
    return 0 if all(not v["atlanan"] for v in rapor.values()) else 1


# ───────────────────────── sizinti ─────────────────────────
def dhash64(yol: str):
    import cv2
    import numpy as np
    im = cv2.imdecode(np.fromfile(yol, dtype=np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_8)
    if im is None:
        return None
    k = cv2.resize(im, (9, 8), interpolation=cv2.INTER_AREA)
    bits = (k[:, 1:] > k[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def cmd_sizinti(a, o: Ortam):
    L = o.resmi_listeler()
    dj = o.splits / f"ccpd_dilimler_seed{o.seed}.json"
    gruplar = {"train": L["train"], "val": L["val"], "test": L["test"]}
    if dj.exists():
        gruplar["weather_dev"] = json.loads(dj.read_text(encoding="utf-8"))["bolumler"]["weather_dev"]
    t_bas = time.time()
    if a.limit:   # DUMAN: her gruptan seed'li ilk-N (sonuçlar tam denetim yerine GEÇMEZ)
        gruplar = {k: sorted(sirala_seedli(v, o.seed)[:a.limit]) for k, v in gruplar.items()}
    rapor = {"zaman": simdi(), "limit": a.limit, "gruplar": {k: len(v) for k, v in gruplar.items()}}
    # (0) ad düzeyi
    ad = {k: set(v) for k, v in gruplar.items()}
    taban = {k: {x.split("/")[-1] for x in v} for k, v in gruplar.items()}
    anah = {k: {"-".join(x.split("/")[-1][:-4].split("-")[2:5]) for x in v if ayristir(x)} for k, v in gruplar.items()}
    ciftler = [(x, y) for i, x in enumerate(gruplar) for y in list(gruplar)[i + 1:]]
    rapor["ad_cakisma"] = {f"{x}∩{y}": {"yol": len(ad[x] & ad[y]), "taban_ad": len(taban[x] & taban[y]),
                                         "bbox+kose+plaka": len(anah[x] & anah[y])} for x, y in ciftler}
    # (1) aynı plaka dizisi (görüntü sayısı olarak)
    plaka = {k: Counter(ayristir(x)["plaka"] for x in v if ayristir(x)) for k, v in gruplar.items()}
    rapor["ayni_plaka"] = {}
    for x, y in ciftler:
        ortak = set(plaka[x]) & set(plaka[y])
        rapor["ayni_plaka"][f"{x}∩{y}"] = {"ortak_plaka_dizisi": len(ortak),
                                           f"{y}_goruntu_plakasi_{x}_te_var": sum(plaka[y][p] for p in ortak)}
    # (2) bayt-özdeş görüntü (sha1) — tüm gruplar
    tum = sorted({r for v in gruplar.values() for r in v})
    t0 = time.time()

    def h(r):
        try:
            return r, hashlib.sha1((o.ham / r).read_bytes()).hexdigest()
        except OSError:
            return r, None
    with cf.ThreadPoolExecutor(a.isci) as ex:
        hs = dict(ex.map(h, tum, chunksize=256))
    print(f"[{simdi()}] sha1 {len(hs)} dosya {time.time()-t0:.0f} sn")
    rapor["hash_okunamayan"] = sum(v is None for v in hs.values())
    hset = {k: {hs[r] for r in v if hs.get(r)} for k, v in gruplar.items()}
    rapor["bayt_ozdes"] = {f"{x}∩{y}": len(hset[x] & hset[y]) for x, y in ciftler}
    rapor["bayt_ozdes_grup_ici"] = {k: len(v) - len({hs[r] for r in v if hs.get(r)}) for k, v in gruplar.items()}
    # (3) yakın-kopya: aynı plaka dizisini paylaşan çiftlerde dHash Hamming (Laroca 2023 tanımına yakın)
    if a.dhash:
        egitim_plaka = defaultdict(list)
        for r in gruplar["train"]:
            m = ayristir(r)
            if m:
                egitim_plaka[m["plaka"]].append(r)
        gerek = set()
        sorgu = {}
        for k in [g for g in gruplar if g != "train"]:
            sorgu[k] = [r for r in gruplar[k] if ayristir(r) and ayristir(r)["plaka"] in egitim_plaka]
            for r in sorgu[k]:
                gerek.add(r)
                gerek.update(egitim_plaka[ayristir(r)["plaka"]])
        t0 = time.time()
        with cf.ThreadPoolExecutor(a.isci) as ex:
            dh = dict(zip(sorted(gerek), ex.map(lambda r: dhash64(str(o.ham / r)), sorted(gerek), chunksize=64)))
        print(f"[{simdi()}] dHash {len(dh)} görüntü {time.time()-t0:.0f} sn")
        rapor["dhash_okunamayan"] = sum(v is None for v in dh.values())
        rapor["dhash_hesaplanan"] = len(dh)
        rapor["yakin_kopya_dhash"] = {}
        for k, rs in sorted(sorgu.items()):
            hist = Counter()
            for r in rs:
                d0 = dh.get(r)
                if d0 is None:
                    continue
                dmin = min((bin(d0 ^ dh[t]).count("1") for t in egitim_plaka[ayristir(r)["plaka"]] if dh.get(t) is not None),
                           default=99)
                hist["0" if dmin == 0 else "1-4" if dmin <= 4 else "5-8" if dmin <= 8 else "9-12" if dmin <= 12 else ">12"] += 1
            rapor["yakin_kopya_dhash"][f"train→{k}"] = {"plakasi_trainde_olan": len(rs), "min_hamming_hist": dict(hist),
                                                       "yakin_kopya_le4": hist["0"] + hist["1-4"],
                                                       "yakin_kopya_le8": hist["0"] + hist["1-4"] + hist["5-8"],
                                                       "toplam": len(gruplar[k])}
    rapor["sure_sn"] = round(time.time() - t_bas, 1)
    hedef = o.splits / (a.cikti or ("ccpd_sizinti_duman.json" if a.limit else "ccpd_sizinti.json"))
    atomik_json(hedef, rapor)
    print(json.dumps(rapor, ensure_ascii=False, indent=1))
    if a.metrics_out:   # kosum.py uyumu: düz sayısal sözlük
        mo = {"sizinti_sure_sn": rapor["sure_sn"], "hash_okunamayan": rapor["hash_okunamayan"],
              "limit": a.limit or 0}
        mo["dhash_okunamayan"] = rapor.get("dhash_okunamayan", 0)
        mo["veri_hata_sayisi"] = rapor["hash_okunamayan"] + mo["dhash_okunamayan"]   # ortak kapı metriği
        for k, v in rapor["gruplar"].items():
            mo[f"n_{k}"] = v
        for k, v in rapor["bayt_ozdes"].items():
            mo["bayt_ozdes_" + k.replace("∩", "_x_")] = v
        for k, v in rapor["ad_cakisma"].items():
            mo["ad_cakisma_" + k.replace("∩", "_x_")] = v["yol"]
        for k, v in rapor["ayni_plaka"].items():
            for kk, vv in v.items():
                mo[f"ayni_plaka_{k.replace('∩', '_x_')}_{kk}"] = vv
        for k, v in rapor.get("yakin_kopya_dhash", {}).items():
            kk = k.replace("→", "_to_")
            mo[f"dhash_{kk}_le4"] = v["yakin_kopya_le4"]
            mo[f"dhash_{kk}_le8"] = v["yakin_kopya_le8"]
            mo[f"dhash_{kk}_plakasi_trainde"] = v["plakasi_trainde_olan"]
        Path(a.metrics_out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.metrics_out).write_text(json.dumps(mo, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


# ───────────────────────── temizle (dev ↔ test bayt-özdeş temizliği) ─────────────────────────
def onbellekli(o: Ortam, ad: str, rels, fn, isci: int):
    """rel → değer (str); <veri>/hash/<ad>.tsv önbelleği; yalnız eksikler hesaplanır. Okunamayan → ''."""
    yol = o.splits.parent / "hash" / f"{ad}.tsv"
    d = {}
    if yol.exists():
        for s in yol.read_text(encoding="utf-8").splitlines():
            if "\t" in s:
                r, v = s.split("\t", 1)
                d[r] = v
    eksik = sorted(set(rels) - set(d))
    if eksik:
        t0 = time.time()
        with cf.ThreadPoolExecutor(max(1, isci)) as ex:
            for r, v in zip(eksik, ex.map(fn, eksik, chunksize=128)):
                d[r] = "" if v is None else v
        yol.parent.mkdir(parents=True, exist_ok=True)
        tmp = yol.with_name(yol.name + ".tmp")
        tmp.write_text("".join(f"{r}\t{d[r]}\n" for r in sorted(d)), encoding="utf-8")
        os.replace(tmp, yol)
        print(f"[{simdi()}] {ad}: {len(eksik)} yeni ({time.time()-t0:.0f} sn), önbellek {len(d)} → {yol}")
    return d


def cmd_temizle(a, o: Ortam):
    """Şef kararı (konu.md "Optimizer sabitleme ve val-test arındırma", 2026-10-07 15:35): SEÇİM listelerinden
    (val türevleri + weather_dev) resmî test görüntülerinden (test.txt ∪ 6 alt küme) herhangi biriyle BAYT-ÖZDEŞ
    (sha1) olanlar çıkarılır; boyut aynı sha256-seed sırasıyla havuzdaki sonraki temiz adaylarla tamamlanır
    (ilk-k → proxy_val ⊂ val5k ⊂ val_sec korunur). Train'e DOKUNULMAZ. → splits/ccpd_temiz_seed{k}.json
    (bölüm adları AYNI; kur bunu öncelikli okur → yaml yolları değişmez). Test görüntülerine yalnız sha1 için dokunulur."""
    L = o.resmi_listeler()
    seed = o.seed
    pj, dj = o.splits / f"ccpd_proxy_seed{seed}.json", o.splits / f"ccpd_dilimler_seed{seed}.json"
    P = json.loads(pj.read_text(encoding="utf-8"))
    D = json.loads(dj.read_text(encoding="utf-8"))
    VA = {vj: json.loads(vj.read_text(encoding="utf-8")) for vj in sorted(o.splits.glob(f"ccpd_valalt_*_seed{seed}.json"))}
    weather = D["bolumler"]["weather_dev"]
    test_tum = sorted(set(L["test"]).union(*(L[t] for t in TEST_ALT)))
    havuz = sorted(set(L["val"]) | set(weather))
    sh = onbellekli(o, "ccpd_sha1", sorted(set(test_tum) | set(havuz)), lambda r: _sha1(o.ham / r), a.isci)
    okunamayan = [r for r in set(test_tum) | set(havuz) if not sh[r]]
    if okunamayan:
        raise SystemExit(f"HATA: okunamayan {len(okunamayan)} dosya (ör. {okunamayan[:3]})")
    test_sha = {sh[r] for r in test_tum}
    kirli = {r for r in havuz if sh[r] in test_sha}
    sira = sirala_seedli([r for r in L["val"] if r not in kirli], seed)
    eski, B = {}, {}
    for ad, n in P["sayilar"].items():
        if ad.startswith("proxy_train"):
            continue                                   # train türevi: karar gereği dokunulmaz
        eski[ad], B[ad] = P["bolumler"][ad], sorted(sira[:n])
    for v in VA.values():
        for ad, n in v["sayilar"].items():
            eski[ad], B[ad] = v["bolumler"][ad], sorted(sira[:n])
    TAM = ("val_tilt", "val_blur", "val_db", "weather_dev")
    hedef_m = {}
    for d in TAM:
        alt_eski = D["bolumler"][f"{d}_s{seed}"]
        m = len(alt_eski) if len(D["bolumler"][d]) > len(alt_eski) else None     # dilimle: en çok M örnek
        tam = [r for r in D["bolumler"][d] if r not in kirli]
        eski[d], B[d] = D["bolumler"][d], sorted(tam)
        eski[f"{d}_s{seed}"] = alt_eski
        B[f"{d}_s{seed}"] = sorted(sirala_seedli(tam, seed)[:m]) if m and len(tam) > m else sorted(tam)
        hedef_m[f"{d}_s{seed}"] = min(m, len(tam)) if m else len(tam)   # dilimle kuralı: en çok M (havuz ≤ M ise tümü)
    # val türevleri: N birebir korunur; dilim alt-örnekleri: min(M, temiz havuz) (gerçek veride havuz ≫ M → M)
    boyut_sabit = {ad: len(B[ad]) == hedef_m.get(ad, len(eski[ad])) for ad in B if ad not in TAM}
    pv, v5, vs = (set(B.get(f"{x}_s{seed}", [])) for x in ("proxy_val", "val5k", "val_sec"))
    ic = {"proxy_val⊂val5k": pv <= v5, "val5k⊂val_sec": v5 <= vs, "proxy_val⊂val_sec": pv <= vs}
    test_kes = {ad: sum(sh[r] in test_sha for r in v) for ad, v in B.items()}
    tr = set(L["train"])
    train_kes = {ad: len(set(v) & tr) for ad, v in B.items()}
    veri = {"olusturma": simdi(), "seed": seed,
            "kural": ("havuz = resmî val ∪ ccpd_weather; çıkarılan = resmî test (test.txt ∪ 6 alt küme) görüntülerinden "
                      "herhangi biriyle sha1 bayt-özdeş olanlar. Yeniden doldurma: aynı sha256(f'{seed}:{yol}') sırası, aynı N "
                      "(val türevleri: temiz val'in ilk-k'sı; dilimler: temiz dilimin ilk-M'si). Train dokunulmadı."),
            "kaynak_sha256": {q.name: dosya_sha256(q) for q in [pj, dj, *VA]},
            "test_dosya": len(test_tum), "test_tekil_sha1": len(test_sha),
            "kirli_havuz": {"val": sum(r in kirli for r in L["val"]), "weather": sum(r in kirli for r in weather)},
            "kirli_liste": sorted(kirli),
            "cikarilan_n": {ad: len(set(eski[ad]) - set(v)) for ad, v in B.items()},
            "eklenen_n": {ad: len(set(v) - set(eski[ad])) for ad, v in B.items()},
            "cikarilan": {ad: sorted(set(eski[ad]) - set(v)) for ad, v in B.items()},
            "boyut_sabit": boyut_sabit, "ic_ice": ic, "test_ile_bayt_ozdes_kalan": test_kes, "train_kesisim": train_kes,
            "bolumler": B, "sayilar": {k: len(v) for k, v in B.items()}}
    atomik_json(o.splits / f"ccpd_temiz_seed{seed}.json", veri, zorla=a.zorla)
    print(json.dumps({k: veri[k] for k in ("test_dosya", "test_tekil_sha1", "kirli_havuz", "cikarilan_n", "eklenen_n",
                                            "sayilar", "boyut_sabit", "ic_ice", "test_ile_bayt_ozdes_kalan", "train_kesisim")},
                     ensure_ascii=False, indent=1))
    ok = (not any(test_kes.values()) and all(ic.values()) and all(boyut_sabit.values()) and not any(train_kes.values()))
    return 0 if ok else 1


def _sha1(p: Path):
    try:
        return hashlib.sha1(p.read_bytes()).hexdigest()
    except OSError:
        return None


# ───────────────────────── CCPD2020 / CCPD-Green (EK, 2026-10-08; Ek B, B1g) ─────────────────────────
# Yalnız EKLEME: yukarıdaki CCPD2019 komutlarının davranışı değişmez. CCPD2020 resmî bölmesi KLASÖR bazlıdır
# (CCPD2020/ccpd_green/{train,val,test}); liste dosyası arşivde yoktur → ccpd2020-dogrula klasörlerden üretir.
# Kurulum yalnız val (+ --test ile test) içindir; train kurulmaz (ince ayar yok, Ek B).
# Hardlink adı "<bölüm>__ccpd_green__<ad>.jpg": test görüntülerinin adı "test__" ile başlar → rakip_kos test kilidi
# (_yol_test_mi: yolun son 4 bileşeninden biri 'test' ile başlıyorsa RED) rakip_kos değiştirilmeden tetiklenir.
G_ALT = "ccpd_green"
G_BOLUMLER = ("train", "val", "test")
G_KURULABILIR = ("val", "test")
G_IL = ["皖", "沪", "津", "渝", "冀", "晋", "蒙", "辽", "吉", "黑", "苏", "浙", "京", "闽", "赣", "鲁", "豫", "鄂", "湘", "粤",
        "桂", "琼", "川", "贵", "云", "藏", "陕", "甘", "青", "宁", "新", "警", "学", "O"]
G_HARF = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'J', 'K', 'L', 'M', 'N', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W',
          'X', 'Y', 'Z', 'O']
G_ADS = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'J', 'K', 'L', 'M', 'N', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X',
         'Y', 'Z', '0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'O']
G_HIST = ("0", "1-4", "5-8", "9-12", ">12")


def plaka_coz(plaka: str):
    """CCPD indeks dizisi → karakter dizisi (README tabloları: 1. il, 2. harf, kalanlar 'ads'). Geçersiz → None.
    'O' README'de "karakter yok" işaretidir; ayrıca sayılır."""
    try:
        ix = [int(x) for x in plaka.split("_")]
    except ValueError:
        return None
    if len(ix) < 2:
        return None
    tablo = [G_IL, G_HARF] + [G_ADS] * (len(ix) - 2)
    if any(not 0 <= i < len(t) for i, t in zip(ix, tablo)):
        return None
    return "".join(t[i] for i, t in zip(ix, tablo))


def kutu_iou(a, b) -> float:
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    k = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - k
    return k / u if u > 0 else 0.0


def iou_ozet(v):
    if not v:
        return {"n": 0}
    s = sorted(v)
    return {"n": len(s), "medyan": round(nicelik(s, 0.5), 4), "p10": round(nicelik(s, 0.10), 4),
            "p1": round(nicelik(s, 0.01), 4), "min": round(s[0], 4), "ortalama": round(sum(s) / len(s), 4),
            "iou_lt_0.75": sum(x < 0.75 for x in s), "iou_lt_0.9": sum(x < 0.9 for x in s),
            "iou_eq_1": sum(x >= 1 - 1e-12 for x in s)}


def g_ham(a, o: Ortam) -> Path:
    return Path(a.ham2020) if getattr(a, "ham2020", None) else o.veri / "raw" / "ccpd2020" / "CCPD2020"


def g_listeler(ham: Path):
    """Resmî klasör bölmesi → {bölüm: sorted['ccpd_green/<bölüm>/<ad>.jpg']}."""
    out = {}
    for b in G_BOLUMLER:
        d = ham / G_ALT / b
        out[b] = sorted(f"{G_ALT}/{b}/{f}" for f in os.listdir(d) if f.lower().endswith(".jpg")) if d.exists() else []
    return out


def dhash64_bayt(veri: bytes):
    """dhash64 ile AYNI algoritma (1/8 gri, 9x8 INTER_AREA, yatay fark), dosya yerine bellekteki bayttan."""
    import cv2
    import numpy as np
    im = cv2.imdecode(np.frombuffer(veri, dtype=np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_8)
    if im is None:
        return None
    k = cv2.resize(im, (9, 8), interpolation=cv2.INTER_AREA)
    bits = (k[:, 1:] > k[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def _sha1_dhash(p: Path):
    """Tek okuma: 'sha1,dhash16hex' (dhash okunamazsa 'sha1,'); dosya okunamazsa None."""
    try:
        b = p.read_bytes()
    except OSError:
        return None
    d = dhash64_bayt(b)
    return f"{hashlib.sha1(b).hexdigest()},{'' if d is None else format(d, '016x')}"


def min_hamming(q, ref, parca: int = 16):
    """q (n,), ref (m,) uint64 → (min Hamming (n,), argmin (n,)). numpy ≥2 bitwise_count."""
    import numpy as np
    n = len(q)
    dmin = np.full(n, 99, dtype=np.int64)
    amin = np.full(n, -1, dtype=np.int64)
    if len(ref) == 0:
        return dmin, amin
    for i in range(0, n, parca):
        x = np.bitwise_count(np.bitwise_xor(q[i:i + parca, None], ref[None, :]))
        dmin[i:i + parca] = x.min(axis=1)
        amin[i:i + parca] = x.argmin(axis=1)
    return dmin, amin


def hamming_hist(dm):
    h = Counter()
    for d in dm:
        d = int(d)
        h["0" if d == 0 else "1-4" if d <= 4 else "5-8" if d <= 8 else "9-12" if d <= 12 else ">12"] += 1
    return {k: h.get(k, 0) for k in G_HIST}


def cmd_g_dogrula(a, o: Ortam):
    """Diskteki CCPD2020 klasör bölmesi: sayılar, ad ayrıştırma (8 karakter plaka), görüntü başlık boyutu,
    bbox alanı ↔ 4 köşe zarfı IoU dağılımı (CCPD2019 §30 tablosu karşılığı). Resmî listeler
    splits/ccpd2020_official/{train,val,test}.txt (bir kez; farklıysa --zorla). Görüntü içeriğine bakılmaz."""
    ham = g_ham(a, o)
    L = g_listeler(ham)
    resmi = o.splits / "ccpd2020_official"
    resmi.mkdir(parents=True, exist_ok=True)
    liste_sha = {}
    for b, v in L.items():
        p = resmi / f"{b}.txt"
        icerik = "\n".join(v) + "\n"
        if p.exists() and p.read_text(encoding="utf-8") != icerik and not a.zorla:
            raise SystemExit(f"HATA: {p} farklı içerikle zaten var (split dosyaları bir kez yazılır; --zorla)")
        if not p.exists() or p.read_text(encoding="utf-8") != icerik:
            p.write_text(icerik, encoding="utf-8")
        liste_sha[b] = dosya_sha256(p)
    rapor = {"zaman": simdi(), "ham_kok": str(ham), "resmi_liste_sha256": liste_sha, "bolumler": {}}
    t0 = time.time()
    for b, v in L.items():
        bozuk, uzunluk, cozulemeyen, o_karakter = [], Counter(), 0, 0
        ious, fark3, bbox_dis, kose_dis, kose_sira = [], 0, 0, 0, 0
        plakalar = Counter()
        mm = []
        for rel in v:
            m = ayristir(rel)
            if m is None:
                bozuk.append(rel)
                continue
            mm.append((rel, m))
            uzunluk[len(m["plaka"].split("_"))] += 1
            pc = plaka_coz(m["plaka"])
            if pc is None:
                cozulemeyen += 1
            else:
                plakalar[pc] += 1
                o_karakter += "O" in pc
        with cf.ThreadPoolExecutor(max(1, a.isci)) as ex:
            boyutlar = list(ex.map(lambda rm: goruntu_boyutu(str(ham / rm[0])), mm, chunksize=64))
        bdag = Counter(f"{w}x{h}" for w, h in boyutlar)
        for (rel, m), (W, H) in zip(mm, boyutlar):
            bb, zr = m["bbox"], etiket_kutusu(m, "kose_zarfi")
            ious.append(kutu_iou(bb, zr))
            if max(abs(p - q) for p, q in zip(bb, zr)) > 3:
                fark3 += 1
            if bb[0] < 0 or bb[1] < 0 or bb[2] > W or bb[3] > H:
                bbox_dis += 1
            if any(x < 0 or y < 0 or x > W or y > H for x, y in m["kose"]):
                kose_dis += 1
            # README: köşeler sağ-alttan başlar (sağ-alt, sol-alt, sol-üst, sağ-üst) → zarf yönünde tutarlılık
            (x0, y0), (x1_, y1_), (x2_, y2_), (x3, y3) = m["kose"]
            if not (x0 > x1_ and y1_ > y2_ and x3 > x2_ and y0 > y3):
                kose_sira += 1
        rapor["bolumler"][b] = {
            "jpg": len(v), "ayristirilamayan": len(bozuk), "ayristirilamayan_ornek": bozuk[:5],
            "plaka_uzunlugu": {str(k): n for k, n in sorted(uzunluk.items())}, "plaka_cozulemeyen": cozulemeyen,
            "plaka_O_iceren": o_karakter, "benzersiz_plaka": len(plakalar),
            "il_dagilimi": dict(Counter(p[0] for p in plakalar.elements()).most_common(8)),
            "ucuncu_karakter": dict(Counter(p[2] for p in plakalar.elements() if len(p) > 2).most_common(6)),
            "boyut_dagilimi": dict(bdag), "bbox_goruntu_disi": bbox_dis, "kose_goruntu_disi": kose_dis,
            "kose_sirasi_readme_disi": kose_sira, "bbox_kose_farki_gt3px": fark3,
            "bbox_zarf_iou": iou_ozet(ious)}
        print(b, json.dumps(rapor["bolumler"][b], ensure_ascii=False))
    rapor["toplam_jpg"] = sum(len(v) for v in L.values())
    rapor["sure_sn"] = round(time.time() - t0, 1)
    atomik_json(o.splits / (a.cikti or "ccpd2020_dogrulama.json"), rapor)
    hata = sum(r["ayristirilamayan"] + r["plaka_cozulemeyen"] for r in rapor["bolumler"].values())
    return 0 if hata == 0 else 1


def cmd_g_sizinti(a, o: Ortam):
    """CCPD2020 ↔ CCPD2019 ve CCPD2020 içi sızıntı: (a) bayt-özdeş (sha1), (b) aynı plaka dizisi (çözülmüş karakter;
    ayrıca CCPD2020 plakasının ilk 7 karakteri = CCPD2019 plakası tanısı), (c) dHash: CCPD2019'un TÜM görüntülerine
    koşulsuz en küçük Hamming (plakalar uzunluk nedeniyle eşleşemez) + CCPD2020 içinde plaka-koşullu (Laroca tarzı).
    Önbellek: <veri>/hash/ccpd2019_sha1_dhash.tsv, ccpd2020_sha1_dhash.tsv (yeni dosyalar; ccpd_sha1.tsv salt-okunur
    tutarlılık denetimi için okunur). Test görüntülerine yalnız hash için dokunulur."""
    import numpy as np
    ham20 = g_ham(a, o)
    G = g_listeler(ham20)
    L = o.resmi_listeler()
    t_bas = time.time()
    g19 = {"train": L["train"], "val": L["val"], "test": sorted(set(L["test"]).union(*(L[t] for t in TEST_ALT)))}
    disk19 = []
    if o.ham.exists():
        for alt in sorted(os.listdir(o.ham)):
            if (o.ham / alt).is_dir() and alt.startswith("ccpd_"):
                disk19 += [f"{alt}/{f}" for f in os.listdir(o.ham / alt) if f.lower().endswith(".jpg")]
    listeli = set().union(*g19.values())
    g19["weather"] = sorted(r for r in disk19 if r.startswith("ccpd_weather/"))
    g19["np"] = sorted(r for r in disk19 if r.startswith("ccpd_np/"))
    g19["diger"] = sorted(r for r in disk19 if r not in listeli and not r.startswith(("ccpd_weather/", "ccpd_np/")))
    tum19 = sorted(set(disk19) | listeli)
    if a.limit:   # DUMAN
        tum19 = sorted(sirala_seedli(tum19, o.seed)[:a.limit])
        s = set(tum19)
        g19 = {k: [r for r in v if r in s] for k, v in g19.items()}
    h20 = onbellekli(o, "ccpd2020_sha1_dhash", [r for v in G.values() for r in v], lambda r: _sha1_dhash(ham20 / r), a.isci)
    h19 = onbellekli(o, "ccpd2019_sha1_dhash", tum19, lambda r: _sha1_dhash(o.ham / r), a.isci)

    def ayir(d):
        sh = {r: (v.split(",")[0] if v else "") for r, v in d.items()}
        dh = {r: (int(v.split(",")[1], 16) if v and v.split(",")[1] else None) for r, v in d.items()}
        return sh, dh
    sh20, dh20 = ayir(h20)
    sh19, dh19 = ayir(h19)
    rapor = {"zaman": simdi(), "limit": a.limit, "ccpd2020": {k: len(v) for k, v in G.items()},
             "ccpd2019": {k: len(v) for k, v in g19.items()}, "ccpd2019_tum": len(tum19),
             "okunamayan": {"ccpd2020": sum(not sh20[r] for r in sh20), "ccpd2019": sum(not sh19[r] for r in tum19)},
             "dhash_okunamayan": {"ccpd2020": sum(dh20[r] is None for r in dh20),
                                  "ccpd2019": sum(dh19[r] is None for r in tum19)}}
    # tutarlılık: K2'de hesaplanan CCPD2019 sha1 önbelleği (salt-okunur) ile aynı mı
    eski = o.splits.parent / "hash" / "ccpd_sha1.tsv"
    if eski.exists():
        ortak = uyumsuz = 0
        for s in eski.read_text(encoding="utf-8").splitlines():
            if "\t" in s:
                r, v = s.split("\t", 1)
                if r in sh19:
                    ortak += 1
                    uyumsuz += sh19[r] != v
        rapor["ccpd_sha1_tsv_tutarlilik"] = {"ortak": ortak, "uyumsuz": uyumsuz}
    # (a) bayt-özdeş
    s19 = {k: {sh19[r] for r in v if sh19.get(r)} for k, v in g19.items()}
    s19_tum = set().union(*s19.values())
    s20 = {k: [sh20[r] for r in v] for k, v in G.items()}
    rapor["bayt_ozdes_ccpd2019"] = {f"{b}→{k}": sum(h in s19[k] for h in s20[b]) for b in G for k in g19}
    rapor["bayt_ozdes_ccpd2019_tum"] = {b: sum(h in s19_tum for h in s20[b]) for b in G}
    rapor["bayt_ozdes_ccpd2020_ici"] = {f"{x}∩{y}": len(set(s20[x]) & set(s20[y]))
                                       for i, x in enumerate(G_BOLUMLER) for y in G_BOLUMLER[i + 1:]}
    rapor["bayt_ozdes_ccpd2020_grup_ici"] = {b: len(v) - len(set(v)) for b, v in s20.items()}
    # (b) plaka dizisi (çözülmüş)
    def plk(r):
        m = ayristir(r)
        return plaka_coz(m["plaka"]) if m else None
    p19 = {k: Counter(p for p in map(plk, v) if p) for k, v in g19.items()}
    p20 = {k: [plk(r) for r in v] for k, v in G.items()}
    rapor["ccpd2019_plaka_uzunlugu"] = dict(Counter(len(p) for c in p19.values() for p in c.elements()))
    rapor["ayni_plaka_ccpd2019"] = {f"{b}→{k}": sum(p in p19[k] for p in p20[b] if p) for b in G for k in g19}
    rapor["ilk7_ccpd2019_plakasi"] = {f"{b}→{k}": sum(p[:7] in p19[k] for p in p20[b] if p) for b in G for k in g19}
    rapor["ayni_plaka_ccpd2020_ici"] = {}
    for i, x in enumerate(G_BOLUMLER):
        for y in G_BOLUMLER[i + 1:]:
            ortak = set(p20[x]) & set(p20[y]) - {None}
            rapor["ayni_plaka_ccpd2020_ici"][f"{x}∩{y}"] = {"ortak_plaka_dizisi": len(ortak),
                                                            f"{y}_goruntu_plakasi_{x}_te_var": sum(p in ortak for p in p20[y])}
    # (c) dHash: CCPD2019'a koşulsuz en yakın
    ref_r = [r for r in tum19 if dh19.get(r) is not None]
    ref = np.array([dh19[r] for r in ref_r], dtype=np.uint64)
    ref_tr_r = [r for r in g19["train"] if dh19.get(r) is not None]
    ref_tr = np.array([dh19[r] for r in ref_tr_r], dtype=np.uint64)
    rapor["dhash_ccpd2019_kosulsuz"] = {}
    rapor["dhash_yakin_ciftler_le4"] = {}
    t0 = time.time()
    for b, v in G.items():
        rr = [r for r in v if dh20.get(r) is not None]
        q = np.array([dh20[r] for r in rr], dtype=np.uint64)
        dm, am = min_hamming(q, ref)
        dmt, _ = min_hamming(q, ref_tr)
        rapor["dhash_ccpd2019_kosulsuz"][b] = {"tum_ccpd2019": hamming_hist(dm), "ccpd2019_train": hamming_hist(dmt),
                                              "min": int(dm.min()) if len(dm) else None}
        rapor["dhash_yakin_ciftler_le4"][b] = [
            {"ccpd2020": r, "ccpd2019": ref_r[int(j)], "hamming": int(d), "sha1_ayni": sh20[r] == sh19[ref_r[int(j)]]}
            for r, d, j in zip(rr, dm, am) if d <= 4]
    print(f"[{simdi()}] dHash koşulsuz {time.time()-t0:.0f} sn")
    # CCPD2020 içi plaka-koşullu (Laroca tarzı; CCPD2019 sizinti ile aynı tanım)
    tr_plaka = defaultdict(list)
    for r, p in zip(G["train"], p20["train"]):
        if p and dh20.get(r) is not None:
            tr_plaka[p].append(dh20[r])
    rapor["dhash_ccpd2020_ici_plaka_kosullu"] = {}
    for b in ("val", "test"):
        dms = [min(bin(dh20[r] ^ t).count("1") for t in tr_plaka[p])
               for r, p in zip(G[b], p20[b]) if p in tr_plaka and dh20.get(r) is not None]
        rapor["dhash_ccpd2020_ici_plaka_kosullu"][f"train→{b}"] = {"plakasi_trainde_olan": len(dms),
                                                                  "min_hamming_hist": hamming_hist(dms)}
    rapor["sure_sn"] = round(time.time() - t_bas, 1)
    atomik_json(o.splits / (a.cikti or ("ccpd2020_sizinti_duman.json" if a.limit else "ccpd2020_sizinti.json")), rapor)
    print(json.dumps({k: v for k, v in rapor.items() if k != "dhash_yakin_ciftler_le4"}, ensure_ascii=False, indent=1))
    return 0 if not any(rapor["okunamayan"].values()) else 1


def g_bolum_kur(o: Ortam, ham: Path, b: str, rel_liste, rapor: dict, etiket: str = "kose_zarfi", isci: int = 4):
    """bolum_kur'un CCPD2020 karşılığı (ayrı fonksiyon; CCPD2019 yolu değişmez). Dizin yolo/ccpd2020_<b>/,
    hardlink adı '<b>__ccpd_green__<ad>.jpg', liste yolo/lists/ccpd2020_<b>.txt."""
    t0 = time.time()
    ad = f"ccpd2020_{b}"
    img_d, lab_d = o.yolo / ad / "images", o.yolo / ad / "labels"
    img_d.mkdir(parents=True, exist_ok=True)
    lab_d.mkdir(parents=True, exist_ok=True)

    def isle(rel):
        alt, bol, taban = rel.replace("\\", "/").split("/", 2)
        m = ayristir(taban)
        if m is None or alt != G_ALT or bol != b:
            return None, "ayristirilamayan", 0, 0
        src = ham / alt / bol / taban
        hedef_ad = f"{b}__{alt}__{taban}"
        dst, lab = img_d / hedef_ad, lab_d / (hedef_ad[:-4] + ".txt")
        yol_denetle(str(dst)); yol_denetle(str(lab))
        if not src.exists():
            return None, "kaynak_yok", 0, 0
        W, H = goruntu_boyutu(str(src))
        s = yolo_satiri(etiket_kutusu(m, etiket), W, H)
        if s is None:
            return None, "gecersiz_bbox", 0, 0
        yeni = yeni_et = 0
        if not dst.exists():
            os.link(src, dst)
            yeni = 1
        if not lab.exists() or lab.read_text(encoding="ascii").strip() != s:
            lab.write_text(s + "\n", encoding="ascii")
            yeni_et = 1
        return str(dst), None, yeni, yeni_et

    satirlar, atlanan, n_yeni, n_et = [], Counter(), 0, 0
    with cf.ThreadPoolExecutor(max(1, isci)) as ex:
        for dst, neden, yeni, yeni_et in ex.map(isle, rel_liste, chunksize=64):
            if dst is None:
                atlanan[neden] += 1
                continue
            satirlar.append(dst)
            n_yeni += yeni
            n_et += yeni_et
    beklenen = {Path(x).name for x in satirlar}
    n_artik = 0
    for f in list(img_d.iterdir()):
        if f.name not in beklenen:
            f.unlink(); n_artik += 1
    beklenen_et = {n[:-4] + ".txt" for n in beklenen}
    for f in list(lab_d.iterdir()):
        if f.suffix == ".txt" and f.name not in beklenen_et:
            f.unlink(); n_artik += 1
    onbellek = o.yolo / ad / "labels.cache"
    onbellek_silindi = False
    if onbellek.exists() and (n_yeni or n_et or n_artik):
        onbellek.unlink(); onbellek_silindi = True
    (o.yolo / "lists").mkdir(parents=True, exist_ok=True)
    lst = o.yolo / "lists" / f"{ad}.txt"
    lst.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    rapor[ad] = {"liste": len(rel_liste), "yazilan": len(satirlar), "yeni_hardlink": n_yeni,
                 "yazilan_etiket": n_et, "silinen_artik": n_artik, "labels_cache_silindi": onbellek_silindi,
                 "etiket_tanimi": etiket, "atlanan": dict(atlanan), "liste_dosyasi": str(lst),
                 "liste_sha256": dosya_sha256(lst), "sure_sn": round(time.time() - t0, 1), "zaman": simdi()}
    print(f"[{simdi()}] {ad}: {rapor[ad]}")


def cmd_g_kur(a, o: Ortam):
    """CCPD2020 YOLO kurulumu: yalnız val (ince ayarsız değerlendirme, Ek B1g) ve --test ile test (KILITLI_ yaml;
    K5'e kadar açılmaz). train kurulmaz. Resmî listeler ccpd2020-dogrula'nın yazdığı splits/ccpd2020_official/*.txt'den
    okunur. yaml'ın 'train' alanı CCPD2019 proxy_train_s{seed}'e işaret eder (yalnız Ultralytics şeması için; yanlışlıkla
    eğitim başlatılırsa bile CCPD2020 görüntüsü eğitime girmez)."""
    ham = g_ham(a, o)
    resmi = o.splits / "ccpd2020_official"
    secili = [b.strip() for b in a.bolumler.split(",") if b.strip()]
    for b in secili:
        if b not in G_KURULABILIR:
            raise SystemExit(f"HATA: CCPD2020 bölümü '{b}' kurulamaz (yalnız {G_KURULABILIR}; train kurulmaz — ince ayar yok)")
        if b == "test" and not a.test:
            raise SystemExit("CCPD2020 test bölümü yalnız --test ile (test kilidi; KILITLI_ yaml, K5)")
        if not (resmi / f"{b}.txt").exists():
            raise SystemExit(f"HATA: {resmi / (b + '.txt')} yok; önce ccpd2020-dogrula")
    egitim = next((n for n in (f"proxy_train_s{o.seed}", "train") if (o.yolo / "lists" / f"{n}.txt").exists()), None)
    if egitim is None:
        raise SystemExit("HATA: yaml 'train' alanı için CCPD2019 proxy_train/train listesi yok (önce CCPD2019 kur)")
    rapor = {}
    for b in secili:
        g_bolum_kur(o, ham, b, liste_oku(resmi / f"{b}.txt"), rapor, etiket=a.etiket, isci=a.isci)
    yd = o.yolo / "yaml"
    if "val" in secili:
        yaml_yaz(yd / "ccpd2020_val.yaml", o.yolo, egitim, "ccpd2020_val",
                 "CCPD2020 (CCPD-Green) resmî val — veri setleri arası genelleme (Ek B1g), İNCE AYARSIZ yalnız "
                 f"değerlendirme; seçimde KULLANILMAZ. train alanı = CCPD2019 {egitim} (şema gereği; eğitim YOK)")
    if "test" in secili:
        yaml_yaz(yd / "KILITLI_ccpd2020_test.yaml", o.yolo, egitim, "ccpd2020_test",
                 "TEST KİLİDİ: CCPD2020 resmî test — yalnız K5'te bir kez — model.val(data=..., split='val')")
    rp = o.yolo / "ccpd2020_kurulum_raporu.json"
    eski = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else {}
    eski.update(rapor)
    atomik_json(rp, eski)
    return 0 if all(not v["atlanan"] for v in rapor.values()) else 1


# ───────────────────────── ana ─────────────────────────
def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--veri", default=None, help="WS/data (varsayılan; Windows'ta 8.3 kısa yola çevrilir)")
    p.add_argument("--ham", default=None, help="açılmış CCPD2019 kökü (varsayılan <veri>/raw/CCPD2019)")
    p.add_argument("--uzun-yol", action="store_true", help="kısa yola çevirme (LongPathsEnabled=1 ise)")
    p.add_argument("--seed", type=int, default=0)
    sp = p.add_subparsers(dest="komut", required=True)
    d = sp.add_parser("dogrula"); d.add_argument("--boyut-adim", type=int, default=100,
                                                 help="her k'inci görüntünün başlığını oku (1 = hepsi)")
    d.add_argument("--isci", type=int, default=8)
    d.add_argument("--cikti", default=None, help="splits/ altında çıktı adı (varsayılan ccpd_dogrulama.json)")
    d.add_argument("--metrics-out", default=None, help="kosum.py için düz metrics.json")
    q = sp.add_parser("proxy"); q.add_argument("--n", type=int, default=10000); q.add_argument("--v", type=int, default=10000)
    q.add_argument("--m", type=int, default=2000); q.add_argument("--zorla", action="store_true")
    s = sp.add_parser("dilimle"); s.add_argument("--oran", type=float, default=0.10)
    s.add_argument("--m", type=int, default=2000); s.add_argument("--kalibre-n", type=int, default=1000)
    s.add_argument("--zorla", action="store_true")
    va = sp.add_parser("valalt", help="ek seed'li val alt-örneği (ör. val5k); proxy ile aynı sıralama → iç içe")
    va.add_argument("--m", type=int, default=5000); va.add_argument("--ad", default="val5k")
    va.add_argument("--zorla", action="store_true")
    k = sp.add_parser("kur"); k.add_argument("--bolumler", default="", help="virgüllü; boş = test dışı tümü")
    k.add_argument("--test", action="store_true", help="test bölümlerini de kur (yalnız K5)")
    k.add_argument("--etiket", choices=ETIKET_MODLARI, default="kose_zarfi",
                   help="etiket kutusu: kose_zarfi (4 köşe zarfı; varsayılan) | bbox (ad alanı 3)")
    k.add_argument("--isci", type=int, default=8)
    z = sp.add_parser("sizinti"); z.add_argument("--dhash", action="store_true"); z.add_argument("--isci", type=int, default=8)
    z.add_argument("--limit", type=int, default=0, help="DUMAN: grup başına seed'li ilk-N (0 = tümü)")
    z.add_argument("--cikti", default=None, help="splits/ altında çıktı adı (varsayılan ccpd_sizinti.json)")
    z.add_argument("--metrics-out", default=None, help="kosum.py için düz metrics.json")
    te = sp.add_parser("temizle", help="dev/val listelerinden testle bayt-özdeş (sha1) görüntüleri çıkar, aynı seed'le doldur")
    te.add_argument("--isci", type=int, default=8)
    te.add_argument("--zorla", action="store_true")
    # CCPD2020 (CCPD-Green) — EK alt komutlar; CCPD2019 komutlarını etkilemez
    H20 = "açılmış CCPD2020 kökü (varsayılan <veri>/raw/ccpd2020/CCPD2020)"
    gd = sp.add_parser("ccpd2020-dogrula", help="CCPD2020 klasör bölmesi + ad/plaka + boyut + bbox↔zarf IoU")
    gd.add_argument("--ham2020", default=None, help=H20); gd.add_argument("--isci", type=int, default=4)
    gd.add_argument("--cikti", default=None); gd.add_argument("--zorla", action="store_true")
    gz = sp.add_parser("ccpd2020-sizinti", help="CCPD2020 ↔ CCPD2019 (+ CCPD2020 içi) sha1 / plaka / dHash")
    gz.add_argument("--ham2020", default=None, help=H20); gz.add_argument("--isci", type=int, default=4)
    gz.add_argument("--limit", type=int, default=0, help="DUMAN: CCPD2019'dan seed'li ilk-N (0 = tümü)")
    gz.add_argument("--cikti", default=None)
    gk = sp.add_parser("ccpd2020-kur", help="CCPD2020 val (+ --test ile KILITLI test) YOLO kurulumu; train kurulmaz")
    gk.add_argument("--ham2020", default=None, help=H20)
    gk.add_argument("--bolumler", default="val", help="virgüllü: val[,test]")
    gk.add_argument("--test", action="store_true", help="test bölümünü kur (KILITLI_ yaml)")
    gk.add_argument("--etiket", choices=ETIKET_MODLARI, default="kose_zarfi")
    gk.add_argument("--isci", type=int, default=4)
    a = p.parse_args(argv)
    o = Ortam(a)
    print(f"veri kökü (erişim) = {o.veri}  | ham = {o.ham}")
    return {"dogrula": cmd_dogrula, "proxy": cmd_proxy, "dilimle": cmd_dilimle, "valalt": cmd_valalt,
            "kur": cmd_kur, "sizinti": cmd_sizinti, "temizle": cmd_temizle,
            "ccpd2020-dogrula": cmd_g_dogrula, "ccpd2020-sizinti": cmd_g_sizinti,
            "ccpd2020-kur": cmd_g_kur}[a.komut](a, o)


if __name__ == "__main__":
    sys.exit(main())
