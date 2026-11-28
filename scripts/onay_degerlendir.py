# -*- coding: utf-8 -*-
"""
onay_degerlendir.py — DONDURULMUŞ modelleri onay dilimlerinde BİR KEZ değerlendirir (K4-protokol §4.3, §5, §10).
(makale için sonradan eklendi — deney-gelistirici, K4b). GPU işidir; ŞEF koşturur.

Ayarlar `rakip_kos.py` dilim çağrısıyla BİREBİR aynı: model.val(data=<dilim yaml>, split='val', imgsz=640,
batch=2×eğitim batch'i (32), device='0', workers=4, rect=True, quantize=16 (eğitimde AMP açıksa → metrics val_fp16=1),
plots=False, save_json=True, verbose=False). Dilim yaml'ı koşumun data_kos.yaml'ından (names/nc/path) türetilir,
yalnız val = onay listesi. Test kilidi rakip_kos.test_nedeni ile ayrıca uygulanır.

Alt komutlar:
  on-ucus                         B0 s1 (20261007-170711_baseline_proxy_s1) val_blur_s0 yeniden hesabı; metrics.json
                                  değeri 0.9582589057… ile |fark| ≤ 1e-6 ve 5 ondalıkta §1 değeri 0.95826. Onay verisine
                                  DOKUNMAZ. Çıktı sonuclar/onay_on_ucus.json.
  degerlendir --etap proxy|tam --dondurma sonuclar/k4-dondurma-<etap>.json
                                  1) ön-uçuş (geçmezse DUR, kilit alınmaz) 2) KİLİT sonuclar/onay/KILIT_<etap>.json
                                  (O_EXCL; ikinci çağrı reddedilir) 3) liste denetimi: data/splits/ccpd_valalt_onay_seed0.json
                                  sha256 = 0a4de071…9089, data/yolo/lists/onay_*.txt sayı ve ad eşleşmesi 4) her model ×
                                  {onay_val_blur_s1, onay_weather_s1, onay_val_s1} 5) best.pt sha256 = dondurma kaydı
                                  6) MÜHÜR: sonuclar/onay/<etap>/onay_sonuclari.json + preds/gt + MUHUR.json (sha256 + zaman),
                                  dosyalar salt-okunur 7) her model degerlendirilen_modeller.json'a girer (bir model bir kez).
  --ariza-yeniden "<gerekçe>"     önceki deneme kilidi aldı ama MÜHÜR yazılamadıysa (teknik arıza) YALNIZ BİR kez yeniden.
Bilgi akışı: çıktılar yalnız sonuclar/onay/ altında; k4_ortak.okuma_izni ajan/B1/B2 rollerine bu yolu kapatır.
metrics.json'lara `onay_` anahtarı YAZILMAZ.

ÇALIŞMA 2 (Ç2, Ek C §4 — deney-gelistirici, 2026-10-10): `degerlendir --etap d2k --dondurma sonuclar/k4-d2k-dondurma.json`
→ ayrı kilit sonuclar/onay/KILIT_d2k.json, mühür sonuclar/onay/d2k/. Mantık Ç1 etaplarıyla aynı (ön-uçuş, tek sefer,
bir model bir kez); proxy/tam etaplarının davranışı değişmedi.
ÇALIŞMA 3 (Ç3, Ek E §4 — deney-gelistirici, 2026-10-11): `--etap d2kb --dondurma sonuclar/k4-d2kb-dondurma.json` → kilit
sonuclar/onay/KILIT_d2kb.json, mühür sonuclar/onay/d2kb/ (yalnız seçenek eklendi; mantık aynı).
ÇALIŞMA 4 (Ç4, Ek F §6.5 — deney-gelistirici, 2026-10-12): `--etap c4 --dondurma sonuclar/c4-dondurma.json` → kilit
sonuclar/onay/KILIT_c4.json, mühür sonuclar/onay/c4/. Dördüncü dilim `onay_olcek_s1` (data/splits/
ccpd_c4_onay_olcek_seed1.json sha256 fc41ea9f…8b5a; data/yolo/lists/onay_olcek_s1.txt); S_onay3 = ⅓(onay_val_blur_s1 +
onay_weather_s1 + onay_olcek_s1) k4_karar --calisma c4 istatistik'te. Diğer etapların dilimleri ve davranışı aynı.
  (şef, 2026-10-18) Ç1'den yeniden kullanılan final modelleri (B0 s4–s5, m04 s1–s5) proxy onayında zaten
  değerlendirildi: c4 etabında bunlar YENİDEN değerlendirilmez; üç Ç1 diliminin değerleri mühürlü proxy kaydından
  devralınır (`kaynak`), yalnız onay_olcek_s1 koşulur (onceki_onaydan_devral). Bir model bir dilimde bir kez.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import shutil
import stat
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI))
import k4_ortak as O  # noqa: E402

ONAY_JSON = O.WS / "data" / "splits" / "ccpd_valalt_onay_seed0.json"
ONAY_JSON_SHA = "0a4de07122f2313c41cdcc6124f34742bae9b75d0a147c204be2269cf3509089"
LISTE_DIZINI = O.WS / "data" / "yolo" / "lists"
ONAY_DILIMLERI = ("onay_val_blur_s1", "onay_weather_s1", "onay_val_s1")
ONAY_DILIMLERI_C4 = ONAY_DILIMLERI + ("onay_olcek_s1",)       # (Ç4, Ek F §6.5)
ONAY_OLCEK_JSON = O.WS / "data" / "splits" / "ccpd_c4_onay_olcek_seed1.json"
ONAY_OLCEK_JSON_SHA = "fc41ea9fa85d12db0bf9d4297793540e582be032befc38872f57cd0c31b68b5a"
ON_UCUS_RUN = O.B0_PROXY_RUNLAR[1]
ON_UCUS_DILIM = "val_blur"
ON_UCUS_YAML = O.WS / "data" / "yolo" / "yaml" / "dev_val_blur_s0.yaml"
ON_UCUS_PROTOKOL = 0.95826
ON_UCUS_TOL = 1e-6


class OnayHatasi(RuntimeError):
    pass


# ───────────── değerlendirme (rakip_kos dilim çağrısı) ─────────────
def ayarlar_kosumdan(rd: Path) -> dict:
    m = json.loads((rd / ".done").read_text(encoding="utf-8"))["metrics"]
    batch = int(m.get("batch") or 16)
    return {"imgsz": int(m.get("imgsz") or 640), "batch": 2 * batch, "workers": 4, "rect": True,
            "quantize": 16 if int(m.get("val_fp16", 0)) == 1 else None, "device": "0", "save_json": True,
            "plots": False, "verbose": False}


def ultralytics_degerlendir(model_pt: Path, liste: Path, data_kos: Path, ayar: dict, cikti: Path, ad: str) -> dict:
    """rakip_kos.py satır 553–565 ile aynı çağrı. → {"mAP50", "mAP50_95", "precision", "recall", "predictions"}."""
    import yaml
    import torch
    from ultralytics import YOLO

    if not torch.cuda.is_available():
        raise OnayHatasi("CUDA yok — onay değerlendirmesi CPU'ya DÜŞÜRÜLMEZ (rakip_kos ile aynı ayar FP16/GPU)")
    import rakip_kos as RK

    neden = RK.test_nedeni(ad, liste)
    if neden:
        raise OnayHatasi(f"test kilidi: {ad} {liste} — {neden}")
    veri = yaml.safe_load(data_kos.read_text(encoding="utf-8")) or {}
    dd = {k: v for k, v in veri.items() if k not in {"train", "val", "test"}}
    dd.update({"train": veri["train"], "val": str(liste)})
    cikti.mkdir(parents=True, exist_ok=True)
    dy = cikti / f"data_{ad}.yaml"
    dy.write_text(yaml.safe_dump(dd, allow_unicode=True, sort_keys=False), encoding="utf-8")
    r = YOLO(str(model_pt)).val(data=str(dy), split="val", imgsz=ayar["imgsz"], batch=ayar["batch"],
                                device=ayar["device"], workers=ayar["workers"], project=str(cikti / "_ul"),
                                name=ad, exist_ok=True, plots=False, save_json=True, verbose=False,
                                quantize=ayar["quantize"], rect=True)
    d = r.results_dict
    pj = Path(r.save_dir) / "predictions.json"
    return {"mAP50": float(d["metrics/mAP50(B)"]), "mAP50_95": float(d["metrics/mAP50-95(B)"]),
            "precision": float(d["metrics/precision(B)"]), "recall": float(d["metrics/recall(B)"]),
            "predictions": json.loads(pj.read_text(encoding="utf-8")) if pj.exists() else None}


def dev_liste(yaml_yolu: Path) -> Path:
    import yaml
    import rakip_kos as RK

    d = yaml.safe_load(yaml_yolu.read_text(encoding="utf-8"))
    return Path(RK.yol_coz(RK.kok_coz(yaml_yolu, d), d["val"]))


def on_ucus(runs: Path = O.RUNS, degerlendir_fn=ultralytics_degerlendir, cikti: Path | None = None) -> dict:
    rd = Path(runs) / ON_UCUS_RUN
    ref = float(json.loads((rd / ".done").read_text(encoding="utf-8"))["metrics"][f"{ON_UCUS_DILIM}_mAP50_95"])
    if round(ref, 5) != ON_UCUS_PROTOKOL:
        raise OnayHatasi(f"B0 s1 metrics {ref} 5 ondalıkta §5 değeri {ON_UCUS_PROTOKOL} değil")
    cikti = cikti or (O.SONUCLAR / "_onay_on_ucus_ul")
    t0 = time.time()
    r = degerlendir_fn(rd / "ul" / "train" / "weights" / "best.pt", dev_liste(ON_UCUS_YAML), rd / "data_kos.yaml",
                       ayarlar_kosumdan(rd), cikti, ON_UCUS_DILIM)
    fark = abs(r["mAP50_95"] - ref)
    sonuc = {"zaman": O.simdi(), "run": ON_UCUS_RUN, "dilim": f"{ON_UCUS_DILIM}_s0", "yeniden": r["mAP50_95"],
             "metrics_json": ref, "protokol_5_ondalik": ON_UCUS_PROTOKOL, "fark": fark, "tolerans": ON_UCUS_TOL,
             "gecti": fark <= ON_UCUS_TOL, "sure_sn": round(time.time() - t0, 1),
             "not": "§5 '0.95826'ya |fark| ≤ 1e-6' metrics.json'daki tam değerle (0.9582589…) uygulanır; yuvarlanmış "
                    "değere uzaklık zaten 1.1e-6'dır (yuvarlama), bu yüzden kaynak değer esas alınır."}
    shutil.rmtree(cikti, ignore_errors=True)
    return sonuc


# ───────────── listeler ─────────────
def liste_denetle(onay_json: Path = ONAY_JSON, liste_dizini: Path = LISTE_DIZINI, beklenen_sha: str = ONAY_JSON_SHA) -> dict:
    sha = O.sha256_dosya(onay_json)
    if sha != beklenen_sha:
        raise OnayHatasi(f"onay liste dosyası sha256 {sha} ≠ ön-kayıt {beklenen_sha}")
    J = json.loads(onay_json.read_text(encoding="utf-8"))
    out = {"onay_json": O._p(onay_json), "onay_json_sha256": sha, "dilimler": {}}
    for ad in ONAY_DILIMLERI:
        lp = Path(liste_dizini) / f"{ad}.txt"
        if not lp.exists():
            raise OnayHatasi(f"liste yok: {lp} (şef `ccpd_to_yolo.py kur --bolumler {','.join(ONAY_DILIMLERI)}`)")
        satir = [x.strip() for x in lp.read_text(encoding="utf-8").splitlines() if x.strip()]
        beklenen = {Path(x).name for x in J["bolumler"][ad]}
        gorulen = {Path(x).name.split("__")[-1] for x in satir}
        if len(satir) != len(J["bolumler"][ad]) or gorulen != beklenen:
            raise OnayHatasi(f"{ad}: liste {len(satir)} satır / json {len(J['bolumler'][ad])}; ad farkı "
                             f"{len(gorulen ^ beklenen)}")
        out["dilimler"][ad] = {"liste": O._p(lp), "n": len(satir), "sha256": O.sha256_dosya(lp)}
    return out


def liste_denetle_c4(onay_json: Path = ONAY_JSON, liste_dizini: Path = LISTE_DIZINI, beklenen_sha: str = ONAY_JSON_SHA,
                     olcek_json: Path = ONAY_OLCEK_JSON, olcek_sha: str = ONAY_OLCEK_JSON_SHA) -> dict:
    """(Ç4) üç Ç1 onay dilimi + onay_olcek_s1 (ayrı split JSON'u, sha256 sabit)."""
    out = liste_denetle(onay_json, liste_dizini, beklenen_sha)
    sha = O.sha256_dosya(olcek_json)
    if sha != olcek_sha:
        raise OnayHatasi(f"onay_olcek split JSON sha256 {sha} ≠ ön-kayıt {olcek_sha}")
    J = json.loads(Path(olcek_json).read_text(encoding="utf-8"))
    ad = "onay_olcek_s1"
    lp = Path(liste_dizini) / f"{ad}.txt"
    if not lp.exists():
        raise OnayHatasi(f"liste yok: {lp} (scripts/c4_olcek_dilim.py kur)")
    satir = [x.strip() for x in lp.read_text(encoding="utf-8").splitlines() if x.strip()]
    beklenen = {Path(x).name for x in J["bolumler"][ad]}
    gorulen = {Path(x).name.split("__")[-1] for x in satir}
    if len(satir) != len(J["bolumler"][ad]) or gorulen != beklenen:
        raise OnayHatasi(f"{ad}: liste {len(satir)} satır / json {len(J['bolumler'][ad])}; ad farkı "
                         f"{len(gorulen ^ beklenen)}")
    out["dilimler"][ad] = {"liste": O._p(lp), "n": len(satir), "sha256": O.sha256_dosya(lp)}
    out["onay_olcek_json"], out["onay_olcek_json_sha256"] = O._p(olcek_json), sha
    return out


def gt_yaz(liste: Path, hedef: Path) -> int:
    """Bootstrap için GT (orijinal piksel xyxy, tek sınıf): {stem: [[x1,y1,x2,y2],...]} → gz. Model bağımsız."""
    from PIL import Image
    from ultralytics.data.utils import img2label_paths

    imgs = [x.strip() for x in liste.read_text(encoding="utf-8").splitlines() if x.strip()]
    labs = img2label_paths(imgs)
    out = {}
    for im, lb in zip(imgs, labs):
        with Image.open(im) as I:
            w, h = I.size
        kut = []
        if os.path.exists(lb):
            for s in Path(lb).read_text(encoding="utf-8").splitlines():
                p = s.split()
                if len(p) >= 5:
                    cx, cy, bw, bh = (float(v) for v in p[1:5])
                    kut.append([(cx - bw / 2) * w, (cy - bh / 2) * h, (cx + bw / 2) * w, (cy + bh / 2) * h])
        out[Path(im).stem] = kut
    with gzip.open(hedef, "wt", encoding="utf-8") as f:
        json.dump(out, f)
    return len(out)


# ───────────── kilit / mühür ─────────────
def _kilit_al(onay_dizini: Path, etap: str, bilgi: dict, ariza_gerekce: str | None) -> Path:
    onay_dizini.mkdir(parents=True, exist_ok=True)
    kp = onay_dizini / f"KILIT_{etap}.json"
    try:
        fd = os.open(kp, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({**bilgi, "durum": "BASLADI", "denemeler": [{"zaman": O.simdi(), "pid": os.getpid()}]}, f,
                      ensure_ascii=False, indent=2)
        return kp
    except FileExistsError:
        k = json.loads(kp.read_text(encoding="utf-8"))
        muhur = onay_dizini / etap / "MUHUR.json"
        if k.get("durum") == "BASLADI" and not muhur.exists() and ariza_gerekce and len(k.get("denemeler", [])) == 1:
            if k.get("dondurma_sha256") != bilgi.get("dondurma_sha256"):
                raise OnayHatasi("arıza yeniden denemesi AYNI dondurma listesiyle yapılmalı")
            k["denemeler"].append({"zaman": O.simdi(), "pid": os.getpid(), "ariza_gerekce": ariza_gerekce})
            O.atomik_json(kp, k)
            return kp
        raise OnayHatasi(f"etap '{etap}' onay değerlendirmesi zaten yapıldı/başladı ({kp}; durum {k.get('durum')}, "
                         f"{len(k.get('denemeler', []))} deneme). §4.3: BİR KEZ. (teknik arızada tek sefer "
                         f"--ariza-yeniden; mühür varsa asla)")


def _salt_okunur(p: Path):
    os.chmod(p, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)


def onceki_onaydan_devral(tekrar: list, onceki: dict, onay_dizini: Path, D: dict, dilimler) -> dict:
    """(Ç4, Ek F §6.5) Önceki bir etabın onayında değerlendirilmiş final modelleri (Ç1'den yeniden kullanılan B0 s4–s5,
    m04 s1–s5) YENİDEN değerlendirilmez: o etabın dilimlerindeki değerler mühürlü kayıttan devralınır, yalnız hiç
    değerlendirilmedikleri dilimler (onay_olcek_s1) koşulur. Bir model bir dilimde bir kez kuralı korunur.
    Denetim: kaynak MUHUR.json'daki onay_sonuclari.json sha256'sı, kaynak dondurma kaydındaki best.pt sha256 = bu
    dondurma kaydındaki sha256."""
    out = {}
    for m in tekrar:
        e = onceki[m].get("etap")
        if e == "c4" or any(x.get("etap") == "c4" for x in onceki[m].get("ek", [])):
            raise OnayHatasi(f"{m}: c4 onayında ZATEN değerlendirildi (bir model bir kez)")
        kd = onay_dizini / e
        sp, mp = kd / "onay_sonuclari.json", kd / "MUHUR.json"
        if not (sp.exists() and mp.exists()):
            raise OnayHatasi(f"{m}: kaynak etap '{e}' mühürlü sonucu yok ({kd})")
        M = json.loads(mp.read_text(encoding="utf-8"))
        if M["dosyalar"].get("onay_sonuclari.json") != O.sha256_dosya(sp):
            raise OnayHatasi(f"{m}: kaynak etap '{e}' onay_sonuclari.json mühürle uyuşmuyor")
        S = json.loads(sp.read_text(encoding="utf-8"))
        kdz = Path(S["dondurma"])
        kdz = kdz if kdz.is_absolute() else O.WS / kdz
        ksha = json.loads(kdz.read_text(encoding="utf-8"))["modeller"][m]["best_pt_sha256"]
        if ksha != D["modeller"][m]["best_pt_sha256"]:
            raise OnayHatasi(f"{m}: kaynak etap '{e}' best.pt sha256'sı bu dondurmadakinden farklı")
        km = S["modeller"][m]["metrikler"]
        eski = [ad for ad in dilimler if f"{ad}_mAP50_95" in km]
        yeni = tuple(ad for ad in dilimler if ad not in eski)
        out[m] = {"kaynak_etap": e, "kaynak_muhur_sha256": O.sha256_dosya(mp), "yeni_dilimler": yeni,
                  "metrikler": {k: v for k, v in km.items() if any(k.startswith(f"{ad}_") for ad in eski)}}
    return out


def degerlendir(etap: str, dondurma: Path, runs: Path = O.RUNS, onay_dizini: Path = O.ONAY_DIZINI,
                liste_dizini: Path = LISTE_DIZINI, onay_json: Path = ONAY_JSON, beklenen_sha: str = ONAY_JSON_SHA,
                degerlendir_fn=ultralytics_degerlendir, on_ucus_fn=None, gt_fn=gt_yaz,
                ariza_gerekce: str | None = None, olcek: dict | None = None) -> dict:
    t0 = time.time()
    D = json.loads(Path(dondurma).read_text(encoding="utf-8"))
    if D.get("etap") != etap:
        raise OnayHatasi(f"dondurma etabı {D.get('etap')} ≠ {etap}")
    modeller = sorted(D["modeller"])
    kayit_yolu = onay_dizini / "degerlendirilen_modeller.json"
    onceki = json.loads(kayit_yolu.read_text(encoding="utf-8")) if kayit_yolu.exists() else {}
    tekrar = [m for m in modeller if m in onceki]
    dilimler = ONAY_DILIMLERI_C4 if etap == "c4" else ONAY_DILIMLERI  # (Ç4) 4. dilim yalnız c4 etabında
    devralinan = {}
    if tekrar and etap == "c4":
        devralinan = onceki_onaydan_devral(tekrar, onceki, onay_dizini, D, dilimler)
    elif tekrar:
        raise OnayHatasi(f"bu modeller onayda ZATEN değerlendirildi (bir model bir kez): {tekrar}")
    for m in modeller:  # dondurmadan sonra model değişmedi
        pt = Path(runs) / m / "ul" / "train" / "weights" / "best.pt"
        if O.sha256_dosya(pt) != D["modeller"][m]["best_pt_sha256"]:
            raise OnayHatasi(f"{m}: best.pt dondurma kaydından farklı")
    listeler = (liste_denetle_c4(onay_json, liste_dizini, beklenen_sha, **(olcek or {})) if etap == "c4"
                else liste_denetle(onay_json, liste_dizini, beklenen_sha))
    ou = (on_ucus_fn or (lambda: on_ucus(runs, degerlendir_fn)))()
    if not ou["gecti"]:
        raise OnayHatasi(f"ön-uçuş KALDI: |fark|={ou['fark']:.2e} > {ON_UCUS_TOL} — kilit alınmadı, onay verisine dokunulmadı")
    bilgi = {"etap": etap, "dondurma": O._p(dondurma), "dondurma_sha256": O.sha256_dosya(dondurma),
             "modeller": modeller, "kod_sha256": O.sha256_dosya(Path(__file__)),
             "devralinan": {m: {k: v[k] for k in ("kaynak_etap", "kaynak_muhur_sha256", "yeni_dilimler")}
                            for m, v in devralinan.items()}}
    kp = _kilit_al(onay_dizini, etap, bilgi, ariza_gerekce)
    hedef = onay_dizini / etap
    if hedef.exists():
        shutil.rmtree(hedef)  # yalnız mühürsüz arıza denemesinin artığı (mühür varsa _kilit_al zaten reddeder)
    hedef.mkdir(parents=True)
    dosyalar = {}
    for ad in dilimler:
        gp = hedef / f"gt_{ad}.json.gz"
        gt_fn(Path(listeler["dilimler"][ad]["liste"]), gp)
        dosyalar[gp.name] = gp
    sonuclar = {}
    for m in modeller:
        rd = Path(runs) / m
        ay = ayarlar_kosumdan(rd)
        md = hedef / m
        md.mkdir()
        dv = devralinan.get(m)
        met = dict(dv["metrikler"]) if dv else {}
        for ad in (dv["yeni_dilimler"] if dv else dilimler):
            r = degerlendir_fn(rd / "ul" / "train" / "weights" / "best.pt", Path(listeler["dilimler"][ad]["liste"]),
                               rd / "data_kos.yaml", ay, md, ad)
            for k in ("mAP50", "mAP50_95", "precision", "recall"):
                met[f"{ad}_{k}"] = r[k]
            if r.get("predictions") is not None:
                pp = md / f"preds_{ad}.json.gz"
                with gzip.open(pp, "wt", encoding="utf-8") as f:
                    json.dump(r["predictions"], f)
                dosyalar[f"{m}/{pp.name}"] = pp
        shutil.rmtree(md / "_ul", ignore_errors=True)
        for y in md.glob("data_*.yaml"):
            y.unlink()
        sonuclar[m] = {"metrikler": met, "ayarlar": ay, "S_onay": O.s_onay(met)}
        if dv:
            sonuclar[m]["kaynak"] = {ad: (dv["kaynak_etap"] if ad not in dv["yeni_dilimler"] else etap)
                                     for ad in dilimler}
    sp = hedef / "onay_sonuclari.json"
    O.atomik_json(sp, {"etap": etap, "zaman": O.simdi(), "dondurma": bilgi["dondurma"], "listeler": listeler,
                       "on_ucus": ou, "modeller": sonuclar})
    dosyalar[sp.name] = sp
    muhur = {"zaman": O.simdi(), "etap": etap, "sure_sn": round(time.time() - t0, 1), **bilgi,
             "onay_json_sha256": listeler["onay_json_sha256"],
             "dosyalar": {k: O.sha256_dosya(v) for k, v in sorted(dosyalar.items())}}
    mp = hedef / "MUHUR.json"
    O.atomik_json(mp, muhur)
    for p in list(dosyalar.values()) + [mp]:
        _salt_okunur(p)
    k = json.loads(kp.read_text(encoding="utf-8"))
    k.update({"durum": "BITTI", "bitis": O.simdi(), "muhur_sha256": O.sha256_dosya(mp)})
    O.atomik_json(kp, k)
    for m in modeller:
        if m in devralinan:  # ilk kayıt (etap/zaman) korunur; yalnız yeni dilimler eklenir
            onceki[m] = {**onceki[m], "ek": onceki[m].get("ek", []) + [
                {"etap": etap, "zaman": muhur["zaman"], "dilimler": list(devralinan[m]["yeni_dilimler"])}]}
        else:
            onceki[m] = {"etap": etap, "zaman": muhur["zaman"]}
    O.atomik_json(kayit_yolu, onceki)
    return {"muhur": O._p(mp), "n_model": len(modeller), "sure_sn": muhur["sure_sn"]}


def muhur_dogrula(etap: str, onay_dizini: Path = O.ONAY_DIZINI) -> dict:
    hedef = onay_dizini / etap
    M = json.loads((hedef / "MUHUR.json").read_text(encoding="utf-8"))
    bozuk = [k for k, h in M["dosyalar"].items() if not (hedef / k).exists() or O.sha256_dosya(hedef / k) != h]
    return {"gecti": not bozuk, "bozuk": bozuk, "zaman": M["zaman"]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("on-ucus")
    d = sp.add_parser("degerlendir")
    d.add_argument("--etap", required=True, choices=["proxy", "tam", "d2k", "d2kb", "c4"])  # d2k: Ç2 · d2kb: Ç3 · c4: Ç4 Ek F §6.5
    d.add_argument("--dondurma", required=True)
    d.add_argument("--ariza-yeniden", default=None)
    m = sp.add_parser("muhur-dogrula")
    m.add_argument("--etap", required=True, choices=["proxy", "tam", "d2k", "d2kb", "c4"])
    a = ap.parse_args(argv)
    try:
        if a.cmd == "on-ucus":
            r = on_ucus()
            O.atomik_json(O.SONUCLAR / "onay_on_ucus.json", r)
            print(json.dumps(r, ensure_ascii=False, indent=1))
            return 0 if r["gecti"] else 2
        if a.cmd == "degerlendir":
            dz = Path(a.dondurma)
            r = degerlendir(a.etap, dz if dz.is_absolute() else O.WS / dz, ariza_gerekce=a.ariza_yeniden)
            print(f"MÜHÜRLENDİ: {r} — sonuç değerleri burada BASILMAZ (§10; yalnız şef `k4_karar.py istatistik`).")
            return 0
        r = muhur_dogrula(a.etap)
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r["gecti"] else 2
    except OnayHatasi as e:
        print(f"ONAY: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
