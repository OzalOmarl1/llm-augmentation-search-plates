# -*- coding: utf-8 -*-
"""
b1g_ccpd2020_val.py — Ek B B1g + Ek D §1–3 (+ §5): dondurulmuş modelleri CCPD2020 resmî VAL'inde (ince ayarsız)
BİR KEZ değerlendirir. (makale için sonradan eklendi — deney-gelistirici, 2026-10-11). GPU işidir; ŞEF koşturur.

Modeller (k5_ortak.model_plani): T-tam (Ç1 K3 baseline_s1..s3 + Ek A3 B2_tune_m04 tam s1), T-Ç1 (k4-dondurma-proxy.json
B0 + B2 finalisti s1–5), T-Ç2 (k4-d2k-dondurma.json B0 + B2 finalisti s1–5), T-Ç3 (Ek D §5; k4-d2kb-dondurma.json,
opsiyonel — yoksa --eksik-calisma-gerekce olmadan DUR).
Ayarlar onay_degerlendir.py ile BİREBİR aynı: aynı fonksiyon (onay_degerlendir.ultralytics_degerlendir; imgsz 640,
batch 2×eğitim (32), rect, quantize=16 (val_fp16), save_json, plots=False) + ayarlar_kosumdan. Bu fonksiyon test
listelerini REDDEDER (rakip_kos.test_nedeni) — bu betik hiçbir yoldan test açamaz.

Alt komutlar
  degerlendir [--kuru] [--calismalar C1,C2,C3] [--dondurma C3=yol] [--eksik-calisma-gerekce ".."] [--ariza-yeniden ".."]
      1) Ek D sha256 = .sha256 dosyası  2) plan (eksik → DUR)  3) best.pt sha256 = dondurma kaydı / T-tam referansı
      4) küme: data/yolo/yaml/ccpd2020_val.yaml → lists/ccpd2020_val.txt; sha256 = ccpd2020_kurulum_raporu.json
      5) ön-uçuş (onay_degerlendir.on_ucus: B0 s1 val_blur_s0 yeniden hesap, |fark| ≤ 1e-6)  6) KİLİT
      sonuclar/b1g/KILIT_b1g.json (O_EXCL)  7) her model bir kez  8) sonuç sonuclar/b1g/b1g_sonuclari.json + preds
      9) MÜHÜR sonuclar/b1g/MUHUR.json.   --kuru: 1–4 + süre tahmini; model YÜKLENMEZ, kilit alınmaz.
  analiz   Ek D §3 B1g ailesi → sonuclar/b1g/b1g_istatistik.json (mühür doğrulanır).
  muhur-dogrula
Sonuç değerleri ekrana BASILMAZ (yalnız analiz çıktısı dosyaya).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI))
import k4_ortak as O  # noqa: E402
import k5_ortak as K  # noqa: E402

DIZIN = O.SONUCLAR / "b1g"
KILIT_ADI = "KILIT_b1g.json"
SONUC_ADI = "b1g_sonuclari.json"
ISTATISTIK = DIZIN / "b1g_istatistik.json"
KUME = "ccpd2020_val"
KUME_YAML = K.YAML_DIZINI / "ccpd2020_val.yaml"
KURULUM_RAPORU = O.WS / "data" / "yolo" / "ccpd2020_kurulum_raporu.json"


def kumeler_hazirla(yaml_yolu: Path = KUME_YAML, rapor: Path = KURULUM_RAPORU) -> dict:
    if not Path(yaml_yolu).exists():
        raise K.K5Hatasi(f"{yaml_yolu} yok (ccpd_to_yolo.py ccpd2020-kur --bolumler val)")
    lp = K.yaml_liste(yaml_yolu)
    if not lp.exists():
        raise K.K5Hatasi(f"liste yok: {lp}")
    sha = O.sha256_dosya(lp)
    R = json.loads(Path(rapor).read_text(encoding="utf-8")) if Path(rapor).exists() else {}
    ref = (R.get(KUME) or {}).get("liste_sha256")
    if ref and ref != sha:
        raise K.K5Hatasi(f"{KUME} liste sha256 {sha} ≠ kurulum raporu {ref} — kurulumdan sonra değişmiş; DUR")
    n = len(K.liste_satirlari(lp))
    return {KUME: {"yaml": O._p(yaml_yolu), "liste": str(lp), "n": n, "sha256": sha, "kurulum_sha256": ref}}


def b1g_degerlendir_fn(model_pt, liste, data_kos, ayar, cikti, ad):
    """onay_degerlendir.ultralytics_degerlendir (test listesini reddeder) + görüntü sayımı (StatYakalayici)."""
    import yaml
    import onay_degerlendir as OD

    names = (yaml.safe_load(Path(data_kos).read_text(encoding="utf-8")) or {}).get("names") or {0: "plate"}
    if isinstance(names, list):
        names = dict(enumerate(names))
    with K.StatYakalayici() as y:
        r = OD.ultralytics_degerlendir(model_pt, liste, data_kos, ayar, cikti, ad)
    hepsi = K.alt_kume_metrikleri(y.kayitlar, lambda _n: "hepsi", names).get("hepsi", {})
    fark = max(abs(hepsi.get(k, float("nan")) - r[k]) for k in K.METRIKLER) if hepsi else float("nan")
    if not (fark <= 1e-9):
        raise K.K5Hatasi(f"{ad}: yakalanan istatistiklerden yeniden hesap Ultralytics sonucundan farklı ({fark})")
    return {**r, "n_degerlendirilen": len(y.kayitlar), "turetme_fark": fark}


def degerlendir(a, runs: Path = O.RUNS, dizin: Path = DIZIN, degerlendir_fn=b1g_degerlendir_fn, on_ucus_fn=None,
                kumeler_fn=kumeler_hazirla, ek_d: Path = K.EK_D) -> dict:
    ek_d_sha = K.ek_d_dogrula(ek_d)
    plan = K.cli_plan(a, runs, kuru=a.kuru)
    sha = K.sha_denetle(plan, kati=not a.kuru)
    kumeler = kumeler_fn()
    n_img = sum(v["n"] for v in kumeler.values())
    ozet = {"ek_d_sha256": ek_d_sha, "plan": K.plan_ozeti(plan, sha), "kumeler": kumeler,
            "sure_tahmini": K.sure_tahmini(n_img, len(kumeler), len(plan["modeller"])),
            "kilit_var": (dizin / KILIT_ADI).exists()}
    if a.kuru:
        ozet["kuru"] = True
        return ozet
    import onay_degerlendir as OD

    ou = on_ucus_fn or (lambda: OD.on_ucus(runs, degerlendir_fn))
    bilgi = {"tur": "B1g", "ek_d_sha256": ek_d_sha, "ek_e_sha256": K.ek_e_sha(),
             "kod_sha256": {"b1g_ccpd2020_val.py": O.sha256_dosya(Path(__file__)),
                            "k5_ortak.py": O.sha256_dosya(Path(K.__file__)),
                            "onay_degerlendir.py": O.sha256_dosya(Path(OD.__file__))},
             "dondurmalar": {c: {"yol": v["dondurma"], "sha256": v["dondurma_sha256"]}
                             for c, v in plan["calismalar"].items()},
             "eksik_calisma_gerekce": plan.get("eksik_calisma_gerekce"),
             "atlanan_calismalar": plan["atlanan_calismalar"]}
    return K.tek_sefer(dizin=dizin, kilit_adi=KILIT_ADI, sonuc_adi=SONUC_ADI, plan=plan, kumeler=kumeler,
                       degerlendir_fn=degerlendir_fn, on_ucus_fn=ou, bilgi=bilgi, ariza_gerekce=a.ariza_yeniden,
                       runs=runs, ilerleme_yolu=getattr(a, 'progress_out', None))


def analiz(dizin: Path = DIZIN, cikti: Path | None = None) -> dict:
    md = K.muhur_dogrula(dizin)
    if not md["gecti"]:
        raise K.K5Hatasi(f"mühür bozuk: {md['bozuk']}")
    S = json.loads((dizin / SONUC_ADI).read_text(encoding="utf-8"))
    out = {"zaman": O.simdi(), "kaynak": O._p(dizin / SONUC_ADI), "muhur_zaman": md["zaman"],
           "on_kayit": "Ek D §3 (+ §5): B1g ikincil aile, CCPD2020 val, eşleştirilmiş t (df 4), Holm, iki yönlü; "
                       "anlamlı = Holm p < 0.05. Birincil metrik mAP50-95; mAP50 ikincil metrik (aynı aile yapısında "
                       "ayrı Holm; karar mAP50-95 ailesinden okunur). T-tam betimsel.",
           "aile_birincil": K.aile_analizi(S, "b1g_ciftler", [KUME], K.BIRINCIL, "B1g (mAP50-95)"),
           "aile_ikincil_metrik": K.aile_analizi(S, "b1g_ciftler", [KUME], K.IKINCIL, "B1g (mAP50; ikincil metrik)"),
           "betimsel": {m: K.grup_betimsel(S, KUME, m) for m in K.METRIKLER},
           "sayim_uyarilari": S.get("sayim_uyarilari", []),
           "not": "Hiçbir B1g sonucu seçimi, kartı veya K5 çıkışını değiştirmez (Ek D §3)."}
    O.atomik_json(cikti or (dizin / ISTATISTIK.name), out)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    d = sp.add_parser("degerlendir")
    K.cli_ortak_argumanlar(d)
    sp.add_parser("analiz")
    sp.add_parser("muhur-dogrula")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "degerlendir":
            r = degerlendir(a)
            if a.kuru:
                print(json.dumps(r, ensure_ascii=False, indent=1))
                if a.metrics_out:
                    O.atomik_json(Path(a.metrics_out), {"kuru": 1, "n_model": r["plan"]["n_model"],
                                                        "eksik_n": len(r["plan"]["eksik"]),
                                                        "sorun_n": len(r.get("sorunlar", [])), "toplam_sn": 0.0})
                if r["plan"]["eksik"]:
                    print("KURU: planda EKSİK var — gerçek değerlendirme DURUR.")
                    return 3
                return 0
            K.metrics_yaz(a.metrics_out, r, DIZIN / "MUHUR.json")
            print(f"MÜHÜRLENDİ: {r} — değerler burada BASILMAZ (analiz alt komutu).")
            return 0
        if a.cmd == "analiz":
            r = analiz()
            print(f"yazıldı: {O._p(DIZIN / ISTATISTIK.name)} (aile m={r['aile_birincil']['m']})")
            return 0
        r = K.muhur_dogrula(DIZIN)
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r["gecti"] else 2
    except K.K5Hatasi as e:
        print(f"B1g DUR: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
