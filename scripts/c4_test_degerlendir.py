# -*- coding: utf-8 -*-
"""
c4_test_degerlendir.py — Ç4 final modellerinin CCPD2019/2020 TEST değerlendirmesi (Ek F §11.3 adım 5; §12.2 bütçe
kalemi D2). SONUÇLAR YALNIZ BETİMSELDİR (Ek F §0.2): hiçbir Ç4 hipotezinin kanıtı değildir; seçimi, finalisti, kartı ya
da §13 çıkışını değiştirmez. (makale için sonradan eklendi — deney-gelistirici, 2026-10-14)
GPU İŞİDİR; ŞEF koşturur. Bu betik yazıldığı oturumda gerçek test verisiyle KOŞULMADI.

K5 ile BİREBİR aynı değerlendirme (kod yeniden kullanılır, kopyalanmaz):
  * kümeler: k5_test_degerlendir.kumeler_hazirla → ccpd2019_test (KILITLI_test.yaml; resmî test.txt, 6 alt küme
    blur/challenge/db/fn/rotate/tilt tek geçişten türetilir) + ccpd2020_test (KILITLI_ccpd2020_test.yaml). Liste
    sha256'ları ayrıca K5'in mühürlü sonuç dosyasındaki (sonuclar/test/k5_sonuclari.json `kumeler`) sha256'larla
    AYNI olmalı (değilse DUR).
  * çağrı: k5_test_degerlendir.k5_degerlendir_fn (model.val, rect=True, StatYakalayici, CUDA zorunlu; CPU'ya düşmez).
  * ayarlar: onay_degerlendir.ayarlar_kosumdan(run) (imgsz = koşumun imgsz'i, batch = 2 × eğitim batch, workers 4,
    FP16 = koşumun val_fp16'sı, device 0) — K5'le aynı fonksiyon.
  * ön-uçuş: onay_degerlendir.on_ucus (B0 s1 val_blur_s0 yeniden hesabı, |fark| ≤ 1e-6), K5'teki gibi izinsiz fn ile.
  * test izni: k5_test_degerlendir.test_kilidi_ac (Ek D sha) + Ek F mühürü (k4_ortak.ek_f_dogrula) + --c4-test-ac;
    her test çağrısında Ek D (k5 fn içinde) ve Ek F (bu betikte) yeniden doğrulanır.

K5'te ZATEN değerlendirilmiş modeller (Ek F §12.2: "B0/m04 s4–s5 K5'te var") YENİDEN DEĞERLENDİRİLMEZ (Ek D: her model
test kümesinde BİR kez). K5 mühürü doğrulanır; run + best.pt sha256 + ayarlar + küme sha256'ları eşleşirse K5 kaydı
`kaynak: K5` etiketiyle kopyalanır; herhangi biri uyuşmazsa DUR.

Ön-koşullar (degerlendir): sonuclar/c4-dondurma.json (etap c4, final_modeller) VAR; sonuclar/harici/MUHUR.json VAR,
doğrulanıyor ve aynı dondurmaya (dondurma_sha256) ait (Ek F §11.3: önce HARİCİ birincil, sonra CCPD test betimsel).

Alt komutlar
  kuru [--dondurma D] [--cikti sonuclar/c4-test-kuru.json]
        Model YÜKLENMEZ, test izni gerekmez, kilit alınmaz. Plan (final_modeller) + best.pt sha256 + küme varlığı/sha
        (+ K5 eşdeğerliği) + K5'ten alınacak / yeni değerlendirilecek ayrımı + HARİCİ ön-koşul durumu + süre tahmini.
        Sonuç DEĞERİ yazmaz. rc 0 = hazır, 3 = eksik/sorun var.
  degerlendir --c4-test-ac [--dondurma D] [--devam "<gerekçe>"] [--metrics-out F] [--progress-out F]
        1) dondurma + plan 2) HARİCİ mühür ön-koşulu 3) test izni (bayrak + Ek F + Ek D) 4) best.pt sha256 5) kümeler
        (K5 denetimleri + K5 sha eşdeğerliği) 6) K5'ten alınanlar ayrılır 7) ön-uçuş 8) KİLİT sonuclar/test/KILIT_c4.json
        (O_EXCL) 9) her yeni model × {ccpd2019_test, ccpd2020_test} BİR kez; ara kayıt sonuclar/test/c4/_ara/<run>.json
        10) sonuclar/test/c4/c4_test_sonuclari.json + preds 11) MÜHÜR sonuclar/test/c4/MUHUR.json; dosyalar salt-okunur.
        KESİNTİ: kilit BASLADI + mühür yok → `--devam "<gerekçe>"` ile yeniden çağrılır; aynı plan/küme/ayar sha'sı
        zorunlu; ara kaydı olan model YENİDEN DEĞERLENDİRİLMEZ; her devam kilit günlüğüne (denemeler) yazılır.
  muhur-dogrula
Değerler ekrana BASILMAZ.
"""
from __future__ import annotations

