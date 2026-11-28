# -*- coding: utf-8 -*-
"""test_uzay3.py — arama_uzayi/3 (Ç4, Ek F §5.2, Ö2) testleri. (makale için sonradan eklendi — deney-gelistirici,
2026-10-12). CPU; GPU/veri yok. Gerçek dosyalara YAZMAZ (m04 politika dosyası yalnız okunur).

Sınananlar (Ek F §17.1 / Ö2):
  1. Varsayılan politika = B0 BİT-BİT: aug_json değerleri ve türleri rakip/default.yaml.snapshot ile aynı; ek bozulum yok.
  2. İki kolun uzayı eşit: ortak_uzay_sozlugu() = tune_uzayi(uzay/3) = 32 boyutun (alt, üst) tablosu.
  3. Aralık kırpma: Tuner çıktısı / aralık dışı değerler izdüşer; dogrula aralık dışını reddeder.
  4. close_mosaic tamsayı (0..25) her yolda (dogrula, rastgele, tune, gerçek Tuner._mutate).
  5. uzay/2 tam üst küme; surum_bul; yukselt; uzay/1–2 davranışı değişmedi.
  6. Ç1 B2 m04 dosyası → uzay/3 politikası: eğitimi belirleyen kısım BİREBİR aynı.
  7. ek_aug_bozulum uzay/3 dosyasını okur (zincir uzay/2 ile aynı).
Kullanım: env/.venv/Scripts/python.exe -I varyantlar/_ortak/test_uzay3.py -v
"""
import json
import os
import random
import re
import sys
import tempfile
import types
import unittest
from pathlib import Path

BURASI = Path(__file__).resolve().parent
WS = BURASI.parents[1]
sys.path[:0] = [str(BURASI), str(WS / "scripts")]
import arama_uzayi as AU  # noqa: E402

V1, V2, S3 = AU.SURUM_1, AU.SURUM_2, AU.SURUM_3
M04 = WS / "varyantlar" / "B2_tune" / "politika_m04.json"
M04_SHA = "3e4abb828b34eec56cd38a1e63ca8c63c897e3762772da71653d52bca70d8ed5"


def _snap() -> dict:
    import yaml

    return yaml.safe_load((WS / "rakip" / "default.yaml.snapshot").read_text(encoding="utf-8"))


class VarsayilanB0(unittest.TestCase):
    def test_varsayilan_bit_bit_b0(self):
        snap = _snap()
        p = AU.varsayilan_politika(S3)
        self.assertEqual(len(p), 32)
        aug, ek = AU.bol(p, S3)
        self.assertEqual(set(aug), set(AU.B2_TUNE_YEREL_SIRASI))  # 16 ultralytics-yerel anahtar
        for k, v in aug.items():
            self.assertEqual(v, snap[k], k)
            self.assertIs(type(v), type(snap[k]), (k, type(v), type(snap[k])))  # ör. close_mosaic int 10, flipud float
        self.assertFalse(AU.ek_aug_etkin(ek))
        d = AU.politika_dosyasi(p, surum=S3)
        self.assertEqual(d["_surum"], S3)
        self.assertEqual(d["_ek_aug"]["_surum"], S3)
        # rakip_kos train_kw.update(aug): snapshot'tan FARK YOK (rakip_cfg.default_snapshot_farki boş kalır)
        fark = {k: v for k, v in d.items() if not k.startswith("_") and snap.get(k) != v}
        self.assertEqual(fark, {})
        self.assertEqual(AU.politika_ozeti(p), "varsayilan (ultralytics 8.4.174 default + ek bozulum yok)")

    def test_varsayilan_tune_ve_yukselt(self):
        v3 = AU.varsayilan_politika(S3)
        self.assertEqual(AU.tune_varsayilan(S3), {k: v3[k] for k in AU.tune_uzayi(S3)})
        self.assertEqual(AU.yukselt(AU.varsayilan_politika(V2), S3), v3)
        self.assertEqual(AU.yukselt(AU.varsayilan_politika(V1), S3), v3)
        self.assertEqual(AU.fark(AU.varsayilan_politika(V2), v3), [])


