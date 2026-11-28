# -*- coding: utf-8 -*-
"""
c4_olcek_dilim.py — Ç4 ölçek-uçları dilimi `val_olcek_s0` (dev) ve onay karşılığı `onay_olcek_s1` (Ek F §2).
(makale için sonradan eklendi — deney-gelistirici, 2026-10-12). CPU; model YOK, görüntü yalnız sha1 / başlık için okunur.

ccpd_to_yolo.py DEĞİŞTİRİLMEDİ; yardımcıları (ayristir, etiket_kutusu, sirala_seedli, bolum_kur, yaml_yaz, _sha1,
Ortam) içe aktarılır. `ccpd_to_yolo.py kur` ÇAĞRILMAZ: o komut bütün geliştirme yaml'larını yeniden yazar (koşum
kayıtları yaml sha256'larını tutar) — burada yalnız iki yeni bölüm ve tek yeni yaml yazılır.

Kural (Ek F §2; sonuçtan önce sabit):
  Havuz V      arındırılmış resmî val = ccpd_official/val.txt − ccpd_temiz_seed0.json kirli_liste (testle sha1 bayt-özdeş)
               = 99 996 − 1 177 = 98 819
  alan         4 köşe zarfının (etiket tanımı kose_zarfi) orijinal piksel genişlik × yüksekliği (dosya adından)
  eşikler      q_alt = Q_V(0.05), q_ust = Q_V(0.95), numpy.quantile(method="linear"), V'nin tamamı
               alt uç = alan ≤ q_alt (uzak/küçük), üst uç = alan ≥ q_ust (yakın/büyük)
  val_olcek_s0 her uçtan sha256("0:"+yol) sırasıyla ilk 1000 → 2000. Hariç: onay_val_blur_s1 ∪ onay_weather_s1 ∪
               onay_val_s1. Diğer dev dilimleri / val_sec ile örtüşmeye izin var.
  onay_olcek_s1 her uçtan sha256("1:"+yol) sırasıyla ilk 2000 → 4000. Hariç: val_olcek_s0 ∪ val_blur_s0 ∪ val_tilt_s0
               ∪ val_db_s0 ∪ val_sec_s0 (⊃ val5k ⊃ proxy_val) ∪ onay_val_blur_s1 ∪ onay_weather_s1 ∪ onay_val_s1
  assert'ler   her uçta aday ≥ 3000 (yoksa DUR; boyut sessizce küçültülmez) · train ile kesişim 0 · testle bayt-özdeş
               0 (listelerin TAZE sha1'i; test tarafı data/hash/ccpd_sha1.tsv önbelleği, eksik test sha1'i taze) · iki
               liste kesişimi 0
  betimsel     q_alt, q_ust (px²); her uçta zarf yüksekliği / bulaniklik / parlaklik medyanı; val_blur_s0 / val_db_s0 /
               val_tilt_s0 ile kesişim sayıları

Alt komutlar:
  uret [--zorla]   listeleri üretir → data/splits/ccpd_c4_val_olcek_seed0.json (dev) ve
                   data/splits/ccpd_c4_onay_olcek_seed1.json (onay; adı '_onay_' içerir → k4_ortak.okuma_izni ajan/B2
                   rollerine KAPALI, mevcut onay düzeniyle aynı). Var ve aynıysa dokunmaz; farklıysa --zorla gerekir.
  kur              iki bölümü kurar (yolo/<bölüm>/{images (hardlink), labels}, lists/<bölüm>.txt) + YALNIZ
                   yaml/dev_val_olcek_s0.yaml (onay için yaml YOK — mevcut onay dilimleri gibi). Rapor
                   data/yolo/c4_kurulum_raporu.json (kurulum_raporu.json'a YAZILMAZ).
  dogrula          kurulumun bağımsız denetimi (liste = split, images = labels = liste, etiket = köşe zarfı satırı,
                   rakip_kos test kilidi val_olcek'i reddetmiyor, onay listesi ajan rolüne kapalı).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import statistics as st
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI))
import ccpd_to_yolo as CY  # noqa: E402

WS = BURASI.parent
SEED_DEV, SEED_ONAY = 0, 1
N_DEV_UC, N_ONAY_UC = 1000, 2000
MIN_ADAY_UC = 3000
KUANTILLER = (0.05, 0.95)          # Ek F §2 / şef kararı K7
DEV_AD, ONAY_AD = "val_olcek_s0", "onay_olcek_s1"
DEV_JSON = "ccpd_c4_val_olcek_seed0.json"
ONAY_JSON = "ccpd_c4_onay_olcek_seed1.json"
YAML_AD = "dev_val_olcek_s0.yaml"
RAPOR_AD = "c4_kurulum_raporu.json"
ONAY_DILIMLERI = ("onay_val_blur_s1", "onay_weather_s1", "onay_val_s1")


class DilimHatasi(RuntimeError):
    pass


def _ortam(veri=None, ham=None) -> CY.Ortam:
    return CY.Ortam(argparse.Namespace(veri=veri, ham=ham, uzun_yol=False, seed=0))


def alan_ve_kutu(rel: str):
    m = CY.ayristir(rel)
    if m is None:
        return None
    x1, y1, x2, y2 = CY.etiket_kutusu(m, "kose_zarfi")
    return (x2 - x1) * (y2 - y1), (x1, y1, x2, y2), m


def _sha256_metin(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def liste_sha(liste) -> str:
    """Bölüm listesinin (sıralı rel yollar) sha256'sı — split JSON içeriği için kararlı kimlik."""
    return _sha256_metin("\n".join(sorted(liste)) + "\n")