import argparse
import functools
import gzip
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
import k5_test_degerlendir as KT  # noqa: E402

TEST_DIZINI = O.SONUCLAR / "test"           # K5 mühürü + K5 sonuçları burada; Ç4 kilidi de burada (ayrı ad)
KILIT_ADI = "KILIT_c4.json"                 # Ek F §11.3-5
DIZIN = TEST_DIZINI / "c4"                  # Ç4 test çıktıları + ayrı mühür
SONUC_ADI = "c4_test_sonuclari.json"
KURU_YOLU = O.SONUCLAR / "c4-test-kuru.json"
K5_SONUC_ADI = KT.SONUC_ADI                 # k5_sonuclari.json
KUMELER = (KT.KUME_2019, KT.KUME_2020)      # K5 ile aynı kümeler (ccpd2019_test, ccpd2020_test)


class C4TestHatasi(RuntimeError):
    pass


# ───────────── izin ─────────────
def test_izni_ac(bayrak: bool, ek_d: Path = K.EK_D, ek_f: Path | None = None):
    """→ (K5 _TestIzni, ek_f_sha). Bayrak yoksa hiçbir dosyaya bakmadan DUR."""
    if not bayrak:
        raise C4TestHatasi("TEST KİLİDİ: --c4-test-ac verilmedi — test listeleri açılmaz")
    try:
        ek_f_sha = O.ek_f_dogrula(ek_f)
    except O.EkFMuhurHatasi as e:
        raise C4TestHatasi(f"TEST KİLİDİ: {e}")
    try:
        izin = KT.test_kilidi_ac(True, ek_d)
    except K.K5Hatasi as e:
        raise C4TestHatasi(f"TEST KİLİDİ: {e}")
    return izin, ek_f_sha


def c4_test_fn(model_pt, liste, data_kos, ayar, cikti, ad, izin=None, ek_f_sha=None, ek_f=None):
    """K5 değerlendirme fonksiyonu + her çağrıda Ek F mühürü yeniden doğrulanır."""
    if ek_f_sha is not None:
        try:
            g = O.ek_f_dogrula(ek_f)
        except O.EkFMuhurHatasi as e:
            raise C4TestHatasi(f"TEST KİLİDİ: {e}")
        if g != ek_f_sha:
            raise C4TestHatasi("TEST KİLİDİ: Ek F değerlendirme sırasında değişti — DUR")
    return KT.k5_degerlendir_fn(model_pt, liste, data_kos, ayar, cikti, ad, izin=izin)


