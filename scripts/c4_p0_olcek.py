# -*- coding: utf-8 -*-
"""
c4_p0_olcek.py — Ç4 P0 kalibrasyonu, GPU kısmı (Ek F §4.1 madde 2). (makale için sonradan eklendi — deney-gelistirici,
2026-10-12). GPU İŞİDİR; ŞEF kuyrukla koşturur (`k4_kuyruk_uret.py c4-p0`). Bu oturumda KOŞULMADI.

Ç1'in B0 s1–s5 ve m04 s1–s5 `best.pt` dosyaları (Ek F §1.3 run'ları; eğitim YOK) YALNIZ `val_olcek_s0`'da
değerlendirilir. Ayar `rakip_kos.py` dilim çağrısıyla aynı: onay_degerlendir.ultralytics_degerlendir (model.val, rect=True,
FP16 = koşumun val_fp16'sı, batch 2×16 = 32, workers 4, imgsz 640). Sessiz CPU düşüşü YOK (CUDA yoksa hata).
Ön-uçuş (varsayılan açık, ≈30 s): B0 s1 val_blur_s0 yeniden hesabı metrics.json ile |fark| ≤ 1e-6 (onay_degerlendir
on_ucus) — değerlendirme yolunun Ç1 koşumlarıyla aynı sayıyı verdiğini sınar; geçmezse DUR, hiçbir model değerlendirilmez.

Çıktı: sonuclar/c4-p0/val_olcek_p0.json — {"modeller": {run_id: {"varyant", "seed", "best_pt_sha256",
"val_olcek_mAP50", "val_olcek_mAP50_95", "val_olcek_precision", "val_olcek_recall"}}, "liste", "liste_sha256",
"on_ucus", ...}. Kesinti: tamamlanan modeller sonuclar/c4-p0/_ara/<run>.json'da; yeniden çağrıda (aynı best.pt sha) YENİDEN
DEĞERLENDİRİLMEZ. Eşikler bu dosyadan `k4_karar.py --calisma c4 esikler` ile hesaplanır (R kararıyla birlikte).
Kuyruk sözleşmesi: --metrics-out {RUN_DIR}/metrics.json (yalnız sayaç/süre), --progress-out {RUN_DIR}/progress.json.

  python scripts/c4_p0_olcek.py [--kuru] [--on-ucus-atla] [--metrics-out F] [--progress-out F]
"""
from __future__ import annotations

import argparse
import gzip
import json
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI))
import k4_ortak as O  # noqa: E402


class P0Hatasi(RuntimeError):
    pass


def plan(runs: Path = O.RUNS) -> list[dict]:
    out = []
    for ad, tablo in (("B0", O.C4_C1_B0_RUNLAR), ("m04", O.C4_C1_M04_RUNLAR)):
        for s, r in sorted(tablo.items()):
            rd = Path(runs) / r
            out.append({"run": r, "politika": ad, "seed": s, "rd": rd,
                        "best_pt": rd / "ul" / "train" / "weights" / "best.pt", "done": (rd / ".done").exists()})
    return out