class OrtakUzay(unittest.TestCase):
    def test_iki_kol_ayni_sozluk(self):
        T = AU.tanim(S3)
        tablo = {b.ad: (float(b.alt), float(b.ust)) for b in T.uzay}
        o = AU.ortak_uzay_sozlugu()
        self.assertEqual(o, AU.tune_uzayi(S3))
        self.assertEqual(o, AU.tune_uzayi(S3, ek_aug_dahil=True))
        self.assertEqual(o, tablo)
        self.assertEqual(len(o), 32)
        self.assertEqual(o["close_mosaic"], (0.0, 25.0))
        with self.assertRaises(ValueError):
            AU.ortak_uzay_sozlugu(V2)

    def test_tuner_kaynagi_ile_karsilastirma(self):
        """16 yerel anahtarın aralığı Tuner.space ile aynı; TEK bilinçli fark close_mosaic (0,10) → (0,25) (Ek F K3)."""
        import inspect

        from ultralytics.engine.tuner import Tuner

        src = inspect.getsource(Tuner.__init__)
        o = AU.ortak_uzay_sozlugu()
        farklar = {}
        for ad in AU.B2_TUNE_YEREL_SIRASI:
            mm = re.search(rf'"{ad}":\s*\(([^)]*)\)', src)
            self.assertIsNotNone(mm, ad)
            t = tuple(float(x) for x in mm.group(1).split(",")[:2])
            if t != o[ad]:
                farklar[ad] = (t, o[ad])
        self.assertEqual(farklar, {"close_mosaic": ((0.0, 10.0), (0.0, 25.0))})

    def test_ust_kume_ve_surum_bul(self):
        self.assertEqual(AU.UZAY_3[:27], AU.UZAY_2)
        self.assertEqual(AU.SURUMLER, (V1, V2, S3))
        self.assertEqual(AU.YALNIZ_3_BOYUTLAR, {"flipud", "bgr", "cutmix", "copy_paste", "close_mosaic"})
        self.assertEqual(AU.surum_bul({"close_mosaic": 5}), S3)
        self.assertEqual(AU.surum_bul({"sis_p": 0.1}), V2)
        self.assertEqual(AU.surum_bul({"motion_blur_p": 0.1}), V1)
        k = AU.tamamla({"close_mosaic": 5, "sis_p": 0.2})
        self.assertEqual((len(k), k["close_mosaic"], k["sis_p"]), (32, 5, 0.2))
        self.assertEqual(AU.fark(AU.varsayilan_politika(S3), k), ["sis_p", "close_mosaic"])
        with self.assertRaises(ValueError):  # uzay/2 sürümünü taşıyan sözlükte uzay/3 anahtarı
            AU.tamamla({"close_mosaic": 5, "_surum": V2})
        with self.assertRaises(ValueError):
            AU.yukselt(AU.varsayilan_politika(S3), V2)  # alt sürüme indirilemez
        self.assertEqual(AU.tanim(S3).zincir, AU.ZINCIR_SIRASI_2)
        self.assertEqual(AU.tanim(S3).ek_gruplar, AU.tanim(V2).ek_gruplar)


class KirpmaTamsayi(unittest.TestCase):
    def test_close_mosaic_tamsayi_dogrula(self):
        b = AU.tanim(S3).boyutlar["close_mosaic"]
        self.assertEqual(b.degerler(), list(range(26)))
        v = AU.varsayilan_politika(S3)
        r = AU.dogrula({**v, "close_mosaic": 7.0}, S3)
        self.assertIs(type(r["close_mosaic"]), int)
        for bozuk in (26, -1, 3.5, True, "5", float("nan")):
            with self.assertRaises(ValueError, msg=repr(bozuk)):
                AU.dogrula({**v, "close_mosaic": bozuk}, S3)
        for k in ("flipud", "bgr", "cutmix", "copy_paste"):
            for bozuk in (-0.01, 1.01):
                with self.assertRaises(ValueError):
                    AU.dogrula({**v, k: bozuk}, S3)

    def test_rastgele_tamsayi_ve_aralik(self):
        r = random.Random(3)
        for _ in range(200):
            p = AU.rastgele_politika(r, S3)
            self.assertIs(type(p["close_mosaic"]), int)
            self.assertTrue(0 <= p["close_mosaic"] <= 25)
            AU.dogrula(p, S3)

    def test_tune_kirpma_ve_izdusum(self):
        h = AU.tune_varsayilan(S3)
        d = AU.tune_politika_dosyasi({**h, "close_mosaic": 40, "flipud": 1.7, "bgr": -0.2, "cutmix": 0.33,
                                      "motion_blur_k_max": 12.2, "jpeg_kalite_alt": 77.0}, S3)
        self.assertEqual((d["close_mosaic"], d["flipud"], d["bgr"], d["cutmix"]), (25, 1.0, 0.0, 0.33))
        self.assertIs(type(d["close_mosaic"]), int)
        self.assertEqual(d["_b2_yerel"], {"flipud": 1.0, "bgr": 0.0, "cutmix": 0.33, "copy_paste": 0.0, "close_mosaic": 25})
        self.assertEqual(d["_politika"]["motion_blur_k_max"], 13)
        self.assertEqual(d["_politika"]["jpeg_kalite_alt"], 75)
        for x, beklenen in ((-3, 0), (7.6, 8), (7.5, 7), (8.5, 8), (24.9, 25)):  # eşitlikte küçük (AU._izdusum)
            self.assertEqual(AU.tune_politika_dosyasi({**h, "close_mosaic": x}, S3)["close_mosaic"], beklenen, x)
        # uzay/2 B2 davranışı değişmedi: close_mosaic (0,10)'a kırpılır
        self.assertEqual(AU.tune_politika_dosyasi({**AU.tune_varsayilan(V2), "close_mosaic": 40}, V2)["close_mosaic"], 10)

    def test_gercek_tuner_mutate_uzay3(self):
        from ultralytics.engine import tuner as TM
        from ultralytics.engine.tuner import Tuner

        uzay, vars_ = AU.ortak_uzay_sozlugu(), AU.tune_varsayilan(S3)
        with tempfile.TemporaryDirectory() as td:
            t = object.__new__(Tuner)
            t.space, t.mongodb, t.prefix = uzay, None, "Tuner: "
            t.tune_file = Path(td) / "tune_results.ndjson"
            t.args = types.SimpleNamespace(**vars_)
            t.tune_file.write_text(json.dumps({"iteration": 1, "fitness": 0.97, "hyperparameters": vars_}) + "\n",
                                   encoding="utf-8")
            orj = TM.np.random.default_rng
            g = orj(2)
            TM.np.random.default_rng = lambda *a, **k: g
            try:
                gorulen = set()
                for i in range(25):
                    h = TM.Tuner._mutate(t, n=9, sigma=0.2)
                    self.assertEqual(set(h), set(uzay))
                    self.assertIs(type(h["close_mosaic"]), int)
                    self.assertTrue(0 <= h["close_mosaic"] <= 25)
                    gorulen.add(h["close_mosaic"])
                    d = AU.tune_politika_dosyasi(h, S3, aciklama=f"mut {i}")
                    self.assertEqual(d["close_mosaic"], h["close_mosaic"])
                    p = AU.dogrula(d["_politika"], S3)
                    self.assertEqual(AU.surum_bul(p), S3)
                    with open(t.tune_file, "a", encoding="utf-8") as f:
                        f.write(json.dumps({"iteration": i + 2, "fitness": 0.97 + 0.001 * (i % 3),
                                            "hyperparameters": h}) + "\n")
            finally:
                TM.np.random.default_rng = orj


