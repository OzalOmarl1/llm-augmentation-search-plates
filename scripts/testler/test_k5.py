# -*- coding: utf-8 -*-
"""k5_ortak / b1g_ccpd2020_val / k5_test_degerlendir testleri — SAHTE değerlendirme fonksiyonlarıyla, geçici dizinlerde
(gerçek runs/, sonuclar/, data/ DEĞİŞTİRİLMEZ; yalnız okunur). Test listesine MODEL UYGULANMAZ.
Kullanım: env/.venv/Scripts/python.exe -I scripts/testler/test_k5.py -v"""
import argparse
import json
import os
import shutil
import stat
import sys
import tempfile
import unittest
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(WS / "scripts"), str(Path(__file__).resolve().parent)]
import k4_ortak as O  # noqa: E402
import k5_ortak as K  # noqa: E402
import b1g_ccpd2020_val as B  # noqa: E402
import k5_test_degerlendir as T  # noqa: E402
from k4_sahte import metrik, run_dizini_yaz  # noqa: E402


def _rm(p):
    def hata(f, yol, _):
        os.chmod(yol, stat.S_IWRITE)
        f(yol)
    shutil.rmtree(p, onerror=hata)


def sahte_fn(patla_sonra=None, deger=None):
    sayac = [0]

    def fn(model_pt, liste, data_kos, ayar, cikti, ad):
        sayac[0] += 1
        if patla_sonra is not None and sayac[0] > patla_sonra:
            raise RuntimeError("sahte CUDA hatası")
        run = Path(model_pt).parents[3].name
        v = deger(run, ad) if deger else 0.9 + (sum(map(ord, run + ad)) % 100) / 1e4
        fn.cagrilar.append((run, ad))
        return {"mAP50": 0.99, "mAP50_95": v, "precision": 1.0, "recall": 1.0, "n_degerlendirilen": 3,
                "predictions": [{"image_id": "a", "score": 0.9}],
                "alt_kumeler": {"ccpd_blur": {"mAP50": 0.99, "mAP50_95": v - 0.01, "precision": 1, "recall": 1,
                                              "n_goruntu": 1},
                                "ccpd_db": {"mAP50": 0.99, "mAP50_95": v - 0.02, "precision": 1, "recall": 1,
                                            "n_goruntu": 2}}}
    fn.cagrilar = []
    return fn


class Ortam:
    """Geçici WS: runs (C1: B0 + B2 finalisti s1–5, C3: A3 finalisti = B0), dondurma kayıtları, Ek D kopyası."""

    def __init__(self, c3_a3_b0=True, eksik_seed=None):
        self.td = Path(tempfile.mkdtemp())
        self.runs = self.td / "runs"
        self.dizin = self.td / "sonuclar" / "x"
        self.ek_d = self.td / "ekd.md"
        self.ek_d.write_text("ön-kayıt", encoding="utf-8")
        (self.td / "ekd.md.sha256").write_text(O.sha256_dosya(self.ek_d) + " *ekd.md\n", encoding="utf-8")
        self.dz = {}
        for c, b0, fin in (("C1", "baseline_proxy", {"ajan": "B0", "B2": "B2_tune_m04"}),
                           ("C3", "baseline_d2kb", {"A3": "B0" if c3_a3_b0 else "A3_llm_p3", "B2": "B2_tune_d2kb_m01"})):
            kay = {}
            varyantlar = {b0} | {v for v in fin.values() if v != "B0"}
            for v in sorted(varyantlar):
                for s in K.SEEDLER:
                    if eksik_seed and (c, v, s) == eksik_seed:
                        continue
                    run = f"20261011-{len(kay):06d}_{v}_s{s}" if c == "C1" else f"20261012-{len(kay):06d}_{v}_s{s}"
                    run_dizini_yaz(self.runs, run, v, s, metrik(), best_pt=run.encode())
                    kay[run] = {"best_pt_sha256": O.sha256_dosya(K.best_pt(self.runs, run))}
            p = self.td / f"dondurma_{c}.json"
            p.write_text(json.dumps({"etap": c, "zaman": "t", "finalistler": fin, "modeller": kay}), encoding="utf-8")
            self.dz[c] = p
        self.kumeler = {"kume_a": {"yaml": "a.yaml", "liste": str(self.td / "a.txt"), "n": 3, "sha256": "s1"},
                        "kume_b": {"yaml": "b.yaml", "liste": str(self.td / "b.txt"), "n": 3, "sha256": "s2"}}

    def plan(self, cal=("C1", "C3")):
        return K.model_plani(cal, self.dz, self.runs, t_tam=False)

    def kapat(self):
        _rm(self.td)