def dilim_uret(L: dict, temiz: dict, onay: dict, sha1_fn, test_sha1: set | None = None) -> dict:
    """Saf çekirdek (test edilir). L: resmî listeler {'train','val','test', alt kümeler}; temiz: ccpd_temiz_seed0.json;
    onay: ccpd_valalt_onay_seed0.json; sha1_fn(rel) → taze sha1 (liste görüntüleri); test_sha1: resmî test görüntülerinin
    sha1 kümesi. → {"dev": {...}, "onay": {...}, "esikler", "denetim", "betimsel"}. İhlalde DilimHatasi."""
    import numpy as np

    kirli = set(temiz["kirli_liste"])
    V = [r for r in L["val"] if r not in kirli]
    beklenen_V = len(L["val"]) - int(temiz["kirli_havuz"]["val"])
    if len(V) != beklenen_V:
        raise DilimHatasi(f"havuz V {len(V)} ≠ resmî val − kirli val {beklenen_V}")
    bilgi, bozuk = {}, []
    for r in V:
        x = alan_ve_kutu(r)
        if x is None:
            bozuk.append(r)
            continue
        bilgi[r] = x
    if bozuk:
        raise DilimHatasi(f"V'de ayrıştırılamayan {len(bozuk)} ad (ör. {bozuk[:2]})")
    alanlar = np.array([bilgi[r][0] for r in V], dtype=float)
    q_alt, q_ust = (float(x) for x in np.quantile(alanlar, KUANTILLER, method="linear"))
    alt = sorted(r for r in V if bilgi[r][0] <= q_alt)
    ust = sorted(r for r in V if bilgi[r][0] >= q_ust)
    if not q_alt < q_ust:
        raise DilimHatasi(f"q_alt {q_alt} ≥ q_ust {q_ust}")
    uclar = {"alt": alt, "ust": ust}
    for u, x in uclar.items():
        if len(x) < MIN_ADAY_UC:
            raise DilimHatasi(f"{u} uçta aday {len(x)} < {MIN_ADAY_UC} — DUR (boyut sessizce küçültülmez; şefe)")
    B = temiz["bolumler"]
    onay_kume = set().union(*(set(onay["bolumler"][k]) for k in ONAY_DILIMLERI))
    dev_sec, dev_aday_n = {}, {}
    for u, x in uclar.items():
        aday = [r for r in x if r not in onay_kume]
        dev_aday_n[u] = len(aday)
        if len(aday) < N_DEV_UC:
            raise DilimHatasi(f"dev {u} uç: dışlamadan sonra aday {len(aday)} < {N_DEV_UC}")
        dev_sec[u] = CY.sirala_seedli(aday, SEED_DEV)[:N_DEV_UC]
    dev = sorted(dev_sec["alt"] + dev_sec["ust"])
    haric_onay = set(dev) | set(B["val_blur_s0"]) | set(B["val_tilt_s0"]) | set(B["val_db_s0"]) | set(B["val_sec_s0"]) \
        | onay_kume
    if not (set(B["val5k_s0"]) <= set(B["val_sec_s0"]) and set(B["proxy_val_s0"]) <= set(B["val5k_s0"])):
        raise DilimHatasi("val_sec ⊃ val5k ⊃ proxy_val iç içeliği bozuk")
    onay_sec, onay_aday_n = {}, {}
    for u, x in uclar.items():
        aday = [r for r in x if r not in haric_onay]
        onay_aday_n[u] = len(aday)
        if len(aday) < N_ONAY_UC:
            raise DilimHatasi(f"onay {u} uç: dışlamadan sonra aday {len(aday)} < {N_ONAY_UC}")
        onay_sec[u] = CY.sirala_seedli(aday, SEED_ONAY)[:N_ONAY_UC]
    onl = sorted(onay_sec["alt"] + onay_sec["ust"])
    # ── denetimler (assert = DilimHatasi; sessiz geçiş yok)
    tr = set(L["train"])
    test_ad = set(L["test"]).union(*(set(L[t]) for t in CY.TEST_ALT))
    den = {"n_dev": len(dev), "n_onay": len(onl), "dev_tekil": len(set(dev)), "onay_tekil": len(set(onl)),
           "train_kesisim_dev": len(set(dev) & tr), "train_kesisim_onay": len(set(onl) & tr),
           "test_ad_kesisim_dev": len(set(dev) & test_ad), "test_ad_kesisim_onay": len(set(onl) & test_ad),
           "iki_liste_kesisim": len(set(dev) & set(onl)),
           "dev_onay_dilimleri_kesisim": len(set(dev) & onay_kume),
           "onay_dev_dilimleri_kesisim": {k: len(set(onl) & set(B[k])) for k in
                                          ("val_blur_s0", "val_tilt_s0", "val_db_s0", "val_sec_s0", "val5k_s0",
                                           "proxy_val_s0")},
           "onay_eski_onay_kesisim": len(set(onl) & onay_kume),
           "uc_kesisim_dev": len(set(dev_sec["alt"]) & set(dev_sec["ust"]))}
    tazesha = {r: sha1_fn(r) for r in sorted(set(dev) | set(onl))}
    okunamayan = [r for r, h in tazesha.items() if not h]
    den["taze_sha1_n"], den["taze_sha1_okunamayan"] = len(tazesha), len(okunamayan)
    if test_sha1 is not None:
        den["test_bayt_ozdes_dev"] = sum(tazesha[r] in test_sha1 for r in dev)
        den["test_bayt_ozdes_onay"] = sum(tazesha[r] in test_sha1 for r in onl)
    hatalar = []
    if len(dev) != 2 * N_DEV_UC or len(set(dev)) != len(dev):
        hatalar.append(f"dev boyutu {len(dev)} (tekil {len(set(dev))}) ≠ {2 * N_DEV_UC}")
    if len(onl) != 2 * N_ONAY_UC or len(set(onl)) != len(onl):
        hatalar.append(f"onay boyutu {len(onl)} ≠ {2 * N_ONAY_UC}")
    for k in ("train_kesisim_dev", "train_kesisim_onay", "test_ad_kesisim_dev", "test_ad_kesisim_onay",
              "iki_liste_kesisim", "dev_onay_dilimleri_kesisim", "onay_eski_onay_kesisim", "uc_kesisim_dev",
              "taze_sha1_okunamayan"):
        if den[k]:
            hatalar.append(f"{k} = {den[k]} (0 olmalı)")
    if any(den["onay_dev_dilimleri_kesisim"].values()):
        hatalar.append(f"onay ∩ dev dilimleri {den['onay_dev_dilimleri_kesisim']}")
    if test_sha1 is None:
        hatalar.append("test sha1 kümesi verilmedi — testle bayt-özdeş denetimi yapılamadı")
    elif den["test_bayt_ozdes_dev"] or den["test_bayt_ozdes_onay"]:
        hatalar.append(f"testle bayt-özdeş: dev {den['test_bayt_ozdes_dev']}, onay {den['test_bayt_ozdes_onay']}")
    if hatalar:
        raise DilimHatasi("denetim KALDI: " + " | ".join(hatalar))

    def ozet(rs):
        if not rs:
            return {"n": 0}
        return {"n": len(rs), "alan_medyan_px2": st.median(bilgi[r][0] for r in rs),
                "alan_min_px2": min(bilgi[r][0] for r in rs), "alan_max_px2": max(bilgi[r][0] for r in rs),
                "zarf_yukseklik_medyan_px": st.median(bilgi[r][1][3] - bilgi[r][1][1] for r in rs),
                "zarf_genislik_medyan_px": st.median(bilgi[r][1][2] - bilgi[r][1][0] for r in rs),
                "bulaniklik_medyan": st.median(bilgi[r][2]["bulaniklik"] for r in rs),
                "parlaklik_medyan": st.median(bilgi[r][2]["parlaklik"] for r in rs)}
    betimsel = {
        "V": ozet(V),
        "uc_havuz": {u: ozet(x) for u, x in uclar.items()},
        "val_olcek_s0": {u: ozet(x) for u, x in dev_sec.items()},
        "onay_olcek_s1": {u: ozet(x) for u, x in onay_sec.items()},
        "val_olcek_s0_dev_dilim_kesisim": {k: len(set(dev) & set(B[k])) for k in
                                           ("val_blur_s0", "val_db_s0", "val_tilt_s0", "val_sec_s0", "proxy_val_s0")},
    }
    return {"dev": {DEV_AD: dev}, "onay": {ONAY_AD: onl},
            "esikler": {"q_alt": q_alt, "q_ust": q_ust, "kuantiller": list(KUANTILLER),
                        "yontem": "numpy.quantile(alan_V, [0.05, 0.95], method='linear')", "V_n": len(V),
                        "alan_tanimi": "kose_zarfi (4 köşenin eksen-hizalı zarfı) genişlik × yükseklik, orijinal px²"},
            "aday": {"uc_havuz": {u: len(x) for u, x in uclar.items()}, "dev_dislama_sonrasi": dev_aday_n,
                     "onay_dislama_sonrasi": onay_aday_n, "min_aday_uc": MIN_ADAY_UC},
            "denetim": den, "betimsel": betimsel, "taze_sha1": tazesha}


