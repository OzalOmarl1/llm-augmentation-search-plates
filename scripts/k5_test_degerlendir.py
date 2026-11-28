# -*- coding: utf-8 -*-
"""
k5_test_degerlendir.py — Ek D: K5 TEST AÇILIŞI. Dondurulmuş modelleri CCPD2019 resmî test (hepsi + 6 alt küme) ve
CCPD2020 resmî test üzerinde BİR KEZ değerlendirir. (makale için sonradan eklendi — deney-gelistirici, 2026-10-11)
GPU işidir; ŞEF koşturur. Ek D §5: test açılışı Ç3 (Ek E) bitene kadar ERTELENMİŞTİR.

TEST KİLİDİ: rakip_kos.test_nedeni her listeyi denetler. Test listesi YALNIZ bu betikte, YALNIZ `degerlendir
--k5-test-ac` bayrağıyla ve Ek D dosyasının sha256'sı yanındaki .sha256 dosyasıyla eşleşiyorsa açılır (TestIzni;
değerlendirme sırasında her test çağrısında Ek D yeniden doğrulanır). rakip_kos.py, onay_degerlendir.py ve
b1g_ccpd2020_val.py test listesini REDDETMEYE devam eder (değiştirilmediler).

Alt komutlar
  kur      CCPD2019 test bölümlerini ccpd_to_yolo.py'nin MEVCUT `kur --test` yoluyla kurar (test, test_blur, …,
           test_tilt → lists/<b>.txt + yaml/KILITLI_<b>.yaml); CCPD2020 test eksikse `ccpd2020-kur --bolumler test
           --test`. Zaten kuruluysa (liste + KILITLI yaml + rapor tam) YENİDEN KURMAZ. `kur` yan etkisi olarak
           geliştirme yaml'larını (proxy_s0, dev_*, full_s0) yeni zaman damgasıyla yeniden yazar; koşum kayıtları bu
           yaml'ların sha256'sını tuttuğu için bu betik onları kur'dan önceki BAYTLARINA ve mtime'ına geri yükler.
           Görüntü sayıları raporlanır. Model UYGULANMAZ.
  degerlendir [--kuru] --k5-test-ac [--calismalar C1,C2,C3] [--dondurma C3=yol] [--eksik-calisma-gerekce ".."]
           1) test izni (bayrak + Ek D sha)  2) plan (eksik → DUR)  3) best.pt sha256  4) liste denetimi (sha256 =
           kurulum raporu; her alt küme listesi = test listesinin o önekli alt kümesi)  5) ön-uçuş (bu betiğin
           değerlendirme fonksiyonuyla B0 s1 val_blur_s0, |fark| ≤ 1e-6)  6) KİLİT sonuclar/test/KILIT_K5.json
           (O_EXCL; ikinci çağrı reddedilir)  7) her model × {ccpd2019_test, ccpd2020_test} BİR kez
           8) sonuclar/test/k5_sonuclari.json + preds  9) MÜHÜR sonuclar/test/MUHUR.json.
           --kuru: 2–4 (+ küme boyutları + süre tahmini); model YÜKLENMEZ, test izni gerekmez, kilit alınmaz.
  analiz   Ek D §3 (+ §5 / Ek E §5.3) K5 ailesi → sonuclar/test/k5_istatistik.json (mühür doğrulanır).
  muhur-dogrula

ALT KÜMELER: CCPD2019 resmî test.txt = 6 alt kümenin (blur, challenge, db, fn, rotate, tilt) birleşimidir (141 982).
Her görüntü BİR kez değerlendirilir (test listesi tek geçiş); alt küme metrikleri aynı geçişin görüntü başına
istatistiklerinden, Ultralytics'in aynı DetMetrics.process/ap_per_class yoluyla hesaplanır (k5_ortak.StatYakalayici).
Tüm görüntüler 720×1160 (ccpd_dogrulama.json) → rect toplu-iş biçimi alt küme ayrı koşulsa da aynıdır. Eşdeğerlik
val verisinde duman ile sınanır (bkz. --duman-esdegerlik). Ek D §2'deki "base-test" ve "weather" resmî test.txt'de
YOKTUR (ccpd_base yalnız train/val'de; ccpd_weather bu projede geliştirme/onay dilimi) → kurulmaz; sapma kayda geçer.
"""
from __future__ import annotations