def degerlendir(runs: Path = O.RUNS, cikti: Path = O.C4_P0_YOLU, degerlendir_fn=None, on_ucus_fn=None,
                kuru: bool = False, on_ucus_atla: bool = False, progress_out=None, yaml_yolu: Path = O.C4_VAL_OLCEK_YAML,
                liste_sha: str = O.C4_VAL_OLCEK_LISTE_SHA256) -> dict:
    import onay_degerlendir as OD

    t0 = time.time()
    P = plan(runs)
    eksik = [p["run"] for p in P if not (p["done"] and p["best_pt"].exists())]
    liste = OD.dev_liste(Path(yaml_yolu))
    sha = O.sha256_dosya(liste) if liste.exists() else None
    ozet = {"zaman": O.simdi(), "plan": [{k: (str(v) if isinstance(v, Path) else v) for k, v in p.items() if k != "rd"}
                                         for p in P],
            "eksik": eksik, "liste": O._p(liste), "liste_sha256": sha, "beklenen_liste_sha256": liste_sha}
    if eksik:
        raise P0Hatasi(f"Ç1 run/best.pt eksik: {eksik}")
    if sha != liste_sha:
        raise P0Hatasi(f"val_olcek_s0 listesi sha256 {sha} ≠ data_manifest {liste_sha}")
    import rakip_kos as RK

    n = RK.test_nedeni("val_olcek", liste)
    if n:
        raise P0Hatasi(f"val_olcek listesi test kilidine takıldı: {n}")
    if kuru:
        return {**ozet, "kuru": True, "n_model": len(P), "n_goruntu": len(liste.read_text(encoding="utf-8").split())}
    fn = degerlendir_fn or OD.ultralytics_degerlendir
    if not on_ucus_atla:
        ou = (on_ucus_fn or (lambda: OD.on_ucus(runs, fn)))()
        if not ou.get("gecti"):
            raise P0Hatasi(f"ön-uçuş KALDI (|fark|={ou.get('fark')}) — hiçbir model değerlendirilmedi")
    else:
        ou = {"atlandi": True}
    cikti = Path(cikti)
    ara = cikti.parent / "_ara"
    ara.mkdir(parents=True, exist_ok=True)
    (cikti.parent / "preds").mkdir(parents=True, exist_ok=True)
    modeller, yeniden = {}, []

    def ilerleme(i, run):
        if progress_out:
            O.atomik_json(Path(progress_out), {"adim": i, "toplam": len(P), "son_model": run,
                                               "gecen_sn": round(time.time() - t0, 1)})
    ilerleme(0, None)
    for i, p in enumerate(P, start=1):
        bsha = O.sha256_dosya(p["best_pt"])
        ap = ara / f"{p['run']}.json"
        if ap.exists():
            A = json.loads(ap.read_text(encoding="utf-8"))
            if A.get("best_pt_sha256") != bsha:
                raise P0Hatasi(f"{p['run']}: ara kayıt sha ≠ best.pt — elle incele")
            modeller[p["run"]] = A
            yeniden.append(p["run"])
            ilerleme(i, p["run"])
            continue
        md = cikti.parent / "_ul" / p["run"]
        r = fn(p["best_pt"], liste, p["rd"] / "data_kos.yaml", OD.ayarlar_kosumdan(p["rd"]), md, "val_olcek")
        A = {"run": p["run"], "politika": p["politika"], "seed": p["seed"], "best_pt_sha256": bsha,
             "ayarlar": OD.ayarlar_kosumdan(p["rd"]), "zaman": O.simdi(),
             **{f"val_olcek_{k}": float(r[k]) for k in ("mAP50", "mAP50_95", "precision", "recall")}}
        if r.get("predictions") is not None:
            with gzip.open(cikti.parent / "preds" / f"{p['run']}.json.gz", "wt", encoding="utf-8") as f:
                json.dump(r["predictions"], f)
        shutil.rmtree(md, ignore_errors=True)
        O.atomik_json(ap, A)
        modeller[p["run"]] = A
        ilerleme(i, p["run"])
    veri = {**ozet, "on_ucus": ou, "modeller": modeller, "ara_kayittan": yeniden,
            "kod_sha256": O.sha256_dosya(Path(__file__)), "sure_sn": round(time.time() - t0, 1),
            "ayar_kaynagi": "onay_degerlendir.ultralytics_degerlendir = rakip_kos dilim çağrısı (rect, FP16, batch 32, "
                            "workers 4, imgsz 640)"}
    if cikti.exists():
        eski = json.loads(cikti.read_text(encoding="utf-8"))
        if {k: {x: v[x] for x in v if x.startswith("val_olcek_")} for k, v in eski["modeller"].items()} != \
                {k: {x: v[x] for x in v if x.startswith("val_olcek_")} for k, v in modeller.items()}:
            raise P0Hatasi(f"{cikti} farklı değerlerle var — üzerine yazılmaz (M1)")
        return {**eski, "zaten_vardi": True}
    O.atomik_json(cikti, veri)
    return veri


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kuru", action="store_true", help="model YÜKLEMEDEN plan + liste sha + kilit denetimi")
    ap.add_argument("--on-ucus-atla", action="store_true")
    ap.add_argument("--metrics-out", default=None)
    ap.add_argument("--progress-out", default=None)
    a = ap.parse_args(argv)
    try:
        r = degerlendir(kuru=a.kuru, on_ucus_atla=a.on_ucus_atla, progress_out=a.progress_out)
    except P0Hatasi as e:
        print(f"P0 DUR: {e}")
        if a.metrics_out:  # kosum.py sözleşmesi: metrics.json yoksa rc=99; burada açık hata kodu
            O.atomik_json(Path(a.metrics_out), {"p0_hata": 1, "toplam_sn": 0.0})
        return 2
    if a.metrics_out:
        O.atomik_json(Path(a.metrics_out), {"n_model": len(r.get("modeller") or r.get("plan") or []),
                                            "kuru": int(bool(r.get("kuru"))), "toplam_sn": r.get("sure_sn", 0.0)})
    if a.kuru:
        print(json.dumps(r, ensure_ascii=False, indent=1, default=str))
    else:
        print(f"P0 val_olcek değerlendirmesi yazıldı: {O._p(O.C4_P0_YOLU)} ({len(r['modeller'])} model). Sonraki: "
              f"`k4_karar.py --calisma c4 esikler` (R koşumu bittikten sonra).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
