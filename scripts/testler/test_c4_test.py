# -*- coding: utf-8 -*-
"""c4_test_degerlendir.py testleri — SAHTE değerlendirme fonksiyonu, SAHTE kümeler (geçici dizinde, test OLMAYAN
listeler), geçici runs/sonuclar. Gerçek runs/, sonuclar/, data/ DEĞİŞTİRİLMEZ; test/HARİCİ/onay verisine model
UYGULANMAZ; GPU kullanılmaz; gerçek test kilidi alınmaz.
Kullanım: env/.venv/Scripts/python.exe -I scripts/testler/test_c4_test.py -v"""
import argparse
import io
import json
import os
import shutil
import stat
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(WS / "scripts"), str(Path(__file__).resolve().parent)]
import k4_ortak as O  # noqa: E402
import k5_ortak as K  # noqa: E402
import k5_test_degerlendir as KT  # noqa: E402
import c4_test_degerlendir as C  # noqa: E402
from k4_sahte import metrik, run_dizini_yaz  # noqa: E402

GERCEK_TEST = (WS / "sonuclar" / "test").resolve()


def _rm(p):
    def hata(f, yol, _):
        os.chmod(yol, stat.S_IWRITE)
        f(yol)
    shutil.rmtree(p, onerror=hata)


def sahte_fn(patla_sonra=None):
    sayac = [0]

    def fn(model_pt, liste, data_kos, ayar, cikti, ad, **kw):
        sayac[0] += 1
        if patla_sonra is not None and sayac[0] > patla_sonra:
            raise RuntimeError("sahte CUDA hatası")
        run = Path(model_pt).parents[3].name
        fn.cagrilar.append((run, ad, kw.get("ek_f_sha")))
        v = 0.9 + (sum(map(ord, run + ad)) % 100) / 1e4
        return {"mAP50": 0.99, "mAP50_95": v, "precision": 1.0, "recall": 1.0, "n_degerlendirilen": 3,
                "predictions": [{"image_id": "a", "score": 0.9}], "turetme_fark": 0.0,
                "alt_kumeler": {"ccpd_blur": {"mAP50": 0.99, "mAP50_95": v, "precision": 1, "recall": 1,
                                              "n_goruntu": 3}}}
    fn.cagrilar = []
    return fn


OU_GECTI = lambda: {"gecti": True, "fark": 0.0}  # noqa: E731
OU_KALDI = lambda: {"gecti": False, "fark": 1e-3}  # noqa: E731
IZIN = lambda bayrak: (object(), "ekf_sha_sahte")  # noqa: E731


