# -*- coding: utf-8 -*-
"""Eşdeğerlik testi: ultralytics 8.4.174 `optimizer=auto` (iterasyon > 10000 → MuSGD dalı) ile rakip_kos.py'nin
sabit `optimizer=MuSGD, lr0=0.01, warmup_bias_lr=0.0` ayarı AYNI optimizer'ı mı kuruyor ve AYNI eğitim yörüngesini mi
üretiyor? Ayrıca auto'nun kısa rejimde AdamW'ye düştüğünü gösterir (tutarsızlığın kanıtı).

Yöntem (gerçek eğitim kod yolu, rakip koduna dokunmadan, callback ile):
  sentetik 64 görüntü, batch 16 → nb=4, iterations = ceil(64/max(16,64)) * epochs. epochs=10001 → 10001 > 10000 → auto=MuSGD.
  Her kol ayrı süreçte: (a) on_pretrain_routine_end'de param_groups anlık görüntüsü (kuruluş anı),
  (b) her train batch sonunda lr/momentum izi, (c) 4. epoch başında (warmup = 3 epoch × 4 = 12 iterasyon bitti)
  model ağırlıklarının sha256'sı → koşum kesilir.
Kullanım: python scripts/testler/optimizer_esdegerlik.py  (iki kol + AdamW gösterimi; ~2–3 dk GPU)"""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
SMOKE = WS / "data" / "_smoke"
CIKTI = WS / "runs" / "_smoke" / "optimizer_esdegerlik"


class Kes(Exception):
    pass


