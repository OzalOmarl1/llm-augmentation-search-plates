# -*- coding: utf-8 -*-
"""SENTETİK CCPD-benzeri veri (YALNIZ duman/hız ölçümü; gerçek veri DEĞİL, makalede kullanılmaz).
720x1160 JPEG (CCPD çözünürlüğü, Xu 2018 §3.2), görüntü başı 1 mavi 'plaka' dikdörtgeni, tek sınıf.
Amaç: veri gelmeden rakip_kos.py'nin imgsz=640 yolunu, seed bağlılığını ve img/s'yi ölçmek.
Kullanım: python sentetik_ccpd_uret.py --cikti data/_smoke/synth_ccpd --n-train 512 --n-val 128 --seed 0"""
import argparse
from pathlib import Path

import cv2
import numpy as np


def goruntu(rng, W=720, H=1160):
    taban = rng.integers(0, 255, (12, 8, 3), dtype=np.uint8)
    img = cv2.resize(taban, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.int16)
    img += rng.normal(0, 12, img.shape).astype(np.int16)  # sensör gürültüsü → gerçekçi JPEG boyu
    img = np.clip(img, 0, 255).astype(np.uint8)
    pw = int(rng.uniform(0.15, 0.45) * W)
    ph = int(pw * rng.uniform(0.28, 0.36))
    x0 = int(rng.uniform(0.05, 0.95) * (W - pw))
    y0 = int(rng.uniform(0.3, 0.8) * (H - ph))
    cv2.rectangle(img, (x0, y0), (x0 + pw, y0 + ph), (160, 60, 20), -1)
    for i in range(7):  # karakter benzeri beyaz bloklar
        cx = x0 + int((i + 0.5) * pw / 7)
        cv2.rectangle(img, (cx - pw // 20, y0 + ph // 5), (cx + pw // 20, y0 + 4 * ph // 5), (235, 235, 235), -1)
    if rng.random() < 0.3:
        k = int(rng.integers(3, 15)) | 1
        img = cv2.GaussianBlur(img, (k, k), 0)
    xc, yc = (x0 + pw / 2) / W, (y0 + ph / 2) / H
    return img, f"0 {xc:.6f} {yc:.6f} {pw / W:.6f} {ph / H:.6f}\n"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", required=True)
    p.add_argument("--n-train", type=int, default=512)
    p.add_argument("--n-val", type=int, default=128)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args()
    kok = Path(a.cikti).resolve()
    rng = np.random.default_rng(a.seed)
    for bol, n in (("train", a.n_train), ("val", a.n_val)):
        (kok / "images" / bol).mkdir(parents=True, exist_ok=True)
        (kok / "labels" / bol).mkdir(parents=True, exist_ok=True)
        for i in range(n):
            img, lab = goruntu(rng)
            ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 90])  # cv2.imwrite Türkçe yolda SESSİZCE başarısız
            (kok / "images" / bol / f"{bol}_{i:05d}.jpg").write_bytes(buf.tobytes())
            (kok / "labels" / bol / f"{bol}_{i:05d}.txt").write_text(lab, encoding="utf-8")
    vals = sorted((kok / "images" / "val").glob("*.jpg"))
    (kok / "dev_ilk32.txt").write_text("".join(f"./images/val/{q.name}\n" for q in vals[:32]), encoding="utf-8")
    (kok.parent / "synth_ccpd.yaml").write_text(
        "# SENTETİK — yalnız duman/hız ölçümü (leaderboard dışı)\n"
        f"path: {kok.name}\ntrain: images/train\nval: images/val\nnames:\n  0: plate\n", encoding="utf-8")
    print(f"yazıldı: {kok} train={a.n_train} val={a.n_val}")


if __name__ == "__main__":
    main()
