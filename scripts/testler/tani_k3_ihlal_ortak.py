# -*- coding: utf-8 -*-
"""tani_k3_ihlal.py içindeki ayrıştırma ve AP fonksiyonlarının birebir kopyası (yan etkisiz içe aktarma için)."""
import numpy as np

def parse(s):
    # alan-egim-bbox-koseler-plaka-parlaklik-bulaniklik
    p = s.split("__", 1)[1].split("-")
    (x1, y1), (x2, y2) = [tuple(map(float, q.split("&"))) for q in p[2].split("_")]
    pts = np.array([[float(v) for v in q.split("&")] for q in p[3].split("_")])
    env = [pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max()]
    return {"bbox": [x1, y1, x2, y2], "env": env, "plaka": p[4]}


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy; u = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - i
    return i / u if u > 0 else 0.0


def ap101(preds, gt, ids, thr):
    # tek sınıf, görüntü başına 1 GT; COCO 101-nokta
    P = sorted([p for p in preds if p["image_id"] in ids], key=lambda p: -p["score"])
    used = set(); tp = []
    for p in P:
        x, y, w, h = p["bbox_xywh"]; b = [x, y, x+w, y+h]
        ok = p["image_id"] not in used and iou(b, gt[p["image_id"]]) >= thr
        if ok: used.add(p["image_id"])
        tp.append(1 if ok else 0)
    tp = np.array(tp); ctp = np.cumsum(tp); cfp = np.cumsum(1 - tp)
    rec = ctp / len(ids); prec = ctp / np.maximum(ctp + cfp, 1)
    for i in range(len(prec) - 2, -1, -1): prec[i] = max(prec[i], prec[i+1])
    rs = np.linspace(0, 1, 101); out = []
    for r in rs:
        k = np.searchsorted(rec, r, side="left"); out.append(prec[k] if k < len(prec) else 0)
    return float(np.mean(out))


def map5095(preds, gt, ids):
    return float(np.mean([ap101(preds, gt, ids, t) for t in np.linspace(0.5, 0.95, 10)]))