# ───────────── plan / ön-koşullar ─────────────
def plan_kur(dondurma: Path, runs: Path = O.RUNS) -> dict:
    """c4-dondurma.json → final_modeller (harici_degerlendir.plan_kur ile aynı okuma; o modül import edilmez)."""
    dondurma = Path(dondurma)
    if not dondurma.exists():
        raise C4TestHatasi(f"Ç4 dondurma kaydı yok: {O._p(dondurma)} — Ek F §11.3(1): önce `k4_karar.py --calisma c4 "
                           f"dondur`, sonra HARİCİ açılışı, sonra bu betik")
    D = json.loads(dondurma.read_text(encoding="utf-8"))
    if D.get("etap") != "c4" or not D.get("final_modeller"):
        raise C4TestHatasi(f"{O._p(dondurma)}: Ç4 dondurma kaydı değil ya da final_modeller boş")
    modeller = []
    for run, v in sorted(D["final_modeller"].items()):
        modeller.append({"run": run, "anahtar": v.get("anahtar"), "seed": v.get("seed"), "roller": v.get("roller"),
                         "best_pt": K.best_pt(runs, run), "beklenen_sha": v.get("best_pt_sha256")})
    return {"dondurma": O._p(dondurma), "dondurma_sha256": O.sha256_dosya(dondurma), "finalistler": D.get("finalistler"),
            "modeller": modeller}


def plan_sha(P: dict) -> str:
    return O.sha256_metin(json.dumps([[m["run"], m["beklenen_sha"]] for m in P["modeller"]], sort_keys=True))


def sha_denetle(P: dict) -> list[dict]:
    out = []
    for m in P["modeller"]:
        pt = Path(m["best_pt"])
        if not pt.exists():
            s = {"run": m["run"], "durum": "best.pt YOK"}
        elif not m.get("beklenen_sha"):
            s = {"run": m["run"], "durum": "beklenen sha YOK"}
        else:
            s = {"run": m["run"], "durum": "OK" if O.sha256_dosya(pt) == m["beklenen_sha"] else "UYUSMAZ"}
        out.append(s)
    return out


def harici_on_kosul(harici_dizin: Path, dondurma_sha: str | None) -> dict:
    """Ek F §11.3: HARİCİ açılışı mühürlenmiş olmalı (aynı dondurmayla). → durum; sorun listesi boş = geçti."""
    mp = Path(harici_dizin) / "MUHUR.json"
    out = {"muhur": O._p(mp), "var": mp.exists(), "sorun": []}
    if not mp.exists():
        out["sorun"].append(f"HARİCİ mühürü yok ({O._p(mp)}) — Ek F §11.3: önce HARİCİ birincil açılış "
                            "(harici_degerlendir.py degerlendir --ac), sonra CCPD test betimsel")
        return out
    try:
        md = K.muhur_dogrula(harici_dizin)
    except K.K5Hatasi as e:
        out["sorun"].append(str(e))
        return out
    out["dogrulandi"] = md["gecti"]
    if not md["gecti"]:
        out["sorun"].append(f"HARİCİ mühürü bozuk: {md['bozuk'][:3]}")
    M = json.loads(mp.read_text(encoding="utf-8"))
    out["harici_dondurma_sha256"] = M.get("dondurma_sha256")
    if dondurma_sha is not None and M.get("dondurma_sha256") != dondurma_sha:
        out["sorun"].append("HARİCİ mühüründeki dondurma_sha256 ≠ mevcut c4-dondurma.json — farklı model listesi")
    return out


