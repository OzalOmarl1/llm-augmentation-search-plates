# -*- coding: utf-8 -*-
"""K3 aşama-2 beklenti ihlali teşhisi (val mAP50-95 0.981 > 0.95).
H1 plaka-kimliği sızıntısı (proxy_train ∩ proxy_val aynı plaka dizisi)
H2 metrik hesabı (ultralytics değerini bağımsız 101-nokta AP ile yeniden üret)
H3 etiket tanımı (köşe zarfı vs dosya-adı bbox alanı)
Kullanım: python -I tani_ihlal.py <WS> <run_dir1> [<run_dir2> ...]
"""
import gzip, json, sys
from pathlib import Path
import numpy as np

ws = Path(sys.argv[1]); runs = [Path(r) for r in sys.argv[2:]]
stem = lambda p: Path(p.strip()).stem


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


L = ws / "data" / "yolo" / "lists"
tr = [stem(l) for l in open(L / "proxy_train_s0.txt", encoding="utf-8") if l.strip()]
va = [stem(l) for l in open(L / "proxy_val_s0.txt", encoding="utf-8") if l.strip()]
full = [stem(l) for l in open(L / "train.txt", encoding="utf-8") if l.strip()]
M = {s: parse(s) for s in va}
tr_plaka = {parse(s)["plaka"] for s in tr}
full_plaka = {parse(s)["plaka"] for s in full}
ortak = {s for s in va if M[s]["plaka"] in tr_plaka}
ortak_full = {s for s in va if M[s]["plaka"] in full_plaka}
ious = np.array([iou(M[s]["bbox"], M[s]["env"]) for s in va])
R = {"n_val": len(va),
     "H1_val_plaka_proxy_train_de": len(ortak), "H1_val_plaka_tam_train_de": len(ortak_full),
     "H3_iou_bbox_vs_env": {"ort": float(ious.mean()), "medyan": float(np.median(ious)),
                            "p05": float(np.percentile(ious, 5)), "lt0.75": int((ious < 0.75).sum()),
                            "lt0.5": int((ious < 0.5).sum())},
     "kosumlar": {}}
gt_env = {s: M[s]["env"] for s in va}; gt_bb = {s: M[s]["bbox"] for s in va}
ids = set(va); temiz = ids - ortak
for r in runs:
    d = json.load(gzip.open(r / "preds_val.json.gz", "rt", encoding="utf-8"))["tahminler"]
    mt = json.loads((r / "metrics.json").read_text(encoding="utf-8"))
    R["kosumlar"][r.name] = {
        "ultralytics_val_mAP50_95": mt["val_mAP50_95"],
        "H2_bagimsiz_env_mAP50_95": map5095(d, gt_env, ids),
        "H2_bagimsiz_env_mAP50": ap101(d, gt_env, ids, 0.5),
        "H3_bbox_alani_GT_mAP50_95": map5095(d, gt_bb, ids),
        "H3_bbox_alani_GT_mAP50": ap101(d, gt_bb, ids, 0.5),
        "H1_plaka_temiz_alt_kume_n": len(temiz),
        "H1_plaka_temiz_env_mAP50_95": map5095(d, gt_env, temiz) if temiz else None,
    }
print(json.dumps(R, ensure_ascii=False, indent=2))
