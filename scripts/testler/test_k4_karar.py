# -*- coding: utf-8 -*-
"""k4_karar.py birim testleri — SENTETİK veri, CPU, GPU/veri yok.
Kullanım: env/.venv/Scripts/python.exe -I scripts/testler/test_k4_karar.py -v"""
import math
import sys
import unittest
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(WS / "scripts"), str(Path(__file__).resolve().parent)]
import k4_karar as K  # noqa: E402
import k4_kartlar as KK  # noqa: E402
import k4_ortak as O  # noqa: E402
from k4_sahte import kosum, metrik, s_bh_icin  # noqa: E402

B0 = O.S_BH_B0


def tablo(*kosumlar):
    return K.tablo_kur(list(kosumlar), "proxy", None)


def pol(v, seedler_delta: dict, **kw):
    """{seed: Δ} → o seed'de S_bh = B0_k + Δ olan koşumlar."""
    return [kosum(v, s, s_bh_icin(B0[s] + d), **kw) for s, d in seedler_delta.items()]


class B0Dogrulama(unittest.TestCase):
    def _m(self):
        """Ham B0 metrikleri (gerçek .done'lardan yalnız okuma; 5 ondalığa yuvarlanmış değerler SD/sınırı birebir
        vermez çünkü §1 tablosu ham veriden hesaplandı)."""
        M = {}
        for s, r in O.B0_PROXY_RUNLAR.items():
            p = O.RUNS / r / ".done"
            if not p.exists():
                self.skipTest("B0 runları yok")
            M[s] = dict(O.guvenli_oku_json(p, "sef")["metrics"])
        return M

    def test_tablo_ile_esit(self):
        r = K.b0_dogrula(self._m())
        self.assertTrue(r["gecti"], r["hata"])
        self.assertEqual(r["hesap"]["val_mAP50_95"]["koruma_alt"], 0.97907)

    def test_sapma_yakalanir(self):
        m = self._m()
        m[2]["val_blur_mAP50_95"] += 0.0001
        r = K.b0_dogrula(m)
        self.assertFalse(r["gecti"])
        self.assertTrue(any("val_blur" in h for h in r["hata"]))

    def test_b0_map50_dusuk(self):
        m = self._m()
        m[1]["val_db_mAP50"] = 0.98
        self.assertFalse(K.b0_dogrula(m)["gecti"])

    def test_gercek_runlar(self):
        """Gerçek B0 run id'leri (yalnız okuma) §1 ile eşit mi."""
        M = {}
        for s, r in O.B0_PROXY_RUNLAR.items():
            p = O.RUNS / r / ".done"
            if not p.exists():
                self.skipTest("B0 runları yok")
            M[s] = O.guvenli_oku_json(p, "sef")["metrics"]
        self.assertTrue(K.b0_dogrula(M)["gecti"])


