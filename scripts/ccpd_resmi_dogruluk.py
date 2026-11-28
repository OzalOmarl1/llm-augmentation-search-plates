# -*- coding: utf-8 -*-
"""ccpd_resmi_dogruluk.py — hakem-raporu-2 Ö11: CCPD'nin resmî ölçütü (görüntü başına en yüksek skorlu tek kutu,
IoU > 0.7 → doğru; tahmin yoksa yanlış) ile finalistlerin CCPD2019 test doğruluğu (şef, 2026-10-19). BETİMSEL.
YALNIZ CPU, salt-okur: mühürlü kayıtlı tahminler (sonuclar/test/<run>/ ve sonuclar/test/c4/<run>/) okunur.
Tanımlar ve GT (4 köşe zarfı) c4_mekanizma.py'den import edilir.
Çıktı: sonuclar/ccpd-resmi-dogruluk.json. Kullanım: env/.venv/Scripts/python.exe -I -X utf8 scripts/ccpd_resmi_dogruluk.py"""
import gzip
import json
import re
import statistics as st
from pathlib import Path

import numpy as np
from scipy import stats

import c4_mekanizma as M

S = M.S


def dogruluk(pp, ids, A):
    by = {}
    for p in json.loads(gzip.open(pp, "rt", encoding="utf-8").read()):
        q = by.get(p["image_id"])
        if q is None or p["score"] > q["score"]:
            by[p["image_id"]] = p
    box = np.zeros((len(ids), 4)); var = np.zeros(len(ids), bool)
    for i, s in enumerate(ids):
        p = by.get(s)
        if p:
            x, y, w, h = p["bbox"]; box[i] = [x, y, x + w, y + h]; var[i] = True
    gt = np.array([A[s]["env"] for s in ids])
    iou = np.where(var, M.iou_mat(box, gt), 0.0)
    return float((iou > 0.7).mean())


def tohum(run):
    return int(re.search(r"_s(\d+)$", run).group(1))


def pred_yolu(run):
    c = S / "test" / "c4" / run / "preds_ccpd2019_test.json.gz"
    return c if c.exists() else S / "test" / run / "preds_ccpd2019_test.json.gz"


def main():
    ids = M.liste("test")
    A = {s: M.ayristir(s) for s in ids}
    gruplar = {
        "S1": {"B0": r"baseline_proxy_s[1-5]$", "B2 m04": r"B2_tune_m04_s[1-5]$"},
        "S3": {"B0": r"baseline_d2kb_s[1-5]$", "A3 j06": r"A3_llm_j06_d2kb_s[1-5]$", "B2 m04": r"B2_tune_d2kb_m04_s[1-5]$"},
    }
    kayit = {"S1": json.loads((S / "k4-dondurma-proxy.json").read_text(encoding="utf-8"))["modeller"],
             "S3": json.loads((S / "k4-d2kb-dondurma.json").read_text(encoding="utf-8"))["modeller"]}
    deg = {}
    for cal, kollar in gruplar.items():
        for kol, desen in kollar.items():
            runs = [r for r in kayit[cal] if re.search(desen, r) and pred_yolu(r).exists()]
            deg.setdefault(cal, {})[kol] = {tohum(r): dogruluk(pred_yolu(r), ids, A) for r in runs}
    D4 = json.loads((S / "c4-dondurma.json").read_text(encoding="utf-8"))["final_modeller"]
    ad4 = {"B0": "B0", "m04": "B2' pi0", "A3_llm_c4_j06": "A3' j06"}
    for run, m in D4.items():
        deg.setdefault("S4", {}).setdefault(ad4[m["anahtar"]], {})[int(m["seed"])] = dogruluk(pred_yolu(run), ids, A)
    ciftler = {"S1": [("B2 m04", "B0")], "S3": [("A3 j06", "B0"), ("A3 j06", "B2 m04"), ("B2 m04", "B0")],
               "S4": [("A3' j06", "B2' pi0"), ("A3' j06", "B0"), ("B2' pi0", "B0")]}
    out = {"not": "CCPD resmî ölçütü: görüntü başına en yüksek skorlu kutu, IoU>0.7 doğru; 141,982 giriş; BETİMSEL",
           "ortalama": {}, "farklar": {}, "tohum": deg}
    for cal, K in deg.items():
        out["ortalama"][cal] = {k: st.mean(v.values()) for k, v in K.items()}
        for x, y in ciftler[cal]:
            ss = sorted(set(K[x]) & set(K[y]))
            d = [K[x][s] - K[y][s] for s in ss]
            out["farklar"][f"{cal}: {x} - {y}"] = {"n": len(d), "ort": st.mean(d), "sd": st.stdev(d),
                                                   "p": float(stats.ttest_1samp(d, 0).pvalue)}
    (S / "ccpd-resmi-dogruluk.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for cal, o in out["ortalama"].items():
        print(cal, {k: round(v, 4) for k, v in o.items()}, {k: len(v) for k, v in deg[cal].items()})
    for k, v in out["farklar"].items():
        print(f"{k:32s} n={v['n']} {v['ort']:+.4f} (SD {v['sd']:.4f}, p {v['p']:.3f})")


if __name__ == "__main__":
    main()
