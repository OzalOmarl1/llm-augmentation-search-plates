# -*- coding: utf-8 -*-
"""
harici_degerlendir.py — Ç4 HARİCİ test (CRPD) AÇILIŞI (Ek F §11.1b, §11.3). (makale için sonradan eklendi —
deney-gelistirici, 2026-10-12). GPU İŞİDİR; ŞEF koşturur. Bu oturumda HİÇBİR alt komut gerçek veriyle KOŞULMADI.

HARİCİ = CRPD `crpd_test` (single ∪ double ∪ multi; 2 502 görüntü). Veri yolu PARAMETRE: --yaml (vars.
data/yolo/yaml/KILITLI_crpd_test.yaml), --tanim (vars. data/splits/harici_crpd.json: beklenen görüntü sayısı ve liste
sha256), --kume (vars. crpd_test). rakip_kos HARİCİ'yi hiçbir bayrakla değerlendirmez (rakip_kos.harici_nedeni);
HARİCİ'ye model YALNIZ bu betiğin `degerlendir --ac` alt komutuyla, dondurmadan sonra, BİR KEZ uygulanır.

Değerlendirme (Ek F §11.1b): her final modeli × {imgsz 1920 (BİRİNCİL), imgsz 640 (İKİNCİL, betimsel)}; rect=True,
FP16 (koşumun val_fp16'sı), workers 4. Batch parametredir (--batch-1920, --batch-640); CUDA bellek yetmezse batch
yarıya düşürülür ve aynı model yeniden değerlendirilir (sonucu değiştirmez; kullanılan batch kayda geçer). Alt kümeler
(single/double/multi) tek geçişin görüntü başına istatistiklerinden (k5_ortak.StatYakalayici, DetMetrics.process)
türetilir — betimseldir. Görüntü tahminleri ve GT (bootstrap için) mühürlü dizine yazılır.

Alt komutlar:
  kuru [--yaml Y] [--tanim T] [--kume K]
        D3 (Ek F §7.1): dosya sayısı = tanım, liste sha256 = tanım, etiket ayrıştırma hatası 0, rakip_kos HARİCİ kilidi
        (harici_nedeni RED; dilimleri_coz --test-kilidi-ac ile bile SystemExit). Model YÜKLENMEZ. Çıktı
        sonuclar/c4-harici-kuru.json (değer içermez).
  bellek-sinama [--run R] [--imgsz 1920] [--batchler 16,8,4,2,1] [--n 64]
        Ön-uçuş BELLEK/SÜRE sınaması (Ek F §11.1b): HARİCİ ile DEĞİL, bir CCPD val görüntüsüyle (proxy_val_s0'ın ilk
        görüntüsü n kez) imgsz 1920'de; her batch için tepe VRAM ve görüntü/s. GPU. Çıktı
        sonuclar/c4-harici-bellek-sinama.json. Önerilen --batch-1920 = sığan en büyük batch.
  degerlendir --ac [--dondurma D] [--batch-1920 8] [--batch-640 32] [--devam "<gerekçe>"]
        [--metrics-out F] [--progress-out F]
        1) izin (--ac + Ek F mühürü) 2) plan = c4-dondurma.json final_modeller (best.pt sha256) 3) küme denetimi
        (n, sha) 4) ön-uçuş: B0 s1 val_blur_s0 yeniden hesabı |fark| ≤ 1e-6 (onay_degerlendir.on_ucus) 5) KİLİT
        sonuclar/harici/KILIT_c4.json (O_EXCL) 6) her model × {1920, 640} BİR kez; ara kayıt _ara/<run>.json
        7) sonuclar/harici/harici_sonuclari.json + preds + gt 8) MÜHÜR sonuclar/harici/MUHUR.json (sha256 + zaman),
        dosyalar salt-okunur. KESİNTİ: kilit BASLADI + mühür yoksa `--devam "<gerekçe>"` ile yeniden çağrılır; aynı plan
        ve küme sha'sı zorunlu; ara kaydı olan model YENİDEN DEĞERLENDİRİLMEZ; her devam kilide (günlük) yazılır.
  muhur-dogrula
Çıktı biçimi (harici_sonuclari.json → modeller[run]): {"anahtar", "seed", "best_pt_sha256",
  "imgsz_1920": {"crpd_test": {mAP50, mAP50_95, precision, recall, n_liste, n_degerlendirilen, alt_kumeler, batch}},
  "imgsz_640": {...}}. Sonuç değerleri ekrana BASILMAZ (k4_karar.py --calisma c4 istatistik).
"""
from __future__ import annotations

