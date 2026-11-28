# -*- coding: utf-8 -*-
"""bbox alanı ile 4-köşe zarfının geometrik ilişkisi (CCPD-Base train/val resmî listeleri) — 2026-11-01."""
import json, sys
from pathlib import Path
import numpy as np
ws = Path(sys.argv[1]); S = ws / "data" / "raw" / "CCPD2019" / "splits"
out = {}
for ad in ["train", "val"]:
    F = []
    for l in open(S / f"{ad}.txt", encoding="utf-8"):
        l = l.strip()
        if not l: continue
        p = Path(l).stem.split("-")
        if len(p) != 7: continue
        (x1, y1), (x2, y2) = [tuple(map(float, q.split("&"))) for q in p[2].split("_")]
        pts = np.array([[float(v) for v in q.split("&")] for q in p[3].split("_")])
        e = [pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max()]
        ic = all(x1 <= x <= x2 and y1 <= y <= y2 for x, y in pts)
        F.append([x1 - e[0], y1 - e[1], x2 - e[2], y2 - e[3], (x2 - x1) - (e[2] - e[0]), (y2 - y1) - (e[3] - e[1]),
                  ((x2 - x1) * (y2 - y1)) / ((e[2] - e[0]) * (e[3] - e[1])), ic, e[3] - e[1]])
    F = np.array(F, dtype=float)
    out[ad] = {"n": len(F),
               "genislik_farki_px_medyan": float(np.median(F[:, 4])), "yukseklik_farki_px_medyan": float(np.median(F[:, 5])),
               "alan_orani_medyan": float(np.median(F[:, 6])), "bbox_kucuk_oran": float((F[:, 6] < 1).mean()),
               "dort_kose_bbox_icinde_oran": float(F[:, 7].mean()),
               "kenar_ort_mutlak_px": [float(np.abs(F[:, i]).mean()) for i in range(4)],
               "kenar_ort_px": [float(F[:, i].mean()) for i in range(4)],
               "zarf_yukseklik_medyan_px": float(np.median(F[:, 8]))}
print(json.dumps(out, ensure_ascii=False, indent=2))