def _oku(p: Path):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def _test_sha1(o: CY.Ortam, L: dict, isci: int) -> tuple[set, dict]:
    test_tum = sorted(set(L["test"]).union(*(set(L[t]) for t in CY.TEST_ALT)))
    onb = {}
    yol = o.splits.parent / "hash" / "ccpd_sha1.tsv"
    if yol.exists():
        for s in yol.read_text(encoding="utf-8").splitlines():
            if "\t" in s:
                r, v = s.split("\t", 1)
                onb[r] = v
    eksik = [r for r in test_tum if not onb.get(r)]
    if eksik:  # önbellekte olmayan test sha1'i taze hesaplanır (önbelleğe YAZILMAZ)
        with cf.ThreadPoolExecutor(max(1, isci)) as ex:
            for r, h in zip(eksik, ex.map(lambda r: CY._sha1(o.ham / r), eksik, chunksize=256)):
                onb[r] = h or ""
    bos = [r for r in test_tum if not onb.get(r)]
    if bos:
        raise DilimHatasi(f"{len(bos)} test görüntüsünün sha1'i okunamadı (ör. {bos[:2]})")
    return {onb[r] for r in test_tum}, {"test_dosya": len(test_tum), "onbellekten": len(test_tum) - len(eksik),
                                        "taze": len(eksik), "onbellek": CY.dosya_sha256(yol) if yol.exists() else None}