OU_GECTI = lambda: {"gecti": True, "fark": 0.0}  # noqa: E731


class EkD(unittest.TestCase):
    def test_gercek_ek_d_sha256_dosyasiyla_eslesir(self):
        sha = K.ek_d_dogrula()
        self.assertEqual(sha, (WS / "hipotezler" / "K4-protokol-ek-D-K5.md.sha256").read_text().split()[0])

    def test_degismis_ek_d_dur(self):
        o = Ortam()
        try:
            K.ek_d_dogrula(o.ek_d)
            o.ek_d.write_text("ön-kayıt DEĞİŞTİ", encoding="utf-8")
            with self.assertRaises(K.K5Hatasi):
                K.ek_d_dogrula(o.ek_d)
        finally:
            o.kapat()


class Plan(unittest.TestCase):
    def test_finalist_b0_yinelenmez_ve_roller(self):
        o = Ortam(c3_a3_b0=True)
        try:
            p = o.plan()
            self.assertEqual(p["eksik"], [])
            self.assertEqual(len(p["modeller"]), 10 + 10)  # C1: B0+B2; C3: B0(=A3)+B2
            b0c3 = [m for m in p["modeller"] if m["calisma"] == "C3" and m["varyant"] == "baseline_d2kb"]
            self.assertEqual(b0c3[0]["roller"], ["A3", "B0"])
        finally:
            o.kapat()

    def test_eksik_seed_uydurulmaz(self):
        o = Ortam(eksik_seed=("C1", "B2_tune_m04", 3))
        try:
            p = o.plan()
            self.assertEqual(len(p["eksik"]), 1)
            self.assertEqual(p["eksik"][0]["seed"], 3)
            a = argparse.Namespace(calismalar="C1", dondurma=[f"C1={o.dz['C1']}"], eksik_calisma_gerekce=None)
            with self.assertRaises(K.K5Hatasi):
                K.cli_plan(a, o.runs, kuru=False, t_tam=False)
        finally:
            o.kapat()

    def test_opsiyonel_c3_yoksa_gerekcesiz_dur(self):
        o = Ortam()
        try:
            a = argparse.Namespace(calismalar="C1,C3", dondurma=[f"C1={o.dz['C1']}", f"C3={o.td / 'yok.json'}"],
                                   eksik_calisma_gerekce=None)
            with self.assertRaises(K.K5Hatasi):
                K.cli_plan(a, o.runs, kuru=False, t_tam=False)
            self.assertIn("C3", K.cli_plan(a, o.runs, kuru=True, t_tam=False)["atlanan_calismalar"])
            a.eksik_calisma_gerekce = "Ç3 futility DUR"
            self.assertEqual(K.cli_plan(a, o.runs, t_tam=False)["eksik_calisma_gerekce"], "Ç3 futility DUR")
        finally:
            o.kapat()

    def test_gercek_dondurma_kayitlari(self):
        """Gerçek dondurma kayıtları (yalnız okuma): Ek D §1 T-Ç1/T-Ç2 = 10 + 10 model, eksik yok."""
        p = K.model_plani(("C1", "C2"), runs=O.RUNS, t_tam=False)
        self.assertEqual(p["eksik"], [])
        self.assertEqual(sum(m["calisma"] == "C1" for m in p["modeller"]), 10)
        self.assertEqual(sum(m["calisma"] == "C2" for m in p["modeller"]), 10)
        self.assertEqual(p["calismalar"]["C1"]["rol_varyant"]["B2"], "B2_tune_m04")
        self.assertEqual(p["calismalar"]["C2"]["rol_varyant"]["B2"], "B2_tune_d2k_m02")


