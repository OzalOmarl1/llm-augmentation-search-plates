# -*- coding: utf-8 -*-
"""capraz_calisma_ozet.py — S1–S4 bütün ön-kayıtlı birincil testlerinin tek özeti (şef, 2026-10-19). Yalnız mühürlü
istatistik dosyalarını okur; yeni test yapmaz. Her satıra t-dağılımlı %95 GA eklenir (testin kendi df'i ve SE'si).
Çıktı: sonuclar/capraz-calisma-ozet.json. Kullanım: env/.venv/Scripts/python.exe -I -X utf8 scripts/capraz_calisma_ozet.py"""
import json
import math
from pathlib import Path

from scipy import stats

WS = Path(__file__).resolve().parents[1]
S = WS / "sonuclar"
oku = lambda p: json.loads((S / p).read_text(encoding="utf-8"))


def satir(calisma, asama, karsilastirma, ort, se, df, p, p_holm, anlamli, n, aile):
    tc = stats.t.ppf(0.975, df)
    return {"calisma": calisma, "asama": asama, "karsilastirma": karsilastirma, "n": n, "df": df, "ort": ort,
            "ga95": [ort - tc * se, ort + tc * se], "p": p, "p_holm": p_holm, "anlamli": anlamli, "aile": aile}


out = []
h = oku("k4-istatistik.json")["testler"]["H_C"]
out.append(satir("S1", "onay", "B0 (ajan finalisti) − B2 m04", h["ort"], h["sigma_D"] / math.sqrt(h["n"]), h["df"],
                 h["p"], h["p_holm"], h["anlamli"], h["n"], "S1 birincil (onay)"))
for ad, key, aile in (("k4-d2k-istatistik.json", "birincil_6_1", "S2 birincil (onay)"),
                      ("k4-d2kb-istatistik.json", "birincil_5_1", "S3 birincil (onay)")):
    for n_, v in oku(ad)[key]["testler"].items():
        if "atlandi" in v:
            out.append({"calisma": aile[:2], "asama": "onay", "karsilastirma": n_, "atlandi": v["atlandi"], "aile": aile})
            continue
        out.append(satir(aile[:2], "onay", f"{n_}: {v.get('ajan', 'A3')} − {v['rakip']}", v["ort"],
                         v["sd"] / math.sqrt(v["n"]), v["df"], v["p"], v["p_holm"], v["anlamli"], v["n"], aile))
for n_, v in oku("test/k5_istatistik.json")["aile_birincil"]["testler"].items():
    out.append(satir(v["calisma"].replace("C", "S"), "kilitli test", f"{v['x']} − {v['y']} [{v['kume']}]", v["ort"],
                     v["sd"] / math.sqrt(v["n"]), v["df"], v["p"], v["p_holm"], v["p_holm"] < 0.05, v["n"],
                     "K5 kilitli test (Holm m=8)"))
for n_, v in oku("harici/c4_istatistik.json")["birincil_8_1"]["testler"].items():
    out.append(satir("S4", "dış test (CRPD, 1920)", f"{n_}: {v['x']} − {v['y']}", v["ort"], v["sd"] / math.sqrt(v["n"]),
                     v["df"], v["p"], v["p_holm"], v["anlamli"], v["n"], "S4 birincil (dış test)"))
(S / "capraz-calisma-ozet.json").write_text(json.dumps({"not": "S1–S4 ön-kayıtlı birincil testler; GA t-tabanlı, betimsel ek",
                                                        "satirlar": out}, ensure_ascii=False, indent=1), encoding="utf-8")
for r in out:
    if "atlandi" in r:
        print(f"{r['calisma']:3s} {r['asama']:22s} {r['karsilastirma']:40s} ATLANDI ({r['atlandi']})")
    else:
        print(f"{r['calisma']:3s} {r['asama']:22s} {r['karsilastirma'][:48]:48s} {r['ort']:+.4f} [{r['ga95'][0]:+.4f},{r['ga95'][1]:+.4f}] Holm {r['p_holm']:.3f} {'ANLAMLI' if r['anlamli'] else '-'}")
