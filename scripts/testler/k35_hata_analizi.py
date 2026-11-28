# -*- coding: utf-8 -*-
"""K3.5 hata analizi — baseline (YOLOv8n varsayılan aug) nerede yanılıyor?

Yalnız CPU, salt-okur. Girdi: runs/*baseline*/preds_<dilim>.json.gz + data/yolo/lists/*.txt (dosya adı → GT).
Test listelerine DOKUNMAZ (yalnız val/val türevi dilimler + weather_dev).
GT = 4 köşenin eksen-hizalı zarfı (data_manifest: etiket = kose_zarfi).

Kullanım (WS kökünden):
  env/.venv/Scripts/python.exe -I scripts/testler/k35_hata_analizi.py <WS>
Çıktı: sonuclar/teshis/k35_*.json, sonuclar/teshis/k35_*.csv (stdout'a özet)
"""
import csv
import gzip
import json
import sys
from pathlib import Path

import numpy as np

WS = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
OUT = WS / "sonuclar" / "teshis"
OUT.mkdir(parents=True, exist_ok=True)
L = WS / "data" / "yolo" / "lists"
THR = np.round(np.linspace(0.5, 0.95, 10), 2)
IMG_W, IMG_H = 720.0, 1160.0
RNG = np.random.default_rng(0)

KOSUMLAR = {
    "tam": ["20261007-191756_baseline_s1", "20261008-012926_baseline_s2", "20261008-072544_baseline_s3"],
    "proxy": ["20261007-170711_baseline_proxy_s1", "20261007-175049_baseline_proxy_s2",
              "20261007-183444_baseline_proxy_s3"],
}
DILIM_LISTE = {  # preds anahtarı -> liste (rejime göre "val" farklı)
    "tam": {"val": "val5k_s0", "val_blur": "val_blur_s0", "val_tilt": "val_tilt_s0",
            "val_db": "val_db_s0", "weather_dev": "weather_dev_s0"},
    "proxy": {"val": "proxy_val_s0", "val_blur": "val_blur_s0", "val_tilt": "val_tilt_s0",
              "val_db": "val_db_s0", "weather_dev": "weather_dev_s0"},
}
for lst in {v for d in DILIM_LISTE.values() for v in d.values()}:
    assert "test" not in lst  # test kilidi


# ---------------------------------------------------------------- GT / öznitelikler
def ayristir(stem):
    alt, ad = stem.split("__", 1)
    p = ad.split("-")
    h, v = (int(x) for x in p[1].split("_"))
    pts = np.array([[float(c) for c in q.split("&")] for q in p[3].split("_")])  # RB, LB, LT, RT
    x1, y1 = pts.min(0); x2, y2 = pts.max(0)
    rb, lb, lt, rt = pts
    # köşe-tabanlı geometri
    alt_kenar = rb - lb; ust_kenar = rt - lt
    rot = np.degrees(np.arctan2((alt_kenar[1] + ust_kenar[1]) / 2, (alt_kenar[0] + ust_kenar[0]) / 2))
    sol = lb - lt; sag = rb - rt  # dikey kenarlar (aşağı yönlü)
    kesme = np.degrees(np.arctan2((sol[0] + sag[0]) / 2, (sol[1] + sag[1]) / 2))
    xs, ys = pts[:, 0], pts[:, 1]
    quad_alan = 0.5 * abs(np.dot(xs, np.roll(ys, 1)) - np.dot(ys, np.roll(xs, 1)))
    w, hh = x2 - x1, y2 - y1
    # dosya-adı eğimi: base 90-merkezli, weather 0-merkezli (dağılımdan; bkz. rapor)
    if alt == "ccpd_weather":
        egim_h, egim_v = abs(h), abs(v)
    else:
        egim_h, egim_v = abs(h - 90), abs(v - 90)
    return {
        "alt": alt, "env": [x1, y1, x2, y2], "w": w, "h": hh,
        "genislik_px": w, "yukseklik_px": hh,
        "iou_1px": (w - 2) * (hh - 2) / (w * hh),  # her kenar 1 px içeri: tek-piksel etiket toleransının IoU karşılığı
        "alan_orani": w * hh / (IMG_W * IMG_H), "en_boy": w / max(hh, 1),
        "dolum": quad_alan / max(w * hh, 1),  # dörtgen/zarf: 1 = eksen hizalı dikdörtgen
        "rot_deg": abs(rot), "kesme_deg": abs(kesme),
        "egim_h": egim_h, "egim_v": egim_v, "egim_max": max(egim_h, egim_v),
        "parlaklik": int(p[5]), "bulaniklik": int(p[6]),
        "cx": (x1 + x2) / 2 / IMG_W, "cy": (y1 + y2) / 2 / IMG_H,
        "il0": int(p[4].split("_")[0]),
    }


def stem(line):
    return Path(line.strip()).stem


LISTE = {}
for lst in {v for d in DILIM_LISTE.values() for v in d.values()}:
    LISTE[lst] = [stem(l) for l in open(L / f"{lst}.txt", encoding="utf-8") if l.strip()]
ATR = {s: ayristir(s) for ids in LISTE.values() for s in ids}