class Kilit(unittest.TestCase):
    def test_o_excl_ikinci_cagri_reddedilir_ariza_bir_kez(self):
        td = Path(tempfile.mkdtemp())
        try:
            b = {"plan_sha256": "p", "kumeler_sha256": "k"}
            K.kilit_al(td, "KILIT_K5.json", b, None)
            with self.assertRaises(K.K5Hatasi):
                K.kilit_al(td, "KILIT_K5.json", b, None)
            with self.assertRaises(K.K5Hatasi):  # farklı planla arıza yeniden yok
                K.kilit_al(td, "KILIT_K5.json", {**b, "plan_sha256": "baska"}, "arıza")
            K.kilit_al(td, "KILIT_K5.json", b, "CUDA arızası")
            with self.assertRaises(K.K5Hatasi):  # ikinci arıza yeniden yok
                K.kilit_al(td, "KILIT_K5.json", b, "yine")
        finally:
            _rm(td)

    def test_muhur_varsa_ariza_yeniden_bile_yok(self):
        td = Path(tempfile.mkdtemp())
        try:
            b = {"plan_sha256": "p", "kumeler_sha256": "k"}
            K.kilit_al(td, "KILIT_b1g.json", b, None)
            (td / "MUHUR.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(K.K5Hatasi):
                K.kilit_al(td, "KILIT_b1g.json", b, "arıza")
        finally:
            _rm(td)


class TekSefer(unittest.TestCase):
    def _kos(self, o, fn, ariza=None, plan=None):
        return K.tek_sefer(dizin=o.dizin, kilit_adi="KILIT_K5.json", sonuc_adi="k5_sonuclari.json",
                           plan=plan or o.plan(), kumeler=o.kumeler, degerlendir_fn=fn, on_ucus_fn=OU_GECTI,
                           bilgi={"tur": "test"}, ariza_gerekce=ariza, runs=o.runs)

    def test_sha_uyusmazliginda_dur_kilit_alinmaz(self):
        o = Ortam()
        try:
            plan = o.plan()
            K.best_pt(o.runs, plan["modeller"][3]["run"]).write_bytes(b"degisti")
            fn = sahte_fn()
            with self.assertRaises(K.K5Hatasi):
                self._kos(o, fn, plan=plan)
            self.assertFalse((o.dizin / "KILIT_K5.json").exists())
            self.assertEqual(fn.cagrilar, [])
        finally:
            o.kapat()

    def test_on_ucus_kalirsa_kilit_alinmaz(self):
        o = Ortam()
        try:
            with self.assertRaises(K.K5Hatasi):
                K.tek_sefer(dizin=o.dizin, kilit_adi="KILIT_K5.json", sonuc_adi="s.json", plan=o.plan(),
                            kumeler=o.kumeler, degerlendir_fn=sahte_fn(),
                            on_ucus_fn=lambda: {"gecti": False, "fark": 1e-3}, bilgi={}, runs=o.runs)
            self.assertFalse((o.dizin / "KILIT_K5.json").exists())
        finally:
            o.kapat()

    def test_tam_akis_muhur_ve_ikinci_cagri_red(self):
        o = Ortam()
        try:
            fn = sahte_fn()
            r = self._kos(o, fn)
            self.assertEqual(r["n_model"], 20)
            self.assertEqual(len(fn.cagrilar), 20 * 2)  # her model × her küme BİR kez
            self.assertEqual(len(set(fn.cagrilar)), 40)
            self.assertTrue(K.muhur_dogrula(o.dizin)["gecti"])
            k = json.loads((o.dizin / "KILIT_K5.json").read_text(encoding="utf-8"))
            self.assertEqual(k["durum"], "BITTI")
            with self.assertRaises(K.K5Hatasi):
                self._kos(o, sahte_fn())
            with self.assertRaises(K.K5Hatasi):
                self._kos(o, sahte_fn(), ariza="arıza")
        finally:
            o.kapat()

    def test_ariza_yeniden_tamamlanan_modeli_tekrar_degerlendirmez(self):
        o = Ortam()
        try:
            with self.assertRaises(RuntimeError):
                self._kos(o, sahte_fn(patla_sonra=7))  # 3 model tamam (6 çağrı), 4. modelin 2. kümesinde arıza
            fn = sahte_fn()
            r = self._kos(o, fn, ariza="sahte CUDA arızası")
            self.assertEqual(len(r["arizada_yeniden_kullanilan"]), 3)
            self.assertEqual(len(fn.cagrilar), (20 - 3) * 2)
            self.assertTrue(K.muhur_dogrula(o.dizin)["gecti"])
        finally:
            o.kapat()


class TestKilidi(unittest.TestCase):
    def test_bayraksiz_reddedilir(self):
        with self.assertRaises(K.K5Hatasi):
            T.test_kilidi_ac(False)

    def test_bayrakli_ama_ek_d_degismis_reddedilir(self):
        o = Ortam()
        try:
            iz = T.test_kilidi_ac(True, o.ek_d)
            T.test_izni_denetle(iz, "test.txt")  # geçerli
            o.ek_d.write_text("değişti", encoding="utf-8")
            with self.assertRaises(K.K5Hatasi):
                T.test_izni_denetle(iz, "test.txt")
            with self.assertRaises(K.K5Hatasi):
                T.test_kilidi_ac(True, o.ek_d)
        finally:
            o.kapat()

    def test_sahte_izin_nesnesi_reddedilir(self):
        class Sahte:
            ek_d, ek_d_sha, _jeton = K.EK_D, "x", object()
        for iz in (None, Sahte(), object()):
            with self.assertRaises(K.K5Hatasi):
                T.test_izni_denetle(iz, "test.txt")

    def test_degerlendir_bayraksiz_kilit_almadan_durur(self):
        o = Ortam()
        try:
            a = argparse.Namespace(kuru=False, k5_test_ac=False, calismalar="C1", dondurma=[f"C1={o.dz['C1']}"],
                                   eksik_calisma_gerekce=None, ariza_yeniden=None)
            fn = sahte_fn()
            with self.assertRaises(K.K5Hatasi):
                T.degerlendir(a, runs=o.runs, dizin=o.dizin, degerlendir_fn=fn, on_ucus_fn=OU_GECTI, ek_d=o.ek_d)
            self.assertFalse((o.dizin / "KILIT_K5.json").exists())
            self.assertEqual(fn.cagrilar, [])
        finally:
            o.kapat()

    def test_k5_fn_izinsiz_test_listesini_reddeder(self):
        td = Path(tempfile.mkdtemp())
        try:
            (td / "lists").mkdir()
            lp = td / "lists" / "test.txt"
            lp.write_text("C:/x/test/images/ccpd_blur__1.jpg\n", encoding="utf-8")
            with self.assertRaises(K.K5Hatasi):  # CUDA yoksa da K5Hatasi (CPU'ya düşmez)
                T.k5_degerlendir_fn(td / "yok.pt", lp, td / "d.yaml", {}, td / "c", "ccpd2019_test", izin=None)
        finally:
            _rm(td)

    def test_b1g_fn_test_listesini_her_zaman_reddeder(self):
        import onay_degerlendir as OD
        td = Path(tempfile.mkdtemp())
        try:
            lp = td / "ccpd2020_test.txt"
            lp.write_text("C:/x/ccpd2020_test/images/test__ccpd_green__1.jpg\n", encoding="utf-8")
            dk = td / "d.yaml"
            dk.write_text("train: a.txt\nval: b.txt\nnc: 1\nnames:\n  0: plate\n", encoding="utf-8")
            with self.assertRaises(OD.OnayHatasi):
                B.b1g_degerlendir_fn(td / "yok.pt", lp, dk, {}, td / "c", "ccpd2020_test")
        finally:
            _rm(td)

    def test_b1g_modulunde_test_acma_yolu_yok(self):
        kaynak = (WS / "scripts" / "b1g_ccpd2020_val.py").read_text(encoding="utf-8")
        self.assertNotIn("test_kilidi_ac", kaynak)
        self.assertNotIn("k5-test-ac", kaynak)
        self.assertNotIn("test_kilidi_ac", (WS / "scripts" / "k5_ortak.py").read_text(encoding="utf-8"))


class Istatistik(unittest.TestCase):
    def test_holm_bilinen(self):
        h = K.holm({"a": 0.01, "b": 0.04, "c": 0.03})
        self.assertAlmostEqual(h["a"], 0.03)
        self.assertAlmostEqual(h["c"], 0.06)
        self.assertAlmostEqual(h["b"], 0.06)  # monoton: max(0.06, 1·0.04)
        self.assertEqual(K.holm({"x": 0.6, "y": 0.7}), {"x": 1.0, "y": 1.0})

    def test_eslestirilmis_t_bilinen(self):
        r = K.eslestirilmis_t([1, 2, 3, 4, 5])  # ort 3, sd √2.5 → t = 3/(√2.5/√5) = 4.2426, df 4
        self.assertEqual(r["df"], 4)
        self.assertAlmostEqual(r["t"], 4.242640687119285, places=9)
        self.assertAlmostEqual(r["p"], 0.0132356, places=6)  # iki yönlü (t-tablosu: 0.01 < p < 0.02)
        r = K.eslestirilmis_t([0.002, -0.001, 0.003, 0.001, 0.0005])
        self.assertAlmostEqual(r["t"], 1.6218615177, places=8)
        self.assertAlmostEqual(r["p"], 0.1801518, places=6)

    def _sonuc(self, o, deger):
        plan = o.plan()
        mod = {}
        for m in plan["modeller"]:
            v = deger(m)
            mod[m["run"]] = {**{k: m[k] for k in ("grup", "calisma", "varyant", "seed", "roller")},
                             "kumeler": {"kume_a": {"mAP50_95": v, "mAP50": v + 0.01},
                                         "kume_b": {"mAP50_95": v - 0.1, "mAP50": v}}}
        return {"plan": plan, "modeller": mod}

    def test_aile_holm_ve_atlama(self):
        o = Ortam(c3_a3_b0=True)
        try:
            ek = {1: 0.001, 2: 0.002, 3: 0.003, 4: 0.004, 5: 0.005}
            S = self._sonuc(o, lambda m: 0.9 + (ek[m["seed"]] if m["varyant"].startswith("B2") else 0.0))
            A = K.aile_analizi(S, "k5_ciftler", ["kume_a", "kume_b"], "mAP50_95", "t")
            # C1: B2 vs B0 × 2 küme; C3: A3(=B0) vs B0 atlanır, A3 vs B2 × 2 küme → m = 4
            self.assertEqual(A["m"], 4)
            self.assertEqual(len(A["atlanan"]), 2)
            t = A["testler"]["C1:B2_vs_B0:kume_a"]
            self.assertAlmostEqual(t["ort"], 0.003, places=12)
            self.assertAlmostEqual(t["t"], 4.242640687119285, places=6)
            self.assertAlmostEqual(t["p_holm"], min(1.0, 4 * t["p"]), places=12)  # dört eşit p → hepsi 4p
            tc3 = A["testler"]["C3:A3_vs_B2:kume_a"]
            self.assertAlmostEqual(tc3["ort"], -0.003, places=12)
        finally:
            o.kapat()

    def test_aile_eksik_seed_uydurulmaz(self):
        o = Ortam()
        try:
            S = self._sonuc(o, lambda m: 0.9)
            del S["modeller"][next(r for r, A in S["modeller"].items() if A["varyant"] == "B2_tune_m04"
                                   and A["seed"] == 2)]
            with self.assertRaises(K.K5Hatasi):
                K.aile_analizi(S, "k5_ciftler", ["kume_a"], "mAP50_95", "t")
        finally:
            o.kapat()


class AltKume(unittest.TestCase):
    def test_turetme_ve_yakalayici_geri_yukleme(self):
        import numpy as np
        from ultralytics.utils import metrics as UM

        asil = UM.DetMetrics.update_stats
        rng = np.random.default_rng(0)
        names = {0: "plate"}
        with K.StatYakalayici() as y:
            dm = UM.DetMetrics(names=names)
            for i in range(40):
                n = int(rng.integers(0, 3))
                dm.update_stats({"tp": rng.random((n, 10)) > 0.3, "conf": rng.random(n), "pred_cls": np.zeros(n),
                                 "target_cls": np.zeros(1), "target_img": np.zeros(1),
                                 "im_name": f"{'ccpd_blur' if i % 2 else 'ccpd_db'}__{i}.jpg"})
            dm.process()
        self.assertIs(UM.DetMetrics.update_stats, asil)
        self.assertEqual(len(y.kayitlar), 40)
        hepsi = K.alt_kume_metrikleri(y.kayitlar, lambda _n: "hepsi", names)["hepsi"]
        self.assertAlmostEqual(hepsi["mAP50_95"], float(dm.results_dict["metrics/mAP50-95(B)"]), places=12)
        alt = K.alt_kume_metrikleri(y.kayitlar, K.onek_anahtari, names)
        self.assertEqual(sorted(alt), ["ccpd_blur", "ccpd_db"])
        self.assertEqual(alt["ccpd_blur"]["n_goruntu"] + alt["ccpd_db"]["n_goruntu"], 40)
        dm2 = UM.DetMetrics(names=names)  # ayrı geçiş eşleniği: yalnız blur görüntüleri
        for k in y.kayitlar:
            if k["im_name"].startswith("ccpd_blur"):
                dm2.update_stats(dict(k))
        dm2.process()
        self.assertAlmostEqual(alt["ccpd_blur"]["mAP50_95"], float(dm2.results_dict["metrics/mAP50-95(B)"]), places=12)


class Kur(unittest.TestCase):
    def _yolo(self, td, kurulu):
        yolo, resmi, resmi20 = td / "yolo", td / "resmi", td / "resmi20"
        for d in (yolo / "lists", yolo / "yaml", resmi, resmi20):
            d.mkdir(parents=True)
        rap = {}
        for b in T.TEST_BOLUMLERI:
            ra = "test" if b == "test" else f"ccpd_{b[5:]}"
            (resmi / f"{ra}.txt").write_text("a\nb\n", encoding="utf-8")
            if kurulu:
                (yolo / "lists" / f"{b}.txt").write_text("x\ny\n", encoding="utf-8")
                (yolo / "yaml" / f"KILITLI_{b}.yaml").write_text("val: x\n", encoding="utf-8")
                rap[b] = {"yazilan": 2, "atlanan": {}, "liste_sha256": "s"}
        (yolo / "kurulum_raporu.json").write_text(json.dumps(rap), encoding="utf-8")
        (resmi20 / "test.txt").write_text("a\n", encoding="utf-8")
        (yolo / "lists" / "ccpd2020_test.txt").write_text("x\n", encoding="utf-8")
        (yolo / "yaml" / "KILITLI_ccpd2020_test.yaml").write_text("val: x\n", encoding="utf-8")
        (yolo / "ccpd2020_kurulum_raporu.json").write_text(json.dumps(
            {"ccpd2020_test": {"yazilan": 1, "atlanan": {}, "liste_sha256": "s"}}), encoding="utf-8")
        (yolo / "yaml" / "proxy_s0.yaml").write_text("# üretildi T0\nval: p\n", encoding="utf-8")
        return yolo, resmi, resmi20

    def test_zaten_kuruluysa_yeniden_kurmaz(self):
        td = Path(tempfile.mkdtemp())
        try:
            yolo, resmi, resmi20 = self._yolo(td, kurulu=True)
            cagri = []
            r = T.kur(yolo, lambda argv: cagri.append(argv) or 0, resmi, resmi20)
            self.assertEqual(cagri, [])
            self.assertTrue(r["hepsi_kurulu"])
        finally:
            _rm(td)

    def test_kur_gelistirme_yamlini_geri_yukler(self):
        td = Path(tempfile.mkdtemp())
        try:
            yolo, resmi, resmi20 = self._yolo(td, kurulu=False)
            py = yolo / "yaml" / "proxy_s0.yaml"
            once = py.read_bytes()

            def sahte_kur(argv):  # ccpd_to_yolo kur --test davranışı: test bölümleri + dev yaml'ı yeniden yazar
                self.assertEqual(argv[:2], ["kur", "--test"])
                py.write_text("# üretildi T1\nval: p\n", encoding="utf-8")
                rap = {}
                for b in T.TEST_BOLUMLERI:
                    (yolo / "lists" / f"{b}.txt").write_text("x\ny\n", encoding="utf-8")
                    (yolo / "yaml" / f"KILITLI_{b}.yaml").write_text("val: x\n", encoding="utf-8")
                    rap[b] = {"yazilan": 2, "atlanan": {}, "liste_sha256": "s"}
                (yolo / "kurulum_raporu.json").write_text(json.dumps(rap), encoding="utf-8")
                return 0
            r = T.kur(yolo, sahte_kur, resmi, resmi20)
            self.assertEqual(py.read_bytes(), once)
            self.assertEqual(r["geri_yuklenen_yaml"], ["proxy_s0.yaml"])
            self.assertTrue(r["hepsi_kurulu"])
            self.assertTrue((yolo / "kurulum_raporu.json.k5_oncesi.bak").exists())
        finally:
            _rm(td)


class AnalizUctanUca(unittest.TestCase):
    def test_k5_ve_b1g_analiz(self):
        o = Ortam(c3_a3_b0=False)
        try:
            ek = {1: 0.001, 2: 0.003, 3: 0.002, 4: 0.004, 5: 0.0}
            deger = lambda run, ad: 0.95 + (ek[int(run[-1])] if "B2" in run else 0.0)  # noqa: E731
            km = {T.KUME_2019: dict(o.kumeler["kume_a"]), T.KUME_2020: dict(o.kumeler["kume_b"])}
            K.tek_sefer(dizin=o.dizin, kilit_adi=T.KILIT_ADI, sonuc_adi=T.SONUC_ADI, plan=o.plan(), kumeler=km,
                        degerlendir_fn=sahte_fn(deger=deger), on_ucus_fn=OU_GECTI, bilgi={}, runs=o.runs)
            r = T.analiz(o.dizin)
            self.assertEqual(r["aile_birincil"]["m"], 2 + 4)  # C1 B2vsB0 ×2; C3 A3vsB0, A3vsB2 ×2
            self.assertTrue((o.dizin / T.ISTATISTIK_ADI).exists())
            self.assertIn(T.AGIRLIKSIZ, r["alt_kumeler_betimsel"])
            t1 = r["aile_birincil"]["testler"]["C1:B2_vs_B0:ccpd2019_test"]
            self.assertAlmostEqual(t1["ort"], 0.002, places=12)
            self.assertTrue(K.muhur_dogrula(o.dizin)["gecti"])  # analiz mühürlü dosyayı değiştirmez
            d2 = o.td / "b1g"
            K.tek_sefer(dizin=d2, kilit_adi=B.KILIT_ADI, sonuc_adi=B.SONUC_ADI, plan=o.plan(),
                        kumeler={B.KUME: dict(o.kumeler["kume_a"])}, degerlendir_fn=sahte_fn(deger=deger),
                        on_ucus_fn=OU_GECTI, bilgi={}, runs=o.runs)
            rb = B.analiz(d2)
            self.assertEqual(rb["aile_birincil"]["m"], 1 + 2)
        finally:
            o.kapat()


if __name__ == "__main__":
    unittest.main()