class Ortam:
    """Geçici WS: Ç4 final runs (B0 s4–s5 = K5'te var + yeni), c4-dondurma, HARİCİ mühürü, K5 mühürlü sonuçları,
    sahte kümeler (geçici dizindeki val-benzeri listeler; test DEĞİL)."""

    def __init__(self, harici=True, k5=True):
        self.td = Path(tempfile.mkdtemp(prefix="c4t_"))
        self.runs = self.td / "runs"
        self.son = self.td / "sonuclar"
        self.test_dizin = self.son / "tdz"     # gerçekteki sonuclar/test karşılığı (geçici)
        self.dizin = self.test_dizin / "c4"
        self.harici = self.son / "harici"
        self.dondurma = self.son / "c4-dondurma.json"
        fm = {}
        self.k5_runlar, self.yeni_runlar = [], []
        for anahtar, v, seedler in (("B0", "baseline_proxy", (4, 5)), ("B0", "baseline_c4", (6, 7)),
                                    ("A3:j06", "A3_llm_c4_j06", (4, 5, 6))):
            for s in seedler:
                run = f"2026101{len(fm)}-000000_{v}_s{s}"
                run_dizini_yaz(self.runs, run, v, s, metrik(), best_pt=run.encode())
                fm[run] = {"anahtar": anahtar, "roller": [anahtar.split(':')[0]], "seed": s,
                           "best_pt_sha256": O.sha256_dosya(K.best_pt(self.runs, run))}
                (self.k5_runlar if v == "baseline_proxy" else self.yeni_runlar).append(run)
        self.fm = fm
        self.dondurma.parent.mkdir(parents=True, exist_ok=True)
        self.dondurma.write_text(json.dumps({"etap": "c4", "final_modeller": fm, "finalistler": {"A3": "j06"}}),
                                 encoding="utf-8")
        self.kumeler = {}
        for kad in C.KUMELER:
            lp = self.td / "listeler" / f"{kad.replace('ccpd', 'kume')}_val.txt"
            lp.parent.mkdir(parents=True, exist_ok=True)
            lp.write_text("a.jpg\nb.jpg\nc.jpg\n", encoding="utf-8")
            self.kumeler[kad] = {"yaml": "x.yaml", "liste": str(lp), "n": 3, "sha256": O.sha256_dosya(lp),
                                 "kurulu": True}
        if harici:
            self.harici_muhurle()
        if k5:
            self.k5_yaz()

    def harici_muhurle(self, dondurma_sha=None):
        self.harici.mkdir(parents=True, exist_ok=True)
        f = self.harici / "harici_sonuclari.json"
        f.write_text("{}", encoding="utf-8")
        O.atomik_json(self.harici / "MUHUR.json", {"zaman": "t", "dondurma_sha256": dondurma_sha or
                                                   O.sha256_dosya(self.dondurma),
                                                   "dosyalar": {f.name: O.sha256_dosya(f)}})

    def k5_yaz(self, sha_boz=None, kume_boz=False, ayar_boz=False):
        import onay_degerlendir as OD
        self.test_dizin.mkdir(parents=True, exist_ok=True)
        mod = {}
        for r in self.k5_runlar:
            ay = OD.ayarlar_kosumdan(self.runs / r)
            if ayar_boz:
                ay = {**ay, "batch": 1}
            mod[r] = {"run": r, "best_pt_sha256": "0" * 64 if r == sha_boz else self.fm[r]["best_pt_sha256"],
                      "ayarlar": ay, "zaman": "k5",
                      "kumeler": {k: {"mAP50": 0.9, "mAP50_95": 0.8, "precision": 1.0, "recall": 1.0, "n_liste": 3,
                                      "n_degerlendirilen": 3, "alt_kumeler": {}} for k in C.KUMELER}}
        kum = {k: {"sha256": ("f" * 64 if kume_boz else v["sha256"]), "n": 3} for k, v in self.kumeler.items()}
        sp = self.test_dizin / KT.SONUC_ADI
        for p in (sp, self.test_dizin / "MUHUR.json"):
            if p.exists():
                os.chmod(p, stat.S_IWRITE)
        sp.write_text(json.dumps({"kumeler": kum, "modeller": mod}), encoding="utf-8")
        O.atomik_json(self.test_dizin / "MUHUR.json", {"zaman": "t", "dosyalar": {sp.name: O.sha256_dosya(sp)}})

    def kumeler_fn(self, kuru=False):
        return {"kumeler": json.loads(json.dumps(self.kumeler)), "sorunlar": []}

    def a(self, bayrak=True, devam=None, dondurma=None):
        return argparse.Namespace(dondurma=str(dondurma or self.dondurma), c4_test_ac=bayrak, devam=devam,
                                  metrics_out=None, progress_out=None)

    def degerlendir(self, fn, ou=OU_GECTI, izin_fn=IZIN, **kw):
        return C.degerlendir(kw.pop("a", None) or self.a(**kw), runs=self.runs, test_dizin=self.test_dizin,
                             dizin=self.dizin, harici_dizin=self.harici, k5_dizin=self.test_dizin,
                             degerlendir_fn=fn, on_ucus_fn=ou, kumeler_fn=self.kumeler_fn, izin_fn=izin_fn)

    @property
    def kilit(self):
        return self.test_dizin / C.KILIT_ADI

    def kapat(self):
        _rm(self.td)


class Sabitler(unittest.TestCase):
    def test_k5_ile_ayni_kumeler_ve_yollar(self):
        self.assertEqual(C.KUMELER, ("ccpd2019_test", "ccpd2020_test"))
        self.assertEqual(C.KUMELER, (KT.KUME_2019, KT.KUME_2020))
        self.assertEqual(C.TEST_DIZINI.resolve(), GERCEK_TEST)
        self.assertEqual((C.TEST_DIZINI / C.KILIT_ADI).name, "KILIT_c4.json")
        self.assertEqual(C.DIZIN.resolve(), (GERCEK_TEST / "c4"))
        self.assertNotEqual(C.KILIT_ADI, KT.KILIT_ADI)
        self.assertIn("k5_degerlendir_fn", C.c4_test_fn.__code__.co_names)