import argparse
import functools
import json
import os
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI))
import k4_ortak as O  # noqa: E402
import k5_ortak as K  # noqa: E402

DIZIN = O.SONUCLAR / "test"
KILIT_ADI = "KILIT_K5.json"
SONUC_ADI = "k5_sonuclari.json"
ISTATISTIK_ADI = "k5_istatistik.json"
YOLO = O.WS / "data" / "yolo"
RESMI = O.WS / "data" / "splits" / "ccpd_official"
RESMI_2020 = O.WS / "data" / "splits" / "ccpd2020_official"
ALT = ("blur", "challenge", "db", "fn", "rotate", "tilt")
TEST_BOLUMLERI = ("test",) + tuple(f"test_{x}" for x in ALT)
KUME_2019 = "ccpd2019_test"
KUME_2020 = "ccpd2020_test"
EK_D_SAPMA = ("Ek D §2 alt küme listesinde 'base-test' ve 'weather' geçer; ancak resmî CCPD2019 test.txt (141 982) = "
              "ccpd_blur ∪ challenge ∪ db ∪ fn ∪ rotate ∪ tilt (6 alt küme, hepsi test.txt içinde). ccpd_base resmî "
              "bölmede yalnız train/val'dedir; ccpd_weather bu projede geliştirme/onay dilimi (weather_dev, "
              "onay_weather_s1) olarak SEÇİMDE kullanıldı → test sayılamaz. Uygulanan: test.txt + 6 alt küme "
              "(ccpd_to_yolo.py kur --test yolunun kurduğu küme).")


class _TestIzni:
    """Yalnız test_kilidi_ac() üretir. Değerlendirme fonksiyonu her test çağrısında yeniden doğrular."""
    __slots__ = ("ek_d", "ek_d_sha", "zaman", "_jeton")


_JETON = object()


def test_kilidi_ac(bayrak: bool, ek_d: Path = K.EK_D) -> _TestIzni:
    if not bayrak:
        raise K.K5Hatasi("TEST KİLİDİ: --k5-test-ac verilmedi — test listeleri açılmaz")
    sha = K.ek_d_dogrula(ek_d)
    iz = _TestIzni()
    iz.ek_d, iz.ek_d_sha, iz.zaman, iz._jeton = Path(ek_d), sha, O.simdi(), _JETON
    return iz


def test_izni_denetle(izin, neden: str):
    if not isinstance(izin, _TestIzni) or getattr(izin, "_jeton", None) is not _JETON:
        raise K.K5Hatasi(f"TEST KİLİDİ: test listesi izinsiz istendi ({neden}) — yalnız k5_test_degerlendir.py "
                         "degerlendir --k5-test-ac")
    if K.ek_d_dogrula(izin.ek_d) != izin.ek_d_sha:
        raise K.K5Hatasi("TEST KİLİDİ: Ek D değerlendirme sırasında değişti — DUR")