def cmd_uret(a) -> int:
    t0 = time.time()
    o = _ortam(a.veri, a.ham)
    L = o.resmi_listeler()
    tj, oj = o.splits / "ccpd_temiz_seed0.json", o.splits / "ccpd_valalt_onay_seed0.json"
    temiz, onay = _oku(tj), _oku(oj)
    ts, tbilgi = _test_sha1(o, L, a.isci)
    tazesha = {}

    def sha1_fn(r):
        return tazesha[r]
    # önce seçim (sha1 gerektirmez), sonra yalnız seçilen görüntülerin taze sha1'i (paralel), sonra tam denetim
    R0 = None
    try:
        R0 = dilim_uret(L, temiz, onay, sha1_fn=lambda r: "x", test_sha1=set())
    except DilimHatasi as e:
        if "testle bayt" not in str(e):
            raise
    secilen = sorted(set(R0["dev"][DEV_AD]) | set(R0["onay"][ONAY_AD])) if R0 else []
    with cf.ThreadPoolExecutor(max(1, a.isci)) as ex:
        for r, h in zip(secilen, ex.map(lambda r: CY._sha1(o.ham / r), secilen, chunksize=64)):
            tazesha[r] = h
    R = dilim_uret(L, temiz, onay, sha1_fn=sha1_fn, test_sha1=ts)
    if R["dev"] != R0["dev"] or R["onay"] != R0["onay"]:
        raise DilimHatasi("iki geçişte seçim farklı (determinizm ihlali)")
    kaynak = {"ccpd_official/val.txt": CY.dosya_sha256(o.resmi / "val.txt"),
              "ccpd_official/train.txt": CY.dosya_sha256(o.resmi / "train.txt"),
              "ccpd_official/test.txt": CY.dosya_sha256(o.resmi / "test.txt"),
              "ccpd_temiz_seed0.json": CY.dosya_sha256(tj), "ccpd_valalt_onay_seed0.json": CY.dosya_sha256(oj),
              "c4_olcek_dilim.py": CY.dosya_sha256(Path(__file__))}
    ortak = {"olusturma": CY.simdi(), "ek_f": "hipotezler/K4-protokol-ek-F-calisma4.md §2 (taslak; şef kararları K6 "
                                           "YAPILMAZ, K7 5/95)",
             "kural": __doc__.split("Kural (Ek F §2; sonuçtan önce sabit):")[1].split("Alt komutlar:")[0].strip(),
             "kaynak_sha256": kaynak, "esikler": R["esikler"], "aday": R["aday"], "test_sha1": tbilgi,
             "denetim": R["denetim"]}
    dev_veri = {**ortak, "seed": SEED_DEV, "betimsel": R["betimsel"], "bolumler": R["dev"],
                "sayilar": {DEV_AD: len(R["dev"][DEV_AD])}, "liste_icerik_sha256": {DEV_AD: liste_sha(R["dev"][DEV_AD])}}
    onay_veri = {**ortak, "seed": SEED_ONAY, "bolumler": R["onay"], "sayilar": {ONAY_AD: len(R["onay"][ONAY_AD])},
                 "liste_icerik_sha256": {ONAY_AD: liste_sha(R["onay"][ONAY_AD])},
                 "not": "ONAY dilimi (Ek F §6.5; ikincil). Seçimde KULLANILMAZ; dosya adı '_onay_' içerir → "
                        "k4_ortak.okuma_izni ajan/B1/B2 rollerine kapalı."}
    yazilan = {}
    for ad, veri in ((DEV_JSON, dev_veri), (ONAY_JSON, onay_veri)):
        hedef = o.splits / ad
        if hedef.exists():
            eski = _oku(hedef)
            if eski["bolumler"] == veri["bolumler"] and eski["esikler"] == veri["esikler"]:
                yazilan[ad] = f"zaten var ve aynı → dokunulmadı ({CY.dosya_sha256(hedef)[:12]}…)"
                continue
            if not a.zorla:
                raise DilimHatasi(f"{hedef} farklı içerikle var — --zorla olmadan yazılmaz (ilk Ç4 koşumundan sonra "
                                  f"ASLA)")
        CY.atomik_json(hedef, veri)
        yazilan[ad] = CY.dosya_sha256(hedef)
    print(json.dumps({"yazilan": yazilan, "esikler": R["esikler"], "aday": R["aday"], "denetim": R["denetim"],
                      "betimsel": R["betimsel"], "test_sha1": tbilgi, "sure_sn": round(time.time() - t0, 1)},
                     ensure_ascii=False, indent=1))
    return 0