class OnKosul(unittest.TestCase):
    def test_kuru_dondurma_yoksa_anlamli_hata(self):
        o = Ortam()
        try:
            with self.assertRaises(C.C4TestHatasi) as c:
                C.kuru(o.td / "yok.json", runs=o.runs, harici_dizin=o.harici, k5_dizin=o.test_dizin,
                       test_dizin=o.test_dizin, dizin=o.dizin, kumeler_fn=o.kumeler_fn)
            self.assertIn("dondurma kaydı yok", str(c.exception))
            cikti = o.td / "kuru.json"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = C.main(["kuru", "--dondurma", str(o.td / "yok.json"), "--cikti", str(cikti)])
            self.assertEqual(rc, 2)
            self.assertIn("Ç4 TEST DUR", buf.getvalue())
            self.assertFalse(cikti.exists())
        finally:
            o.kapat()

    def test_degerlendir_dondurma_yoksa_red(self):
        o = Ortam()
        try:
            fn = sahte_fn()
            with self.assertRaises(C.C4TestHatasi):
                o.degerlendir(fn, dondurma=o.td / "yok.json")
            self.assertFalse(o.kilit.exists())
            self.assertEqual(fn.cagrilar, [])
        finally:
            o.kapat()

    def test_harici_muhur_yoksa_red_kilit_yok(self):
        o = Ortam(harici=False)
        try:
            fn = sahte_fn()
            with self.assertRaises(C.C4TestHatasi) as c:
                o.degerlendir(fn)
            self.assertIn("HARİCİ", str(c.exception))
            self.assertFalse(o.kilit.exists())
            self.assertFalse(o.dizin.exists())
            self.assertEqual(fn.cagrilar, [])
        finally:
            o.kapat()

    def test_harici_baska_dondurmaya_aitse_red(self):
        o = Ortam(harici=False)
        try:
            o.harici_muhurle(dondurma_sha="a" * 64)
            with self.assertRaises(C.C4TestHatasi):
                o.degerlendir(sahte_fn())
            self.assertFalse(o.kilit.exists())
        finally:
            o.kapat()

    def test_bayraksiz_red_kilit_yok(self):
        o = Ortam()
        try:
            fn = sahte_fn()
            with self.assertRaises(C.C4TestHatasi) as c:
                o.degerlendir(fn, bayrak=False, izin_fn=C.test_izni_ac)
            self.assertIn("--c4-test-ac", str(c.exception))
            self.assertFalse(o.kilit.exists())
            self.assertEqual(fn.cagrilar, [])
        finally:
            o.kapat()

    def test_ek_f_muhursuz_izin_reddedilir(self):
        td = Path(tempfile.mkdtemp(prefix="c4t_"))
        try:
            ek_f = td / "ekf.md"
            ek_f.write_text("taslak", encoding="utf-8")
            with self.assertRaises(C.C4TestHatasi):
                C.test_izni_ac(True, ek_f=ek_f)  # .sha256 yok
            (td / "ekf.md.sha256").write_text(O.sha256_dosya(ek_f) + "\n", encoding="utf-8")
            sha = O.ek_f_dogrula(ek_f)
            ek_f.write_text("taslak DEĞİŞTİ", encoding="utf-8")
            with self.assertRaises(C.C4TestHatasi):  # değerlendirme sırasında Ek F değişirse fn DUR (k5 fn çağrılmaz)
                C.c4_test_fn("x/a/b/c/best.pt", td / "l.txt", td / "d.yaml", {}, td, "kume", ek_f_sha=sha, ek_f=ek_f)
        finally:
            _rm(td)