def k5_degerlendir_fn(model_pt, liste, data_kos, ayar, cikti, ad, izin=None, kayit_listesi=None):
    """onay_degerlendir.ultralytics_degerlendir ile AYNI model.val çağrısı; farklar: (a) test listesi yalnız geçerli
    _TestIzni ile, (b) görüntü başına istatistik yakalanır → alt küme metrikleri, (c) predictions.json belleğe
    alınmaz, dosya yolu döner (tek_sefer gz'ye akıtır)."""
    import yaml
    import torch
    from ultralytics import YOLO
    import rakip_kos as RK

    if not torch.cuda.is_available():
        raise K.K5Hatasi("CUDA yok — K5 değerlendirmesi CPU'ya DÜŞÜRÜLMEZ (onay ile aynı FP16/GPU ayarı)")
    neden = RK.test_nedeni(ad, liste)
    if neden:
        test_izni_denetle(izin, neden)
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
    print(f"[{O.simdi()}] {ad}: {Path(model_pt).parents[3].name} cihaz=cuda:{ayar['device']} "
          f"({torch.cuda.get_device_name(0)})", flush=True)
    with K.StatYakalayici() as y:
        r = YOLO(str(model_pt)).val(data=str(dy), split="val", imgsz=ayar["imgsz"], batch=ayar["batch"],
                                    device=ayar["device"], workers=ayar["workers"], project=str(cikti / "_ul"),
                                    name=ad, exist_ok=True, plots=False, save_json=True, verbose=False,
                                    quantize=ayar["quantize"], rect=True)
    d = r.results_dict
    out = {"mAP50": float(d["metrics/mAP50(B)"]), "mAP50_95": float(d["metrics/mAP50-95(B)"]),
           "precision": float(d["metrics/precision(B)"]), "recall": float(d["metrics/recall(B)"]),
           "n_degerlendirilen": len(y.kayitlar)}
    hepsi = K.alt_kume_metrikleri(y.kayitlar, lambda _n: "hepsi", names).get("hepsi", {})
    fark = max(abs(hepsi.get(k, float("nan")) - out[k]) for k in K.METRIKLER) if hepsi else float("nan")
    if not (fark <= 1e-9):
        raise K.K5Hatasi(f"{ad}: yakalanan istatistiklerden yeniden hesap Ultralytics sonucundan farklı ({fark})")
    out["turetme_fark"] = fark
    if kayit_listesi is not None:  # yalnız duman: görüntü başına kayıtlar dışarı (iç içe yakalayıcı KULLANILMAZ —
        kayit_listesi.extend(y.kayitlar)  # dış yakalayıcı alt_kume_metrikleri'nin update_stats çağrılarını da görür)
    alt = K.alt_kume_metrikleri(y.kayitlar, K.onek_anahtari, names)
    out["alt_kumeler"] = alt if len(alt) > 1 else {}
    pj = Path(r.save_dir) / "predictions.json"
    out["predictions_dosyasi"] = str(pj) if pj.exists() else None
    return out


# ───────────── kur ─────────────
def _say(p: Path) -> int | None:
    return len(K.liste_satirlari(p)) if Path(p).exists() else None


def kurulum_durumu(yolo: Path = YOLO, resmi: Path = RESMI, resmi_2020: Path = RESMI_2020) -> dict:
    R = json.loads((yolo / "kurulum_raporu.json").read_text(encoding="utf-8")) if (yolo / "kurulum_raporu.json").exists() else {}
    R2 = (json.loads((yolo / "ccpd2020_kurulum_raporu.json").read_text(encoding="utf-8"))
          if (yolo / "ccpd2020_kurulum_raporu.json").exists() else {})
    out = {"ccpd2019": {}, "ccpd2020": {}}
    for b in TEST_BOLUMLERI:
        resmi_ad = "test" if b == "test" else f"ccpd_{b[5:]}"
        r = R.get(b) or {}
        e = {"resmi_liste": _say(resmi / f"{resmi_ad}.txt"), "yolo_liste": _say(yolo / "lists" / f"{b}.txt"),
             "yaml": (yolo / "yaml" / f"KILITLI_{b}.yaml").exists(), "rapor_yazilan": r.get("yazilan"),
             "rapor_atlanan": r.get("atlanan"), "rapor_sha256": r.get("liste_sha256")}
        e["kurulu"] = bool(e["yaml"] and e["yolo_liste"] is not None and e["yolo_liste"] == e["resmi_liste"]
                           and r and not r.get("atlanan"))
        out["ccpd2019"][b] = e
    r = R2.get("ccpd2020_test") or {}
    e = {"resmi_liste": _say(resmi_2020 / "test.txt"), "yolo_liste": _say(yolo / "lists" / "ccpd2020_test.txt"),
         "yaml": (yolo / "yaml" / "KILITLI_ccpd2020_test.yaml").exists(), "rapor_yazilan": r.get("yazilan"),
         "rapor_atlanan": r.get("atlanan"), "rapor_sha256": r.get("liste_sha256")}
    e["kurulu"] = bool(e["yaml"] and e["yolo_liste"] is not None and e["yolo_liste"] == e["resmi_liste"]
                       and r and not r.get("atlanan"))
    out["ccpd2020"]["ccpd2020_test"] = e
    return out


def _ccpd_to_yolo_main(argv):
    import ccpd_to_yolo as CY
    return CY.main(argv)