class Tarama(unittest.TestCase):
    def test_esitlik_oldur(self):
        t = tablo(*pol("H01_altornek", {1: 0.0}))
        x = K.tarama_karari(t, "A")["ajan"][0]
        self.assertEqual(x["karar"], "ÖLDÜR")
        self.assertIn("(a)", x["neden"])
        self.assertEqual(x["delta_T"], 0.0)

    def test_kayan_nokta_artigi_sifir(self):
        k = kosum("H02_motion", 1, metrik(blur=0.95826, weather=0.96800))  # S_bh = 0.96313 (± 1e-16)
        x = K.tarama_karari(tablo(k), "A")["ajan"][0]
        self.assertEqual(x["karar"], "ÖLDÜR")

    def test_aday_ve_siralama_esitlik(self):
        L = (pol("H01_altornek", {1: 0.002}) + pol("H02_motion", {1: 0.002}) + pol("H03_dikey", {1: 0.003})
             + pol("H04_sis", {1: 0.001}))
        tar = K.tarama_karari(tablo(*L), "A")["ajan"]
        s = {x["varyant"]: x["sonuc"] for x in tar}
        self.assertEqual(s["H03_dikey"], "DOĞRULAMAYA")
        self.assertEqual(s["H01_altornek"], "DOĞRULAMAYA")  # eşitlikte önce koşulan
        self.assertEqual(s["H02_motion"], "ELENDİ (sıra 3)")
        self.assertEqual(s["H04_sis"], "ELENDİ (sıra 4)")

    def test_koruma_esitlik_gecer_alti_oldur(self):
        ok = kosum("B1_rs_k00", 1, metrik(blur=0.962, weather=0.97, val=0.97907))
        kotu = kosum("B1_rs_k01", 1, metrik(blur=0.962, weather=0.97, val=0.97906))
        tar = {x["varyant"]: x for x in K.tarama_karari(tablo(ok, kotu), "A")["B1"]}
        self.assertEqual(tar["B1_rs_k00"]["karar"], "ADAY")
        self.assertEqual(tar["B1_rs_k01"]["karar"], "ÖLDÜR")
        self.assertIn("(b)", tar["B1_rs_k01"]["neden"])

    def test_map50_boru_hatti(self):
        k = kosum("H01_altornek", 1, metrik(blur=0.962, weather=0.97, map50=0.989))
        x = K.tarama_karari(tablo(k), "A")["ajan"][0]
        self.assertEqual(x["karar"], "ÖLDÜR")
        self.assertTrue(x["incele_bayragi"])

    def test_tilt_db_koruma(self):
        a = kosum("B2_tune_m01", 1, metrik(blur=0.962, weather=0.97, tilt=0.98032))
        b = kosum("B2_tune_m02", 1, metrik(blur=0.962, weather=0.97, db=0.97330))
        tar = K.tarama_karari(tablo(a, b), "A")["B2"]
        self.assertTrue(all(x["karar"] == "ÖLDÜR" for x in tar))

    def test_rc_bir_ariza_yeniden_iki_ariza_oldur(self):
        t = tablo(kosum("H01_altornek", 1, rc=1))
        x = K.tarama_karari(t, "A")["ajan"][0]
        self.assertEqual(x["karar"], "BEKLİYOR")
        self.assertEqual(x["yeniden_kos"], [1])
        t = tablo(kosum("H01_altornek", 1, rc=1), kosum("H01_altornek", 1, rc=137))
        self.assertEqual(K.tarama_karari(t, "A")["ajan"][0]["karar"], "ÖLDÜR")

    def test_ariza_sonra_basari_kullanilir(self):
        t = tablo(kosum("H01_altornek", 1, rc=1), *pol("H01_altornek", {1: 0.001}))
        x = K.tarama_karari(t, "A")["ajan"][0]
        self.assertEqual(x["karar"], "ADAY")
        self.assertAlmostEqual(x["delta_T"], 0.001, places=10)

    def test_nan_teknik_ariza(self):
        m = s_bh_icin(0.97)
        m["val_db_mAP50_95"] = float("nan")
        t = tablo(kosum("H01_altornek", 1, m))
        self.assertEqual(K.tarama_karari(t, "A")["ajan"][0]["karar"], "BEKLİYOR")

    def test_ilk_basari_mukerrer_yok_sayilir(self):
        L = pol("H01_altornek", {1: 0.001}) + pol("H01_altornek", {1: 0.009})
        x = K.tarama_karari(tablo(*L), "A")["ajan"][0]
        self.assertAlmostEqual(x["delta_T"], 0.001, places=10)

    def test_mod_b_eksik_seed_bekliyor(self):
        t = tablo(*pol("H03_dikey", {1: 0.002}))
        self.assertEqual(K.tarama_karari(t, "B")["ajan"][0]["karar"], "BEKLİYOR")
        t = tablo(*pol("H03_dikey", {1: 0.002, 2: -0.001}))
        x = K.tarama_karari(t, "B")["ajan"][0]
        self.assertAlmostEqual(x["delta_T"], 0.0005, places=10)

    def test_incele_esikleri(self):
        a = pol("H01_altornek", {1: 0.0137})
        b = [kosum("H04_sis", 1, metrik(blur=0.95826 - 0.0060, weather=0.968 + 0.0076))]  # ΔS 0.0008, Δweather 0.0076
        c = pol("B1_rs_k00", {1: 0.0095})
        tar = K.tarama_karari(tablo(*a, *b, *c), "A")
        self.assertEqual(tar["ajan"][0]["karar"], "İNCELE")
        self.assertEqual(tar["ajan"][1]["karar"], "İNCELE")
        self.assertIn("weather", tar["ajan"][1]["neden"])
        self.assertEqual(tar["B1"][0]["karar"], "İNCELE")

    def test_mod_yokken_gecici(self):
        x = K.tarama_karari(tablo(*pol("H01_altornek", {1: 0.001})), None)["ajan"][0]
        self.assertTrue(x["gecici"])

    def test_b0_e1_ham_deger(self):
        b0s4 = kosum("baseline_proxy", 4, s_bh_icin(0.9650))
        v = kosum("H01_altornek", 4, s_bh_icin(0.9660))
        t = tablo(b0s4, v)
        self.assertAlmostEqual(K.deltalar(t, "H01_altornek", (4,))[0], 0.001, places=10)


