# -*- coding: utf-8 -*-
"""
_v1_parmak_izi.py — arama_uzayi/1 davranışının deterministik PARMAK İZİ (bit-bit regresyon referansı).

Yalnız uzay/1'in herkese açık API'sini kullanır (sürüm argümanı VERMEZ): EkBozulum çıktısı (görüntü baytları +
bbox + cls + sayaç), B1 rastgele politika dizisi, politika dosyası içeriği, bol/tamamla/fark/özet çıktıları.
Bu dosya uzay/2 eklenmeden ÖNCE (yedek: *.uzay2_oncesi.bak) koşuldu; çıkan özetler test_uzay2.py içinde
sabit olarak durur. Uzay/2 kodu bu özetleri DEĞİŞTİRMEMELİDİR.

  env/.venv/Scripts/python.exe -I varyantlar/_ortak/_v1_parmak_izi.py   → JSON (özetler)
"""
from __future__ import annotations

import hashlib
import json
import random
import sys
from pathlib import Path

import numpy as np
import torch

BURASI = Path(__file__).resolve().parent
WS = BURASI.parents[1]
for _k in (str(BURASI), str(WS / "scripts")):
    if _k not in sys.path:
        sys.path.insert(0, _k)

import arama_uzayi as AU  # noqa: E402
import ek_aug_bozulum as EB  # noqa: E402
from test_ortak import sentetik_labels  # noqa: E402

V1_GRUPLAR = ("dusuk_isik_gama", "motion_blur", "gauss_blur", "gurultu", "jpeg")


def _sha(*parcalar) -> str:
    h = hashlib.sha256()
    for p in parcalar:
        h.update(p if isinstance(p, bytes) else str(p).encode("utf-8"))
    return h.hexdigest()


def _kapali():
    return AU.bol(AU.varsayilan_politika())[1]


def _konfigler():
    k = {}
    for g in V1_GRUPLAR:  # tek bozulum p=1 (uzay dışı; yalnız sınama)
        e = _kapali()
        e[g]["p"] = 1.0
        k[f"tek_{g}"] = e
    e = _kapali()
    for g in V1_GRUPLAR:
        e[g]["p"] = 1.0
    k["hepsi_p1"] = e
    k["karisik_gecerli"] = AU.ek_aug_dogrula({
        "dusuk_isik_gama": {"p": 0.5, "gama_max": 2.6}, "motion_blur": {"p": 0.4, "k_max": 17},
        "gauss_blur": {"p": 0.3, "sigma_max": 2.2}, "gurultu": {"p": 0.45, "std_max": 0.12},
        "jpeg": {"p": 0.35, "kalite_alt": 25}})
    return k


def parmak_izi() -> dict:
    out = {}
    for ad, ek in _konfigler().items():
        parca = []
        for ts in (0, 7):
            for ls in (0, 1):
                lab, _ = sentetik_labels(ls, 160, 224)
                torch.manual_seed(ts)
                d = EB.EkBozulum(ek)
                r = d(lab)
                parca += [r["img"].tobytes(), r["instances"].bboxes.tobytes(), r["cls"].tobytes(),
                          json.dumps(d.sayac, sort_keys=True)]
        out[f"ekbozulum:{ad}"] = _sha(*parca)
    # aynı nesneyle ardışık 12 görüntü (özel RNG akışının sürekliliği)
    torch.manual_seed(3)
    d = EB.EkBozulum(_konfigler()["karisik_gecerli"])
    parca = []
    for i in range(12):
        r = d(sentetik_labels(i, 128, 128)[0])
        parca.append(r["img"].tobytes())
    out["ekbozulum:akis12"] = _sha(*parca, json.dumps(d.sayac, sort_keys=True))
    out["ekbozulum:repr"] = _sha(repr(d))
    # B1 politika dizisi + dosya içeriği
    r = random.Random(0)
    pols = [AU.rastgele_politika(r) for _ in range(9)]
    out["b1:politikalar_seed0_n9"] = _sha(json.dumps(pols, sort_keys=False))
    out["b1:politika_dosyalari"] = _sha(*[json.dumps(AU.politika_dosyasi(p, aciklama=f"k={k}"), ensure_ascii=False)
                                          for k, p in enumerate(pols)])
    out["b1:ozetler"] = _sha(*[AU.politika_ozeti(p) for p in pols])
    out["uzay:bol_varsayilan"] = _sha(json.dumps(AU.bol(AU.varsayilan_politika()), sort_keys=False))
    out["uzay:tablo"] = _sha(json.dumps(AU.uzay_tablosu(), ensure_ascii=False))
    v = AU.varsayilan_politika()
    k3 = AU.tamamla({"motion_blur_p": 0.3, "motion_blur_k_max": 21, "shear": 5.0})
    out["uzay:fark_ozet"] = _sha(json.dumps([AU.fark(v, k3), AU.fark(v, k3, etkin=True), AU.politika_ozeti(k3),
                                             AU.ek_aug_dogrula({"jpeg": {"p": 0.2}})], ensure_ascii=False))
    out["uzay:surum"] = AU.SURUM
    out["eb:zincir_sirasi"] = list(EB.ZINCIR_SIRASI)
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(json.dumps(parmak_izi(), ensure_ascii=False, indent=1))