def kur(yolo: Path = YOLO, kur_fn=_ccpd_to_yolo_main, resmi: Path = RESMI, resmi_2020: Path = RESMI_2020) -> dict:
    t0 = time.time()
    once = kurulum_durumu(yolo, resmi, resmi_2020)
    out = {"zaman": O.simdi(), "once": once, "yapilan": [], "geri_yuklenen_yaml": [], "ek_d_sapma": EK_D_SAPMA}
    yd = yolo / "yaml"
    if not all(v["kurulu"] for v in once["ccpd2019"].values()):
        rp = yolo / "kurulum_raporu.json"
        bak = rp.with_name(rp.name + ".k5_oncesi.bak")
        if rp.exists() and not bak.exists():
            shutil.copy2(rp, bak)
        anlik = {p.name: (p.read_bytes(), p.stat().st_mtime) for p in yd.glob("*.yaml")
                 if not p.name.upper().startswith("KILITLI_")}
        rc = kur_fn(["kur", "--test", "--bolumler", ",".join(TEST_BOLUMLERI)])
        out["yapilan"].append({"komut": "ccpd_to_yolo.py kur --test --bolumler " + ",".join(TEST_BOLUMLERI), "rc": rc})
        for ad, (bayt, mt) in anlik.items():  # geliştirme yaml'larını kur'dan önceki baytlarına geri yükle
            p = yd / ad
            if not p.exists() or p.read_bytes() != bayt:
                p.write_bytes(bayt)
                os.utime(p, (mt, mt))
                out["geri_yuklenen_yaml"].append(ad)
        yeni = [p.name for p in yd.glob("*.yaml") if not p.name.upper().startswith("KILITLI_") and p.name not in anlik]
        if yeni:
            out["uyari_yeni_yaml"] = yeni
    if not once["ccpd2020"]["ccpd2020_test"]["kurulu"]:
        rc = kur_fn(["ccpd2020-kur", "--bolumler", "test", "--test"])
        out["yapilan"].append({"komut": "ccpd_to_yolo.py ccpd2020-kur --bolumler test --test", "rc": rc})
    out["sonra"] = kurulum_durumu(yolo, resmi, resmi_2020)
    out["hepsi_kurulu"] = all(v["kurulu"] for g in out["sonra"].values() for v in g.values())
    out["sure_sn"] = round(time.time() - t0, 1)
    return out


# ───────────── kümeler ─────────────
def kumeler_hazirla(yolo: Path = YOLO, kuru: bool = False) -> dict:
    """K5 kümeleri + denetimler. kuru=True: kurulmamış küme DUR değil, resmî sayıyla raporlanır."""
    du = kurulum_durumu(yolo)
    kumeler, sorun = {}, []
    tanim = {KUME_2019: ("test", du["ccpd2019"]["test"]), KUME_2020: ("ccpd2020_test", du["ccpd2020"]["ccpd2020_test"])}
    for kad, (b, e) in tanim.items():
        yp = yolo / "yaml" / f"KILITLI_{b}.yaml"
        if not e["kurulu"]:
            sorun.append(f"{kad}: kurulu değil ({e})")
            kumeler[kad] = {"yaml": O._p(yp), "liste": None, "n": e["resmi_liste"], "sha256": None, "kurulu": False}
            continue
        lp = K.yaml_liste(yp)
        sha = O.sha256_dosya(lp)
        if e["rapor_sha256"] and sha != e["rapor_sha256"]:
            sorun.append(f"{kad}: liste sha256 {sha} ≠ kurulum raporu {e['rapor_sha256']}")
        kumeler[kad] = {"yaml": O._p(yp), "liste": str(lp), "n": e["yolo_liste"], "sha256": sha, "kurulu": True,
                        "resmi_n": e["resmi_liste"]}
    if kumeler[KUME_2019]["kurulu"]:
        tum = [Path(x).name for x in K.liste_satirlari(Path(kumeler[KUME_2019]["liste"]))]
        alt_n = {}
        for x in ALT:
            lp = yolo / "lists" / f"test_{x}.txt"
            beklenen = {n for n in tum if n.startswith(f"ccpd_{x}__")}
            gor = {Path(s).name for s in K.liste_satirlari(lp)} if lp.exists() else set()
            alt_n[f"ccpd_{x}"] = len(beklenen)
            if gor != beklenen:
                sorun.append(f"test_{x}: alt küme listesi ({len(gor)}) ≠ test listesinin ccpd_{x}__ önekli kısmı "
                             f"({len(beklenen)})")
        diger = [n for n in tum if n.split("__")[0] not in {f"ccpd_{x}" for x in ALT}]
        if diger:
            sorun.append(f"test listesinde 6 alt küme dışında {len(diger)} görüntü: {diger[:3]}")
        kumeler[KUME_2019]["alt_kume_n"] = alt_n
    if sorun and not kuru:
        raise K.K5Hatasi("küme denetimi KALDI: " + " | ".join(sorun))
    return {"kumeler": kumeler, "sorunlar": sorun, "ek_d_sapma": EK_D_SAPMA}