def kol(ad: str, kw: dict):
    os.environ["YOLO_AUTOINSTALL"] = "False"
    import torch
    from ultralytics import YOLO

    os.chdir(WS / "rakip" / "weights")
    out = {"ad": ad, "kw": kw, "iz": []}
    m = YOLO(str(WS / "rakip" / "weights" / "yolov8n.pt"))

    def pg_ozet(tr):
        isim = {id(p): n for n, p in tr.model.named_parameters()}
        gr = []
        for g in tr.optimizer.param_groups:
            gr.append({k: (v if not isinstance(v, torch.Tensor) else float(v)) for k, v in g.items() if k != "params"}
                      | {"n_param": len(g["params"]),
                         "param_isim_sha": hashlib.sha256("|".join(sorted(isim.get(id(p), "?") for p in g["params"])).encode()).hexdigest()[:16]})
        return gr

    def on_pre_end(tr):
        out["optimizer"] = type(tr.optimizer).__name__
        out["args"] = {k: getattr(tr.args, k) for k in ("optimizer", "lr0", "warmup_bias_lr", "momentum",
                                                          "warmup_momentum", "weight_decay", "nbs", "epochs")}
        out["param_groups_kurulus"] = pg_ozet(tr)
        out["defaults"] = {k: (v if isinstance(v, (int, float, bool, str)) else str(v)) for k, v in tr.optimizer.defaults.items()}

    def on_batch_end(tr):
        g = tr.optimizer.param_groups
        out["iz"].append({"ep": tr.epoch, "lr": [round(x["lr"], 10) for x in g], "mom": [round(x.get("momentum", float("nan")), 10) for x in g]})

    def on_epoch_start(tr):
        if tr.epoch == 3:  # warmup (3 epoch × 4 iterasyon = 12) bitti
            h = hashlib.sha256()
            for n, p in sorted(tr.model.state_dict().items()):
                h.update(n.encode()); h.update(p.detach().float().cpu().numpy().tobytes())
            out["agirlik_sha256_warmup_sonrasi"] = h.hexdigest()
            out["param_groups_warmup_sonrasi"] = pg_ozet(tr)
            raise Kes()

    m.add_callback("on_pretrain_routine_end", on_pre_end)
    m.add_callback("on_train_batch_end", on_batch_end)
    m.add_callback("on_train_epoch_start", on_epoch_start)
    try:
        m.train(data=str(SMOKE / "optim_64.yaml"), imgsz=320, batch=16, seed=1, deterministic=True, device=0,
                workers=2, val=False, plots=False, project=str(CIKTI / "ul"), name=ad, exist_ok=True,
                close_mosaic=10, **kw)
    except Kes:
        pass
    (CIKTI / f"{ad}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--kol":
        kol(sys.argv[2], json.loads(sys.argv[3]))
        return 0
    CIKTI.mkdir(parents=True, exist_ok=True)
    imgs = sorted((SMOKE / "synth_ccpd" / "images" / "train").glob("*.jpg"))[:64]
    (SMOKE / "optim_64.txt").write_text("\n".join(str(p) for p in imgs) + "\n", encoding="utf-8")
    (SMOKE / "optim_64.yaml").write_text(
        f"path: '{SMOKE / 'synth_ccpd'}'\ntrain: '{SMOKE / 'optim_64.txt'}'\nval: images/val\nnames:\n  0: plate\n",
        encoding="utf-8")
    kollar = {"auto_uzun": {"optimizer": "auto", "epochs": 10001},
              "sabit_musgd": {"optimizer": "MuSGD", "lr0": 0.01, "warmup_bias_lr": 0.0, "epochs": 10001},
              "auto_kisa": {"optimizer": "auto", "epochs": 30}}
    for ad, kw in kollar.items():
        r = subprocess.run([sys.executable, __file__, "--kol", ad, json.dumps(kw)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        (CIKTI / f"{ad}.log").write_text(r.stdout + r.stderr, encoding="utf-8")
        if r.returncode:
            print(f"{ad}: rc={r.returncode} — log: {CIKTI / (ad + '.log')}")
            return 2
    A, B, C = (json.loads((CIKTI / f"{k}.json").read_text(encoding="utf-8")) for k in kollar)
    print(f"auto (iter>10000) optimizer: {A['optimizer']}  args→ {A['args']}")
    print(f"sabit MuSGD       optimizer: {B['optimizer']}  args→ {B['args']}")
    print(f"auto (kısa, 30 ep) optimizer: {C['optimizer']}  args→ {C['args']}")
    kontroller = {
        "optimizer sınıfı": A["optimizer"] == B["optimizer"] == "MuSGD",
        "args lr0 / warmup_bias_lr": (A["args"]["lr0"], A["args"]["warmup_bias_lr"]) == (B["args"]["lr0"], B["args"]["warmup_bias_lr"]),
        "optimizer.defaults (muon/sgd oranları)": A["defaults"] == B["defaults"],
        "param_groups sayısı/üyeleri/lr/wd/nesterov/use_muon (kuruluş)": [
            {k: v for k, v in g.items() if k != "momentum"} for g in A["param_groups_kurulus"]] == [
            {k: v for k, v in g.items() if k != "momentum"} for g in B["param_groups_kurulus"]],
        "lr/momentum izi (her batch, 12 warmup + sonrası)": A["iz"] == B["iz"],
        "param_groups (warmup sonrası, momentum dahil)": A["param_groups_warmup_sonrasi"] == B["param_groups_warmup_sonrasi"],
        "model ağırlıkları sha256 (3 epoch sonrası)": A["agirlik_sha256_warmup_sonrasi"] == B["agirlik_sha256_warmup_sonrasi"],
        "kısa rejimde auto ≠ MuSGD (tutarsızlık kanıtı)": C["optimizer"] != "MuSGD",
    }
    mom_a = sorted({g["momentum"] for g in A["param_groups_kurulus"]})
    mom_b = sorted({g["momentum"] for g in B["param_groups_kurulus"]})
    print(f"kuruluş anı momentum: auto {mom_a} vs sabit {mom_b} (ilk batch'te warmup tarafından üzerine yazılır)")
    print(f"ilk batch momentum: auto {A['iz'][0]['mom'][:2]} sabit {B['iz'][0]['mom'][:2]}; "
          f"warmup sonrası: auto {sorted({g['momentum'] for g in A['param_groups_warmup_sonrasi']})} "
          f"sabit {sorted({g['momentum'] for g in B['param_groups_warmup_sonrasi']})}")
    print(f"ağırlık sha256: auto {A['agirlik_sha256_warmup_sonrasi'][:16]} sabit {B['agirlik_sha256_warmup_sonrasi'][:16]}")
    for k, v in kontroller.items():
        print(f"{'GEÇTİ' if v else 'KALDI'}  {k}")
    (CIKTI / "ozet.json").write_text(json.dumps({"kontroller": kontroller, "mom_kurulus": [mom_a, mom_b]},
                                                ensure_ascii=False, indent=1), encoding="utf-8")
    return 0 if all(kontroller.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
