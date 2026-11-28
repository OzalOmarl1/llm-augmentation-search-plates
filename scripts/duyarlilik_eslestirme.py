# -*- coding: utf-8 -*-
"""duyarlilik_eslestirme.py — hakem-raporu-2 K2 ve Ö1 için BETİMSEL duyarlılık analizi (şef, 2026-10-19).
Yalnız mühürlü sonuç dosyalarını okur; ön-kayıtlı kararları değiştirmez.
(1) Her birincil test için eşleştirilmiş farkların SD'si ile eşleştirilmemiş birleşik SD'yi (sqrt(s_x^2 + s_y^2))
    karşılaştırır ve Welch t testini (eşleştirilmemiş) uygular.
(2) 15 testin ham p değerlerine tek bir Holm düzeltmesi (global) ve H3_C hariç 14 test üzerinde Holm uygular.
Çıktı: sonuclar/duyarlilik-eslestirme.json. Kullanım: env/.venv/Scripts/python.exe -I -X utf8 scripts/duyarlilik_eslestirme.py"""
import json
import math
import re
import statistics as st
from pathlib import Path

from scipy import stats

WS = Path(__file__).resolve().parents[1]
S = WS / "sonuclar"
oku = lambda p: json.loads((S / p).read_text(encoding="utf-8"))


def seed_of(run):
    return int(re.search(r"_s(\d+)$", run).group(1))


def onay_degerleri(etap, desen):
    """etap onayında run adı desene uyan modellerin seed → S_onay sözlüğü."""
    M = oku(f"onay/{etap}/onay_sonuclari.json")["modeller"]
    return {seed_of(r): v["S_onay"] for r, v in M.items() if re.search(desen, r)}


def ozet(ad, x, y):
    ss = sorted(set(x) & set(y))
    xs, ys = [x[s] for s in ss], [y[s] for s in ss]
    d = [a - b for a, b in zip(xs, ys)]
    sd_p = st.stdev(d)
    sd_u = math.sqrt(st.variance(xs) + st.variance(ys))
    w = stats.ttest_ind(xs, ys, equal_var=False)
    return {"test": ad, "n": len(ss), "ort": st.mean(d), "sd_eslestirilmis": sd_p, "sd_eslestirilmemis": sd_u,
            "r": float(stats.pearsonr(xs, ys)[0]), "welch_t": float(w.statistic), "welch_p": float(w.pvalue)}


out = []
out.append(ozet("S1 onay: B0 (kart finalisti) − B2 m04",
                onay_degerleri("proxy", r"baseline_proxy_s\d+$"), onay_degerleri("proxy", r"B2_tune_m04_s\d+$")))
out.append(ozet("S2 onay: B0 (kart finalisti) − B2 m02",
                onay_degerleri("d2k", r"baseline_d2k_s\d+$"), onay_degerleri("d2k", r"B2_tune_d2k_m02_s\d+$")))
b0_3 = onay_degerleri("d2kb", r"baseline_d2kb_s\d+$")
a3_3 = onay_degerleri("d2kb", r"A3_llm_j06_d2kb_s\d+$")
b2_3 = onay_degerleri("d2kb", r"B2_tune_d2kb_m04_s\d+$")
out.append(ozet("S3 onay H3_A: A3 − B0", a3_3, b0_3))
out.append(ozet("S3 onay H3_B: A3 − B2", a3_3, b2_3))
for n_, v in oku("test/k5_istatistik.json")["aile_birincil"]["testler"].items():
    x = {r["seed"]: r["x"] for r in v["seedler"]}
    y = {r["seed"]: r["y"] for r in v["seedler"]}
    out.append(ozet(f"kilitli test {n_}", x, y))
H = oku("harici/harici_sonuclari.json")["modeller"]
D = oku("c4-dondurma.json")["final_modeller"]
kol = {}
for run, m in D.items():
    kol.setdefault(m["anahtar"], {})[int(m["seed"])] = H[run]["imgsz_1920"]["crpd_test"]["mAP50_95"]
out.append(ozet("S4 dış test H4_A: j06 − π0", kol["A3_llm_c4_j06"], kol["m04"]))
out.append(ozet("S4 dış test H4_B: j06 − B0", kol["A3_llm_c4_j06"], kol["B0"]))

# (2) global Holm
C = oku("capraz-calisma-ozet.json")["satirlar"]
P = [(r["calisma"] + " " + r["asama"] + " " + r["karsilastirma"], r["p"]) for r in C if "p" in r]


def holm(ps):
    m = len(ps)
    sira = sorted(range(m), key=lambda i: ps[i][1])
    adj, onceki = [None] * m, 0.0
    for k, i in enumerate(sira):
        onceki = max(onceki, min(1.0, (m - k) * ps[i][1]))
        adj[i] = onceki
    return [(ps[i][0], ps[i][1], adj[i]) for i in range(m)]


g15 = holm(P)
g14 = holm([p for p in P if "H3_C" not in p[0]])
J = {"not": "BETİMSEL duyarlılık; ön-kayıtlı kararlar aile içi Holm ile verildi ve değişmez.",
     "eslestirme": out, "global_holm_15": g15, "global_holm_14_H3C_haric": g14}
(S / "duyarlilik-eslestirme.json").write_text(json.dumps(J, ensure_ascii=False, indent=1), encoding="utf-8")
for r in out:
    print(f"{r['test'][:52]:52s} n={r['n']:2d} ort {r['ort']:+.4f} SD_es {r['sd_eslestirilmis']:.4f} "
          f"SD_esz {r['sd_eslestirilmemis']:.4f} r {r['r']:+.2f} Welch p {r['welch_p']:.4f}")
print("--- global Holm (15)")
for a, p, q in sorted(g15, key=lambda t: t[1]):
    print(f"{a[:70]:70s} p {p:.4f} Holm15 {q:.3f}")
print("--- global Holm (14, H3_C hariç)")
for a, p, q in sorted(g14, key=lambda t: t[1])[:4]:
    print(f"{a[:70]:70s} p {p:.4f} Holm14 {q:.3f}")