# ───────────── değerlendir ─────────────
def degerlendir(a, runs: Path = O.RUNS, dizin: Path = DIZIN, degerlendir_fn=k5_degerlendir_fn, on_ucus_fn=None,
                kumeler_fn=kumeler_hazirla, ek_d: Path = K.EK_D) -> dict:
    izin = None
    if not a.kuru:
        izin = test_kilidi_ac(a.k5_test_ac, ek_d)  # bayrak + Ek D sha; yoksa DUR (kilit alınmadı)
    ek_d_sha = K.ek_d_dogrula(ek_d)
    plan = K.cli_plan(a, runs, kuru=a.kuru)
    sha = K.sha_denetle(plan, kati=not a.kuru)
    KH = kumeler_fn(kuru=a.kuru)
    kumeler = KH["kumeler"]
    n_img = sum(int(v["n"] or 0) for v in kumeler.values())
    ozet = {"ek_d_sha256": ek_d_sha, "plan": K.plan_ozeti(plan, sha), "kumeler": kumeler, "sorunlar": KH["sorunlar"],
            "ek_d_sapma": KH["ek_d_sapma"],
            "sure_tahmini": K.sure_tahmini(n_img, len(kumeler), len(plan["modeller"])),
            "kilit_var": (dizin / KILIT_ADI).exists()}
    if a.kuru:
        ozet["kuru"] = True
        return ozet
    import onay_degerlendir as OD

    fn = functools.partial(degerlendir_fn, izin=izin)
    ou = on_ucus_fn or (lambda: OD.on_ucus(runs, functools.partial(degerlendir_fn, izin=None)))
    bilgi = {"tur": "K5 test", "ek_d_sha256": ek_d_sha, "ek_e_sha256": K.ek_e_sha(), "test_izni_zaman": izin.zaman,
             "kod_sha256": {"k5_test_degerlendir.py": O.sha256_dosya(Path(__file__)),
                            "k5_ortak.py": O.sha256_dosya(Path(K.__file__))},
             "dondurmalar": {c: {"yol": v["dondurma"], "sha256": v["dondurma_sha256"]}
                             for c, v in plan["calismalar"].items()},
             "eksik_calisma_gerekce": plan.get("eksik_calisma_gerekce"),
             "atlanan_calismalar": plan["atlanan_calismalar"], "ek_d_sapma": KH["ek_d_sapma"],
             "alt_kume_yontemi": "tek geçiş + görüntü başına istatistikten DetMetrics.process (k5_ortak)"}
    kum = {k: {x: v[x] for x in ("yaml", "liste", "n", "sha256", "alt_kume_n") if x in v} for k, v in kumeler.items()}
    return K.tek_sefer(dizin=dizin, kilit_adi=KILIT_ADI, sonuc_adi=SONUC_ADI, plan=plan, kumeler=kum,
                       degerlendir_fn=fn, on_ucus_fn=ou, bilgi=bilgi, ariza_gerekce=a.ariza_yeniden, runs=runs,
                       ilerleme_yolu=getattr(a, 'progress_out', None))


# ───────────── analiz ─────────────
AGIRLIKSIZ = "_agirliksiz_ort_6_alt_kume"


