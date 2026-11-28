# -*- coding: utf-8 -*-
"""SALT-OKUR: dev listeleri (val türevleri + weather_dev) ile resmî test arasında bayt-özdeş (sha1) sayımı.
Aday daraltma: yalnız aynı plaka dizisini paylaşan dosyalar hash'lenir (şefin train∩test çift dosyasındaki yöntem;
tam koşumun 1238 sayısıyla birebir tuttuğu bildirildi). Ayrıca val∩test toplamının 1177 ile tutup tutmadığı denetlenir.
Kullanım: python -I -X utf8 dev_test_kesisim.py <WS_kisa> <cikti.json>"""
import hashlib, json, os, sys, time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

WS = Path(sys.argv[1]); OUT = Path(sys.argv[2])
SP = WS / "data" / "splits"; HAM = WS / "data" / "raw" / "CCPD2019"; LST = WS / "data" / "yolo" / "lists"
oku = lambda p: [s.strip() for s in Path(p).read_text(encoding="utf-8").splitlines() if s.strip()]
def plaka(r):
    p = os.path.basename(r)[:-4].split("-")
    return p[4] if len(p) == 7 else None
L = {k: oku(SP / "ccpd_official" / f"{k}.txt") for k in ["train", "val", "test"]}
D = json.load(open(SP / "ccpd_dilimler_seed0.json", encoding="utf-8"))["bolumler"]
weather = D["weather_dev"]
test_pl = defaultdict(list)
for r in L["test"]:
    test_pl[plaka(r)].append(r)
aday_dev = [r for r in L["val"] + weather if plaka(r) in test_pl]
aday_test = sorted({t for r in aday_dev for t in test_pl[plaka(r)]})
tum = sorted(set(aday_dev) | set(aday_test))
t0 = time.time()
def h(r): return r, hashlib.sha1((HAM / r).read_bytes()).hexdigest()
with ThreadPoolExecutor(8) as ex:
    sh = dict(ex.map(h, tum, chunksize=128))
sure = round(time.time() - t0, 1)
test_sha = {sh[r] for r in aday_test}
kirli = {r for r in aday_dev if sh[r] in test_sha}
alt_of_sha = defaultdict(set)
for r in aday_test:
    alt_of_sha[sh[r]].add(r.split("/")[0])
R = {"yontem": "aynı plaka dizisi koşullu aday daraltma + sha1 (salt-okur, scratchpad)", "hashlenen": len(tum), "sure_sn": sure,
     "val_aday": sum(1 for r in aday_dev if r.startswith("ccpd_base/")), "weather_aday": sum(1 for r in aday_dev if r.startswith("ccpd_weather/")),
     "val_test_bayt_ozdes_val_goruntusu": sum(1 for r in kirli if r.startswith("ccpd_base/")),
     "weather_test_bayt_ozdes": sum(1 for r in kirli if r.startswith("ccpd_weather/")),
     "val_kirli_test_alt_kume": dict(Counter(a for r in kirli if r.startswith("ccpd_base/") for a in alt_of_sha[sh[r]])),
     "weather_kirli_test_alt_kume": dict(Counter(a for r in kirli if r.startswith("ccpd_weather/") for a in alt_of_sha[sh[r]])),
     "val_test_bayt_ozdes_test_giris": sum(1 for r in aday_test if sh[r] in {sh[x] for x in kirli if x.startswith("ccpd_base/")}),
     "listeler": {}}
for ad in ["proxy_val_s0", "val5k_s0", "val_sec_s0", "val_tilt_s0", "val_blur_s0", "val_db_s0", "weather_dev_s0"]:
    rels = {os.path.basename(p).replace("__", "/", 1) for p in oku(LST / f"{ad}.txt")}
    R["listeler"][ad] = {"n": len(rels), "test_ile_bayt_ozdes": len(rels & kirli)}
for ad in ["val_tilt", "val_blur", "val_db", "weather_dev"]:
    R["listeler"][ad + "(tam)"] = {"n": len(D[ad]), "test_ile_bayt_ozdes": len(set(D[ad]) & kirli)}
R["proxy_train_s0_test_ile_bayt_ozdes"] = None  # train tarafı şefin çift dosyasında (134)
OUT.write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(R, ensure_ascii=False, indent=1))
