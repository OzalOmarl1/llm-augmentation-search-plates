# -*- coding: utf-8 -*-
"""
ornekler_uzay2.py — arama_uzayi/2'nin üç yeni işleminin GÖZ DENETİMİ örnekleri (makale için DEĞİL). Yalnız CPU.

  env/.venv/Scripts/python.exe -I varyantlar/_ortak/ornekler_uzay2.py

Girdi: val türevi listelerden (val_blur_s0, weather_dev_s0, proxy_val_s0) her birinin ilk 2 görüntüsü = 6 görüntü
(test listelerine dokunulmaz; liste adı/satırı rakip_kos.test_nedeni ile denetlenir). Görüntü ultralytics gibi
640'a letterbox'lanır (114 dolgu), GT kutusu YOLO etiketinden çizilir (yeşil).
Çıktı (varyantlar/_ortak/ornekler_uzay2/):
  alt_ornek_buyut.png  sütunlar: özgün | oran 0.75 | 0.5 | 0.25 (başlıkta örneklenen s); altta plaka yakın planı
  sis.png              sütunlar: özgün | yogunluk_max 0.2 | 0.5 | 0.75 (başlıkta örneklenen y, A)
  dikey_olcek.png      sütunlar: özgün | s = 1/1.5 | 1/1.25 | 1.25 | 1.5 — kutu DikeyOlcek'in DÖNÜŞTÜRDÜĞÜ kutudur;
                       plaka kenarına oturuyorsa bbox dönüşümü doğrudur
  zincir_p1.png        uzay/2'nin bütün işlemleri p=1 (varsayılan yoğunluklar) EkBozulum zinciriyle, 3 tohum
  ornekler.json        kaynak görüntüler, parametreler, örneklenen değerler
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

BURASI = Path(__file__).resolve().parent
WS = BURASI.parents[1]
for _k in (str(BURASI), str(WS / "scripts")):
    if _k not in sys.path:
        sys.path.insert(0, _k)

import arama_uzayi as AU  # noqa: E402
import ek_aug_bozulum as EB  # noqa: E402

CIKTI = BURASI / "ornekler_uzay2"
LISTELER = ("val_blur_s0", "weather_dev_s0", "proxy_val_s0")
N_LISTE = 2
IMGSZ = 640
KUCUK = 320  # küçük resim kenarı
YAKIN_Y = 140  # plaka yakın planı yüksekliği (en-boy korunur)


def oku(yol: str) -> np.ndarray:
    a = np.fromfile(yol, dtype=np.uint8)  # Türkçe karakterli yol güvenli
    img = cv2.imdecode(a, cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError(f"okunamadı: {yol}")
    return img


def yaz(yol: Path, img: np.ndarray):
    ok, buf = cv2.imencode(".png", img)
    assert ok
    yol.write_bytes(buf.tobytes())


def letterbox(img, kutular_norm):
    h0, w0 = img.shape[:2]
    r = IMGSZ / max(h0, w0)
    nh, nw = round(h0 * r), round(w0 * r)
    out = np.full((IMGSZ, IMGSZ, 3), 114, np.uint8)
    top, left = (IMGSZ - nh) // 2, (IMGSZ - nw) // 2
    out[top:top + nh, left:left + nw] = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
    kut = []
    for cx, cy, bw, bh in kutular_norm:
        kut.append([(cx - bw / 2) * nw + left, (cy - bh / 2) * nh + top, (cx + bw / 2) * nw + left,
                    (cy + bh / 2) * nh + top])
    return out, np.array(kut, np.float32)


def ornekleri_yukle():
    import rakip_kos

    out = []
    for ad in LISTELER:
        liste = WS / "data" / "yolo" / "lists" / f"{ad}.txt"
        assert rakip_kos.test_nedeni(ad, liste) is None, f"test kilidi: {ad}"
        satirlar = [s.strip() for s in liste.read_text(encoding="utf-8").splitlines() if s.strip()][:N_LISTE]
        for s in satirlar:
            p = Path(s)
            et = p.parent.parent / "labels" / (p.stem + ".txt")
            kut = [[float(x) for x in ln.split()[1:5]] for ln in et.read_text(encoding="utf-8").splitlines()
                   if ln.strip()]
            img, bb = letterbox(oku(s), kut)
            out.append({"liste": ad, "dosya": p.name, "img": img, "bb": bb})
    return out


def ciz(img, bb, baslik):
    o = img.copy()
    for x1, y1, x2, y2 in bb:
        cv2.rectangle(o, (int(round(x1)), int(round(y1))), (int(round(x2)) - 1, int(round(y2)) - 1), (0, 255, 0), 1)
    k = cv2.resize(o, (KUCUK, KUCUK), interpolation=cv2.INTER_AREA)
    cv2.rectangle(k, (0, 0), (KUCUK, 22), (0, 0, 0), -1)
    cv2.putText(k, baslik, (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    # plaka yakın planı (ilk kutu, ±%35 pay), en yakın komşu ile büyütülmüş → piksel yapısı görünür
    if len(bb):
        x1, y1, x2, y2 = bb[0]
        pw, ph = (x2 - x1) * 0.35, (y2 - y1) * 0.6
        xa, ya = max(0, int(x1 - pw)), max(0, int(y1 - ph))
        xb, yb = min(IMGSZ, int(np.ceil(x2 + pw))), min(IMGSZ, int(np.ceil(y2 + ph)))
        kirp = o[ya:yb, xa:xb]
        if kirp.size:  # en-boy KORUNUR (dikey ölçek yakın planda da görünsün); tuvale ortalanır/kırpılır
            f = KUCUK / kirp.shape[1]
            kirp = cv2.resize(kirp, (KUCUK, max(1, round(kirp.shape[0] * f))), interpolation=cv2.INTER_NEAREST)
            tuval = np.zeros((YAKIN_Y, KUCUK, 3), np.uint8)
            hk = kirp.shape[0]
            if hk >= YAKIN_Y:
                a = (hk - YAKIN_Y) // 2
                tuval[:] = kirp[a:a + YAKIN_Y]
            else:
                a = (YAKIN_Y - hk) // 2
                tuval[a:a + hk] = kirp
            kirp = tuval
        else:
            kirp = np.zeros((YAKIN_Y, KUCUK, 3), np.uint8)
    else:
        kirp = np.zeros((YAKIN_Y, KUCUK, 3), np.uint8)
    return np.vstack([k, kirp])


def izgara(satirlar):
    return np.vstack([np.hstack([np.hstack([h, np.full((h.shape[0], 4, 3), 255, np.uint8)]) for h in s])
                      for s in satirlar])


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    CIKTI.mkdir(exist_ok=True)
    ornek = ornekleri_yukle()
    kayit = {"surum": AU.SURUM_2, "kaynak": [{"liste": o["liste"], "dosya": o["dosya"]} for o in ornek],
             "alt_ornek_buyut": [], "sis": [], "dikey_olcek": [], "zincir_p1": []}

    # 1) alt-örnekle-büyüt
    satirlar = []
    for i, o in enumerate(ornek):
        hucre = [ciz(o["img"], o["bb"], f"ozgun ({o['liste']})")]
        for oran in (0.75, 0.5, 0.25):
            t = EB.AltOrnekBuyut(oran)
            t.set_random_state(np.random.default_rng(100 + i))
            r = t(image=o["img"])["image"]
            hucre.append(ciz(r, o["bb"], f"oran={oran:g}  s={t.son_olcek:.3f}"))
            kayit["alt_ornek_buyut"].append({"i": i, "oran": oran, "s": t.son_olcek})
        satirlar.append(hucre)
    yaz(CIKTI / "alt_ornek_buyut.png", izgara(satirlar))

    # 2) sis
    satirlar = []
    for i, o in enumerate(ornek):
        hucre = [ciz(o["img"], o["bb"], f"ozgun ({o['liste']})")]
        for ym in (0.2, 0.5, 0.75):
            t = EB.SisKoschmieder(ym)
            t.set_random_state(np.random.default_rng(200 + i))
            r = t(image=o["img"])["image"]
            y, A = t.son
            hucre.append(ciz(r, o["bb"], f"ymax={ym:g}  y={y:.2f} A={A:.0f}"))
            kayit["sis"].append({"i": i, "yogunluk_max": ym, "y": y, "A": A})
        satirlar.append(hucre)
    yaz(CIKTI / "sis.png", izgara(satirlar))

    # 3) dikey ölçek — kutu DikeyOlcek'in kendisinin dönüştürdüğü kutu
    from ultralytics.utils.instance import Instances

    satirlar = []
    for i, o in enumerate(ornek):
        hucre = [ciz(o["img"], o["bb"], f"ozgun ({o['liste']})")]
        for s in (1 / 1.5, 1 / 1.25, 1.25, 1.5):
            lab = {"img": o["img"].copy(), "cls": np.zeros((len(o["bb"]), 1), np.float32),
                   "instances": Instances(o["bb"].copy(), segments=np.zeros((0, 1000, 2), np.float32),
                                          bbox_format="xyxy", normalized=False)}
            r = EB.DikeyOlcek(1.5).olcekle(lab, s)
            hucre.append(ciz(r["img"], r["instances"].bboxes, f"s={s:.3f}  kutu={len(r['instances'])}"))
            kayit["dikey_olcek"].append({"i": i, "s": s, "kutu_once": o["bb"].round(2).tolist(),
                                         "kutu_sonra": r["instances"].bboxes.round(2).tolist()})
        satirlar.append(hucre)
    yaz(CIKTI / "dikey_olcek.png", izgara(satirlar))

    # 4) bütün uzay/2 zinciri p=1 (varsayılan yoğunluklar), EkBozulum ile
    import torch

    ek = AU.bol(AU.varsayilan_politika(AU.SURUM_2))[1]
    for g in ek:
        ek[g]["p"] = 1.0
    satirlar = []
    for i, o in enumerate(ornek[::2]):
        hucre = [ciz(o["img"], o["bb"], f"ozgun ({o['liste']})")]
        for tohum in (0, 1, 2):
            torch.manual_seed(1000 * i + tohum)
            d = EB.EkBozulum(ek)
            lab = {"img": o["img"].copy(), "cls": np.zeros((len(o["bb"]), 1), np.float32),
                   "instances": Instances(o["bb"].copy(), segments=np.zeros((0, 1000, 2), np.float32),
                                          bbox_format="xyxy", normalized=False)}
            r = d(lab)
            sy = [t for g, _, t in d._ops if g == "dikey_olcek"][0].son_olcek
            hucre.append(ciz(r["img"], r["instances"].bboxes, f"zincir p=1 tohum={tohum} sy={sy:.2f}"))
            kayit["zincir_p1"].append({"i": i, "tohum": tohum, "dikey_s": sy, "sayac": d.sayac})
        satirlar.append(hucre)
    yaz(CIKTI / "zincir_p1.png", izgara(satirlar))

    (CIKTI / "ornekler.json").write_text(json.dumps(kayit, ensure_ascii=False, indent=1), encoding="utf-8")
    for f in sorted(CIKTI.iterdir()):
        print(f"{f.name}  {f.stat().st_size} B")


if __name__ == "__main__":
    main()
