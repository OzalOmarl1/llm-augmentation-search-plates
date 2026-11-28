# -*- coding: utf-8 -*-
"""Hbox (dosya-adı bbox alanı) plakanın ne kadarını kesiyor? (2026-11-01)
Plaka = 4 köşe dörtgeni. Ölçüler: kapsama = alan(dörtgen ∩ kutu)/alan(dörtgen);
fazlalık = alan(kutu − dörtgen)/alan(kutu). Hem Hbox hem köşe zarfı için. Resmî train listesi."""
import json, sys
from pathlib import Path
import numpy as np

def alan(P):
    if len(P) < 3: return 0.0
    x, y = np.array(P).T
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))

def kirp(P, x1, y1, x2, y2):
    def kes(P, ic, kesis):
        Q = []
        for i in range(len(P)):
            a, b = P[i - 1], P[i]
            if ic(b):
                if not ic(a): Q.append(kesis(a, b))
                Q.append(b)
            elif ic(a): Q.append(kesis(a, b))
        return Q
    def lx(a, b, X): t = (X - a[0]) / (b[0] - a[0]); return (X, a[1] + t * (b[1] - a[1]))
    def ly(a, b, Y): t = (Y - a[1]) / (b[1] - a[1]); return (a[0] + t * (b[0] - a[0]), Y)
    for ic, ks in [(lambda p: p[0] >= x1, lambda a, b: lx(a, b, x1)), (lambda p: p[0] <= x2, lambda a, b: lx(a, b, x2)),
                   (lambda p: p[1] >= y1, lambda a, b: ly(a, b, y1)), (lambda p: p[1] <= y2, lambda a, b: ly(a, b, y2))]:
        P = kes(P, ic, ks)
        if not P: return []
    return P

ws = Path(sys.argv[1]); S = ws / "data" / "raw" / "CCPD2019" / "splits"
K = []; ornek = []
for l in open(S / "train.txt", encoding="utf-8"):
    l = l.strip(); p = Path(l).stem.split("-")
    if len(p) != 7: continue
    (x1, y1), (x2, y2) = [tuple(map(float, q.split("&"))) for q in p[2].split("_")]
    Q = [tuple(map(float, q.split("&"))) for q in p[3].split("_")]
    aq = alan(Q); ex = [min(q[0] for q in Q), min(q[1] for q in Q), max(q[0] for q in Q), max(q[1] for q in Q)]
    kap_h = alan(kirp(Q, x1, y1, x2, y2)) / aq
    fazla_h = 1 - alan(kirp(Q, x1, y1, x2, y2)) / ((x2 - x1) * (y2 - y1))
    fazla_z = 1 - aq / ((ex[2] - ex[0]) * (ex[3] - ex[1]))
    K.append([kap_h, fazla_h, fazla_z]); ornek.append((l, kap_h))
K = np.array(K)
pc = lambda v: {f"p{q}": float(np.percentile(v, q)) for q in (1, 5, 10, 25, 50, 75)}
out = {"n": len(K),
       "hbox_plaka_kapsama": {**pc(K[:, 0]), "ort": float(K[:, 0].mean()),
                              "lt0.95_oran": float((K[:, 0] < 0.95).mean()), "lt0.90_oran": float((K[:, 0] < 0.90).mean()),
                              "lt0.80_oran": float((K[:, 0] < 0.80).mean())},
       "zarf_plaka_kapsama": 1.0,
       "hbox_arka_plan_payi": pc(K[:, 1]), "zarf_arka_plan_payi": pc(K[:, 2])}
srt = sorted(ornek, key=lambda t: t[1])
out["gorsel_ornekler"] = {"en_kotu": [srt[0][0], srt[50][0]], "p10": [srt[len(srt)//10][0]], "medyan": [srt[len(srt)//2][0]]}
print(json.dumps(out, ensure_ascii=False, indent=2))
