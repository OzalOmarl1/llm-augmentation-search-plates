# -*- coding: utf-8 -*-
"""c4_mekanizma.py — S4 ön-kayıtlı BETİMSEL mekanizma ayrıştırması (Ek F §8.2 son madde → K4-protokol §8.3).
(şef/fork, 2026-10-19). YALNIZ CPU, salt-okur: mühürlü kayıtlı tahminler okunur, model YÜKLENMEZ, GPU kullanılmaz.

Tanımlar K3.5 betiğinden (scripts/testler/k35_hata_analizi.py) BİREBİR kopyalandı (o betik modül düzeyinde val
analizini koşturduğu için import edilemez): GT = 4 köşenin eksen-hizalı zarfı (dosya adından), görüntü başına BİRİNCİL
(en yüksek skorlu) tahmin, AP = ultralytics 8.4.174 compute_ap (101 nokta), kusursuz-sıralama mAP = skor yerine IoU ile
sıralanmış mAP, ortalama IoU, IoU p05, log_h = log(tahmin yüksekliği / GT yüksekliği), küçük plaka = zarf yüksekliği
< 75 px, yassı = en_boy ≥ 3.

Kümeler: CCPD2019 test (+ FN alt kümesi), CCPD2020 test (1 plaka/görüntü; K3.5 tanımı doğrudan geçerli) ve CRPD
(HARİCİ, 1920 + 640; görüntü başına 1–7 plaka → K3.5'in "tek tahmin/görüntü" varsayımı geçmez: GT başına skor ≥ 0.25
tahminler arasında açgözlü IoU eşleşmesi; yalnız IoU ort/p05/log_h/küçük-plaka IoU raporlanır, kusursuz-sıralama mAP
hesaplanmaz). weather_dev: S4 koşumlarında dilim tahmini kaydedilmemiş (ul/dilim_* boş) → GPU gerekir → KOŞULMADI.

Modeller: sonuclar/c4-dondurma.json final_modeller (A3' j06, π0 = m04, B0 × s4–s13). Tahmin yolu: sonuclar/test/c4/<run>/
ya da (K5'ten alınan B0/m04 s4–s5) sonuclar/test/<run>/. Öz-denetim: bizim mAP50-95 ↔ mühürlü c4_test_sonuclari.json.
Çıktı: sonuclar/c4-mekanizma.json. Kullanım: env/.venv/Scripts/python.exe -I -X utf8 scripts/c4_mekanizma.py
"""
import gzip
import json
from pathlib import Path

import numpy as np
from scipy import stats

WS = Path(__file__).resolve().parents[1]
S = WS / "sonuclar"
L = WS / "data" / "yolo" / "lists"
THR = np.round(np.linspace(0.5, 0.95, 10), 2)
KOLLAR = {"A3_llm_c4_j06": "j06", "m04": "pi0", "B0": "B0"}
FARKLAR = [("j06", "pi0"), ("j06", "B0"), ("pi0", "B0")]
CRPD_SKOR = 0.25


# ---------------------------------------------------------------- K3.5'ten birebir
def ayristir(stem):
    if stem.startswith("test__"):  # CCPD2020 id önekli
        stem = stem[len("test__"):]
    alt, ad = stem.split("__", 1)
    p = ad.split("-")
    pts = np.array([[float(c) for c in q.split("&")] for q in p[3].split("_")])
    x1, y1 = pts.min(0); x2, y2 = pts.max(0)
    return {"alt": alt, "env": [x1, y1, x2, y2], "h": y2 - y1, "en_boy": (x2 - x1) / max(y2 - y1, 1)}


def iou_mat(b, g):
    ix = np.clip(np.minimum(b[:, 2], g[:, 2]) - np.maximum(b[:, 0], g[:, 0]), 0, None)
    iy = np.clip(np.minimum(b[:, 3], g[:, 3]) - np.maximum(b[:, 1], g[:, 1]), 0, None)
    i = ix * iy
    u = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1]) + (g[:, 2] - g[:, 0]) * (g[:, 3] - g[:, 1]) - i
    return np.where(u > 0, i / np.maximum(u, 1e-9), 0.0)


def _pr(score, iou, n_gt, t):
    ok = ~np.isnan(score)
    s, u = score[ok], iou[ok]
    o = np.argsort(-s, kind="stable")
    tp = (u[o] >= t).astype(float)
    ctp = np.cumsum(tp); cfp = np.cumsum(1 - tp)
    return ctp / n_gt, ctp / np.maximum(ctp + cfp, 1)