class Plan(unittest.TestCase):
    def test_plan_ve_k5_ayrimi(self):
        o = Ortam()
        try:
            P = C.plan_kur(o.dondurma, o.runs)
            self.assertEqual(len(P["modeller"]), 7)
            self.assertTrue(all(s["durum"] == "OK" for s in C.sha_denetle(P)))
            import onay_degerlendir as OD
            AY = C.k5_ayir(P, o.kumeler, o.test_dizin, o.runs, OD.ayarlar_kosumdan)
            self.assertEqual(sorted(AY["k5"]), sorted(o.k5_runlar))
            self.assertEqual(sorted(m["run"] for m in AY["yeni"]), sorted(o.yeni_runlar))
        finally:
            o.kapat()

    def test_c4_disi_dondurma_red(self):
        o = Ortam()
        try:
            o.dondurma.write_text(json.dumps({"etap": "d2kb", "modeller": {}}), encoding="utf-8")
            with self.assertRaises(C.C4TestHatasi):
                C.plan_kur(o.dondurma, o.runs)
        finally:
            o.kapat()

    def test_kuru_deger_yazmaz_model_yuklemez(self):
        o = Ortam()
        try:
            r = C.kuru(o.dondurma, runs=o.runs, harici_dizin=o.harici, k5_dizin=o.test_dizin,
                       test_dizin=o.test_dizin, dizin=o.dizin, kumeler_fn=o.kumeler_fn)
            self.assertFalse(r["model_uygulandi"])
            self.assertEqual(sorted(r["yeni_degerlendirilecek"]), sorted(o.yeni_runlar))
            self.assertEqual(sorted(r["k5_ten_alinacak"]), sorted(o.k5_runlar))
            self.assertFalse(r["kilit_var"])
            self.assertNotIn("mAP50_95", json.dumps(r))
            self.assertFalse(o.kilit.exists())
        finally:
            o.kapat()

    def test_kuru_harici_yoksa_sorun_raporlar(self):
        o = Ortam(harici=False)
        try:
            r = C.kuru(o.dondurma, runs=o.runs, harici_dizin=o.harici, k5_dizin=o.test_dizin,
                       test_dizin=o.test_dizin, dizin=o.dizin, kumeler_fn=o.kumeler_fn)
            self.assertFalse(r["hazir"])
            self.assertTrue(any("HARİCİ" in s for s in r["sorunlar"]))
        finally:
            o.kapat()


class ShaVeEsdegerlik(unittest.TestCase):
    def test_best_pt_sha_uyusmazligi_red(self):
        o = Ortam()
        try:
            K.best_pt(o.runs, o.yeni_runlar[0]).write_bytes(b"degisti")
            fn = sahte_fn()
            with self.assertRaises(C.C4TestHatasi) as c:
                o.degerlendir(fn)
            self.assertIn("sha256", str(c.exception))
            self.assertFalse(o.kilit.exists())
            self.assertEqual(fn.cagrilar, [])
        finally:
            o.kapat()

    def test_k5_sha_uyusmazligi_red(self):
        o = Ortam()
        try:
            o.k5_yaz(sha_boz=o.k5_runlar[0])
            with self.assertRaises(C.C4TestHatasi):
                o.degerlendir(sahte_fn())
            self.assertFalse(o.kilit.exists())
        finally:
            o.kapat()

    def test_kume_sha_k5ten_farkliysa_red(self):
        o = Ortam()
        try:
            o.k5_yaz(kume_boz=True)
            with self.assertRaises(C.C4TestHatasi) as c:
                o.degerlendir(sahte_fn())
            self.assertIn("K5", str(c.exception))
            self.assertFalse(o.kilit.exists())
        finally:
            o.kapat()

    def test_ayar_k5ten_farkliysa_red(self):
        o = Ortam()
        try:
            o.k5_yaz(ayar_boz=True)
            with self.assertRaises(C.C4TestHatasi):
                o.degerlendir(sahte_fn())
            self.assertFalse(o.kilit.exists())
        finally:
            o.kapat()

    def test_k5_sonuclari_yoksa_red(self):
        o = Ortam(k5=False)
        try:
            with self.assertRaises(C.C4TestHatasi):
                o.degerlendir(sahte_fn())
            self.assertFalse(o.kilit.exists())
        finally:
            o.kapat()

    def test_on_ucus_kalirsa_kilit_alinmaz(self):
        o = Ortam()
        try:
            fn = sahte_fn()
            with self.assertRaises(C.C4TestHatasi):
                o.degerlendir(fn, ou=OU_KALDI)
            self.assertFalse(o.kilit.exists())
            self.assertEqual(fn.cagrilar, [])
        finally:
            o.kapat()