def analiz(dizin: Path = DIZIN, cikti: Path | None = None) -> dict:
    md = K.muhur_dogrula(dizin)
    if not md["gecti"]:
        raise K.K5Hatasi(f"mühür bozuk: {md['bozuk']}")
    S = json.loads((dizin / SONUC_ADI).read_text(encoding="utf-8"))
    alt_adlar = sorted({a for A in S["modeller"].values()
                        for a in (A["kumeler"].get(KUME_2019, {}).get("alt_kumeler") or {})})
    for A in S["modeller"].values():  # ağırlıksız ortalama (Ek D §3) — yalnız bellekte, mühürlü dosyaya yazılmaz
        ak = A["kumeler"].get(KUME_2019, {}).get("alt_kumeler") or {}
        if ak and len(ak) == len(alt_adlar):
            ak[AGIRLIKSIZ] = {m: sum(ak[x][m] for x in alt_adlar) / len(alt_adlar) for m in K.METRIKLER}
    kumeler = [KUME_2019, KUME_2020]
    out = {"zaman": O.simdi(), "kaynak": O._p(dizin / SONUC_ADI), "muhur_zaman": md["zaman"],
           "on_kayit": "Ek D §3 + §5 / Ek E §5.3: K5 test ailesi — her çalışmada finalist-rakip vs B0 (Ç3: A3 vs B0 ve "
                       "A3 vs B2) × {CCPD2019 test hepsi, CCPD2020 test}, eşleştirilmiş t (n=5, df 4), TEK Holm "
                       "ailesi, iki yönlü; anlamlı = Holm p < 0.05. Birincil metrik mAP50-95; mAP50 ikincil metrik "
                       "(ayrı Holm). Alt kümeler ve ağırlıksız ortalama betimsel (düzeltilmemiş). T-tam betimsel. "
                       "İki tarafı aynı varyanta çözülen çift atlanır.",
           "aile_birincil": K.aile_analizi(S, "k5_ciftler", kumeler, K.BIRINCIL, "K5 test (mAP50-95)"),
           "aile_ikincil_metrik": K.aile_analizi(S, "k5_ciftler", kumeler, K.IKINCIL, "K5 test (mAP50; ikincil)"),
           "betimsel": {k: {m: K.grup_betimsel(S, k, m) for m in K.METRIKLER} for k in kumeler},
           "alt_kumeler_betimsel": {}, "ek_d_sapma": EK_D_SAPMA, "sayim_uyarilari": S.get("sayim_uyarilari", []),
           "not": "Hiçbir test sonucu seçimi, kartı veya K5 çıkışını değiştirmez (Ek D §3)."}
    for alt in alt_adlar + [AGIRLIKSIZ]:
        out["alt_kumeler_betimsel"][alt] = {
            m: {"gruplar": K.grup_betimsel(S, KUME_2019, m, alt),
                "eslestirilmis_duzeltilmemis": K.betimsel_cift_analizi(S, "k5_ciftler", KUME_2019, m, alt)}
            for m in (K.BIRINCIL, K.IKINCIL)}
    O.atomik_json(cikti or (dizin / ISTATISTIK_ADI), out)
    return out