def iou_mat(b, g):  # b,g: (n,4) xyxy
    ix = np.clip(np.minimum(b[:, 2], g[:, 2]) - np.maximum(b[:, 0], g[:, 0]), 0, None)
    iy = np.clip(np.minimum(b[:, 3], g[:, 3]) - np.maximum(b[:, 1], g[:, 1]), 0, None)
    i = ix * iy
    u = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1]) + (g[:, 2] - g[:, 0]) * (g[:, 3] - g[:, 1]) - i
    return np.where(u > 0, i / np.maximum(u, 1e-9), 0.0)


# ---------------------------------------------------------------- AP (COCO 101 nokta, tek sınıf, 1 GT/görüntü)
def _pr(score, iou, n_gt, t):
    ok = ~np.isnan(score)
    s, u = score[ok], iou[ok]
    o = np.argsort(-s, kind="stable")
    tp = (u[o] >= t).astype(float)
    ctp = np.cumsum(tp); cfp = np.cumsum(1 - tp)
    return ctp / n_gt, ctp / np.maximum(ctp + cfp, 1)


def ap_t(score, iou, n_gt, t):
    """ANA: ultralytics 8.4.174 compute_ap birebir (sentinel + zarf + 101 nokta np.interp + trapez).
    score/iou: görüntü başına BİRİNCİL tahmin (tek tahmin/görüntü). Eksik görüntü = score NaN."""
    rec, prec = _pr(score, iou, n_gt, t)
    mrec = np.concatenate(([0.0], rec, [rec[-1] if len(rec) else 1.0], [1.0]))
    mpre = np.concatenate(([1.0], prec, [0.0], [0.0]))
    mpre = np.flip(np.maximum.accumulate(np.flip(mpre)))
    x = np.linspace(0, 1, 101)
    return float(np.trapezoid(np.interp(x, mrec, mpre), x))


def ap_t_coco(score, iou, n_gt, t):
    """İKİNCİL: pycocotools tarzı 101-nokta (r=1.0 noktası; tek hata bile ≈1/101 düşürür)."""
    rec, prec = _pr(score, iou, n_gt, t)
    prec = np.maximum.accumulate(prec[::-1])[::-1]
    k = np.searchsorted(rec, np.linspace(0, 1, 101), side="left")
    return float(np.mean(np.where(k < len(prec), prec[np.minimum(k, len(prec) - 1)], 0.0)))


def map_(score, iou, thr=THR):
    n = len(score)
    return float(np.mean([ap_t(score, iou, n, t) for t in thr]))


# ---------------------------------------------------------------- tahminleri yükle
def yukle(run, rejim):
    rd = WS / "runs" / run
    if not (rd / "metrics.json").exists():
        return None
    mt = json.loads((rd / "metrics.json").read_text(encoding="utf-8"))
    out = {"metrics": mt, "dilim": {}}
    for d, lst in DILIM_LISTE[rejim].items():
        ids = LISTE[lst]
        P = json.load(gzip.open(rd / f"preds_{d}.json.gz", "rt", encoding="utf-8"))["tahminler"]
        by = {}
        for p in P:
            by.setdefault(p["image_id"], []).append(p)
        n_dup = sum(len(v) - 1 for v in by.values())
        yabanci = len(set(by) - set(ids))
        score = np.full(len(ids), np.nan); box = np.full((len(ids), 4), np.nan)
        dup_maxiou = []
        for i, s in enumerate(ids):
            ps = sorted(by.get(s, []), key=lambda q: -q["score"])
            if not ps:
                continue
            x, y, w, h = ps[0]["bbox_xywh"]; box[i] = [x, y, x + w, y + h]; score[i] = ps[0]["score"]
            for q in ps[1:]:
                x, y, w, h = q["bbox_xywh"]
                dup_maxiou.append(float(iou_mat(np.array([[x, y, x + w, y + h]]),
                                                np.array([ATR[s]["env"]]))[0]))
        gt = np.array([ATR[s]["env"] for s in ids])
        iou = np.where(np.isnan(score), 0.0, iou_mat(np.nan_to_num(box), gt))
        out["dilim"][d] = {"ids": ids, "score": score, "box": box, "gt": gt, "iou": iou,
                           "n_eksik": int(np.isnan(score).sum()), "n_ek_tahmin": n_dup,
                           "ek_tahmin_iou_ge05": int(sum(v >= 0.5 for v in dup_maxiou)),
                           "yabanci_id": yabanci}
    return out


R = {rj: {} for rj in KOSUMLAR}
for rj, runs in KOSUMLAR.items():
    for r in runs:
        y = yukle(r, rj)
        if y is None:
            print(f"[atla] {r}: metrics.json yok (koşum sürüyor)")
            continue
        R[rj][r] = y
print("koşumlar:", {rj: list(v) for rj, v in R.items()})

SONUC = {"esikler": THR.tolist(), "kosumlar": {rj: list(v) for rj, v in R.items()}}