def _olcum_tablo(d: dict, koruma_kir=None):
    L = []
    for v, (d1, d2) in d.items():
        L += pol(v, {1: d1, 2: d2})
    if koruma_kir:
        L.append(kosum(koruma_kir, 1, metrik(blur=0.96, weather=0.97, val=0.97)))
    return tablo(*L)


ALTI = ["H01_altornek", "H02_motion", "B1_rs_k00", "B1_rs_k01", "B2_tune_m01", "B2_tune_m02"]


class ModKurali(unittest.TestCase):
    def test_sigma_hesap_ve_a(self):
        d = {v: (0.001, 0.001 + 0.002) for v in ALTI}  # fark 0.002 → σ̂² = 0.002²/2
        r = K.mod_karari(_olcum_tablo(d))
        self.assertAlmostEqual(r["sigma_delta"], 0.002 / math.sqrt(2), places=12)
        self.assertEqual(r["mod"], "A")
        self.assertEqual(r["N"], 9)
        self.assertEqual(r["df"], 6)
        self.assertAlmostEqual(r["rho"], 1 - (0.002 ** 2 / 2) / 0.00296 ** 2, places=12)

    def test_sinir_esit_a(self):
        f = O.MOD_ESIK * math.sqrt(2)
        d = {v: (0.0, f) for v in ALTI}
        r = K.mod_karari(_olcum_tablo(d))
        self.assertAlmostEqual(r["sigma_delta"], O.MOD_ESIK, places=12)
        self.assertEqual(r["mod"], "A" if r["sigma_delta"] <= O.MOD_ESIK else "B")

    def test_b(self):
        d = {v: (0.0, 0.004) for v in ALTI}
        r = K.mod_karari(_olcum_tablo(d))
        self.assertEqual(r["mod"], "B")
        self.assertEqual(r["N"], 7)

    def test_bekleyen_karar_yok(self):
        d = {v: (0.0, 0.001) for v in ALTI[:5]}
        r = K.mod_karari(_olcum_tablo(d))
        self.assertIsNone(r["mod"])

    def test_koruma_gecemeyen_dusulur_m_ve_m3_kurali(self):
        L = []
        for i, v in enumerate(ALTI):
            if i < 2:
                L += pol(v, {1: 0.0, 2: 0.001})
            else:  # 4 politika s1'de koruma ihlali
                L += [kosum(v, 1, metrik(blur=0.96, weather=0.97, val=0.97)), *pol(v, {2: 0.001})]
        r = K.mod_karari(tablo(*L))
        self.assertEqual(r["m"], 6)  # yalnız 2 korumalı → m<3 → hepsi
        self.assertIn("m<3", r["kume"])

    def test_iki_ariza_politika_dusulur(self):
        L = []
        for v in ALTI[:5]:
            L += pol(v, {1: 0.0, 2: 0.001})
        L += [kosum(ALTI[5], 1, rc=1), kosum(ALTI[5], 1, rc=1), *pol(ALTI[5], {2: 0.0})]
        r = K.mod_karari(tablo(*L))
        self.assertEqual(r["m"], 5)


class Dogrulama(unittest.TestCase):
    def test_mod_a_tut_oldur_finalist(self):
        L = (pol("H01_altornek", {1: 0.003, 2: 0.001, 3: 0.002}) + pol("H02_motion", {1: 0.002, 2: -0.001, 3: 0.0005})
             + pol("H03_dikey", {1: 0.001}))
        t = tablo(*L)
        tar = K.tarama_karari(t, "A")
        dg = K.dogrulama_karari(t, tar, "A")["ajan"]
        k = {x["varyant"]: x for x in dg["kararlar"]}
        self.assertEqual(k["H01_altornek"]["karar"], "TUT")
        self.assertEqual(k["H02_motion"]["karar"], "ÖLDÜR")  # ½(−0.001+0.0005) < 0
        self.assertEqual(dg["finalist"], "H01_altornek")

    def test_mod_b_ve_tut_yok_b0(self):
        L = pol("B1_rs_k00", {1: 0.002, 2: 0.002, 3: 0.0}) + pol("B1_rs_k01", {1: 0.001, 2: 0.001, 3: -0.001})
        t = tablo(*L)
        dg = K.dogrulama_karari(t, K.tarama_karari(t, "B"), "B")["B1"]
        self.assertEqual(dg["finalist"], "B0")  # Δ(v,3) = 0 → TUT değil (eşitlik)

    def test_3seed_koruma(self):
        L = pol("H01_altornek", {1: 0.003, 2: 0.002}) + [kosum("H01_altornek", 3, metrik(blur=0.97, weather=0.97,
                                                                                            val=0.97))]
        t = tablo(*L)
        # 3 seed val ort = (0.981+0.981+0.97)/3 = 0.97733 < 0.97907
        dg = K.dogrulama_karari(t, K.tarama_karari(t, "A"), "A")["ajan"]
        self.assertEqual(dg["kararlar"][0]["karar"], "ÖLDÜR")

    def test_eksik_seed_bekliyor(self):
        t = tablo(*pol("H01_altornek", {1: 0.003, 2: 0.002}))
        dg = K.dogrulama_karari(t, K.tarama_karari(t, "A"), "A")["ajan"]
        self.assertEqual(dg["kararlar"][0]["karar"], "BEKLİYOR")
        self.assertIsNone(dg["finalist"])