def cmd_kur(a) -> int:
    o = _ortam(a.veri, a.ham)
    rapor = {}
    for js, ad in ((DEV_JSON, DEV_AD), (ONAY_JSON, ONAY_AD)):
        j = _oku(o.splits / js)
        CY.bolum_kur(o, ad, j["bolumler"][ad], rapor, etiket="kose_zarfi", isci=a.isci)
    yd = o.yolo / "yaml"
    yp = yd / YAML_AD
    CY.yaml_yaz(yp, o.yolo, "proxy_train_s0", DEV_AD,
                "GELİŞTİRME dilimi val_olcek (Ç4, Ek F §2; ölçek uçları; val türevi; test DEĞİL) — "
                "model.val(data=..., split='val')")
    rp = o.yolo / RAPOR_AD
    eski = _oku(rp) if rp.exists() else {}
    eski.update(rapor)
    eski["_yaml"] = {YAML_AD: CY.dosya_sha256(yp)}
    CY.atomik_json(rp, eski)
    print(json.dumps({k: {x: v[x] for x in ("liste", "yazilan", "atlanan", "liste_sha256")} for k, v in rapor.items()},
                     ensure_ascii=False, indent=1))
    return 0 if all(not v["atlanan"] for v in rapor.values()) else 1


def cmd_dogrula(a) -> int:
    o = _ortam(a.veri, a.ham)
    import rakip_kos as RK
    import k4_ortak as KO

    out, sorun = {}, []
    for js, ad in ((DEV_JSON, DEV_AD), (ONAY_JSON, ONAY_AD)):
        j = _oku(o.splits / js)
        bek = j["bolumler"][ad]
        lp = o.yolo / "lists" / f"{ad}.txt"
        satir = CY.liste_oku(lp)
        adlar = [Path(s).name for s in satir]
        beklenen = [r.replace("\\", "/").replace("/", "__", 1) for r in bek]
        img = sorted(p.name for p in (o.yolo / ad / "images").iterdir())
        lab = sorted(p.name for p in (o.yolo / ad / "labels").iterdir() if p.suffix == ".txt")
        uyumsuz = 0
        for r in bek:
            alt, taban = r.split("/", 1)
            m = CY.ayristir(taban)
            W, H = CY.goruntu_boyutu(str(o.ham / alt / taban))
            s = CY.yolo_satiri(CY.etiket_kutusu(m, "kose_zarfi"), W, H)
            et = (o.yolo / ad / "labels" / f"{alt}__{taban[:-4]}.txt").read_text(encoding="ascii").strip()
            uyumsuz += et != s
        e = {"split_n": len(bek), "liste_n": len(satir), "images_n": len(img), "labels_n": len(lab),
             "liste=split": sorted(adlar) == sorted(beklenen), "etiket_uyumsuz": uyumsuz,
             "liste_sha256": CY.dosya_sha256(lp), "split_json_sha256": CY.dosya_sha256(o.splits / js)}
        if not (e["liste=split"] and e["liste_n"] == e["images_n"] == e["labels_n"] == e["split_n"] and not uyumsuz):
            sorun.append(f"{ad}: {e}")
        out[ad] = e
    yp = o.yolo / "yaml" / YAML_AD
    out["test_kilidi_val_olcek"] = RK.test_nedeni("val_olcek", yp)
    if out["test_kilidi_val_olcek"]:
        sorun.append(f"rakip_kos test kilidi val_olcek'i reddediyor: {out['test_kilidi_val_olcek']}")
    try:
        KO.okuma_izni(o.yolo / "lists" / f"{ONAY_AD}.txt", "ajan")
        sorun.append("onay_olcek_s1 listesi ajan rolüne AÇIK (kapalı olmalı)")
        out["onay_ajan_kapali"] = False
    except KO.BilgiAkisiIhlali:
        out["onay_ajan_kapali"] = True
    try:
        KO.okuma_izni(o.splits / ONAY_JSON, "B2")
        sorun.append("onay split JSON'u B2 rolüne AÇIK")
    except KO.BilgiAkisiIhlali:
        out["onay_json_b2_kapali"] = True
    out["sorun"] = sorun
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if not sorun else 2


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--veri", default=None, help="WS/data (vars.; 8.3 kısa yola çevrilir)")
    ap.add_argument("--ham", default=None)
    sp = ap.add_subparsers(dest="cmd", required=True)
    u = sp.add_parser("uret")
    u.add_argument("--zorla", action="store_true")
    u.add_argument("--isci", type=int, default=4)
    k = sp.add_parser("kur")
    k.add_argument("--isci", type=int, default=4)
    sp.add_parser("dogrula")
    a = ap.parse_args(argv)
    try:
        return {"uret": cmd_uret, "kur": cmd_kur, "dogrula": cmd_dogrula}[a.cmd](a)
    except DilimHatasi as e:
        print(f"DUR: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
