# -*- coding: utf-8 -*-
"""K4 testleri için SENTETİK koşum kayıtları ve geçici run klasörleri (GPU/veri gerekmez). Gerçek runs/'a yazmaz."""
from __future__ import annotations

import json
import sys
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WS / "scripts"))
import k4_ortak as O  # noqa: E402

_SAYAC = [0]


def metrik(blur=0.95826, weather=0.96800, val=0.98100, tilt=0.98200, db=0.97500, map50=0.995, **ek) -> dict:
    m = {"val_mAP50_95": val, "val_blur_mAP50_95": blur, "weather_dev_mAP50_95": weather, "val_tilt_mAP50_95": tilt,
         "val_db_mAP50_95": db, "mAP50": map50, "mAP50_95": val, "toplam_sn": 2600.0, "batch": 16, "imgsz": 640,
         "val_fp16": 1}
    for d in O.DILIMLER:
        m[f"{d}_mAP50"] = map50
    m.update(ek)
    return m


def s_bh_icin(hedef: float, weather=0.968) -> dict:
    """S_bh = hedef olacak metrikler (blur = 2·hedef − weather)."""
    return metrik(blur=2 * hedef - weather, weather=weather)


def kosum(varyant, seed, metrics=None, rc=0, rejim="proxy", aug_json=None, ek_aug=False, bitti=True, baslangic=None,
          run_id=None, kuyruk="k4-test") -> dict:
    _SAYAC[0] += 1
    b = baslangic or f"2026-10-09T{_SAYAC[0] // 3600:02d}:{(_SAYAC[0] // 60) % 60:02d}:{_SAYAC[0] % 60:02d}"
    komut = ["py", "rakip_kos.py", "--data", "x/full_s0.yaml" if rejim == "tam" else "x/proxy_s0.yaml",
             "--seed", str(seed)] + (["--fraction", "2000"] if rejim == "duman" else [])
    if aug_json:
        komut += ["--aug-json", str(aug_json)]
    if ek_aug:
        komut += ["--ek-aug", "ek_aug_bozulum.py"]
    return {"run_id": run_id or f"r{_SAYAC[0]:05d}_{varyant}_s{seed}", "rd": Path("."), "varyant": varyant,
            "seed": int(seed), "kuyruk": kuyruk, "asama": 2, "baslangic": b, "komut": komut, "rejim": rejim,
            "aug_json": aug_json, "ek_aug": ek_aug, "bitti": bitti, "rc": rc if bitti else None,
            "metrics": (metrics or {}) if bitti else {}}


def run_dizini_yaz(runs: Path, run_id: str, varyant: str, seed: int, metrics: dict | None, rc: int = 0, komut=None,
                   etkin=None, kuyruk="k4-test", baslangic=None, best_pt: bytes | None = None) -> Path:
    rd = Path(runs) / run_id
    rd.mkdir(parents=True, exist_ok=True)
    _SAYAC[0] += 1
    cfg = {"run_id": run_id, "varyant": varyant, "seed": str(seed), "kuyruk": kuyruk, "asama": 2,
           "baslangic": baslangic or f"2026-10-09T10:{(_SAYAC[0] // 60) % 60:02d}:{_SAYAC[0] % 60:02d}",
           "komut": komut or ["py", "rakip_kos.py", "--data", "x/proxy_s0.yaml", "--seed", str(seed)]}
    (rd / "config.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    (rd / ".done").write_text(json.dumps({"rc": rc, "metrics_var": bool(metrics), "metrics": metrics}), encoding="utf-8")
    if etkin is not None:
        (rd / "ek_aug.json").write_text(json.dumps([{"tur": "ek_aug_param", "etkin": etkin},
                                                    {"tur": "donusum", "sinif": "ek_aug_bozulum.EkBozulum"}]),
                                        encoding="utf-8")
    if best_pt is not None:
        w = rd / "ul" / "train" / "weights"
        w.mkdir(parents=True, exist_ok=True)
        (w / "best.pt").write_bytes(best_pt)
        (rd / "data_kos.yaml").write_text("train: a.txt\nval: b.txt\nnc: 1\nnames:\n  0: plate\n", encoding="utf-8")
    return rd