def _pol_oku(k):
    return KK.kart_politikasi(k)


class H08H09(unittest.TestCase):
    def _tar(self, d: dict, mod="A"):
        L = []
        for kart, dt in d.items():
            L += pol(KK.KARTLAR[kart]["varyant"], {1: dt})
        return K.tarama_karari(tablo(*L), mod)

    def test_h08_e_secimi_ve_politika(self):
        tar = self._tar({"H01": 0.002, "H02": 0.002, "H05": 0.005, "H06": -0.001})
        r = K.h08_uygula(tar, "A", False, _pol_oku)
        self.assertEqual(r["secim"]["E"], "H01")  # H05 uygun değil; H01=H02 eşit → küçük numara
        self.assertEqual(r["denetim"]["fark_E_H08"], ["alt_ornek_oran"])
        self.assertEqual(r["politika"]["alt_ornek_oran"], 0.25)

    def test_h08_mod_b_kumesi_ve_bos(self):
        tar = self._tar({"H05": 0.003, "H06": 0.002}, "B")
        r = K.h08_uygula(tar, "B", False, _pol_oku)
        self.assertIsNone(r["secim"]["E"])
        self.assertIsNone(r["politika"])

    def test_h08_h07_yedek(self):
        tar = self._tar({"H07": 0.002, "H03": 0.001})
        r = K.h08_uygula(tar, "A", True, _pol_oku)
        self.assertEqual(r["secim"]["E"], "H07")
        self.assertEqual(r["politika"]["scale"], 0.95)

    def test_h09_iki_grup(self):
        tar = self._tar({"H01": 0.003, "H02": 0.001, "H04": 0.002})
        r = K.h09_uygula(tar, None, _pol_oku, 0.0015, 1)
        self.assertEqual((r["secim"]["R1"], r["secim"]["R2"]), ("H01", "H04"))
        self.assertEqual(r["denetim"]["gruplar_B0_H09"], ["alt_ornek_buyut", "sis"])
        self.assertEqual(r["politika"]["sis_p"], 0.5)
        self.assertAlmostEqual(r["incele_toplanabilirlik_ustu"], 0.003 + 0.002 + 2 * 0.0015, places=12)

    def test_h09_h08_grubu_e_ile_ayni(self):
        L = (pol("H01_altornek", {1: 0.002}) + pol("H08_doz_H01", {1: 0.004}))
        tar = K.tarama_karari(tablo(*L), "A")
        sec = KK.h09_secim({x["pid"]: x["delta_T"] for x in tar["ajan"]}, "H01")
        self.assertIsNone(sec["R1"])  # aynı grup → tek temsilci

    def test_h09_az_temsilci(self):
        tar = self._tar({"H01": 0.003, "H02": -0.001})
        self.assertIsNone(K.h09_uygula(tar, None, _pol_oku, 0.001, 1)["politika"])


class Anytime(unittest.TestCase):
    def test_kesitler(self):
        L = []
        for i, d in enumerate([0.001, -0.002, 0.004, 0.002, 0.003, 0.005]):
            L += pol(f"B1_rs_k{i:02d}", {1: d})
        L.append(kosum("B1_rs_k06", 1, metrik(blur=0.99, weather=0.99, val=0.97)))  # koruma ihlali, yüksek Δ
        a = K.anytime(K.tarama_karari(tablo(*L), "A"))["B1"]
        self.assertEqual(a["satirlar"][0]["varyant"], "B0")
        self.assertAlmostEqual(a["kesit_5"], 0.004, places=10)  # B0, k00, k01, k02, k03
        self.assertAlmostEqual(a["kesit_son"], 0.005, places=10)  # k06 geçersiz sayılmaz
        self.assertEqual(a["n"], 8)


