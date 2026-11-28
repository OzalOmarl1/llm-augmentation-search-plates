# -*- coding: utf-8 -*-
"""c4_harici_incele.py — Ek F §11.4 İNCELE denetimi (şef, 2026-10-18). 640'ta |D̄| = 0.0318 > 0.030 (betimsel ikincil).
Sonuç DEĞİŞTİRİLMEZ; yalnız mühürlü HARİCİ çıktılarını (preds_*.json.gz, gt_crpd_test.json.gz) okur, model koşturmaz.
(1) boru hattı: iki çözünürlük aynı GT ve aynı model listesi; (2) mekanizma: GT plaka yüksekliği (orijinal piksel)
üçte-birliklerinde kol başına recall@IoU0.5 ve eşleşen ortalama IoU (skor ≥ 0.25, açgözlü eşleştirme).
Çıktı: sonuclar/harici-c4-incele.json. Kullanım: env/.venv/Scripts/python.exe -I -X utf8 scripts/c4_harici_incele.py"""
import gzip
import json
import statistics as st
from pathlib import Path

WS = Path(__file__).resolve().parents[1]
H = WS / "sonuclar" / "harici"
ESIK = 0.25


def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u > 0 else 0.0


def main():
    gt = json.loads(gzip.open(H / "gt_crpd_test.json.gz", "rt", encoding="utf-8").read())
    hs = sorted(b[3] - b[1] for v in gt.values() for b in v)
    t1, t2 = hs[len(hs) // 3], hs[2 * len(hs) // 3]
    bin_ = lambda b: "kucuk" if b[3] - b[1] < t1 else ("orta" if b[3] - b[1] < t2 else "buyuk")
    D = json.loads((WS / "sonuclar" / "c4-dondurma.json").read_text(encoding="utf-8"))["final_modeller"]
    S = json.loads((H / "harici_sonuclari.json").read_text(encoding="utf-8"))
    assert set(S["modeller"]) == set(D), "HARİCİ model listesi ≠ dondurma"
    out = {"not": "Ek F §11.4 İNCELE (betimsel; sonuç değiştirilmez)", "esik_skor": ESIK,
           "yukseklik_sinirlari_px": [t1, t2], "n_plaka": len(hs), "kollar": {}}
    for imgsz in (640, 1920):
        A = {}
        for run, m in D.items():
            P = json.loads(gzip.open(H / run / f"preds_crpd_test_{imgsz}.json.gz", "rt", encoding="utf-8").read())
            byimg = {}
            for p in P:
                if p["score"] >= ESIK:
                    x, y, w, h = p["bbox"]
                    byimg.setdefault(p["image_id"], []).append((p["score"], [x, y, x + w, y + h]))
            say = {k: [0, 0, []] for k in ("kucuk", "orta", "buyuk")}
            fp = 0
            for im, gts in gt.items():
                pr = sorted(byimg.get(im, []), key=lambda t: -t[0])
                kul = [False] * len(gts)
                for _, pb in pr:
                    best, j = 0.0, -1
                    for i, g in enumerate(gts):
                        if not kul[i]:
                            v = iou(pb, g)
                            if v > best:
                                best, j = v, i
                    if j >= 0 and best >= 0.5:
                        kul[j] = True
                        say[bin_(gts[j])][2].append(best)
                    else:
                        fp += 1
                for i, g in enumerate(gts):
                    s = say[bin_(g)]; s[1] += 1; s[0] += kul[i]
            A.setdefault(m["anahtar"], []).append(
                {"fp": fp, **{k: {"recall50": v[0] / v[1], "iou_ort": st.mean(v[2]) if v[2] else None} for k, v in say.items()}})
        out["kollar"][str(imgsz)] = {
            a: {"n": len(L), "fp_ort": st.mean(x["fp"] for x in L),
                **{k: {"recall50": st.mean(x[k]["recall50"] for x in L),
                       "iou_ort": st.mean(x[k]["iou_ort"] for x in L if x[k]["iou_ort"] is not None)}
                   for k in ("kucuk", "orta", "buyuk")}} for a, L in A.items()}
    (WS / "sonuclar" / "harici-c4-incele.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"yükseklik sınırları px: {t1:.1f} / {t2:.1f} (n={len(hs)})")
    for imgsz, K in out["kollar"].items():
        for a, v in K.items():
            print(imgsz, f"{a:14s}", "FP", round(v["fp_ort"], 1),
                  " | ".join(f"{k} R {v[k]['recall50']:.3f} IoU {v[k]['iou_ort']:.3f}" for k in ("kucuk", "orta", "buyuk")))


if __name__ == "__main__":
    main()