def k5_ayir(P: dict, kumeler: dict, k5_dizin: Path, runs: Path, ayar_fn, kati: bool = True) -> dict:
    """K5 mühürlü sonuçlarıyla eşdeğerlik + K5'te zaten değerlendirilmiş final modellerinin ayrılması.
    → {"yeni": [m], "k5": {run: K5 kaydı}, "sorun": [...], "k5_muhur_sha256"}. Değer okunur ama BASILMAZ."""
    sp = Path(k5_dizin) / K5_SONUC_ADI
    sorun = []
    if not sp.exists() or not (Path(k5_dizin) / "MUHUR.json").exists():
        sorun.append(f"K5 mühürlü sonuçları yok ({O._p(sp)}) — küme eşdeğerliği kurulamaz")
        out = {"yeni": list(P["modeller"]), "k5": {}, "sorun": sorun, "k5_muhur_sha256": None}
        if kati:
            raise C4TestHatasi(sorun[0])
        return out
    md = K.muhur_dogrula(k5_dizin)
    if not md["gecti"]:
        sorun.append(f"K5 mühürü bozuk: {md['bozuk'][:3]}")
    S = json.loads(sp.read_text(encoding="utf-8"))
    for kad in KUMELER:
        k5s = (S.get("kumeler", {}).get(kad) or {}).get("sha256")
        g = (kumeler.get(kad) or {}).get("sha256")
        if k5s is None:
            sorun.append(f"{kad}: K5 sonuçlarında yok")
        elif g is not None and g != k5s:
            sorun.append(f"{kad}: liste sha256 {g[:12]}… ≠ K5 {k5s[:12]}… — kümeler K5'le aynı değil")
        elif g is None:
            sorun.append(f"{kad}: liste kurulu değil / sha yok")
    yeni, k5 = [], {}
    for m in P["modeller"]:
        A = (S.get("modeller") or {}).get(m["run"])
        if A is None:
            yeni.append(m)
            continue
        if A.get("best_pt_sha256") != m["beklenen_sha"]:
            sorun.append(f"{m['run']}: K5'teki best.pt sha256 ≠ c4 dondurması — aynı run farklı ağırlık")
            continue
        if set(KUMELER) - set(A.get("kumeler") or {}):
            sorun.append(f"{m['run']}: K5 kaydında küme eksik {sorted(set(KUMELER) - set(A.get('kumeler') or {}))}")
            continue
        try:
            ay = ayar_fn(Path(runs) / m["run"])
        except Exception as e:  # noqa: BLE001 — .done okunamazsa eşdeğerlik kurulamaz
            sorun.append(f"{m['run']}: ayarlar okunamadı ({e})")
            continue
        if A.get("ayarlar") != ay:
            sorun.append(f"{m['run']}: K5 ayarları ≠ şimdiki ayarlar — K5 kaydı yeniden kullanılamaz")
            continue
        k5[m["run"]] = A
    out = {"yeni": yeni, "k5": k5, "sorun": sorun, "k5_muhur_sha256": O.sha256_dosya(Path(k5_dizin) / "MUHUR.json"),
           "k5_sonuc": O._p(sp)}
    if kati and sorun:
        raise C4TestHatasi("K5 eşdeğerlik denetimi KALDI: " + " | ".join(sorun))
    return out


def _kumeler(kumeler_fn, kuru: bool) -> dict:
    try:
        return kumeler_fn(kuru=kuru)
    except K.K5Hatasi as e:
        raise C4TestHatasi(str(e))


# ───────────── kuru ─────────────
def kuru(dondurma: Path = O.C4_DONDURMA_YOLU, runs: Path = O.RUNS, harici_dizin: Path = O.HARICI_DIZINI,
         k5_dizin: Path = TEST_DIZINI, test_dizin: Path = TEST_DIZINI, dizin: Path = DIZIN,
         kumeler_fn=KT.kumeler_hazirla, ayar_fn=None) -> dict:
    """Model YÜKLENMEZ, değer YAZILMAZ. Dondurma yoksa C4TestHatasi."""
    import onay_degerlendir as OD

    ayar_fn = ayar_fn or OD.ayarlar_kosumdan
    P = plan_kur(Path(dondurma), runs)
    sha = sha_denetle(P)
    hr = harici_on_kosul(harici_dizin, P["dondurma_sha256"])
    KH = _kumeler(kumeler_fn, kuru=True)
    kumeler = KH["kumeler"]
    ay = k5_ayir(P, kumeler, k5_dizin, runs, ayar_fn, kati=False)
    izin = {}
    for ad, f in (("ek_f", O.ek_f_dogrula), ("ek_d", K.ek_d_dogrula)):
        try:
            izin[ad] = {"sha256": f(), "gecti": True}
        except (O.EkFMuhurHatasi, K.K5Hatasi) as e:
            izin[ad] = {"gecti": False, "hata": str(e)}
    n_img = sum(int(kumeler.get(k, {}).get("n") or 0) for k in KUMELER)
    sha_sorun = [s for s in sha if s["durum"] != "OK"]
    sorunlar = ([f"best.pt: {s['run']} {s['durum']}" for s in sha_sorun] + hr["sorun"] + list(KH["sorunlar"])
                + ay["sorun"] + [f"{k}: {v.get('hata')}" for k, v in izin.items() if not v["gecti"]])
    kp = Path(test_dizin) / KILIT_ADI
    return {"zaman": O.simdi(), "model_uygulandi": False, "deger_icermez": True,
            "dondurma": P["dondurma"], "dondurma_sha256": P["dondurma_sha256"], "finalistler": P["finalistler"],
            "n_final_model": len(P["modeller"]), "best_pt_sha": sha,
            "k5_ten_alinacak": sorted(ay["k5"]), "yeni_degerlendirilecek": [m["run"] for m in ay["yeni"]],
            "kumeler": {k: {x: v.get(x) for x in ("yaml", "n", "sha256", "kurulu", "alt_kume_n")}
                        for k, v in kumeler.items()},
            "harici_on_kosul": hr, "izin_durumu": izin, "kilit_var": kp.exists(),
            "c4_muhur_var": (Path(dizin) / "MUHUR.json").exists(),
            "sure_tahmini": K.sure_tahmini(n_img, len(KUMELER), len(ay["yeni"])),
            "ayarlar_kaynagi": "onay_degerlendir.ayarlar_kosumdan (K5 ile aynı)",
            "sorunlar": sorunlar, "hazir": not sorunlar}