class Akis(unittest.TestCase):
    def test_tam_akis_muhur_k5_tekrarlanmaz_ikinci_cagri_red(self):
        o = Ortam()
        try:
            fn = sahte_fn()
            r = o.degerlendir(fn)
            self.assertEqual((r["n_model"], r["n_yeni"], r["n_k5"]), (7, 5, 2))
            self.assertEqual(sorted({c[0] for c in fn.cagrilar}), sorted(o.yeni_runlar))
            self.assertEqual(len(fn.cagrilar), 5 * 2)
            self.assertTrue(all(c[2] == "ekf_sha_sahte" for c in fn.cagrilar))
            self.assertTrue(C.muhur_dogrula(o.dizin)["gecti"])
            S = json.loads((o.dizin / C.SONUC_ADI).read_text(encoding="utf-8"))
            self.assertTrue(S["betimsel"])
            self.assertEqual({r_: A["kaynak"] for r_, A in S["modeller"].items() if A["kaynak"] == "K5"},
                             {r_: "K5" for r_ in o.k5_runlar})
            self.assertTrue(all(set(A["kumeler"]) == set(C.KUMELER) for A in S["modeller"].values()))
            k = json.loads(o.kilit.read_text(encoding="utf-8"))
            self.assertEqual(k["durum"], "BITTI")
            self.assertFalse((o.test_dizin / "MUHUR.json").read_text(encoding="utf-8") ==
                             (o.dizin / "MUHUR.json").read_text(encoding="utf-8"))  # K5 mühürü ezilmedi
            self.assertTrue(K.muhur_dogrula(o.test_dizin)["gecti"])
            for devam in (None, "yine"):
                with self.assertRaises(C.C4TestHatasi):
                    o.degerlendir(sahte_fn(), devam=devam)
        finally:
            o.kapat()

    def test_kesinti_devam_tamamlanani_tekrarlamaz_ve_gunluk(self):
        o = Ortam()
        try:
            with self.assertRaises(RuntimeError):
                o.degerlendir(sahte_fn(patla_sonra=5))  # 2 model tamam (4 çağrı), 3. modelin 2. kümesinde arıza
            self.assertFalse((o.dizin / "MUHUR.json").exists())
            self.assertEqual(json.loads(o.kilit.read_text(encoding="utf-8"))["durum"], "BASLADI")
            with self.assertRaises(C.C4TestHatasi):
                o.degerlendir(sahte_fn())  # --devam olmadan red
            fn = sahte_fn()
            r = o.degerlendir(fn, devam="sahte CUDA arızası")
            self.assertEqual(len(r["devamda_yeniden_kullanilan"]), 2)
            self.assertEqual(len(fn.cagrilar), 3 * 2)
            self.assertTrue(not set(r["devamda_yeniden_kullanilan"]) & {c[0] for c in fn.cagrilar})
            k = json.loads(o.kilit.read_text(encoding="utf-8"))
            self.assertEqual(len(k["denemeler"]), 2)
            self.assertEqual(k["denemeler"][1]["devam_gerekce"], "sahte CUDA arızası")
            self.assertTrue(C.muhur_dogrula(o.dizin)["gecti"])
        finally:
            o.kapat()

    def test_devam_farkli_planla_red(self):
        o = Ortam()
        try:
            with self.assertRaises(RuntimeError):
                o.degerlendir(sahte_fn(patla_sonra=1))
            D = json.loads(o.dondurma.read_text(encoding="utf-8"))
            D["final_modeller"].pop(o.yeni_runlar[-1])
            o.dondurma.write_text(json.dumps(D), encoding="utf-8")
            o.harici_muhurle()
            with self.assertRaises(C.C4TestHatasi) as c:
                o.degerlendir(sahte_fn(), devam="x")
            self.assertIn("AYNI", str(c.exception))
        finally:
            o.kapat()


class GercekDosyalaraDokunulmadi(unittest.TestCase):
    def test_gercek_kilit_ve_c4_dizini_yok(self):
        self.assertFalse((GERCEK_TEST / C.KILIT_ADI).exists())
        self.assertFalse((GERCEK_TEST / "c4").exists())


if __name__ == "__main__":
    unittest.main()
