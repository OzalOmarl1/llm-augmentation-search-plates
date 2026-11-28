# -*- coding: utf-8 -*-
"""B2 sürücüsü testleri — sahte (sentetik) sonuçlarla geri beslemeli birkaç adım. CPU; gerçek runs/ ve durum.json'a
DOKUNMAZ (geçici dizinler). Kullanım: env/.venv/Scripts/python.exe -I varyantlar/B2_tune/test_surucu.py -v"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

BURASI = Path(__file__).resolve().parent
WS = BURASI.parents[1]
sys.path[:0] = [str(BURASI), str(WS / "scripts"), str(WS / "scripts" / "testler")]
import surucu as S  # noqa: E402
import k4_ortak as O  # noqa: E402
from k4_sahte import metrik, run_dizini_yaz, s_bh_icin  # noqa: E402

B0S1 = metrik(blur=0.9582589057209854, weather=0.9679952411357939, val=0.98019, tilt=0.98137, db=0.97418)


class Ortam:
    def __init__(self):
        self.td = Path(tempfile.mkdtemp())
        self.runs = self.td / "runs"
        self.kayit = self.td / "kayit.json"
        run_dizini_yaz(self.runs, O.B0_PROXY_RUNLAR[1], "baseline_proxy", 1, B0S1)
        self.d = S.Durum(self.td / "b2")
        S.baslat(self.d, runs=self.runs)
        self.n = 0

    def kos(self, satir, metrics, rc=0, etkin_bozuk=False):
        """Kuyruk satırını 'koşar': sahte run klasörü (config + .done + ek_aug.json)."""
        self.n += 1
        pol = json.loads(Path(O._arg(satir["komut"], "--aug-json")).read_text(encoding="utf-8"))
        etkin = O.politika_beklenen_etkin(pol) if "--ek-aug" in satir["komut"] else None
        if etkin_bozuk:
            etkin = ["sis"]
        run_dizini_yaz(self.runs, f"2026101{self.n:03d}_{satir['varyant']}_s{satir['seed']}", satir["varyant"],
                       int(satir["seed"]), metrics, rc=rc, komut=satir["komut"], etkin=etkin,
                       baslangic=f"2026-10-10T10:{self.n // 60:02d}:{self.n % 60:02d}")

    def oner(self, kuyruk="q"):
        return S.oner(self.d, kuyruk, self.kayit)

    def oku(self):
        return S.oku(self.d, self.runs, self.kayit)

    def sil(self):
        shutil.rmtree(self.td, ignore_errors=True)


class Surucu(unittest.TestCase):
    def setUp(self):
        self.o = Ortam()

    def tearDown(self):
        self.o.sil()

    def test_baslat_b0_satiri(self):
        L = self.o.d.tune_file.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(L), 1)
        r = json.loads(L[0])
        self.assertEqual(r["fitness"], 0.96313)
        self.assertEqual(set(r["hyperparameters"]), set(S.AU.tune_uzayi(O.V2)))
        with self.assertRaises(S.SurucuHatasi):
            S.baslat(self.o.d, runs=self.o.runs)  # ikinci kez yok

    def test_geri_beslemeli_adimlar(self):
        o = self.o
        s1 = o.oner("k4-tur1")
        self.assertEqual([(x["varyant"], x["seed"]) for x in s1], [("B2_tune_m01", "1"), ("B2_tune_m01", "2")])
        self.assertIn("--workers", s1[0]["komut"])
        with self.assertRaises(S.SurucuHatasi):  # sonuç gelmeden yeni mutasyon YOK
            o.oner()
        o.kos(s1[0], s_bh_icin(0.9650))
        o.kos(s1[1], s_bh_icin(0.9670))
        o.oku()
        m1 = o.d.mutasyon(1)
        self.assertAlmostEqual(m1["uygunluk"], 0.9650, places=10)  # mod yok → s1
        hist = [json.loads(x) for x in o.d.tune_file.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([h["fitness"] for h in hist], [0.96313, m1["uygunluk"]])
        s2 = o.oner("k4-b2-m02")
        self.assertEqual([(x["varyant"], x["seed"]) for x in s2], [("B2_tune_m02", "1"), ("B2_tune_m02", "2")])
        self.assertNotEqual(o.d.mutasyon(2)["hyp"], m1["hyp"])
        o.kos(s2[0], s_bh_icin(0.9640))
        o.kos(s2[1], s_bh_icin(0.9660))
        o.oku()
        s3 = o.oner("k4-b2-m03")
        self.assertEqual([x["seed"] for x in s3], ["1"])  # m03 ölçüm değil, mod yok → yalnız s1
        o.kos(s3[0], s_bh_icin(0.9630))
        o.oku()
        S.mod_ayarla(o.d, "B")
        self.assertAlmostEqual(o.d.mutasyon(1)["uygunluk"], 0.96313 + 0.5 * ((0.9650 - 0.96313) + (0.9670 - 0.96641)),
                               places=10)
        self.assertIsNone(o.d.mutasyon(3)["uygunluk"])
        s4 = o.oner("k4-b2-m03b")
        self.assertEqual([(x["varyant"], x["seed"]) for x in s4], [("B2_tune_m03", "2")])  # eksik seed önce
        with self.assertRaises(S.SurucuHatasi):
            S.mod_ayarla(o.d, "A")  # karar değiştirilemez

    def test_tekrarlanabilir_tohum0(self):
        """Aynı sonuç dizisi → aynı mutasyonlar (ayrı durum dizini, ayrı süreç eşdeğeri)."""
        hyps = []
        for _ in range(2):
            o = Ortam()
            try:
                a = o.oner()
                o.kos(a[0], s_bh_icin(0.9650))
                o.kos(a[1], s_bh_icin(0.9660))
                o.oku()
                o.oner()
                hyps.append((o.d.mutasyon(1)["hyp"], o.d.mutasyon(2)["hyp"]))
            finally:
                o.sil()
        self.assertEqual(hyps[0], hyps[1])

    def test_teknik_ariza_bir_kez_yeniden_sonra_sifir(self):
        o = self.o
        a = o.oner()
        o.kos(a[0], None, rc=1)
        o.kos(a[1], s_bh_icin(0.966))
        o.oku()
        r = o.oner()
        self.assertEqual([(x["varyant"], x["seed"]) for x in r], [("B2_tune_m01", "1")])
        self.assertIn("yeniden", r[0]["etiket"])
        o.kos(r[0], None, rc=137)
        o.oku()
        self.assertEqual(o.d.mutasyon(1)["uygunluk"], 0.0)
        b = o.oner()
        self.assertEqual(b[0]["varyant"], "B2_tune_m02")

    def test_nan_ariza(self):
        o = self.o
        a = o.oner()
        m = s_bh_icin(0.966)
        m["val_mAP50_95"] = float("nan")
        o.kos(a[0], m)
        o.oku()
        self.assertEqual(o.d.mutasyon(1)["sonuclar"]["1"]["durum"], "ARIZA")

    def test_koruma_ihlali_uygunluk_sifir(self):
        o = self.o
        a = o.oner()
        o.kos(a[0], metrik(blur=0.97, weather=0.97, val=0.9700))
        o.oku()
        self.assertEqual(o.d.mutasyon(1)["uygunluk"], 0.0)
        self.assertIn("koruma", o.d.mutasyon(1)["uygunluk_neden"])

    def test_mekanik_ihlal_durdurur(self):
        o = self.o
        a = o.oner()
        o.kos(a[0], s_bh_icin(0.966), etkin_bozuk=True)
        o.oku()
        self.assertEqual(o.d.mutasyon(1)["sonuclar"]["1"]["durum"], "MEKANIK")
        with self.assertRaises(S.SurucuHatasi):
            o.oner()

    def test_butce_mod_a(self):
        o = self.o
        S.mod_ayarla(o.d, "A")
        for j in range(1, 9):
            for x in o.oner():
                o.kos(x, s_bh_icin(0.964 + 0.0001 * j))
            o.oku()
        self.assertEqual(len(o.d.d["mutasyonlar"]), 8)
        with self.assertRaises(S.SurucuHatasi) as c:
            o.oner()
        self.assertIn("bütçe", str(c.exception))
        L = o.d.tune_file.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(L), 9)  # B0 + 8

    def test_baska_kolun_sonucu_acilmaz(self):
        o = self.o
        a = o.oner()
        run_dizini_yaz(o.runs, "x_H01_altornek_s1", "H01_altornek", 1, s_bh_icin(0.99))
        o.kos(a[0], s_bh_icin(0.966))
        acilan = []
        orj = O.guvenli_oku_json

        def kayitli(yol, rol):
            acilan.append(str(yol))
            return orj(yol, rol)
        O.guvenli_oku_json = kayitli
        try:
            o.oku()
        finally:
            O.guvenli_oku_json = orj
        self.assertTrue(any("x_H01_altornek_s1" in p and p.endswith("config.json") for p in acilan))
        self.assertFalse(any("x_H01_altornek_s1" in p and p.endswith(".done") for p in acilan))

    def test_onay_yolu_reddedilir(self):
        with self.assertRaises(O.BilgiAkisiIhlali):
            O.guvenli_oku_json(O.ONAY_DIZINI / "proxy" / "onay_sonuclari.json", S.ROL)

    def test_gercek_tuner_mutate_kullaniliyor(self):
        from ultralytics.engine import tuner as TM
        cagri = []
        orj = TM.Tuner._mutate

        def say(self, n=9, sigma=0.2):
            cagri.append((n, sigma))
            return orj(self, n=n, sigma=sigma)
        TM.Tuner._mutate = say
        try:
            self.o.oner()
        finally:
            TM.Tuner._mutate = orj
        self.assertEqual(cagri, [(9, 0.2)])
        import numpy as np
        self.assertIs(TM.np.random.default_rng, np.random.default_rng)  # sarma geri alındı

    def test_duman_tek_seed(self):
        d = S.Durum(self.o.td / "duman", "k4_duman_B2_m", "duman")
        S.baslat(d, runs=self.o.runs)
        r = S.oner(d, "k4-duman", self.o.kayit, yalniz_seedler=(1,))
        self.assertEqual([x["seed"] for x in r], ["1"])
        self.assertIn("--fraction", r[0]["komut"])
        self.assertEqual(r[0]["asama"], 1)
        with self.assertRaises(S.SurucuHatasi):
            S.oner(self.o.d, "q", self.o.kayit, yalniz_seedler=(1,))  # proxy'de yasak


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    unittest.main(verbosity=2)
