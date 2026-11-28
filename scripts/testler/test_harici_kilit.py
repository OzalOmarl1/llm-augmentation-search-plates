# -*- coding: utf-8 -*-
"""Ç4 HARİCİ kilidi (rakip_kos.harici_nedeni) — gerçek CRPD yapıtları; veri değiştirmez. Çıkış 0 = hepsi geçti.
(notlar/c4-harici-test-kilit-onerisi.md §3'teki test; deney-gelistirici 2026-10-12 tarafından eklendi, içerik aynen.)"""
import argparse, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
WS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WS / "scripts"))
import rakip_kos as rk  # noqa: E402
Y = WS / "data" / "yolo"; hata = 0
def k(ad, ok, d=""):
    global hata; hata += not ok; print(("GEÇTİ " if ok else "KALDI ") + ad + (f" — {d}" if d else ""))
for ad in ["crpd_test", "crpd_test_single", "crpd_test_double", "crpd_test_multi"]:
    for nm, p in [("yaml", Y / "yaml" / f"KILITLI_{ad}.yaml"), ("liste", Y / "lists" / f"{ad}.txt"), ("dizin", Y / ad / "images")]:
        k(f"harici RED {ad} {nm}", rk.harici_nedeni("masum", p) is not None)
    for flag in (False, True):
        try:
            rk.dilimleri_coz(argparse.Namespace(eval_listeler=f"masum={Y / 'lists' / f'{ad}.txt'}", test_kilidi_ac=flag))
            k(f"dilimleri_coz {ad} test_kilidi_ac={flag} → RED", False)
        except SystemExit as e:
            k(f"dilimleri_coz {ad} test_kilidi_ac={flag} → RED", "HARİCİ" in str(e))
k("dilim adı 'harici' → RED", rk.harici_nedeni("harici", None) is not None)
d = rk.dilimleri_coz(argparse.Namespace(eval_listeler=f"g2020={Y / 'lists' / 'ccpd2020_test.txt'}", test_kilidi_ac=True))
k("CCPD2020 test + --test-kilidi-ac → KABUL (test=True), davranış değişmedi", len(d) == 1 and d[0][2] is True)
for p in sorted((Y / "yaml").glob("*.yaml")) + sorted((Y / "lists").glob("*.txt")):
    if "crpd" not in p.name.lower():
        k(f"yanlış alarm yok: {p.name}", rk.harici_nedeni("x", p) is None)
print("\nSONUÇ:", "HEPSİ GEÇTİ" if hata == 0 else f"{hata} KALDI"); sys.exit(1 if hata else 0)