class M04SicakBaslangic(unittest.TestCase):
    def test_m04_egitim_birebir(self):
        from k4_ortak import sha256_dosya

        self.assertEqual(sha256_dosya(M04), M04_SHA)
        m = json.loads(M04.read_text(encoding="utf-8"))
        p = AU.b2_dosyasindan_politika(m)
        self.assertEqual(AU.surum_bul(p), S3)
        self.assertEqual(p["close_mosaic"], 8)
        self.assertEqual(p["flipud"], 0.17461)
        f = AU.politika_dosyasi(p, surum=S3)
        self.assertEqual(AU.egitim_parmak_izi(f), AU.egitim_parmak_izi(m))
        t = AU.tune_politika_dosyasi({**m["_politika"], **m["_b2_yerel"]}, S3)
        self.assertEqual(AU.egitim_parmak_izi(t), AU.egitim_parmak_izi(m))
        self.assertEqual(sha256_dosya(M04), M04_SHA)  # salt-okur

    def test_m04_bozuk_reddedilir(self):
        m = json.loads(M04.read_text(encoding="utf-8"))
        with self.assertRaises(ValueError):
            AU.b2_dosyasindan_politika({**m, "close_mosaic": 9})  # üst düzey ≠ _b2_yerel
        with self.assertRaises(ValueError):
            AU.b2_dosyasindan_politika({k: v for k, v in m.items() if k != "_b2_yerel"})


class EkAugUzay3(unittest.TestCase):
    def test_ek_aug_bozulum_okur(self):
        import ek_aug_bozulum as EB

        m = json.loads(M04.read_text(encoding="utf-8"))
        f = AU.politika_dosyasi(AU.b2_dosyasindan_politika(m), surum=S3)
        with tempfile.TemporaryDirectory() as td:
            yol = Path(td) / "p.json"
            yol.write_text(json.dumps(f), encoding="utf-8")
            eski = os.environ.get("EK_AUG_JSON")
            os.environ["EK_AUG_JSON"] = str(yol)
            try:
                ek, _ = EB.param_oku([])
            finally:
                if eski is None:
                    os.environ.pop("EK_AUG_JSON", None)
                else:
                    os.environ["EK_AUG_JSON"] = eski
        ek_m = AU.ek_aug_dogrula(m["_ek_aug"])
        self.assertEqual(ek, ek_m)
        self.assertEqual(EB.EkBozulum(ek).zincir, EB.ZINCIR_SIRASI_2)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    unittest.main()