def ap_t(score, iou, n_gt, t):
    rec, prec = _pr(score, iou, n_gt, t)
    mrec = np.concatenate(([0.0], rec, [rec[-1] if len(rec) else 1.0], [1.0]))
    mpre = np.concatenate(([1.0], prec, [0.0], [0.0]))
    mpre = np.flip(np.maximum.accumulate(np.flip(mpre)))
    x = np.linspace(0, 1, 101)
    return float(np.trapezoid(np.interp(x, mrec, mpre), x))


def map_(score, iou):
    return float(np.mean([ap_t(score, iou, len(score), t) for t in THR]))


# ---------------------------------------------------------------- CCPD (1 plaka/görüntü)
def liste(ad):
    return [Path(x.strip().replace("\\", "/")).stem for x in open(L / f"{ad}.txt", encoding="utf-8") if x.strip()]


def ccpd_metrikler(pp, ids, A, alt_suzgec=None):
    by = {}
    for p in json.loads(gzip.open(pp, "rt", encoding="utf-8").read()):
        q = by.get(p["image_id"])
        if q is None or p["score"] > q["score"]:
            by[p["image_id"]] = p
    out = {}
    for ad, secim in [("hepsi", None)] + ([(alt_suzgec, alt_suzgec)] if alt_suzgec else []):
        I = ids if secim is None else [s for s in ids if A[s]["alt"] == secim]
        sc = np.full(len(I), np.nan); box = np.full((len(I), 4), np.nan)
        for i, s in enumerate(I):
            p = by.get(s)
            if p:
                x, y, w, h = p["bbox"]; box[i] = [x, y, x + w, y + h]; sc[i] = p["score"]
        gt = np.array([A[s]["env"] for s in I])
        iou = np.where(np.isnan(sc), 0.0, iou_mat(np.nan_to_num(box), gt))
        gh = gt[:, 3] - gt[:, 1]
        ok = ~np.isnan(sc) & (iou >= 0.5)
        logh = np.log((box[:, 3] - box[:, 1]) / gh)
        yassi = np.array([A[s]["en_boy"] >= 3 for s in I])
        kucuk = gh < 75
        m = map_(sc, iou)
        oracle = map_(np.where(np.isnan(sc), np.nan, iou), iou)
        out[ad] = {"n": len(I), "eksik": int(np.isnan(sc).sum()), "mAP50_95": m, "mAP_kusursuz_siralama": oracle,
                   "siralama_kaybi": oracle - m, "iou_ort": float(iou.mean()), "iou_p05": float(np.percentile(iou, 5)),
                   "log_h": float(np.mean(logh[ok])), "log_h_yassi": float(np.mean(logh[ok & yassi])) if (ok & yassi).any() else None,
                   "n_yassi": int(yassi.sum()), "iou_kucuk": float(iou[kucuk].mean()) if kucuk.any() else None,
                   "n_kucuk": int(kucuk.sum())}
    return out


