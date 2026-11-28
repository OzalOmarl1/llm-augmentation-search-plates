# -*- coding: utf-8 -*-
"""Hbox (dosya-adı bbox alanı) teşhisinin yorum kontrolü — 2026-11-01.

Soru: zarf etiketiyle eğitilmiş modelin bbox alanına karşı 0.98 -> 0.63 düşüşü
(a) modelin hatası mı, (b) iki etiket tanımının birbirine uyum tavanı mı,
(c) bbox alanı köşelerden öğrenilebilir sistematik bir kural mı (ör. sabit pay)?

Hesaplar (proxy_val_s0, n=2000; GPU yok):
 T1 ideal-sıralama tavanı: mean_t frac(IoU(zarf, bbox) >= t)  (zarfı birebir üreten kusursuz model)
 T2 zarf-kâhini: zarf kutusu, modelin güven skoru ile -> bbox GT'ye karşı mAP50-95
 T3 doğrusal düzeltme: bbox = A*[x1 y1 x2 y2 w h 1] (proxy_train_s0 üzerinde en küçük kareler),
    val'de zarfa uygulanır -> bbox GT'ye karşı mAP50-95 (köşelerden öğrenilebilir kural tavanı)
 T4 modelin tahminleri aynı düzeltmeyle -> bbox GT'ye karşı mAP50-95
 T5 sapma istatistikleri (bbox - zarf, px): ortalama/SS her kenar için
Kullanım: python -I tani_hbox_tavan.py <WS> <run_dir> [...]
"""
import gzip, json, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tani_k3_ihlal_ortak import parse, iou, ap101, map5095  # noqa: E402

ws = Path(sys.argv[1]); runs = [Path(r) for r in sys.argv[2:]]
stem = lambda p: Path(p.strip()).stem
L = ws / "data" / "yolo" / "lists"
tr = [stem(l) for l in open(L / "proxy_train_s0.txt", encoding="utf-8") if l.strip()]
va = [stem(l) for l in open(L / "proxy_val_s0.txt", encoding="utf-8") if l.strip()]
MT = [parse(s) for s in tr]; MV = {s: parse(s) for s in va}
ids = set(va)
gt_bb = {s: MV[s]["bbox"] for s in va}
THR = np.linspace(0.5, 0.95, 10)


def ozellik(b):
    x1, y1, x2, y2 = b
    return [x1, y1, x2, y2, x2 - x1, y2 - y1, 1.0]


X = np.array([ozellik(m["env"]) for m in MT]); Y = np.array([m["bbox"] for m in MT])
A, *_ = np.linalg.lstsq(X, Y, rcond=None)
duzelt = lambda b: list(np.array(ozellik(b)) @ A)

iou_env = np.array([iou(MV[s]["env"], MV[s]["bbox"]) for s in va])
iou_duz = np.array([iou(duzelt(MV[s]["env"]), MV[s]["bbox"]) for s in va])
fark = np.array([np.array(MV[s]["bbox"]) - np.array(MV[s]["env"]) for s in va])
R = {"n_val": len(va), "n_train_fit": len(tr),
     "T1_ideal_siralama_tavani_zarf": float(np.mean([(iou_env >= t).mean() for t in THR])),
     "T3_ideal_siralama_tavani_duzeltilmis_zarf": float(np.mean([(iou_duz >= t).mean() for t in THR])),
     "iou_zarf_bbox": {"ort": float(iou_env.mean()), "medyan": float(np.median(iou_env))},
     "iou_duzeltilmis_zarf_bbox": {"ort": float(iou_duz.mean()), "medyan": float(np.median(iou_duz))},
     "T5_sapma_px_bbox_eksi_zarf": {k: {"ort": float(fark[:, i].mean()), "ss": float(fark[:, i].std()),
                                        "ort_mutlak": float(np.abs(fark[:, i]).mean())}
                                    for i, k in enumerate(["x1", "y1", "x2", "y2"])},
     "kosumlar": {}}
for r in runs:
    d = json.load(gzip.open(r / "preds_val.json.gz", "rt", encoding="utf-8"))["tahminler"]
    en_iyi = {}
    for p in d:
        if p["image_id"] in ids and p["score"] > en_iyi.get(p["image_id"], {"score": -1})["score"]:
            en_iyi[p["image_id"]] = p
    kahin = [{"image_id": s, "score": en_iyi[s]["score"] if s in en_iyi else 0.0,
              "bbox_xywh": [MV[s]["env"][0], MV[s]["env"][1], MV[s]["env"][2] - MV[s]["env"][0],
                            MV[s]["env"][3] - MV[s]["env"][1]]} for s in va]
    duz = []
    for p in d:
        x, y, w, h = p["bbox_xywh"]; b = duzelt([x, y, x + w, y + h])
        duz.append({"image_id": p["image_id"], "score": p["score"], "bbox_xywh": [b[0], b[1], b[2] - b[0], b[3] - b[1]]})
    R["kosumlar"][r.name] = {
        "model_vs_bbox_mAP50_95": map5095(d, gt_bb, ids),
        "T2_zarf_kahini_vs_bbox_mAP50_95": map5095(kahin, gt_bb, ids),
        "T4_model_duzeltilmis_vs_bbox_mAP50_95": map5095(duz, gt_bb, ids),
    }
print(json.dumps(R, ensure_ascii=False, indent=2))