import argparse
import functools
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

DIZIN = O.HARICI_DIZINI
KILIT_ADI = "KILIT_c4.json"
SONUC_ADI = "harici_sonuclari.json"
VARSAYILAN_YAML = O.WS / "data" / "yolo" / "yaml" / "KILITLI_crpd_test.yaml"
VARSAYILAN_TANIM = O.WS / "data" / "splits" / "harici_crpd.json"
VARSAYILAN_KUME = "crpd_test"
IMGSZ_BIRINCIL, IMGSZ_IKINCIL = 1920, 640          # Ek F §11.1b
VARS_BATCH = {IMGSZ_BIRINCIL: 8, IMGSZ_IKINCIL: 32}
METRIKLER = ("mAP50", "mAP50_95", "precision", "recall")


class HariciHatasi(RuntimeError):
    pass


class _HariciIzni:
    __slots__ = ("ek_f_sha", "zaman", "_jeton")


_JETON = object()


def harici_kilidi_ac(bayrak: bool) -> _HariciIzni:
    if not bayrak:
        raise HariciHatasi("HARİCİ KİLİDİ: --ac verilmedi — HARİCİ listesi açılmaz")
    try:
        sha = O.ek_f_dogrula()
    except O.EkFMuhurHatasi as e:
        raise HariciHatasi(f"HARİCİ KİLİDİ: {e}")
    iz = _HariciIzni()
    iz.ek_f_sha, iz.zaman, iz._jeton = sha, O.simdi(), _JETON
    return iz


def izin_denetle(izin, neden: str):
    if not isinstance(izin, _HariciIzni) or getattr(izin, "_jeton", None) is not _JETON:
        raise HariciHatasi(f"HARİCİ KİLİDİ: HARİCİ listesi izinsiz istendi ({neden}) — yalnız degerlendir --ac")
    if O.ek_f_dogrula() != izin.ek_f_sha:
        raise HariciHatasi("HARİCİ KİLİDİ: Ek F değerlendirme sırasında değişti — DUR")


def alt_kume_anahtari(im_name: str) -> str:
    """'test__crpd_single__41_0002.jpg' → 'crpd_single' (crpd_to_yolo hardlink adı)."""
    p = Path(str(im_name)).name.split("__")
    return p[1] if len(p) >= 3 else "?"


class BellekYetmedi(RuntimeError):
    pass