# ---------------------------------------------------------------- 1) dilim düzeyi: AP eğrisi, IoU dağılımı, kayıp ayrıştırma
dilim_tab = []
for rj, runs in R.items():
    for r, y in runs.items():
        for d, D in y["dilim"].items():
            sc, iu = D["score"], D["iou"]
            n = len(sc)
            aps = [ap_t(sc, iu, n, t) for t in THR]
            m = float(np.mean(aps))
            oracle = map_(np.where(np.isnan(sc), np.nan, iu), iu)  # skor = IoU (kusursuz sıralama)
            m_coco = float(np.mean([ap_t_coco(sc, iu, n, t) for t in THR]))
            gecer = [float(np.nanmean(iu >= t)) for t in THR]
            ul = y["metrics"].get(f"{d}_mAP50_95") if d != "val" else y["metrics"].get("val_mAP50_95")
            from scipy.stats import spearmanr  # noqa
            rho = float(spearmanr(sc, iu, nan_policy="omit").correlation)
            dilim_tab.append({
                "rejim": rj, "kosum": r, "dilim": d, "n": n, "eksik": D["n_eksik"],
                "ek_tahmin": D["n_ek_tahmin"], "ek_tahmin_iou_ge05": D["ek_tahmin_iou_ge05"],
                "mAP50_95_bizim": m, "mAP50_95_ultralytics": ul, "mAP50_95_coco101": m_coco,
                "AP": dict(zip([f"{t:.2f}" for t in THR], aps)),
                "gecis_orani": dict(zip([f"{t:.2f}" for t in THR], gecer)),
                "mAP_kusursuz_siralama": oracle,
                "kayip_toplam": 1 - m, "kayip_lokalizasyon": 1 - oracle, "kayip_siralama": oracle - m,
                "iou_ort": float(np.nanmean(iu)), "iou_medyan": float(np.nanmedian(iu)),
                "iou_p05": float(np.nanpercentile(iu, 5)), "iou_p01": float(np.nanpercentile(iu, 1)),
                "iou_min": float(np.nanmin(iu)),
                "n_iou_lt05": int(np.nansum(iu < 0.5)), "n_iou_lt075": int(np.nansum(iu < 0.75)),
                "n_iou_lt085": int(np.nansum(iu < 0.85)), "n_iou_lt09": int(np.nansum(iu < 0.9)),
                "spearman_skor_iou": rho,
                "skor_p01": float(np.nanpercentile(sc, 1)), "skor_min": float(np.nanmin(sc)),
                "AP_coco": dict(zip([f"{t:.2f}" for t in THR], [ap_t_coco(sc, iu, n, t) for t in THR])),
            })
SONUC["dilim"] = dilim_tab