class Istatistik(unittest.TestCase):
    def test_holm(self):
        q = K.holm({"a": 0.01, "b": 0.04, "c": 0.03})
        self.assertAlmostEqual(q["a"], 0.03)
        self.assertAlmostEqual(q["c"], 0.06)
        self.assertAlmostEqual(q["b"], 0.06)  # monotonluk

    def test_eslestirilmis_t_scipy(self):
        from scipy import stats
        D = [0.002, 0.0015, 0.0031]
        r = K.eslestirilmis_t(D)
        ref = stats.ttest_1samp(D, 0.0)
        self.assertAlmostEqual(r["t"], ref.statistic, places=10)
        self.assertAlmostEqual(r["p"], ref.pvalue, places=10)
        self.assertAlmostEqual(r["t_c"], 4.303, places=3)

    def test_havuz_ve_havuzlanmis_t(self):
        g = [[0.001, 0.002, 0.003], [0.0, 0.001, -0.001, 0.002, 0.0], [0.004, 0.002, 0.003]]
        sd, df = K.havuz_sd(g)
        self.assertEqual(df, 2 + 4 + 2)
        D = [0.002, 0.003, 0.001, 0.0025, 0.002]
        r = K.havuzlanmis_t(D, sd, df)
        self.assertEqual(r["df"], 8)
        self.assertAlmostEqual(r["t"], (sum(D) / 5) / (math.sqrt(2) * sd / math.sqrt(5)), places=10)

    def test_havuz_df_az_duser(self):
        r = K.havuzlanmis_t([0.001, 0.002, 0.003], 0.001, 4)
        self.assertEqual(r["df"], 2)
        self.assertIn("df=n−1", r["not"])

    def test_anlamli(self):
        self.assertTrue(K.anlamli(0.01, 0.0022, O.M_PROXY))
        self.assertFalse(K.anlamli(0.01, 0.0020, O.M_PROXY))
        self.assertFalse(K.anlamli(0.06, 0.005, O.M_PROXY))

    def test_tam_koruma_t2920(self):
        r = K.tam_koruma([-0.0002, 0.0001, -0.0001], 0.001)
        self.assertAlmostEqual(r["t"], 2.920, places=3)
        self.assertTrue(r["gecti"])
        self.assertFalse(K.tam_koruma([-0.002, -0.0015, -0.0025], 0.001)["gecti"])

    def test_tam_esikler_taban(self):
        b = {s: metrik(blur=0.97 + 1e-5 * s, weather=0.977, val=0.9863 + 1e-5 * s) for s in (1, 2, 3)}
        r = K.tam_esikler(b)
        self.assertEqual(r["delta_tam"]["val_mAP50_95"]["delta"], 0.0010)  # 2·SD < taban
        self.assertEqual(r["m_tam"], 0.0010)
        with self.assertRaises(ValueError):
            K.tam_esikler({1: b[1], 2: b[2]})

    def test_istatistik_hesapla(self):
        Sp = {"baseline_proxy": {s: 0.96 for s in range(1, 6)},
              "H01_altornek": {s: 0.963 + 0.0002 * s for s in range(1, 6)},
              "B1_rs_k03": {s: 0.9605 + 0.0001 * (s % 2) for s in range(1, 6)},
              "H02_motion": {1: 0.961, 2: 0.9615, 3: 0.9612}}
        St = {"baseline": {1: 0.97, 2: 0.9702, 3: 0.9701}, "H01_altornek": {1: 0.972, 2: 0.9721, 3: 0.9725}}
        r = K.istatistik_hesapla(Sp, {"ajan": "H01_altornek", "B1": "B1_rs_k03", "B2": "B0"}, St,
                                 {"m_tam": 0.001}, "H01_altornek")
        T = r["testler"]
        self.assertEqual(set(T), {"H_A", "H_B", "H_C"})
        self.assertEqual(T["H_B"]["n"], 5)
        self.assertEqual(T["H_C"]["rakip"], "baseline_proxy")
        self.assertEqual(r["df_havuz"], 4 + 4 + 2)
        for k in T:
            self.assertIn("p_holm", T[k])
            self.assertGreaterEqual(T[k]["p_holm"], T[k]["p"])


