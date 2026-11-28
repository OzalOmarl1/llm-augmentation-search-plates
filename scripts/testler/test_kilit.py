# -*- coding: utf-8 -*-
"""Birim test: rakip_kos.py TEST KİLİDİ (veri gerektirmez; geçici sahte listeler/yaml'lar üretir).
Kullanım: python scripts/testler/test_kilit.py   → her vaka için GEÇTİ/KALDI, çıkış 0 = hepsi geçti."""
import argparse
import shutil
import sys
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WS / "scripts"))
import rakip_kos as rk  # noqa: E402

T = WS / "data" / "_smoke" / "_kilit_test"
shutil.rmtree(T, ignore_errors=True)
for d in ("test_blur/images", "test_db/images", "val_blur_s0/images", "lists", "yaml"):
    (T / d).mkdir(parents=True, exist_ok=True)
(T / "test_blur/images/ccpd_blur__0001-90_88-1&2_3&4.jpg").write_bytes(b"x")
(T / "test_db/images/ccpd_db__0002.jpg").write_bytes(b"x")
(T / "val_blur_s0/images/ccpd_base__0003.jpg").write_bytes(b"x")


def yaz(ad, satirlar):
    p = T / ad
    p.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    return p


L = T / "lists"
vakalar_red = {
    "ad 'test_blur'": ("test_blur", yaz("lists/dev_ok.txt", [str(T / "val_blur_s0/images/ccpd_base__0003.jpg")])),
    "ad 'KILITLI_x'": ("KILITLI_x", None),
    "liste satırı test_blur/images/ccpd_blur__": ("dev", yaz("lists/karisik.txt",
        [str(T / "val_blur_s0/images/ccpd_base__0003.jpg")] * 3 + [str(T / "test_blur/images/ccpd_blur__0001-90_88-1&2_3&4.jpg")])),
    "satır yalnız ccpd_tilt__ deseni (test klasörü yok)": ("dev", yaz("lists/gizli.txt", ["/d/yolo/val_x/images/ccpd_tilt__9.jpg"])),
    "satır ./ göreli test_ dizini": ("dev", yaz("lists/goreli.txt", ["./test_fn/images/a.jpg"])),
    "eski biçim /ccpd_blur/ klasörü": ("dev", yaz("lists/eski.txt", ["D:/CCPD2019/ccpd_blur/0001.jpg"])),
    "liste dosyası test_blur/ altında": ("dev", yaz("test_blur/liste.txt", ["a.jpg"])),
    "liste adı ccpd_fn.txt": ("dev", yaz("lists/ccpd_fn.txt", ["a.jpg"])),
    "liste adı test.txt": ("dev", yaz("lists/test.txt", ["a.jpg"])),
    "yaml adı KILITLI_test_blur.yaml": ("dev", yaz("yaml/KILITLI_test_blur.yaml", [f"path: '{T}'", "val: lists/dev_ok.txt", "names:", "  0: plate"])),
    "yaml adı kilitli_x.yml (küçük harf)": ("dev", yaz("yaml/kilitli_x.yml", [f"path: '{T}'", "val: lists/dev_ok.txt"])),
    "yaml val → test_db/images dizini": ("dev", yaz("yaml/dev_masum_ad.yaml", [f"path: '{T}'", "val: test_db/images", "names:", "  0: plate"])),
    "yaml val → içeriği ccpd_blur__ olan liste": ("dev", yaz("yaml/dev_masum2.yaml", [f"path: '{T}'", "val: lists/karisik.txt"])),
    "dizin kaynağı test_db/images": ("dev", T / "test_db/images"),
}
vakalar_kabul = {
    "temiz liste (ccpd_base__)": ("val_blur", T / "lists/dev_ok.txt"),
    "temiz liste (ccpd_weather__)": ("weather_dev", yaz("lists/weather.txt", ["/d/yolo/weather_dev_s0/images/ccpd_weather__1.jpg"])),
    "temiz dizin val_blur_s0/images": ("val_blur", T / "val_blur_s0/images"),
}
gercek = WS / "data" / "yolo" / "yaml"
if gercek.exists():  # veri ajanının gerçek dev/proxy/full yaml'ları YANLIŞ ALARM vermemeli
    for y in sorted(gercek.glob("*.yaml")):
        if not y.name.lower().startswith("kilitli_"):
            vakalar_kabul[f"gerçek {y.name}"] = (y.stem.replace("dev_", ""), y)

hata = 0
for ad, (dilim, kaynak) in vakalar_red.items():
    n = rk.test_nedeni(dilim, kaynak)
    ok = n is not None
    hata += not ok
    print(f"{'GEÇTİ' if ok else 'KALDI'}  RED   {ad:<52} → {n}")
for ad, (dilim, kaynak) in vakalar_kabul.items():
    n = rk.test_nedeni(dilim, kaynak)
    ok = n is None
    hata += not ok
    print(f"{'GEÇTİ' if ok else 'KALDI'}  KABUL {ad:<52} → {n or 'temiz'}")

# dilimleri_coz: bayraksız reddeder (SystemExit), --test-kilidi-ac ile kabul eder ve test=True işaretler
ns = argparse.Namespace(eval_listeler=f"test_blur={T / 'lists/karisik.txt'}", test_kilidi_ac=False)
try:
    rk.dilimleri_coz(ns)
    print("KALDI  dilimleri_coz bayraksız test dilimini KABUL etti"); hata += 1
except SystemExit as e:
    print(f"GEÇTİ  dilimleri_coz bayraksız → reddetti: {str(e)[:110]}…")
ns.test_kilidi_ac = True
d = rk.dilimleri_coz(ns)
ok = len(d) == 1 and d[0][2] is True
hata += not ok
print(f"{'GEÇTİ' if ok else 'KALDI'}  dilimleri_coz --test-kilidi-ac → kabul, test={d[0][2]} (sonuç test_kilitli.json'a gider)")
# orta satıra gömülü test görüntüsü (ilk/son 500 dışında) da yakalanmalı
orta = yaz("lists/uzun.txt", ["/d/yolo/val_x/images/ccpd_base__1.jpg"] * 3000 + ["/d/yolo/val_x/images/ccpd_challenge__7.jpg"]
           + ["/d/yolo/val_x/images/ccpd_base__1.jpg"] * 3000)
n = rk.test_nedeni("dev", orta)
hata += n is None
print(f"{'GEÇTİ' if n else 'KALDI'}  RED   6001 satırlık listenin ortasındaki ccpd_challenge__ → {n}")
# yaml dilim → val hedefi mutlak yola çözülüyor mu
d = rk.dilimleri_coz(argparse.Namespace(eval_listeler=f"dev={T / 'yaml/dev_ok.yaml'}", test_kilidi_ac=False)) if (
    yaz("yaml/dev_ok.yaml", [f"path: '{T}'", "val: lists/dev_ok.txt"])) else None
ok = d and d[0][1] == (T / "lists/dev_ok.txt").resolve() and d[0][2] is False
hata += not ok
print(f"{'GEÇTİ' if ok else 'KALDI'}  yaml dilim → val hedefi çözüldü: {d[0][1] if d else None}")
shutil.rmtree(T, ignore_errors=True)
print(f"\nSONUÇ: {'HEPSİ GEÇTİ' if hata == 0 else f'{hata} KALDI'}")
sys.exit(1 if hata else 0)