# IoU histogram CSV (pgfplots): tam rejim, seed ortalaması, dilim başına
kutu = np.round(np.arange(0.70, 1.0001, 0.01), 2)
with open(OUT / "k35_iou_hist.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); dl = list(DILIM_LISTE["tam"])
    w.writerow(["iou_alt"] + dl)
    H = {}
    for d in dl:
        hs = [np.histogram(np.clip(y["dilim"][d]["iou"], 0.70, 0.9999), bins=np.append(kutu[:-1], 1.0))[0]
              / len(y["dilim"][d]["iou"]) for y in R["tam"].values()]
        H[d] = np.mean(hs, 0)
    for i, k in enumerate(kutu[:-1]):
        w.writerow([f"{k:.2f}"] + [f"{H[d][i]:.5f}" for d in dl])
# AP@t eğrisi CSV
with open(OUT / "k35_ap_esik.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); dl = list(DILIM_LISTE["tam"])
    w.writerow(["esik"] + dl)
    for t in THR:
        w.writerow([f"{t:.2f}"] + [f"{np.mean([x['AP'][f'{t:.2f}'] for x in dilim_tab if x['rejim']=='tam' and x['dilim']==d]):.5f}" for d in dl])


# ---------------------------------------------------------------- 2) havuz: görüntü x seed tablosu
def havuz(rj):
    """Benzersiz görüntüler (tüm dilimlerin birleşimi). Aynı görüntü birden çok dilimde ise ilk görüleni al."""
    runs = list(R[rj].values())
    ids, src = [], {}
    for d in DILIM_LISTE[rj]:
        for i, s in enumerate(runs[0]["dilim"][d]["ids"]):
            if s not in src:
                src[s] = (d, i); ids.append(s)
    iou = np.array([[y["dilim"][src[s][0]]["iou"][src[s][1]] for s in ids] for y in runs])  # (seed, n)
    sc = np.array([[y["dilim"][src[s][0]]["score"][src[s][1]] for s in ids] for y in runs])
    box = np.array([[y["dilim"][src[s][0]]["box"][src[s][1]] for s in ids] for y in runs])
    dil = np.array([src[s][0] for s in ids])
    return ids, iou, sc, box, dil


ATTR_BINS = {  # sabit kesimler (havuz dağılımından okunabilir yuvarlak değerler; rapor tablolarında n verilir)
    "egim_max": [0, 3, 6, 10, 15, 20, 25, 90],
    "rot_deg": [0, 2, 5, 10, 15, 20, 90],
    "kesme_deg": [0, 2, 5, 10, 15, 20, 90],
    "dolum": [0, 0.80, 0.85, 0.90, 0.95, 0.98, 1.01],
    "parlaklik": [0, 40, 60, 80, 120, 160, 190, 256],
    "bulaniklik": [0, 10, 14, 20, 40, 80, 150, 1000],
    "genislik_px": [0, 160, 200, 250, 300, 800],
    "yukseklik_px": [0, 60, 75, 90, 110, 140, 600],
    "en_boy": [0, 2.0, 2.5, 3.0, 3.5, 4.0, 20],
    "cx": [0, 0.3, 0.4, 0.5, 0.6, 0.7, 1.0],
    "cy": [0, 0.35, 0.45, 0.55, 0.65, 1.0],
}


def kenar_hatalari(box, gt):
    """İşaretli kenar hataları (GT genişlik/yükseklik ile normalize). + = tahmin dışarı taşar."""
    w = gt[:, 2] - gt[:, 0]; h = gt[:, 3] - gt[:, 1]
    return {
        "sol": (gt[:, 0] - box[..., 0]) / w, "ust": (gt[:, 1] - box[..., 1]) / h,
        "sag": (box[..., 2] - gt[:, 2]) / w, "alt": (box[..., 3] - gt[:, 3]) / h,
        "log_w": np.log((box[..., 2] - box[..., 0]) / w), "log_h": np.log((box[..., 3] - box[..., 1]) / h),
        "dx": ((box[..., 0] + box[..., 2]) / 2 - (gt[:, 0] + gt[:, 2]) / 2) / w,
        "dy": ((box[..., 1] + box[..., 3]) / 2 - (gt[:, 1] + gt[:, 3]) / 2) / h,
    }


def loss_k(iou):  # görüntünün kaçırdığı eşik sayısı (0..10) — kusursuz sıralamada mAP kaybı katkısı
    return np.sum(iou[..., None] < THR, axis=-1)


tabaka = {}
geo = {}
for rj in R:
    if not R[rj]:
        continue
    ids, iou, sc, box, dil = havuz(rj)
    S = len(iou)
    gt = np.array([ATR[s]["env"] for s in ids])
    k = loss_k(iou)  # (seed, n)
    toplam_k = k.sum(1)  # seed başına
    gl_ort = iou.mean(1)  # seed başına global ort IoU
    gl_med = float(np.median(iou.mean(0)))
    E = kenar_hatalari(box, gt)
    TB = []
    gruplar = {**{a: np.array([ATR[s][a] for s in ids]) for a in ATTR_BINS},
               "il0": np.array([ATR[s]["il0"] for s in ids]), "dilim": dil}
    for a, x in gruplar.items():
        if a in ATTR_BINS:
            e = ATTR_BINS[a]; lab = np.digitize(x, e[1:-1])
            adlar = [f"[{e[i]}, {e[i+1]})" for i in range(len(e) - 1)]
        elif a == "il0":
            lab = (x != 0).astype(int); adlar = ["il=0 (皖)", "il≠0"]
        else:
            u = list(DILIM_LISTE[rj]); lab = np.array([u.index(v) for v in x]); adlar = u
        for b, ad in enumerate(adlar):
            m = lab == b
            n = int(m.sum())
            if n == 0:
                continue
            d_seed = iou[:, m].mean(1) - gl_ort  # seed başına Δ ort IoU
            # seed-içi standart hata (görüntü örneklemesi)
            se = float(np.mean([iou[j, m].std(ddof=1) / np.sqrt(n) if n > 1 else np.nan for j in range(S)]))
            TB.append({
                "rejim": rj, "oznitelik": a, "kutu": ad, "n": n, "pay": n / len(ids),
                "iou_ort": float(iou[:, m].mean()), "iou_medyan": float(np.median(iou[:, m].mean(0))),
                "delta_iou_seed": d_seed.tolist(), "delta_iou_ort": float(d_seed.mean()), "se": se,
                "lt085_oran": float((iou[:, m] < 0.85).mean()), "lt075_oran": float((iou[:, m] < 0.75).mean()),
                "kayip_payi": float(np.mean(k[:, m].sum(1) / toplam_k)),  # hata kütlesi payı
                "zenginlesme": float(np.mean(k[:, m].sum(1) / toplam_k) / (n / len(ids))),
                "sistematik": bool(np.all(d_seed < 0) and abs(d_seed.mean()) > 3 * se and n >= 30),
                "skor_ort": float(np.nanmean(sc[:, m])),
                "geo": {g: float(np.nanmean(v[:, m])) for g, v in E.items()},
            })
    tabaka[rj] = TB
    geo[rj] = {g: float(np.nanmean(v)) for g, v in E.items()}
    # seed tutarlılığı (görüntü düzeyi)
    from scipy.stats import spearmanr
    rhos = [float(spearmanr(iou[i], iou[j]).correlation) for i in range(S) for j in range(i + 1, S)]
    zor_hep = (iou < 0.85).all(0); zor_herhangi = (iou < 0.85).any(0)
    SONUC.setdefault("seed_tutarlilik", {})[rj] = {
        "n_goruntu": len(ids), "n_seed": S, "spearman_iou_cift": rhos,
        "iou_lt085_tum_seedler": int(zor_hep.sum()), "iou_lt085_herhangi": int(zor_herhangi.sum()),
        "iou_lt075_tum_seedler": int((iou < 0.75).all(0).sum()),
        "iou_lt075_herhangi": int((iou < 0.75).any(0).sum()),
        "seed_ort_iou_sd_goruntu_medyan": float(np.median(iou.std(0, ddof=1))),
        "global_iou_ort_seed": gl_ort.tolist(), "global_iou_medyan": gl_med,
        "kenar_hatasi_ort": geo[rj],
        "kenar_hatasi_mutlak_ort": {g: float(np.nanmean(np.abs(v))) for g, v in E.items()},
    }
    # sistematik zor görüntüler (tam rejim) — en kötü 30 listesi
    if rj == "tam":
        o = np.argsort(iou.mean(0))[:30]
        SONUC["en_kotu_30_tam"] = [{"id": ids[i], "dilim": str(dil[i]), "iou_seed": iou[:, i].round(3).tolist(),
                                    "skor_seed": sc[:, i].round(3).tolist(),
                                    **{a: round(float(ATR[ids[i]][a]), 3) for a in
                                       ["egim_max", "rot_deg", "kesme_deg", "dolum", "parlaklik", "bulaniklik",
                                        "genislik_px", "en_boy"]},
                                    "kenar": {g: round(float(v[:, i].mean()), 3) for g, v in E.items()}}
                                   for i in o]
        # zor görüntülerin öznitelik zenginleşmesi
        SONUC["zor_tum_seed_lt085_ozellik"] = {
            a: {"zor_medyan": float(np.median(gruplar[a][zor_hep])) if zor_hep.any() else None,
                "hepsi_medyan": float(np.median(gruplar[a]))}
            for a in ATTR_BINS}
SONUC["tabaka"] = tabaka


# ---------------------------------------------------------------- 3) eğim → zarf geometrisi (dolum oranı) ilişkisi
def korelasyon(rj):
    from scipy.stats import spearmanr
    ids, iou, sc, box, dil = havuz(rj)
    m_iou = iou.mean(0)
    return {a: float(spearmanr(np.array([ATR[s][a] for s in ids]), m_iou).correlation)
            for a in list(ATTR_BINS) + ["egim_h", "egim_v", "alan_orani"]}


SONUC["spearman_oznitelik_iou"] = {rj: korelasyon(rj) for rj in R if R[rj]}


# ---------------------------------------------------------------- 4) tavan payı: tabaka "tipik" olsaydı dilim mAP50-95 kaç artardı
def esle(iou_b, iou_rest):
    """Tabaka içi IoU'ları kendi yüzdelik sırasıyla geri kalanın dağılımına eşle (quantile mapping)."""
    q = (np.argsort(np.argsort(iou_b)) + 0.5) / len(iou_b)
    return np.quantile(iou_rest, q)


TAVAN_TABAKA = {  # (ad, öznitelik, alt, üst) — tek boyutlu, öznitelik tanımlı (hata tanımlı değil)
    "egim_max>=15": ("egim_max", 15, 999), "kesme>=10": ("kesme_deg", 10, 999),
    "rot>=10": ("rot_deg", 10, 999), "dolum<0.90": ("dolum", 0, 0.90),
    "bulaniklik<=14": ("bulaniklik", 0, 14), "bulaniklik<=10": ("bulaniklik", 0, 10),
    "parlaklik<60": ("parlaklik", 0, 60), "parlaklik>=160": ("parlaklik", 160, 999),
    "parlaklik>=190": ("parlaklik", 190, 999),
    "yukseklik<75px": ("yukseklik_px", 0, 75), "genislik<200px": ("genislik_px", 0, 200),
    "en_boy>=3": ("en_boy", 3, 99), "egim_max<3": ("egim_max", 0, 3),
}
tavan = []
for rj in R:
    for r, y in R[rj].items():
        for d, D in y["dilim"].items():
            sc, iu = D["score"], D["iou"]
            base = map_(sc, iu)
            for ad, (a, lo, hi) in TAVAN_TABAKA.items():
                x = np.array([ATR[s][a] for s in D["ids"]])
                m = (x >= lo) & (x < hi) if a not in ("bulaniklik",) else (x >= lo) & (x <= hi)
                if a == "dolum":
                    m = x < hi
                n = int(m.sum())
                if n < 20 or n > len(x) - 20:
                    continue
                iu2 = iu.copy(); iu2[m] = esle(iu[m], iu[~m])
                tavan.append({"rejim": rj, "kosum": r, "dilim": d, "tabaka": ad, "n": n,
                              "mAP": base, "mAP_tipik": map_(sc, iu2), "delta": map_(sc, iu2) - base})
            # tüm dilim kusursuz-lokalizasyon tavanı (yalnız bilgi)
            tavan.append({"rejim": rj, "kosum": r, "dilim": d, "tabaka": "HEPSI_iou>=0.95", "n": len(iu),
                          "mAP": base, "mAP_tipik": map_(sc, np.maximum(iu, 0.951)),
                          "delta": map_(sc, np.maximum(iu, 0.951)) - base})
SONUC["tavan"] = tavan

# ---------------------------------------------------------------- 5) "daha zor dev sinyali" adayları (yalnız val türevi)
HARD = {  # öznitelik tanımlı; hata tanımlı değil (seçim yanlılığı yok)
    "H_zor": lambda a: a["bulaniklik"] <= 14 or a["egim_max"] >= 15 or a["parlaklik"] < 60
    or a["parlaklik"] >= 190 or a["alt"] == "ccpd_weather" or a["genislik_px"] < 90,
}


def bootstrap_se(sc, iu, f, B=200):
    n = len(sc); v = []
    for _ in range(B):
        i = RNG.integers(0, n, n); v.append(f(sc[i], iu[i]))
    return float(np.std(v, ddof=1))


def sinyaller(y, rj):
    ids, sc_all, iu_all, dl = [], [], [], []
    seen = set()
    for d, D in y["dilim"].items():
        for i, s in enumerate(D["ids"]):
            if s in seen:
                continue
            seen.add(s); ids.append(s); sc_all.append(D["score"][i]); iu_all.append(D["iou"][i]); dl.append(d)
    sc_all, iu_all, dl = np.array(sc_all), np.array(iu_all), np.array(dl)
    hz = np.array([HARD["H_zor"](ATR[s]) for s in ids])
    v = y["dilim"]["val"]
    sl = [d for d in y["dilim"] if d != "val"]
    out = {
        "val_mAP50_95": map_(v["score"], v["iou"]),
        "dilim4_ort_mAP50_95": float(np.mean([map_(y["dilim"][d]["score"], y["dilim"][d]["iou"]) for d in sl])),
        "havuz_mAP50_95": map_(sc_all, iu_all),
        "havuz_mAP75": ap_t(sc_all, iu_all, len(sc_all), 0.75),
        "havuz_mAP85": ap_t(sc_all, iu_all, len(sc_all), 0.85),
        "havuz_mAP90": ap_t(sc_all, iu_all, len(sc_all), 0.90),
        "havuz_mAP_80_95": map_(sc_all, iu_all, np.array([0.80, 0.85, 0.90, 0.95])),
        "H_zor_mAP50_95": map_(sc_all[hz], iu_all[hz]),
        "H_zor_mAP_80_95": map_(sc_all[hz], iu_all[hz], np.array([0.80, 0.85, 0.90, 0.95])),
        "weather_dev_mAP50_95": map_(y["dilim"]["weather_dev"]["score"], y["dilim"]["weather_dev"]["iou"]),
        "val_blur_mAP50_95": map_(y["dilim"]["val_blur"]["score"], y["dilim"]["val_blur"]["iou"]),
        "n_havuz": int(len(ids)), "n_H_zor": int(hz.sum()),
    }
    out["bootstrap_se"] = {
        "val_mAP50_95": bootstrap_se(v["score"], v["iou"], map_),
        "havuz_mAP50_95": bootstrap_se(sc_all, iu_all, map_),
        "havuz_mAP_80_95": bootstrap_se(sc_all, iu_all, lambda a, b: map_(a, b, np.array([0.8, .85, .9, .95]))),
        "H_zor_mAP50_95": bootstrap_se(sc_all[hz], iu_all[hz], map_),
        "H_zor_mAP_80_95": bootstrap_se(sc_all[hz], iu_all[hz], lambda a, b: map_(a, b, np.array([0.8, .85, .9, .95]))),
    }
    return out


SG = {}
for rj in R:
    SG[rj] = {r: sinyaller(y, rj) for r, y in R[rj].items()}
    ks = [k for k in next(iter(SG[rj].values())) if k not in ("bootstrap_se",)]
    ozet = {}
    for k in ks:
        vals = np.array([SG[rj][r][k] for r in SG[rj]], dtype=float)
        ozet[k] = {"seedler": vals.tolist(), "ort": float(vals.mean()),
                   "sd": float(vals.std(ddof=1)) if len(vals) > 1 else None,
                   "tavan_payi": float(1 - vals.mean()) if not k.startswith("n_") else None}
    ozet["bootstrap_se_ort"] = {k: float(np.mean([SG[rj][r]["bootstrap_se"][k] for r in SG[rj]]))
                                for k in next(iter(SG[rj].values()))["bootstrap_se"]}
    SG[rj]["_ozet"] = ozet
SONUC["dev_sinyal_adaylari"] = SG


# ---------------------------------------------------------------- 6) karışıklık ayrıştırma: base-yalnız tabakalar, bulanıklık × boyut
def tabaka_basit(rj, maske_fn, ozn, kenarlar):
    ids, iou, sc, box, dil = havuz(rj)
    keep = np.array([maske_fn(ATR[s]) for s in ids])
    ids = [s for s, k in zip(ids, keep) if k]; iou = iou[:, keep]; box = box[:, keep]
    gt = np.array([ATR[s]["env"] for s in ids]); E = kenar_hatalari(box, gt)
    x = np.array([ATR[s][ozn] for s in ids]); lab = np.digitize(x, kenarlar[1:-1]); g = iou.mean(1)
    out = []
    for b in range(len(kenarlar) - 1):
        m = lab == b; n = int(m.sum())
        if n == 0:
            continue
        d = iou[:, m].mean(1) - g
        out.append({"kutu": f"[{kenarlar[b]}, {kenarlar[b+1]})", "n": n, "iou_ort": float(iou[:, m].mean()),
                    "delta_seed": d.tolist(), "lt09_oran": float((iou[:, m] < 0.9).mean()),
                    "log_h": float(np.nanmean(E["log_h"][:, m])), "log_w": float(np.nanmean(E["log_w"][:, m]))})
    return out


SONUC["base_yalniz"] = {}
for rj in R:
    if R[rj]:
        SONUC["base_yalniz"][rj] = {a: tabaka_basit(rj, lambda t: t["alt"] == "ccpd_base", a, ATTR_BINS[a])
                                    for a in ["egim_max", "rot_deg", "kesme_deg", "dolum", "en_boy", "yukseklik_px",
                                              "bulaniklik", "parlaklik"]}


def capraz(rj, a1, e1, a2, e2):
    ids, iou, sc, box, dil = havuz(rj)
    x1 = np.digitize([ATR[s][a1] for s in ids], e1[1:-1]); x2 = np.digitize([ATR[s][a2] for s in ids], e2[1:-1])
    g = iou.mean(); tab = []
    for i in range(len(e1) - 1):
        for j in range(len(e2) - 1):
            m = (x1 == i) & (x2 == j); n = int(m.sum())
            if n:
                tab.append({a1: f"[{e1[i]}, {e1[i+1]})", a2: f"[{e2[j]}, {e2[j+1]})", "n": n,
                            "iou_ort": float(iou[:, m].mean()), "delta": float(iou[:, m].mean() - g),
                            "lt09_oran": float((iou[:, m] < 0.9).mean())})
    return tab


SONUC["capraz_bulaniklik_yukseklik"] = {rj: capraz(rj, "bulaniklik", [0, 11, 15, 40, 1000], "yukseklik_px",
                                                   [0, 75, 100, 600]) for rj in R if R[rj]}
SONUC["capraz_egim_enboy"] = {rj: capraz(rj, "egim_max", [0, 3, 10, 90], "en_boy", [0, 2.5, 3.0, 99])
                              for rj in R if R[rj]}

# piksel ölçeğinde kenar hataları (tam rejim, havuz) + 1-px tolerans
if R["tam"]:
    ids, iou, sc, box, dil = havuz("tam")
    gt = np.array([ATR[s]["env"] for s in ids])
    px = {"ust": gt[:, 1] - box[..., 1], "alt": box[..., 3] - gt[:, 3],
          "sol": gt[:, 0] - box[..., 0], "sag": box[..., 2] - gt[:, 2]}
    i1 = np.array([ATR[s]["iou_1px"] for s in ids]); hh = np.array([ATR[s]["yukseklik_px"] for s in ids])
    lh = np.log((box[..., 3] - box[..., 1]) / (gt[:, 3] - gt[:, 1]))
    lw = np.log((box[..., 2] - box[..., 0]) / (gt[:, 2] - gt[:, 0]))
    SONUC["piksel"] = {
        "kenar_mutlak_px_ort": {k: float(np.nanmean(np.abs(v))) for k, v in px.items()},
        "kenar_mutlak_px_medyan": {k: float(np.nanmedian(np.abs(v))) for k, v in px.items()},
        "kenar_isaretli_px_ort": {k: float(np.nanmean(v)) for k, v in px.items()},
        "gt_yukseklik_px_medyan": float(np.median(hh)),
        "iou_1px_medyan": float(np.median(i1)), "iou_1px_lt095_oran": float((i1 < 0.95).mean()),
        "iou_lt095_goruntu_orani_seed": [float((iou[j] < 0.95).mean()) for j in range(len(iou))],
        "iou_090_095_bandi_orani_seed": [float(((iou[j] >= 0.9) & (iou[j] < 0.95)).mean()) for j in range(len(iou))],
        "iou_lt090_orani_seed": [float((iou[j] < 0.9).mean()) for j in range(len(iou))],
        "kotu_lt09": {"n_goruntu_seed": int((iou < 0.9).sum()),
                      "kutu_GTden_uzun_oran": float(np.mean(lh[iou < 0.9] > 0)),
                      "kutu_GTden_genis_oran": float(np.mean(lw[iou < 0.9] > 0)),
                      "log_h_ort": float(np.mean(lh[iou < 0.9])), "log_w_ort": float(np.mean(lw[iou < 0.9]))},
        "bant_090_095": {"kutu_GTden_uzun_oran": float(np.mean(lh[(iou >= 0.9) & (iou < 0.95)] > 0)),
                         "kutu_GTden_genis_oran": float(np.mean(lw[(iou >= 0.9) & (iou < 0.95)] > 0)),
                         "abs_log_h_ort": float(np.mean(np.abs(lh[(iou >= 0.9) & (iou < 0.95)]))),
                         "abs_log_w_ort": float(np.mean(np.abs(lw[(iou >= 0.9) & (iou < 0.95)])))},
    }

# ---------------------------------------------------------------- 7) sinyal duyarlılığı: tabaka "tipik" olsaydı her aday sinyal kaç seed-SD oynardı
SINYAL_KISA = ["val_mAP50_95", "dilim4_ort_mAP50_95", "havuz_mAP50_95", "havuz_mAP90", "havuz_mAP_80_95",
               "H_zor_mAP50_95", "H_zor_mAP_80_95", "weather_dev_mAP50_95", "val_blur_mAP50_95"]
KARSI = {"bulaniklik<=14": lambda a: a["bulaniklik"] <= 14, "yukseklik<75px": lambda a: a["yukseklik_px"] < 75,
         "weather": lambda a: a["alt"] == "ccpd_weather", "en_boy>=3": lambda a: a["en_boy"] >= 3}
_bse = bootstrap_se


def sinyal_kisa(y):
    global bootstrap_se
    bootstrap_se = lambda *a, **k: float("nan")  # noqa: E731
    try:
        return sinyaller(y, None)
    finally:
        bootstrap_se = _bse


duyarlilik = {}
for rj in R:
    if not R[rj]:
        continue
    sd = {k: SG[rj]["_ozet"][k]["sd"] for k in SINYAL_KISA}
    for kad, f in KARSI.items():
        dl = {k: [] for k in SINYAL_KISA}
        for r, y in R[rj].items():
            ids_all, iu_all = [], []
            seen = set()
            for d, D in y["dilim"].items():
                for i, s in enumerate(D["ids"]):
                    if s not in seen:
                        seen.add(s); ids_all.append(s); iu_all.append(D["iou"][i])
            iu_all = np.array(iu_all); m = np.array([f(ATR[s]) for s in ids_all])
            yeni = dict(zip([s for s, k in zip(ids_all, m) if k], esle(iu_all[m], iu_all[~m])))
            y2 = {"dilim": {d: {**D, "iou": np.array([yeni.get(s, D["iou"][i]) for i, s in enumerate(D["ids"])])}
                            for d, D in y["dilim"].items()}}
            a0 = SG[rj][r]; a1 = sinyal_kisa(y2)
            for k in SINYAL_KISA:
                dl[k].append(a1[k] - a0[k])
        duyarlilik.setdefault(rj, {})[kad] = {
            "n_tabaka_havuz": int(m.sum()),
            **{k: {"delta_ort": float(np.mean(v)),
                   "delta_bolu_seed_sd": float(np.mean(v) / sd[k]) if sd[k] else None} for k, v in dl.items()}}
SONUC["sinyal_duyarlilik"] = duyarlilik

def js(o):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


(OUT / "k35_hata_analizi.json").write_text(json.dumps(SONUC, ensure_ascii=False, indent=1, default=js),
                                          encoding="utf-8")
# Tabaka CSV
with open(OUT / "k35_tabaka.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["rejim", "oznitelik", "kutu", "n", "iou_ort", "delta_iou_ort", "se", "lt085_oran", "kayip_payi",
                "zenginlesme", "sistematik", "log_w", "log_h", "dx", "dy"])
    for rj, TB in tabaka.items():
        for t in TB:
            w.writerow([rj, t["oznitelik"], t["kutu"], t["n"], f"{t['iou_ort']:.4f}", f"{t['delta_iou_ort']:+.4f}",
                        f"{t['se']:.4f}", f"{t['lt085_oran']:.4f}", f"{t['kayip_payi']:.4f}",
                        f"{t['zenginlesme']:.2f}", int(t["sistematik"]), f"{t['geo']['log_w']:+.4f}",
                        f"{t['geo']['log_h']:+.4f}", f"{t['geo']['dx']:+.4f}", f"{t['geo']['dy']:+.4f}"])
print("yazıldı:", OUT / "k35_hata_analizi.json")

# ---------------------------------------------------------------- 8) ek: eşik başına kayıp payı, bulanık+hava bileşik sinyal, seçim iyimserliği
pay = {}
for x in SONUC["dilim"]:
    if x["rejim"] != "tam":
        continue
    kay = {t: (0.995 - v) / 10 for t, v in x["AP"].items()}
    top = sum(max(v, 0) for v in kay.values())
    pay.setdefault(x["dilim"], []).append({t: (max(v, 0) / top if top > 0 else 0) for t, v in kay.items()})
SONUC["esik_kayip_payi_tam"] = {d: {t: float(np.mean([p[t] for p in v])) for t in v[0]} for d, v in pay.items()}
for rj in R:
    if not R[rj]:
        continue
    bw = [(SG[rj][r]["val_blur_mAP50_95"] + SG[rj][r]["weather_dev_mAP50_95"]) / 2 for r in R[rj]]
    sdbw = float(np.std(bw, ddof=1)) if len(bw) > 1 else None
    SG[rj]["_ozet"]["bulanik_hava_ort"] = {"seedler": bw, "ort": float(np.mean(bw)), "sd": sdbw,
                                          "tavan_payi": float(0.995 - np.mean(bw))}
    for kad, v in SONUC["sinyal_duyarlilik"][rj].items():
        dd = (v["val_blur_mAP50_95"]["delta_ort"] + v["weather_dev_mAP50_95"]["delta_ort"]) / 2
        v["bulanik_hava_ort"] = {"delta_ort": dd, "delta_bolu_seed_sd": dd / sdbw if sdbw else None}
sim = RNG.standard_normal((200000, 24))
SONUC["secim_iyimserligi"] = {"E_max_24_normal": float(sim.max(1).mean()),
                              "E_max_12_normal": float(sim[:, :12].max(1).mean()),
                              "E_max_5_normal": float(sim[:, :5].max(1).mean())}
(OUT / "k35_hata_analizi.json").write_text(json.dumps(SONUC, ensure_ascii=False, indent=1, default=js),
                                          encoding="utf-8")
print("ek bölüm yazıldı")