class Bootstrap(unittest.TestCase):
    def _gt(self, n=40):
        return {f"g{i}": [[100.0, 100.0, 200.0, 140.0]] for i in range(n)}

    def _pred(self, gt, kayma, sk=0.9):
        return [{"image_id": i, "bbox": [b[0][0] + kayma(i), b[0][1], 100.0, 40.0], "score": sk, "category_id": 1}
                for i, b in gt.items()]

    def test_esleme_ve_map(self):
        gt = self._gt(10)
        e = K.goruntu_eslesme(self._pred(gt, lambda i: 0.0), gt)
        self.assertAlmostEqual(K.map50_95(e, sorted(e)), 0.995, places=3)
        # çift tahmin: ikincisi FP olmalı
        p = self._pred(gt, lambda i: 0.0) + self._pred(gt, lambda i: 0.0, sk=0.5)
        e2 = K.goruntu_eslesme(p, gt)
        self.assertEqual(int(e2["g0"][0][:, 0].sum()), 1)

    def test_eslestirilmis_bootstrap(self):
        gt = self._gt(60)
        iyi = K.goruntu_eslesme(self._pred(gt, lambda i: 0.0), gt)
        kotu = K.goruntu_eslesme(self._pred(gt, lambda i: 12.0 if int(i[1:]) % 2 else 0.0), gt)
        A = {"onay_val_blur_s1": [iyi], "onay_weather_s1": [iyi]}
        B = {"onay_val_blur_s1": [kotu], "onay_weather_s1": [kotu]}
        r = K.goruntu_bootstrap(A, B, B_n=200, tohum=1)
        self.assertGreater(r["nokta"], 0)
        self.assertGreater(r["ga95"][0], 0)
        self.assertLess(r["p_bootstrap"], 0.05)
        r0 = K.goruntu_bootstrap(A, A, B_n=50)
        self.assertEqual(r0["nokta"], 0.0)
        self.assertEqual(r0["p_bootstrap"], 1.0)

    def test_farkli_goruntu_kumesi_reddedilir(self):
        gt = self._gt(5)
        e = K.goruntu_eslesme(self._pred(gt, lambda i: 0.0), gt)
        gt2 = self._gt(6)
        e2 = K.goruntu_eslesme(self._pred(gt2, lambda i: 0.0), gt2)
        with self.assertRaises(ValueError):
            K.goruntu_bootstrap({"d": [e]}, {"d": [e2]}, B_n=5)


class MaliyetBilgiAkisi(unittest.TestCase):
    def test_maliyet(self):
        L = [kosum("H01_altornek", 1, metrik(toplam_sn=3000.0), kuyruk="k4-tur1"),
             kosum("B1_rs_k00", 1, metrik(toplam_sn=2800.0), kuyruk="k4-tur1"),
             kosum("baseline_proxy", 4, metrik(toplam_sn=9000.0), kuyruk="k4-tur1")]
        r = K.maliyet(L)
        self.assertEqual(r["n"], 2)
        self.assertTrue(r["asim"])  # (3000+2800)/2 = 0.806 sa > 0.80
        self.assertFalse(K.maliyet([L[1]])["asim"])

    def test_rol_onay_reddi(self):
        for rol in ("ajan", "B1", "B2"):
            with self.assertRaises(O.BilgiAkisiIhlali):
                O.okuma_izni(O.ONAY_DIZINI / "proxy" / "onay_sonuclari.json", rol)
            with self.assertRaises(O.BilgiAkisiIhlali):
                O.okuma_izni(WS / "data" / "yolo" / "lists" / "onay_val_s1.txt", rol)
            with self.assertRaises(O.BilgiAkisiIhlali):
                O.okuma_izni(O.RUNS / "x" / "test_kilitli.json", rol)
            O.okuma_izni(O.RUNS / "x" / "metrics.json", rol)
        O.okuma_izni(O.ONAY_DIZINI / "proxy" / "onay_sonuclari.json", "sef")

    def test_kol_bul(self):
        self.assertEqual(K.kol_bul("H09_birlesim_H01_H04"), ("ajan", "H09"))
        self.assertEqual(K.kol_bul("B1_rs_k07"), ("B1", "k07"))
        self.assertEqual(K.kol_bul("B2_tune_m08"), ("B2", "m08"))
        self.assertEqual(K.kol_bul("k4_duman_B2_m01"), (None, None))
        self.assertEqual(K.kol_bul("baseline_proxy"), ("B0", "B0"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    unittest.main(verbosity=2)