# ---------------------------------------------------------------- CRPD (çok plaka/görüntü)
def crpd_metrikler(pp, gt):
    by = {}
    for p in json.loads(gzip.open(pp, "rt", encoding="utf-8").read()):
        if p["score"] >= CRPD_SKOR:
            x, y, w, h = p["bbox"]
            by.setdefault(p["image_id"], []).append((p["score"], [x, y, x + w, y + h]))
    hs = np.array([b[3] - b[1] for v in gt.values() for b in v])
    t1 = np.sort(hs)[len(hs) // 3]
    ious, loghs, kucuk = [], [], []
    for im, gts in gt.items():
        G = np.array(gts, float)
        pr = sorted(by.get(im, []), key=lambda t: -t[0])
        best = np.zeros(len(G)); bh = np.full(len(G), np.nan); kul = np.zeros(len(G), bool)
        for _, b in pr:
            u = iou_mat(np.array([b] * len(G), float), G)
            u[kul] = -1
            j = int(np.argmax(u))
            if u[j] >= 0.5:
                kul[j] = True; best[j] = u[j]; bh[j] = b[3] - b[1]
        gh = G[:, 3] - G[:, 1]
        ious += best.tolist(); kucuk += (gh < t1).tolist()
        loghs += np.log(bh[kul] / gh[kul]).tolist()
    ious, kucuk = np.array(ious), np.array(kucuk)
    return {"hepsi": {"n_plaka": len(ious), "skor_esigi": CRPD_SKOR, "iou_ort": float(ious.mean()),
                      "iou_p05": float(np.percentile(ious, 5)), "log_h": float(np.mean(loghs)),
                      "iou_kucuk": float(ious[kucuk].mean()), "kucuk_esigi_px": float(t1), "n_kucuk": int(kucuk.sum()),
                      "not": "IoU = GT başına eşleşen tahminin IoU'su (eşleşmeyen GT = 0)"}}


def ozet(per, metrikler):
    out = {}
    for kume, K in per.items():
        out[kume] = {}
        for alt in next(iter(next(iter(K.values())).values())).keys():
            o = {}
            for met in metrikler:
                vals = {k: {s: K[k][s][alt].get(met) for s in K[k]} for k in K}
                if any(v is None for d in vals.values() for v in d.values()):
                    continue
                o[met] = {"ort": {k: float(np.mean(list(d.values()))) for k, d in vals.items()},
                          "sd": {k: float(np.std(list(d.values()), ddof=1)) for k, d in vals.items()}}
                for a, b in FARKLAR:
                    sd = sorted(set(vals[a]) & set(vals[b]))
                    dd = np.array([vals[a][s] - vals[b][s] for s in sd])
                    p = float(stats.ttest_rel([vals[a][s] for s in sd], [vals[b][s] for s in sd]).pvalue)
                    o[met][f"{a}-{b}"] = {"ort": float(dd.mean()), "sd": float(dd.std(ddof=1)), "p": p,
                                          "pozitif": int((dd > 0).sum()), "n": len(dd)}
            out[kume][alt] = o
    return out


def main():
    D = json.loads((S / "c4-dondurma.json").read_text(encoding="utf-8"))["final_modeller"]
    T = json.loads((S / "test" / "c4" / "c4_test_sonuclari.json").read_text(encoding="utf-8"))["modeller"]
    ids19, ids20 = liste("test"), liste("ccpd2020_test")
    A = {s: ayristir(s) for s in ids19 + ids20}
    gt_crpd = json.loads(gzip.open(S / "harici" / "gt_crpd_test.json.gz", "rt", encoding="utf-8").read())
    per = {"ccpd2019_test": {}, "ccpd2020_test": {}, "crpd_1920": {}, "crpd_640": {}}
    oz_denetim = []
    for run, m in sorted(D.items()):
        kol, s = KOLLAR[m["anahtar"]], int(m["seed"])
        td = S / "test" / "c4" / run if (S / "test" / "c4" / run / "preds_ccpd2019_test.json.gz").exists() else S / "test" / run
        for kume, ids, alt in (("ccpd2019_test", ids19, "ccpd_fn"), ("ccpd2020_test", ids20, None)):
            r = ccpd_metrikler(td / f"preds_{kume}.json.gz", ids, A, alt)
            per[kume].setdefault(kol, {})[s] = r
            muhur = T[run]["kumeler"][kume]["mAP50_95"]
            oz_denetim.append({"run": run, "kume": kume, "bizim": r["hepsi"]["mAP50_95"], "muhurlu": muhur,
                               "fark": r["hepsi"]["mAP50_95"] - muhur})
        for imgsz in (1920, 640):
            per[f"crpd_{imgsz}"].setdefault(kol, {})[s] = crpd_metrikler(
                S / "harici" / run / f"preds_crpd_test_{imgsz}.json.gz", gt_crpd)
        print("tamam", run, flush=True)
    met = ["mAP50_95", "mAP_kusursuz_siralama", "siralama_kaybi", "iou_ort", "iou_p05", "log_h", "log_h_yassi",
           "iou_kucuk"]
    fark = np.array([x["fark"] for x in oz_denetim])
    out = {"not": "BETİMSEL (Ek F §8.2; düzeltilmemiş p, kanıt değil). Tanımlar K3.5 (scripts/testler/k35_hata_analizi.py).",
           "hesaplanamayan": {"log_h(weather_dev)": "S4 koşumlarında weather_dev tahmini kaydedilmemiş; GPU ile yeniden "
                                                    "değerlendirme gerekir → koşulmadı",
                              "crpd_kusursuz_siralama_mAP": "çok plakalı görüntü; K3.5 tek-tahmin tanımı geçmez → hesaplanmadı"},
           "oz_denetim": {"mutlak_fark_maks": float(np.abs(fark).max()), "mutlak_fark_ort": float(np.abs(fark).mean()),
                          "satirlar": oz_denetim},
           "ozet": ozet(per, met), "seed_degerleri": per}
    (S / "c4-mekanizma.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("öz-denetim |bizim − mühürlü| maks", round(float(np.abs(fark).max()), 5), "ort", round(float(np.abs(fark).mean()), 5))


if __name__ == "__main__":
    main()