def harici_degerlendir_fn(model_pt, liste, data_kos, ayar, cikti, ad, izin=None):
    """onay_degerlendir.ultralytics_degerlendir ile AYNI model.val çağrısı (imgsz/batch ayar'dan). HARİCİ listesi yalnız
    geçerli izinle; CCPD test listesi REDDEDİLİR (bu betik onu değerlendirmez). CUDA OOM → BellekYetmedi."""
    import yaml
    import torch
    from ultralytics import YOLO
    import k5_ortak as K
    import rakip_kos as RK

    if not torch.cuda.is_available():
        raise HariciHatasi("CUDA yok — HARİCİ değerlendirmesi CPU'ya DÜŞÜRÜLMEZ")
    if RK.harici_nedeni(ad, liste) or RK.harici_nedeni("", liste):
        izin_denetle(izin, str(liste))
    elif RK.test_nedeni(ad, liste):
        raise HariciHatasi(f"{liste}: CCPD test listesi — bu betik yalnız HARİCİ'yi değerlendirir")
    veri = yaml.safe_load(Path(data_kos).read_text(encoding="utf-8")) or {}
    dd = {k: v for k, v in veri.items() if k not in {"train", "val", "test"}}
    dd.update({"train": veri["train"], "val": str(liste)})
    names = dd.get("names") or {0: "plate"}
    if isinstance(names, list):
        names = dict(enumerate(names))
    cikti = Path(cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    dy = cikti / f"data_{ad}.yaml"
    dy.write_text(yaml.safe_dump(dd, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"[{O.simdi()}] {ad}: {Path(model_pt).parents[3].name} imgsz={ayar['imgsz']} batch={ayar['batch']} "
          f"cuda ({torch.cuda.get_device_name(0)})", flush=True)
    try:
        with K.StatYakalayici() as y:
            r = YOLO(str(model_pt)).val(data=str(dy), split="val", imgsz=ayar["imgsz"], batch=ayar["batch"],
                                        device=ayar["device"], workers=ayar["workers"], project=str(cikti / "_ul"),
                                        name=f"{ad}_{ayar['imgsz']}", exist_ok=True, plots=False, save_json=True,
                                        verbose=False, quantize=ayar["quantize"], rect=True)
    except torch.cuda.OutOfMemoryError as e:
        torch.cuda.empty_cache()
        raise BellekYetmedi(str(e))
    d = r.results_dict
    out = {"mAP50": float(d["metrics/mAP50(B)"]), "mAP50_95": float(d["metrics/mAP50-95(B)"]),
           "precision": float(d["metrics/precision(B)"]), "recall": float(d["metrics/recall(B)"]),
           "n_degerlendirilen": len({k["im_name"] for k in y.kayitlar})}
    alt = K.alt_kume_metrikleri(y.kayitlar, alt_kume_anahtari, names)
    out["alt_kumeler"] = alt if len(alt) > 1 else {}
    pj = Path(r.save_dir) / "predictions.json"
    out["predictions_dosyasi"] = str(pj) if pj.exists() else None
    return out


def batch_dusurerek(fn, ayar: dict, *a, **k) -> tuple[dict, dict]:
    """fn(..., ayar, ...) → BellekYetmedi'de batch yarıya; 1'de de yetmezse HariciHatasi. → (sonuç, kullanılan ayar)."""
    ay = dict(ayar)
    denemeler = []
    while True:
        try:
            r = fn(*a[:3], ay, *a[3:], **k)
            r["batch"], r["batch_denemeleri"] = ay["batch"], denemeler
            return r, ay
        except BellekYetmedi as e:
            denemeler.append({"batch": ay["batch"], "hata": "CUDA OOM"})
            if ay["batch"] <= 1:
                raise HariciHatasi(f"batch 1'de de bellek yetmedi: {e}")
            ay["batch"] = max(1, ay["batch"] // 2)


# ───────────── küme ─────────────
def kume_hazirla(yaml_yolu: Path = VARSAYILAN_YAML, tanim: Path = VARSAYILAN_TANIM, kume: str = VARSAYILAN_KUME) -> dict:
    import k5_ortak as K

    T = json.loads(Path(tanim).read_text(encoding="utf-8"))
    beklenen = (T.get("kume") or {}).get(kume)
    if beklenen is None:
        raise HariciHatasi(f"{tanim}: küme '{kume}' tanımlı değil ({sorted(T.get('kume') or {})})")
    lp = K.yaml_liste(Path(yaml_yolu))
    satir = K.liste_satirlari(lp)
    sha = O.sha256_dosya(lp)
    sorun = []
    if sha != beklenen.get("liste_sha256"):
        sorun.append(f"liste sha256 {sha[:12]}… ≠ tanım {str(beklenen.get('liste_sha256'))[:12]}…")
    if len(satir) != int(beklenen.get("goruntu", -1)):
        sorun.append(f"görüntü sayısı {len(satir)} ≠ tanım {beklenen.get('goruntu')}")
    if beklenen.get("yaml_sha256") and O.sha256_dosya(Path(yaml_yolu)) != beklenen["yaml_sha256"]:
        sorun.append("yaml sha256 ≠ tanım")
    return {"ad": kume, "yaml": O._p(yaml_yolu), "liste": str(lp), "n": len(satir), "sha256": sha,
            "beklenen": beklenen, "tanim": O._p(tanim), "tanim_sha256": O.sha256_dosya(Path(tanim)), "sorun": sorun}


def etiket_denetle(liste: Path) -> dict:
    """Etiket dosyaları (ultralytics img2label_paths) var ve her satır '0 cx cy w h' (0 < değer ≤ 1)."""
    from ultralytics.data.utils import img2label_paths
    import k5_ortak as K

    imgs = K.liste_satirlari(liste)
    hata, n_kutu, eksik = [], 0, 0
    for lb in img2label_paths(imgs):
        if not os.path.exists(lb):
            eksik += 1
            continue
        for s in Path(lb).read_text(encoding="utf-8").splitlines():
            p = s.split()
            if not p:
                continue
            try:
                ok = len(p) == 5 and p[0] == "0" and all(0.0 <= float(x) <= 1.0 for x in p[1:]) and float(p[3]) > 0 \
                    and float(p[4]) > 0
            except ValueError:
                ok = False
            if not ok:
                hata.append(lb)
            n_kutu += 1
    return {"n_goruntu": len(imgs), "etiket_eksik": eksik, "ayristirma_hatasi": len(hata), "n_kutu": n_kutu,
            "hata_ornek": hata[:3]}


def kilit_sinamasi(liste: Path, yaml_yolu: Path) -> dict:
    """rakip_kos HARİCİ kilidi: harici_nedeni RED ve dilimleri_coz (--test-kilidi-ac ile bile) SystemExit."""
    import rakip_kos as RK

    out = {"harici_nedeni_liste": RK.harici_nedeni("masum", Path(liste)),
           "harici_nedeni_yaml": RK.harici_nedeni("masum", Path(yaml_yolu))}
    for bayrak in (False, True):
        try:
            RK.dilimleri_coz(argparse.Namespace(eval_listeler=f"masum={liste}", test_kilidi_ac=bayrak))
            out[f"dilimleri_coz_test_kilidi_ac_{bayrak}"] = "KABUL (KİLİT AÇIK!)"
        except SystemExit as e:
            out[f"dilimleri_coz_test_kilidi_ac_{bayrak}"] = "RED" if "HARİCİ" in str(e) else f"RED (başka neden): {e}"
    out["gecti"] = bool(out["harici_nedeni_liste"] and out["harici_nedeni_yaml"]) and all(
        out[f"dilimleri_coz_test_kilidi_ac_{b}"] == "RED" for b in (False, True))
    return out


def kuru(yaml_yolu=VARSAYILAN_YAML, tanim=VARSAYILAN_TANIM, kume=VARSAYILAN_KUME) -> dict:
    Kh = kume_hazirla(Path(yaml_yolu), Path(tanim), kume)
    et = etiket_denetle(Path(Kh["liste"]))
    ks = kilit_sinamasi(Path(Kh["liste"]), Path(yaml_yolu))
    sorun = list(Kh["sorun"])
    if et["etiket_eksik"] or et["ayristirma_hatasi"]:
        sorun.append(f"etiket eksik {et['etiket_eksik']} / ayrıştırma hatası {et['ayristirma_hatasi']}")
    if Kh["beklenen"].get("plaka") is not None and et["n_kutu"] != int(Kh["beklenen"]["plaka"]):
        sorun.append(f"kutu sayısı {et['n_kutu']} ≠ tanım plaka {Kh['beklenen']['plaka']}")
    if not ks["gecti"]:
        sorun.append(f"rakip_kos HARİCİ kilidi sınaması KALDI: {ks}")
    return {"zaman": O.simdi(), "kume": {k: v for k, v in Kh.items() if k != "sorun"}, "etiket": et, "kilit": ks,
            "sorun": sorun, "gecti": not sorun, "model_uygulandi": False}


# ───────────── bellek / süre sınaması (CCPD val görüntüsüyle; HARİCİ DEĞİL) ─────────────
def bellek_sinama(run: str = O.C4_C1_B0_RUNLAR[1], imgsz: int = IMGSZ_BIRINCIL, batchler=(16, 8, 4, 2, 1), n: int = 64,
                  runs: Path = O.RUNS, cikti: Path | None = None) -> dict:
    """Bir CCPD val görüntüsü (proxy_val_s0'ın ilk satırı) n kez listelenir; B0 s1 best.pt imgsz 1920'de her batch için
    model.val → tepe VRAM ve görüntü/s. HARİCİ verisine dokunulmaz (rakip_kos kilidi listeyi ayrıca sınar)."""
    import torch
    from ultralytics import YOLO
    import onay_degerlendir as OD
    import rakip_kos as RK
    import yaml

    if not torch.cuda.is_available():
        raise HariciHatasi("CUDA yok — bellek sınaması GPU'da yapılır (CPU'ya düşülmez)")
    rd = Path(runs) / run
    pv = OD.dev_liste(O.PROXY_YAML)
    ilk = next(x.strip() for x in pv.read_text(encoding="utf-8").splitlines() if x.strip())
    cikti = Path(cikti or (O.SONUCLAR / "_c4_bellek_sinama"))
    shutil.rmtree(cikti, ignore_errors=True)
    cikti.mkdir(parents=True)
    lp = cikti / "ccpd_val_tek_goruntu.txt"
    lp.write_text("\n".join([ilk] * n) + "\n", encoding="utf-8")
    if RK.test_nedeni("bellek", lp) or RK.harici_nedeni("bellek", lp):
        raise HariciHatasi("sınama listesi test/HARİCİ kilidine takıldı — yalnız CCPD val görüntüsü kullanılmalı")
    ay = OD.ayarlar_kosumdan(rd)
    veri = yaml.safe_load((rd / "data_kos.yaml").read_text(encoding="utf-8")) or {}
    dd = {k: v for k, v in veri.items() if k not in {"train", "val", "test"}}
    dd.update({"train": veri["train"], "val": str(lp)})
    dy = cikti / "data.yaml"
    dy.write_text(yaml.safe_dump(dd, allow_unicode=True, sort_keys=False), encoding="utf-8")
    sonuc = []
    for b in batchler:
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        t0 = time.time()
        try:
            YOLO(str(rd / "ul" / "train" / "weights" / "best.pt")).val(
                data=str(dy), split="val", imgsz=imgsz, batch=b, device="0", workers=4, project=str(cikti / "_ul"),
                name=f"b{b}", exist_ok=True, plots=False, save_json=False, verbose=False, quantize=ay["quantize"],
                rect=True)
            sn = time.time() - t0
            sonuc.append({"batch": b, "sigdi": True, "vram_tepe_mb": round(torch.cuda.max_memory_reserved() / 2**20),
                          "sure_sn": round(sn, 2), "img_s": round(n / sn, 1)})
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            sonuc.append({"batch": b, "sigdi": False})
    sigan = [x["batch"] for x in sonuc if x["sigdi"]]
    out = {"zaman": O.simdi(), "run": run, "imgsz": imgsz, "n": n, "goruntu": ilk, "gpu": torch.cuda.get_device_name(0),
           "quantize": ay["quantize"], "sonuclar": sonuc, "onerilen_batch_1920": max(sigan) if sigan else None,
           "not": "HARİCİ (CRPD) DEĞİL; tek CCPD val görüntüsü (720×1160) — CRPD 1920×1080'de süre/VRAM benzer ölçek "
                  "(Ek F §11.1b). Model çıktısı değer olarak kaydedilmez."}
    shutil.rmtree(cikti, ignore_errors=True)
    O.atomik_json(O.SONUCLAR / "c4-harici-bellek-sinama.json", out)
    return out


# ───────────── kilit / mühür ─────────────
def kilit_al(dizin: Path, bilgi: dict, devam_gerekce: str | None) -> Path:
    """O_EXCL kilit. Var ise: BASLADI + mühür yok + --devam gerekçesi + aynı plan/küme sha → devam (sayı sınırı yok,
    her devam günlüğe); aksi hâlde RED (tek sefer)."""
    dizin.mkdir(parents=True, exist_ok=True)
    kp = dizin / KILIT_ADI
    try:
        fd = os.open(kp, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({**bilgi, "durum": "BASLADI", "denemeler": [{"zaman": O.simdi(), "pid": os.getpid()}]}, f,
                      ensure_ascii=False, indent=2)
        return kp
    except FileExistsError:
        k = json.loads(kp.read_text(encoding="utf-8"))
        if k.get("durum") == "BASLADI" and not (dizin / "MUHUR.json").exists() and devam_gerekce:
            for x in ("plan_sha256", "kume_sha256", "ayar_sha256"):
                if k.get(x) != bilgi.get(x):
                    raise HariciHatasi(f"kesinti devamı AYNI plan/küme/ayarla yapılmalı ({x} farklı)")
            k["denemeler"].append({"zaman": O.simdi(), "pid": os.getpid(), "devam_gerekce": devam_gerekce})
            O.atomik_json(kp, k)
            return kp
        raise HariciHatasi(f"{kp.name}: HARİCİ açılışı zaten yapıldı/başladı (durum {k.get('durum')}, "
                           f"{len(k.get('denemeler', []))} deneme). Ek F §11.3: BİR KEZ (kesintide --devam; mühür varsa "
                           f"asla)")


def _salt_okunur(p: Path):
    os.chmod(p, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)


def _gz_kopya(kaynak: Path, hedef: Path):
    with open(kaynak, "rb") as fi, gzip.open(hedef, "wb") as fo:
        shutil.copyfileobj(fi, fo, 1 << 20)


def plan_kur(dondurma: Path, runs: Path = O.RUNS) -> dict:
    D = json.loads(Path(dondurma).read_text(encoding="utf-8"))
    if D.get("etap") != "c4" or not D.get("final_modeller"):
        raise HariciHatasi(f"{dondurma}: Ç4 dondurma kaydı değil ya da final_modeller boş")
    modeller = []
    for run, v in sorted(D["final_modeller"].items()):
        modeller.append({"run": run, "anahtar": v["anahtar"], "seed": v["seed"], "roller": v.get("roller"),
                         "best_pt": Path(runs) / run / "ul" / "train" / "weights" / "best.pt",
                         "beklenen_sha": v["best_pt_sha256"]})
    return {"dondurma": O._p(dondurma), "dondurma_sha256": O.sha256_dosya(Path(dondurma)), "modeller": modeller,
            "finalistler": D.get("finalistler")}


def degerlendir(a, runs: Path = O.RUNS, dizin: Path = DIZIN, degerlendir_fn=harici_degerlendir_fn, on_ucus_fn=None,
                gt_fn=None, ayar_fn=None) -> dict:
    import onay_degerlendir as OD

    t0 = time.time()
    izin = harici_kilidi_ac(a.ac)
    P = plan_kur(Path(a.dondurma), runs)
    for m in P["modeller"]:
        if not m["best_pt"].exists() or O.sha256_dosya(m["best_pt"]) != m["beklenen_sha"]:
            raise HariciHatasi(f"{m['run']}: best.pt yok ya da dondurma sha256'sından farklı — kilit alınmadı")
    Kh = kume_hazirla(Path(a.yaml), Path(a.tanim), a.kume)
    if Kh["sorun"]:
        raise HariciHatasi("küme denetimi KALDI: " + " | ".join(Kh["sorun"]))
    ou = (on_ucus_fn or (lambda: OD.on_ucus(runs, OD.ultralytics_degerlendir)))()
    if not ou.get("gecti"):
        raise HariciHatasi(f"ön-uçuş KALDI (|fark|={ou.get('fark')}) — kilit alınmadı, HARİCİ'ye dokunulmadı")
    imgszler = (IMGSZ_BIRINCIL, IMGSZ_IKINCIL)
    batch = {IMGSZ_BIRINCIL: a.batch_1920, IMGSZ_IKINCIL: a.batch_640}
    bilgi = {"tur": "Ç4 HARİCİ açılışı (Ek F §11.3)", "ek_f_sha256": izin.ek_f_sha, "izin_zaman": izin.zaman,
             "kod_sha256": O.sha256_dosya(Path(__file__)), "dondurma": P["dondurma"],
             "dondurma_sha256": P["dondurma_sha256"],
             "plan_sha256": O.sha256_metin(json.dumps([[m["run"], m["beklenen_sha"]] for m in P["modeller"]])),
             "kume_sha256": Kh["sha256"], "kume": {k: v for k, v in Kh.items() if k != "sorun"},
             "ayar_sha256": O.sha256_metin(json.dumps({"imgsz": imgszler, "batch_baslangic": batch}, sort_keys=True)),
             "modeller": [m["run"] for m in P["modeller"]]}
    kp = kilit_al(dizin, bilgi, getattr(a, "devam", None))
    ara = dizin / "_ara"
    ara.mkdir(parents=True, exist_ok=True)
    gp = dizin / f"gt_{a.kume}.json.gz"
    if not gp.exists():
        (gt_fn or OD.gt_yaz)(Path(Kh["liste"]), gp)
    fn = functools.partial(degerlendir_fn, izin=izin)
    ayar_fn = ayar_fn or OD.ayarlar_kosumdan
    sonuclar, yeniden, dosyalar = {}, [], {gp.name: gp}

    def ilerleme(i, run):
        if getattr(a, "progress_out", None):
            O.atomik_json(Path(a.progress_out), {"adim": i, "toplam": len(P["modeller"]), "son_model": run,
                                                 "gecen_sn": round(time.time() - t0, 1)})
    ilerleme(0, None)
    for i, m in enumerate(P["modeller"], start=1):
        run = m["run"]
        ap, md = ara / f"{run}.json", dizin / run
        if ap.exists():
            A = json.loads(ap.read_text(encoding="utf-8"))
            if A.get("best_pt_sha256") != m["beklenen_sha"] or any(f"imgsz_{x}" not in A for x in imgszler):
                raise HariciHatasi(f"{run}: ara kayıt plana uymuyor — elle incele")
            sonuclar[run] = A
            yeniden.append(run)
            for pp in md.glob("preds_*.json.gz"):
                dosyalar[f"{run}/{pp.name}"] = pp
            ilerleme(i, run)
            continue
        if md.exists():
            shutil.rmtree(md)  # yarım kalmış (ara kaydı yazılmamış) model artığı
        md.mkdir(parents=True)
        if O.sha256_dosya(m["best_pt"]) != m["beklenen_sha"]:
            raise HariciHatasi(f"{run}: best.pt değerlendirme sırasında değişti — DUR")
        rd = Path(runs) / run
        A = {"run": run, "anahtar": m["anahtar"], "seed": m["seed"], "roller": m["roller"],
             "best_pt_sha256": m["beklenen_sha"], "zaman": O.simdi()}
        for imgsz in imgszler:
            ay = {**ayar_fn(rd), "imgsz": imgsz, "batch": batch[imgsz]}
            r, ay2 = batch_dusurerek(fn, ay, m["best_pt"], Path(Kh["liste"]), rd / "data_kos.yaml", md, a.kume)
            pp = md / f"preds_{a.kume}_{imgsz}.json.gz"
            if r.get("predictions_dosyasi") and Path(r["predictions_dosyasi"]).exists():
                _gz_kopya(Path(r["predictions_dosyasi"]), pp)
            elif r.get("predictions") is not None:
                with gzip.open(pp, "wt", encoding="utf-8") as f:
                    json.dump(r["predictions"], f)
            if pp.exists():
                dosyalar[f"{run}/{pp.name}"] = pp
            A[f"imgsz_{imgsz}"] = {a.kume: {**{k: float(r[k]) for k in METRIKLER}, "n_liste": Kh["n"],
                                            "n_degerlendirilen": r.get("n_degerlendirilen"),
                                            "alt_kumeler": r.get("alt_kumeler") or {}, "batch": r["batch"],
                                            "batch_denemeleri": r.get("batch_denemeleri", []),
                                            "rect": True, "quantize": ay2["quantize"]}}
            shutil.rmtree(md / "_ul", ignore_errors=True)
        for y in md.glob("data_*.yaml"):
            y.unlink()
        O.atomik_json(ap, A)
        sonuclar[run] = A
        ilerleme(i, run)
    uyari = [f"{r}/{k}: liste {v[a.kume]['n_liste']} ≠ değerlendirilen {v[a.kume]['n_degerlendirilen']}"
             for r, A in sonuclar.items() for k, v in A.items() if k.startswith("imgsz_")
             if v[a.kume].get("n_degerlendirilen") not in (None, v[a.kume]["n_liste"])]
    sp = dizin / SONUC_ADI
    O.atomik_json(sp, {"zaman": O.simdi(), "kume": bilgi["kume"], "on_ucus": ou,
                       "imgsz_birincil": IMGSZ_BIRINCIL, "imgsz_ikincil": IMGSZ_IKINCIL,
                       "plan": {k: v for k, v in P.items() if k != "modeller"} | {
                           "modeller": [{k: (str(v) if isinstance(v, Path) else v) for k, v in m.items()}
                                        for m in P["modeller"]]},
                       "arizada_yeniden_kullanilan": yeniden, "sayim_uyarilari": uyari, "modeller": sonuclar})
    dosyalar[sp.name] = sp
    for p in sorted(ara.glob("*.json")):
        dosyalar[f"_ara/{p.name}"] = p
    muhur = {"zaman": O.simdi(), "sure_sn": round(time.time() - t0, 1), **{k: v for k, v in bilgi.items()},
             "dosyalar": {k: O.sha256_dosya(v) for k, v in sorted(dosyalar.items())}}
    mp = dizin / "MUHUR.json"
    O.atomik_json(mp, muhur)
    for p in list(dosyalar.values()) + [mp]:
        _salt_okunur(p)
    k = json.loads(kp.read_text(encoding="utf-8"))
    k.update({"durum": "BITTI", "bitis": O.simdi(), "muhur_sha256": O.sha256_dosya(mp)})
    O.atomik_json(kp, k)
    return {"muhur": O._p(mp), "n_model": len(sonuclar), "sure_sn": muhur["sure_sn"], "sayim_uyarilari": uyari,
            "arizada_yeniden_kullanilan": yeniden}


def muhur_dogrula(dizin: Path = DIZIN) -> dict:
    mp = Path(dizin) / "MUHUR.json"
    if not mp.exists():
        raise HariciHatasi(f"mühür yok: {mp}")
    M = json.loads(mp.read_text(encoding="utf-8"))
    bozuk = [k for k, h in M["dosyalar"].items() if not (Path(dizin) / k).exists()
             or O.sha256_dosya(Path(dizin) / k) != h]
    return {"gecti": not bozuk, "bozuk": bozuk, "zaman": M["zaman"]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    def ortak(p):
        p.add_argument("--yaml", default=str(VARSAYILAN_YAML))
        p.add_argument("--tanim", default=str(VARSAYILAN_TANIM))
        p.add_argument("--kume", default=VARSAYILAN_KUME)
    k = sp.add_parser("kuru")
    ortak(k)
    b = sp.add_parser("bellek-sinama")
    b.add_argument("--run", default=O.C4_C1_B0_RUNLAR[1])
    b.add_argument("--imgsz", type=int, default=IMGSZ_BIRINCIL)
    b.add_argument("--batchler", default="16,8,4,2,1")
    b.add_argument("--n", type=int, default=64)
    d = sp.add_parser("degerlendir")
    ortak(d)
    d.add_argument("--ac", action="store_true", help="HARİCİ KİLİDİNİ AÇ (Ek F mühürü gerekir). Bu bayrak olmadan açılmaz.")
    d.add_argument("--dondurma", default=str(O.C4_DONDURMA_YOLU))
    d.add_argument("--batch-1920", type=int, default=VARS_BATCH[IMGSZ_BIRINCIL])
    d.add_argument("--batch-640", type=int, default=VARS_BATCH[IMGSZ_IKINCIL])
    d.add_argument("--devam", default=None, help="kesinti devamı gerekçesi (kilit BASLADI + mühür yok)")
    d.add_argument("--metrics-out", default=None)
    d.add_argument("--progress-out", default=None)
    sp.add_parser("muhur-dogrula")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "kuru":
            r = kuru(Path(a.yaml), Path(a.tanim), a.kume)
            O.atomik_json(O.SONUCLAR / "c4-harici-kuru.json", r)
            print(json.dumps(r, ensure_ascii=False, indent=1))
            return 0 if r["gecti"] else 2
        if a.cmd == "bellek-sinama":
            r = bellek_sinama(a.run, a.imgsz, tuple(int(x) for x in a.batchler.split(",")), a.n)
            print(json.dumps(r, ensure_ascii=False, indent=1))
            return 0
        if a.cmd == "degerlendir":
            r = degerlendir(a)
            if a.metrics_out:
                O.atomik_json(Path(a.metrics_out), {"n_model": r["n_model"], "sure_sn": r["sure_sn"],
                                                    "toplam_sn": r["sure_sn"],
                                                    "sayim_uyari_n": len(r["sayim_uyarilari"]),
                                                    "muhur_sha256": O.sha256_dosya(DIZIN / "MUHUR.json")})
            print(f"MÜHÜRLENDİ: {r['muhur']} ({r['n_model']} model) — değerler BASILMAZ "
                  f"(k4_karar.py --calisma c4 istatistik).")
            return 0
        r = muhur_dogrula()
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r["gecti"] else 2
    except HariciHatasi as e:
        print(f"HARİCİ DUR: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