# ───────────── kilit ─────────────
def kilit_al(test_dizin: Path, dizin: Path, bilgi: dict, devam_gerekce: str | None) -> Path:
    """O_EXCL kilit (harici_degerlendir.kilit_al deseni). Var ise: BASLADI + Ç4 test mühürü yok + --devam gerekçesi +
    aynı plan/küme/ayar sha → devam (her devam günlüğe); aksi hâlde RED."""
    test_dizin = Path(test_dizin)
    test_dizin.mkdir(parents=True, exist_ok=True)
    kp = test_dizin / KILIT_ADI
    try:
        fd = os.open(kp, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({**bilgi, "durum": "BASLADI", "denemeler": [{"zaman": O.simdi(), "pid": os.getpid()}]}, f,
                      ensure_ascii=False, indent=2)
        return kp
    except FileExistsError:
        k = json.loads(kp.read_text(encoding="utf-8"))
        if k.get("durum") == "BASLADI" and not (Path(dizin) / "MUHUR.json").exists() and devam_gerekce:
            for x in ("plan_sha256", "kumeler_sha256", "ayar_sha256"):
                if k.get(x) != bilgi.get(x):
                    raise C4TestHatasi(f"kesinti devamı AYNI plan/küme/ayarla yapılmalı ({x} farklı)")
            k["denemeler"].append({"zaman": O.simdi(), "pid": os.getpid(), "devam_gerekce": devam_gerekce})
            O.atomik_json(kp, k)
            return kp
        raise C4TestHatasi(f"{kp.name}: Ç4 CCPD test değerlendirmesi zaten yapıldı/başladı (durum {k.get('durum')}, "
                           f"{len(k.get('denemeler', []))} deneme). Ek F §11.3-5: BİR KEZ (kesintide --devam; mühür "
                           f"varsa asla)")


# ───────────── değerlendir ─────────────
def degerlendir(a, runs: Path = O.RUNS, test_dizin: Path = TEST_DIZINI, dizin: Path = DIZIN,
                harici_dizin: Path = O.HARICI_DIZINI, k5_dizin: Path = TEST_DIZINI, degerlendir_fn=c4_test_fn,
                on_ucus_fn=None, kumeler_fn=KT.kumeler_hazirla, ayar_fn=None, izin_fn=None) -> dict:
    import onay_degerlendir as OD

    t0 = time.time()
    ayar_fn = ayar_fn or OD.ayarlar_kosumdan
    P = plan_kur(Path(a.dondurma), runs)                                      # 1
    hr = harici_on_kosul(harici_dizin, P["dondurma_sha256"])                 # 2
    if hr["sorun"]:
        raise C4TestHatasi("ön-koşul KALDI: " + " | ".join(hr["sorun"]))
    izin, ek_f_sha = (izin_fn or test_izni_ac)(a.c4_test_ac)                 # 3
    sha = sha_denetle(P)                                                      # 4
    bozuk = [s for s in sha if s["durum"] != "OK"]
    if bozuk:
        raise C4TestHatasi(f"best.pt sha256 denetimi KALDI ({len(bozuk)} model): {bozuk[:3]} — kilit alınmadı")
    KH = _kumeler(kumeler_fn, kuru=False)                                     # 5
    kumeler = {k: {x: v[x] for x in ("yaml", "liste", "n", "sha256", "alt_kume_n") if x in v}
               for k, v in KH["kumeler"].items() if k in KUMELER}
    if set(kumeler) != set(KUMELER):
        raise C4TestHatasi(f"kümeler K5'le aynı değil: {sorted(kumeler)} ≠ {sorted(KUMELER)}")
    AY = k5_ayir(P, kumeler, k5_dizin, runs, ayar_fn, kati=True)             # 6
    yeni = AY["yeni"]
    ayarlar = {m["run"]: ayar_fn(Path(runs) / m["run"]) for m in yeni}
    ou = (on_ucus_fn or (lambda: OD.on_ucus(runs, functools.partial(KT.k5_degerlendir_fn, izin=None))))()  # 7
    if not ou.get("gecti"):
        raise C4TestHatasi(f"ön-uçuş KALDI (|fark|={ou.get('fark')}) — kilit alınmadı, test verisine dokunulmadı")
    bilgi = {"tur": "Ç4 CCPD2019/2020 test — BETİMSEL (Ek F §11.3-5, §12.2 D2)", "betimsel": True,
             "ek_f_sha256": ek_f_sha, "ek_d_sha256": getattr(izin, "ek_d_sha", None),
             "test_izni_zaman": getattr(izin, "zaman", None),
             "kod_sha256": {p.name: O.sha256_dosya(p) for p in (Path(__file__), Path(KT.__file__), Path(K.__file__))},
             "dondurma": P["dondurma"], "dondurma_sha256": P["dondurma_sha256"],
             "harici_muhur": hr["muhur"], "harici_muhur_sha256": O.sha256_dosya(Path(harici_dizin) / "MUHUR.json"),
             "plan_sha256": plan_sha(P),
             "kumeler_sha256": O.sha256_metin(json.dumps({k: v["sha256"] for k, v in kumeler.items()}, sort_keys=True)),
             "ayar_sha256": O.sha256_metin(json.dumps(ayarlar, sort_keys=True)),
             "k5_ten_alinan": sorted(AY["k5"]), "k5_muhur_sha256": AY["k5_muhur_sha256"],
             "modeller": [m["run"] for m in P["modeller"]], "yeni_degerlendirilen": [m["run"] for m in yeni],
             "alt_kume_yontemi": "tek geçiş + görüntü başına istatistikten DetMetrics.process (k5_ortak; K5 ile aynı)"}
    kp = kilit_al(test_dizin, dizin, bilgi, getattr(a, "devam", None))        # 8
    dizin = Path(dizin)
    ara = dizin / "_ara"
    ara.mkdir(parents=True, exist_ok=True)
    fn = functools.partial(degerlendir_fn, izin=izin, ek_f_sha=ek_f_sha)
    sonuclar, devamda, dosyalar = {}, [], {}

    def ilerleme(i, run):  # yalnız sayaç; sonuç değeri YAZILMAZ
        if getattr(a, "progress_out", None):
            O.atomik_json(Path(a.progress_out), {"adim": i, "toplam": len(yeni), "son_model": run,
                                                 "gecen_sn": round(time.time() - t0, 1)})
    ilerleme(0, None)
    for i, m in enumerate(yeni, start=1):                                     # 9
        run = m["run"]
        ap, md = ara / f"{run}.json", dizin / run
        if ap.exists():  # yalnız kesinti devamında: tamamlanmış model tekrar DEĞERLENDİRİLMEZ
            A = json.loads(ap.read_text(encoding="utf-8"))
            if A.get("best_pt_sha256") != m["beklenen_sha"] or set(A.get("kumeler", {})) != set(KUMELER):
                raise C4TestHatasi(f"{run}: ara kayıt plana uymuyor (sha/küme) — elle incele")
            sonuclar[run] = A
            devamda.append(run)
            for pp in md.glob("preds_*.json.gz"):
                dosyalar[f"{run}/{pp.name}"] = pp
            ilerleme(i, run)
            continue
        if md.exists():
            shutil.rmtree(md)  # yarım kalmış (ara kaydı yazılmamış) model artığı
        md.mkdir(parents=True)
        if O.sha256_dosya(Path(m["best_pt"])) != m["beklenen_sha"]:
            raise C4TestHatasi(f"{run}: best.pt değerlendirme sırasında değişti — DUR")
        rd = Path(runs) / run
        ay = ayarlar[run]
        km = {}
        for kad in KUMELER:
            kb = kumeler[kad]
            r = fn(Path(m["best_pt"]), Path(kb["liste"]), rd / "data_kos.yaml", ay, md, kad)
            pp = md / f"preds_{kad}.json.gz"
            if r.get("predictions_dosyasi") and Path(r["predictions_dosyasi"]).exists():
                K._gz_kopya(Path(r["predictions_dosyasi"]), pp)
            elif r.get("predictions") is not None:
                with gzip.open(pp, "wt", encoding="utf-8") as f:
                    json.dump(r["predictions"], f)
            if pp.exists():
                dosyalar[f"{run}/{pp.name}"] = pp
            km[kad] = {**{k: float(r[k]) for k in K.METRIKLER}, "n_liste": kb["n"],
                       "n_degerlendirilen": r.get("n_degerlendirilen"), "alt_kumeler": r.get("alt_kumeler") or {},
                       "turetme_fark": r.get("turetme_fark")}
        shutil.rmtree(md / "_ul", ignore_errors=True)
        for y in md.glob("data_*.yaml"):
            y.unlink()
        A = {"run": run, "kaynak": "c4_test", "anahtar": m["anahtar"], "seed": m["seed"], "roller": m["roller"],
             "best_pt_sha256": m["beklenen_sha"], "ayarlar": ay, "kumeler": km, "zaman": O.simdi()}
        O.atomik_json(ap, A)
        sonuclar[run] = A
        ilerleme(i, run)
    for m in P["modeller"]:  # K5'ten alınanlar (yeniden değerlendirilmedi)
        if m["run"] in AY["k5"]:
            A5 = AY["k5"][m["run"]]
            sonuclar[m["run"]] = {"run": m["run"], "kaynak": "K5", "k5_sonuc": AY["k5_sonuc"],
                                  "k5_muhur_sha256": AY["k5_muhur_sha256"], "anahtar": m["anahtar"], "seed": m["seed"],
                                  "roller": m["roller"], "best_pt_sha256": m["beklenen_sha"], "ayarlar": A5["ayarlar"],
                                  "kumeler": {k: A5["kumeler"][k] for k in KUMELER}, "k5_zaman": A5.get("zaman")}
    sonuclar = {r: sonuclar[r] for r in sorted(sonuclar)}
    uyari = [f"{r}/{k}: liste {v['n_liste']} ≠ değerlendirilen {v['n_degerlendirilen']}"
             for r, A in sonuclar.items() for k, v in A["kumeler"].items()
             if v.get("n_degerlendirilen") is not None and v["n_degerlendirilen"] != v["n_liste"]]
    sp = dizin / SONUC_ADI                                                    # 10
    O.atomik_json(sp, {"zaman": O.simdi(), "betimsel": True,
                       "not": "Ek F §0.2 / §11.3-6: CCPD2019/2020 test sonuçları Ç4 için YALNIZ betimseldir; hiçbir "
                              "seçimi, finalisti, kartı ya da §13 çıkışını değiştirmez.",
                       "kumeler": kumeler, "on_ucus": ou, "harici_on_kosul": hr,
                       "plan": {k: v for k, v in P.items() if k != "modeller"} | {
                           "modeller": [{k: (O._p(v) if isinstance(v, Path) else v) for k, v in m.items()}
                                        for m in P["modeller"]]},
                       "k5_ten_alinan": sorted(AY["k5"]), "devamda_yeniden_kullanilan": devamda,
                       "sayim_uyarilari": uyari, "modeller": sonuclar})
    dosyalar[sp.name] = sp
    for p in sorted(ara.glob("*.json")):
        dosyalar[f"_ara/{p.name}"] = p
    muhur = {"zaman": O.simdi(), "sure_sn": round(time.time() - t0, 1), **bilgi,             # 11
             "dosyalar": {k: O.sha256_dosya(v) for k, v in sorted(dosyalar.items())}}
    mp = dizin / "MUHUR.json"
    O.atomik_json(mp, muhur)
    for p in list(dosyalar.values()) + [mp]:
        K._salt_okunur(p)
    k = json.loads(kp.read_text(encoding="utf-8"))
    k.update({"durum": "BITTI", "bitis": O.simdi(), "muhur_sha256": O.sha256_dosya(mp)})
    O.atomik_json(kp, k)
    return {"muhur": O._p(mp), "n_model": len(sonuclar), "n_yeni": len(yeni), "n_k5": len(AY["k5"]),
            "sure_sn": muhur["sure_sn"], "sayim_uyarilari": uyari, "devamda_yeniden_kullanilan": devamda}


def muhur_dogrula(dizin: Path = DIZIN) -> dict:
    try:
        return K.muhur_dogrula(dizin)
    except K.K5Hatasi as e:
        raise C4TestHatasi(str(e))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    k = sp.add_parser("kuru")
    k.add_argument("--dondurma", default=str(O.C4_DONDURMA_YOLU))
    k.add_argument("--cikti", default=str(KURU_YOLU))
    d = sp.add_parser("degerlendir")
    d.add_argument("--c4-test-ac", action="store_true",
                   help="Ç4 CCPD TEST KİLİDİNİ AÇ (Ek F mühürü + Ek D sha256 gerekir). Bu bayrak olmadan açılmaz.")
    d.add_argument("--dondurma", default=str(O.C4_DONDURMA_YOLU))
    d.add_argument("--devam", default=None, help="kesinti devamı gerekçesi (kilit BASLADI + mühür yok)")
    d.add_argument("--metrics-out", default=None, help="{RUN_DIR}/metrics.json — yalnız mekanik alanlar")
    d.add_argument("--progress-out", default=None, help="{RUN_DIR}/progress.json (model sayacı)")
    sp.add_parser("muhur-dogrula")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "kuru":
            r = kuru(Path(a.dondurma))
            O.atomik_json(Path(a.cikti), r)
            print(json.dumps({x: r[x] for x in ("n_final_model", "k5_ten_alinacak", "yeni_degerlendirilecek",
                                                 "kilit_var", "c4_muhur_var", "sure_tahmini", "sorunlar", "hazir")},
                             ensure_ascii=False, indent=1))
            print(f"yazıldı: {O._p(Path(a.cikti))} (değer içermez)")
            return 0 if r["hazir"] else 3
        if a.cmd == "degerlendir":
            r = degerlendir(a)
            if a.metrics_out:
                O.atomik_json(Path(a.metrics_out), {"n_model": r["n_model"], "n_yeni": r["n_yeni"], "n_k5": r["n_k5"],
                                                    "sure_sn": r["sure_sn"], "toplam_sn": r["sure_sn"],
                                                    "sayim_uyari_n": len(r["sayim_uyarilari"]),
                                                    "devamda_yeniden_kullanilan_n": len(r["devamda_yeniden_kullanilan"]),
                                                    "muhur_sha256": O.sha256_dosya(DIZIN / "MUHUR.json")})
            print(f"MÜHÜRLENDİ: {r['muhur']} ({r['n_model']} model; {r['n_yeni']} yeni, {r['n_k5']} K5'ten) — "
                  f"değerler BASILMAZ (betimsel).")
            return 0
        r = muhur_dogrula()
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r["gecti"] else 2
    except C4TestHatasi as e:
        print(f"Ç4 TEST DUR: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