# ───────────── duman: alt küme türetme eşdeğerliği (TEST OLMAYAN val listesiyle) ─────────────
def duman_esdegerlik(liste: Path, cikti: Path, run: str = O.B0_PROXY_RUNLAR[1], runs: Path = O.RUNS) -> dict:
    """Bir val listesini iki yarıya böler; (a) bütün liste tek geçiş → yarıların metrikleri türetilir, (b) her yarı
    ayrı geçiş. |a − b| raporlanır. Test listesi verilirse test_nedeni → izinsiz → DUR."""
    import onay_degerlendir as OD

    satir = K.liste_satirlari(liste)
    yari = len(satir) // 2
    cikti = Path(cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    la, lb = cikti / "yari_a.txt", cikti / "yari_b.txt"
    la.write_text("\n".join(satir[:yari]) + "\n", encoding="utf-8")
    lb.write_text("\n".join(satir[yari:]) + "\n", encoding="utf-8")
    a_adlar = {Path(x).name for x in satir[:yari]}
    rd = Path(runs) / run
    ay = OD.ayarlar_kosumdan(rd)
    pt = K.best_pt(runs, run)
    import yaml
    from ultralytics.utils.metrics import DetMetrics  # noqa: F401
    t0 = time.time()
    # (a) tek geçiş + türetme (anahtar: yarı a / b)
    import torch  # noqa: F401
    res = {}
    kayit = []
    tum = k5_degerlendir_fn(pt, liste, rd / "data_kos.yaml", ay, cikti / "a", "duman_tum", kayit_listesi=kayit)
    names = (yaml.safe_load((rd / "data_kos.yaml").read_text(encoding="utf-8")) or {}).get("names") or {0: "plate"}
    turet = K.alt_kume_metrikleri(kayit, lambda n: "a" if Path(n).name in a_adlar else "b", names)
    ra = k5_degerlendir_fn(pt, la, rd / "data_kos.yaml", ay, cikti / "b", "duman_yari_a")
    rb = k5_degerlendir_fn(pt, lb, rd / "data_kos.yaml", ay, cikti / "b", "duman_yari_b")
    for g, r in (("a", ra), ("b", rb)):
        res[g] = {m: {"turetilen": turet[g][m], "ayri_gecis": r[m], "fark": abs(turet[g][m] - r[m])}
                  for m in K.METRIKLER}
        res[g]["n"] = {"turetilen": turet[g]["n_goruntu"], "ayri_gecis": r["n_degerlendirilen"]}
    mf = max(v["fark"] for g in res.values() for k, v in g.items() if k != "n")
    out = {"zaman": O.simdi(), "liste": str(liste), "run": run, "n": len(satir), "tum_mAP50_95": tum["mAP50_95"],
           "tum_turetme_fark": tum["turetme_fark"], "yarilar": res, "max_fark": mf, "sure_sn": round(time.time() - t0, 1),
           "n_kayit_tum": len(kayit), "n_tekil_tum": len({k["im_name"] for k in kayit}),
           "not": "fark ≠ 0 ise kaynak FP16 toplu-iş bileşimi (aynı görüntü farklı toplu-işte); alt küme ayrı geçişte de "
                  "toplu-iş bileşimi değişeceğinden bu, yöntem değil sayısal gürültü düzeyidir."}
    shutil.rmtree(cikti / "a", ignore_errors=True)
    shutil.rmtree(cikti / "b", ignore_errors=True)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("kur")
    d = sp.add_parser("degerlendir")
    K.cli_ortak_argumanlar(d)
    d.add_argument("--k5-test-ac", action="store_true",
                   help="K5 TEST KİLİDİNİ AÇ (yalnız Ek D sha256 doğrulanırsa). Bu bayrak olmadan test açılmaz.")
    sp.add_parser("analiz")
    sp.add_parser("muhur-dogrula")
    du = sp.add_parser("duman-esdegerlik", help="alt küme türetme ≡ ayrı geçiş (YALNIZ test olmayan val listesiyle)")
    du.add_argument("--yaml", default=str(K.YAML_DIZINI / "dev_val_blur_s0.yaml"))
    du.add_argument("--cikti", required=True)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "kur":
            r = kur()
            O.atomik_json(DIZIN / "k5_kurulum.json", r)
            print(json.dumps({k: r[k] for k in ("yapilan", "geri_yuklenen_yaml", "hepsi_kurulu", "sure_sn")},
                             ensure_ascii=False, indent=1))
            print(json.dumps({g: {b: {"resmi": v["resmi_liste"], "yolo": v["yolo_liste"], "atlanan": v["rapor_atlanan"]}
                                  for b, v in x.items()} for g, x in r["sonra"].items()}, ensure_ascii=False, indent=1))
            return 0 if r["hepsi_kurulu"] else 1
        if a.cmd == "degerlendir":
            r = degerlendir(a)
            if a.kuru:
                print(json.dumps(r, ensure_ascii=False, indent=1))
                if a.metrics_out:
                    O.atomik_json(Path(a.metrics_out), {"kuru": 1, "n_model": r["plan"]["n_model"],
                                                        "eksik_n": len(r["plan"]["eksik"]),
                                                        "sorun_n": len(r.get("sorunlar", [])), "toplam_sn": 0.0})
                if r["plan"]["eksik"] or r["sorunlar"]:
                    print("KURU: planda EKSİK ya da küme SORUNU var — gerçek değerlendirme DURUR.")
                    return 3
                return 0
            K.metrics_yaz(a.metrics_out, r, DIZIN / "MUHUR.json")
            print(f"MÜHÜRLENDİ: {r} — değerler burada BASILMAZ (analiz alt komutu).")
            return 0
        if a.cmd == "analiz":
            r = analiz()
            print(f"yazıldı: {O._p(DIZIN / ISTATISTIK_ADI)} (aile m={r['aile_birincil']['m']})")
            return 0
        if a.cmd == "duman-esdegerlik":
            r = duman_esdegerlik(K.yaml_liste(Path(a.yaml)), Path(a.cikti))
            O.atomik_json(Path(a.cikti) / "duman_esdegerlik.json", r)
            print(json.dumps(r, ensure_ascii=False, indent=1))
            return 0
        r = K.muhur_dogrula(DIZIN)
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r["gecti"] else 2
    except K.K5Hatasi as e:
        print(f"K5 DUR: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
