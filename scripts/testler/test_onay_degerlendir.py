# -*- coding: utf-8 -*-
"""onay_degerlendir.py testleri — GPU'SUZ, SAHTE değerlendirme fonksiyonuyla; geçici dizinler (gerçek data/, runs/,
sonuclar/onay/ DOKUNULMAZ). Kullanım: env/.venv/Scripts/python.exe -I scripts/testler/test_onay_degerlendir.py -v"""
import ast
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
import onay_degerlendir as OD  # noqa: E402
from k4_sahte import metrik, run_dizini_yaz  # noqa: E402

REF = 0.9582589057209854


def sahte_fn(degerler=None, patla_sonra=None):
    """Deterministik sahte model.val: mAP = f(model, dilim). patla_sonra=n → n. çağrıdan sonra istisna (arıza)."""
    sayac = [0]

    def fn(model_pt, liste, data_kos, ayar, cikti, ad):
        sayac[0] += 1
        if patla_sonra is not None and sayac[0] > patla_sonra:
            raise RuntimeError("sahte CUDA hatası")
        if ad == OD.ON_UCUS_DILIM:
            v = (degerler or {}).get("on_ucus", REF)
        else:
            v = 0.95 + (hash((model_pt.parent.parent.parent.parent.name, ad)) % 1000) / 1e5
        fn.cagrilar.append({"model": model_pt.parent.parent.parent.parent.name, "ad": ad, "ayar": dict(ayar)})
        return {"mAP50": 0.995, "mAP50_95": v, "precision": 1.0, "recall": 1.0,
                "predictions": [{"image_id": "a", "bbox": [1, 2, 3, 4], "score": 0.9, "category_id": 1}]}
    fn.cagrilar = []
    return fn


class Ortam:
    def __init__(self):
        self.td = Path(tempfile.mkdtemp())
        self.runs = self.td / "runs"
        self.onay = self.td / "sonuclar" / "onay"
        self.lists = self.td / "lists"
        self.lists.mkdir(parents=True)
        b = {}
        for ad in OD.ONAY_DILIMLERI:
            ad_listesi = [f"ccpd_base/{ad}_{i:03d}.jpg" for i in range(5)]
            b[ad] = ad_listesi
            (self.lists / f"{ad}.txt").write_text("\n".join(f"C:/x/{ad}/images/ccpd_base__{Path(x).name}"
                                                            for x in ad_listesi) + "\n", encoding="utf-8")
        self.onay_json = self.td / "onay.json"
        self.onay_json.write_text(json.dumps({"bolumler": b}), encoding="utf-8")
        self.sha = O.sha256_dosya(self.onay_json)
        run_dizini_yaz(self.runs, OD.ON_UCUS_RUN, "baseline_proxy", 1, metrik(blur=REF, weather=0.968), best_pt=b"b0")
        self.modeller = {}
        for i, (v, s) in enumerate([("baseline_proxy", 2), ("H01_altornek", 1), ("B1_rs_k00", 1)]):
            rid = f"r{i}_{v}_s{s}"
            run_dizini_yaz(self.runs, rid, v, s, metrik(), best_pt=f"model{i}".encode())
            self.modeller[rid] = {"best_pt_sha256": O.sha256_dosya(self.runs / rid / "ul/train/weights/best.pt")}
        self.dondurma = self.td / "dondurma.json"
        self.dondurma.write_text(json.dumps({"etap": "proxy", "modeller": self.modeller}), encoding="utf-8")

    def kos(self, fn, **kw):
        return OD.degerlendir("proxy", self.dondurma, runs=self.runs, onay_dizini=self.onay, liste_dizini=self.lists,
                              onay_json=self.onay_json, beklenen_sha=self.sha, degerlendir_fn=fn,
                              gt_fn=lambda liste, hedef: hedef.write_bytes(b"gt"), **kw)

    def sil(self):
        for kok, _, dosyalar in os.walk(self.td):
            for f in dosyalar:
                os.chmod(os.path.join(kok, f), stat.S_IWRITE | stat.S_IREAD)
        shutil.rmtree(self.td, ignore_errors=True)


class Onay(unittest.TestCase):
    def setUp(self):
        self.o = Ortam()

    def tearDown(self):
        self.o.sil()

    def test_mutlu_yol_muhur_kilit_tek_sefer(self):
        fn = sahte_fn()
        r = self.o.kos(fn)
        self.assertEqual(r["n_model"], 3)
        hedef = self.o.onay / "proxy"
        M = json.loads((hedef / "MUHUR.json").read_text(encoding="utf-8"))
        self.assertEqual(len(M["dosyalar"]), 3 + 1 + 3 * 3)  # gt×3 + sonuç + preds 3 model × 3 dilim
        self.assertTrue(OD.muhur_dogrula("proxy", self.o.onay)["gecti"])
        self.assertFalse(os.access(hedef / "onay_sonuclari.json", os.W_OK))  # salt-okunur
        S = json.loads((hedef / "onay_sonuclari.json").read_text(encoding="utf-8"))
        self.assertEqual(set(S["modeller"]), set(self.o.modeller))
        for v in S["modeller"].values():
            self.assertEqual(set(v["metrikler"]), {f"{d}_{k}" for d in OD.ONAY_DILIMLERI
                                                   for k in ("mAP50", "mAP50_95", "precision", "recall")})
        k = json.loads((self.o.onay / "KILIT_proxy.json").read_text(encoding="utf-8"))
        self.assertEqual(k["durum"], "BITTI")
        with self.assertRaises(OD.OnayHatasi):  # BİR KEZ
            self.o.kos(sahte_fn())
        with self.assertRaises(OD.OnayHatasi):  # arıza gerekçesiyle de: mühür var
            self.o.kos(sahte_fn(), ariza_gerekce="deneme")
        # bir model başka etapta da ikinci kez değerlendirilemez
        d2 = self.o.td / "d2.json"
        d2.write_text(json.dumps({"etap": "tam", "modeller": self.o.modeller}), encoding="utf-8")
        with self.assertRaises(OD.OnayHatasi):
            OD.degerlendir("tam", d2, runs=self.o.runs, onay_dizini=self.o.onay, liste_dizini=self.o.lists,
                           onay_json=self.o.onay_json, beklenen_sha=self.o.sha, degerlendir_fn=sahte_fn(),
                           gt_fn=lambda a, b: b.write_bytes(b""))

    def test_ayarlar_rakip_kos_ile_ayni(self):
        fn = sahte_fn()
        self.o.kos(fn)
        for c in fn.cagrilar:
            self.assertEqual(c["ayar"], {"imgsz": 640, "batch": 32, "workers": 4, "rect": True, "quantize": 16,
                                         "device": "0", "save_json": True, "plots": False, "verbose": False})
        self.assertEqual(fn.cagrilar[0]["ad"], "val_blur")  # önce ön-uçuş

    def test_val_cagrisi_anahtarlari_rakip_kos_ile_ayni(self):
        """Statik: onay model.val(...) anahtar kümesi = rakip_kos dilim bm.val(...) anahtar kümesi."""
        def val_kw(dosya, nesne):
            agac = ast.parse(Path(dosya).read_text(encoding="utf-8"))
            for n in ast.walk(agac):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "val":
                    tgt = n.func.value
                    ad = tgt.id if isinstance(tgt, ast.Name) else (tgt.func.id if isinstance(tgt, ast.Call) and
                                                                   isinstance(tgt.func, ast.Name) else None)
                    if ad == nesne:
                        return {k.arg for k in n.keywords}
        a = val_kw(WS / "scripts" / "rakip_kos.py", "bm")
        b = val_kw(WS / "scripts" / "onay_degerlendir.py", "YOLO")
        self.assertIsNotNone(a)
        self.assertEqual(a, b)

    def test_on_ucus_tolerans(self):
        ok = OD.on_ucus(self.o.runs, sahte_fn({"on_ucus": REF + 9e-7}), self.o.td / "ou")
        self.assertTrue(ok["gecti"])
        kotu = OD.on_ucus(self.o.runs, sahte_fn({"on_ucus": REF + 2e-6}), self.o.td / "ou")
        self.assertFalse(kotu["gecti"])
        self.assertEqual(ok["protokol_5_ondalik"], 0.95826)

    def test_on_ucus_kalirsa_kilit_yok(self):
        with self.assertRaises(OD.OnayHatasi):
            self.o.kos(sahte_fn({"on_ucus": REF + 1e-4}))
        self.assertFalse((self.o.onay / "KILIT_proxy.json").exists())
        self.assertFalse((self.o.onay / "proxy").exists())

    def test_liste_sha_ve_icerik(self):
        with self.assertRaises(OD.OnayHatasi):
            OD.liste_denetle(self.o.onay_json, self.o.lists, "0" * 64)
        lp = self.o.lists / "onay_val_s1.txt"
        lp.write_text(lp.read_text(encoding="utf-8") + "C:/x/fazla.jpg\n", encoding="utf-8")
        with self.assertRaises(OD.OnayHatasi):
            OD.liste_denetle(self.o.onay_json, self.o.lists, self.o.sha)

    def test_gercek_onay_json_sha(self):
        if not OD.ONAY_JSON.exists():
            self.skipTest("onay json yok")
        self.assertEqual(O.sha256_dosya(OD.ONAY_JSON), OD.ONAY_JSON_SHA)

    def test_dondurma_sonrasi_model_degisirse_red(self):
        rid = sorted(self.o.modeller)[1]
        (self.o.runs / rid / "ul/train/weights/best.pt").write_bytes(b"degisti")
        with self.assertRaises(OD.OnayHatasi):
            self.o.kos(sahte_fn())

    def test_ariza_tek_yeniden_deneme(self):
        with self.assertRaises(RuntimeError):
            self.o.kos(sahte_fn(patla_sonra=3))  # ön-uçuş + 2 değerlendirme sonra çöker
        k = json.loads((self.o.onay / "KILIT_proxy.json").read_text(encoding="utf-8"))
        self.assertEqual(k["durum"], "BASLADI")
        with self.assertRaises(OD.OnayHatasi):  # gerekçesiz yeniden yok
            self.o.kos(sahte_fn())
        self.o.kos(sahte_fn(), ariza_gerekce="sahte CUDA hatası")
        k = json.loads((self.o.onay / "KILIT_proxy.json").read_text(encoding="utf-8"))
        self.assertEqual((k["durum"], len(k["denemeler"])), ("BITTI", 2))

    def test_ikinci_ariza_sonrasi_red(self):
        with self.assertRaises(RuntimeError):
            self.o.kos(sahte_fn(patla_sonra=2))
        with self.assertRaises(RuntimeError):
            self.o.kos(sahte_fn(patla_sonra=2), ariza_gerekce="1")
        with self.assertRaises(OD.OnayHatasi):
            self.o.kos(sahte_fn(), ariza_gerekce="2")

    def test_rol_okuyamaz(self):
        self.o.kos(sahte_fn())
        p = self.o.onay / "proxy" / "onay_sonuclari.json"
        for rol in ("ajan", "B1", "B2"):
            with self.assertRaises(O.BilgiAkisiIhlali):
                O.guvenli_oku_json(O.ONAY_DIZINI / "proxy" / "onay_sonuclari.json", rol)
            with self.assertRaises(O.BilgiAkisiIhlali):
                O.okuma_izni(p.parent / "MUHUR.json".replace("MUHUR", "onay_x"), rol)
        self.assertIn("modeller", O.guvenli_oku_json(p, "sef"))

    def test_metrics_jsonlara_onay_yazilmaz(self):
        self.o.kos(sahte_fn())
        for rid in self.o.modeller:
            d = json.loads((self.o.runs / rid / ".done").read_text(encoding="utf-8"))
            self.assertFalse(any(k.startswith("onay_") for k in (d["metrics"] or {})))

    def _c4_hazirla(self):
        """proxy etabı mühürlü; c4 dondurması = proxy'nin 3 modeli + 1 yeni model; onay_olcek_s1 listesi."""
        o = self.o
        o.kos(sahte_fn())
        ol = [f"ccpd_base/olcek_{i:03d}.jpg" for i in range(4)]
        (o.lists / "onay_olcek_s1.txt").write_text("\n".join(f"C:/x/o/images/ccpd_base__{Path(x).name}" for x in ol)
                                                   + "\n", encoding="utf-8")
        oj = o.td / "olcek.json"
        oj.write_text(json.dumps({"bolumler": {"onay_olcek_s1": ol}}), encoding="utf-8")
        run_dizini_yaz(o.runs, "r9_A3_llm_c4_j06_s4", "A3_llm_c4_j06", 4, metrik(), best_pt=b"yeni")
        mod = {**o.modeller, "r9_A3_llm_c4_j06_s4": {
            "best_pt_sha256": O.sha256_dosya(o.runs / "r9_A3_llm_c4_j06_s4/ul/train/weights/best.pt")}}
        dz = o.td / "c4-dondurma.json"
        dz.write_text(json.dumps({"etap": "c4", "modeller": mod}), encoding="utf-8")
        olcek = {"olcek_json": oj, "olcek_sha": O.sha256_dosya(oj)}

        def kos(fn):
            return OD.degerlendir("c4", dz, runs=o.runs, onay_dizini=o.onay, liste_dizini=o.lists,
                                  onay_json=o.onay_json, beklenen_sha=o.sha, degerlendir_fn=fn,
                                  gt_fn=lambda a, b: b.write_bytes(b"gt"), olcek=olcek)
        return kos

    def test_c4_onceki_etap_modelleri_yalniz_yeni_dilimde(self):
        kos = self._c4_hazirla()
        P = json.loads((self.o.onay / "proxy" / "onay_sonuclari.json").read_text(encoding="utf-8"))
        fn = sahte_fn()
        kos(fn)
        gorulen = {(c["model"], c["ad"]) for c in fn.cagrilar if c["ad"] != OD.ON_UCUS_DILIM}
        for rid in self.o.modeller:  # eski modeller: yalnız onay_olcek_s1
            self.assertEqual({a for m, a in gorulen if m == rid}, {"onay_olcek_s1"})
        self.assertEqual({a for m, a in gorulen if m == "r9_A3_llm_c4_j06_s4"}, set(OD.ONAY_DILIMLERI_C4))
        S = json.loads((self.o.onay / "c4" / "onay_sonuclari.json").read_text(encoding="utf-8"))
        anahtar = {f"{d}_{k}" for d in OD.ONAY_DILIMLERI_C4 for k in ("mAP50", "mAP50_95", "precision", "recall")}
        for rid, v in S["modeller"].items():
            self.assertEqual(set(v["metrikler"]), anahtar)
        for rid in self.o.modeller:  # devralınan değerler mühürlü proxy kaydıyla birebir
            for k, x in P["modeller"][rid]["metrikler"].items():
                self.assertEqual(S["modeller"][rid]["metrikler"][k], x)
            self.assertEqual(S["modeller"][rid]["kaynak"]["onay_val_blur_s1"], "proxy")
            self.assertEqual(S["modeller"][rid]["kaynak"]["onay_olcek_s1"], "c4")
        self.assertNotIn("kaynak", S["modeller"]["r9_A3_llm_c4_j06_s4"])
        R = json.loads((self.o.onay / "degerlendirilen_modeller.json").read_text(encoding="utf-8"))
        rid0 = next(iter(self.o.modeller))
        self.assertEqual(R[rid0]["etap"], "proxy")
        self.assertEqual(R[rid0]["ek"][0]["dilimler"], ["onay_olcek_s1"])
        self.assertEqual(R["r9_A3_llm_c4_j06_s4"]["etap"], "c4")
        self.assertTrue(OD.muhur_dogrula("c4", self.o.onay)["gecti"])
        with self.assertRaises(OD.OnayHatasi):  # c4 de BİR KEZ
            kos(sahte_fn())

    def test_c4_kaynak_muhur_bozuksa_red_kilit_yok(self):
        kos = self._c4_hazirla()
        sp = self.o.onay / "proxy" / "onay_sonuclari.json"
        os.chmod(sp, stat.S_IWRITE | stat.S_IREAD)
        sp.write_text(sp.read_text(encoding="utf-8").replace("0.9", "0.8", 1), encoding="utf-8")
        with self.assertRaises(OD.OnayHatasi):
            kos(sahte_fn())
        self.assertFalse((self.o.onay / "KILIT_c4.json").exists())

    def test_c4_kaynak_best_pt_farkliysa_red(self):
        kos = self._c4_hazirla()
        dp = self.o.dondurma
        D = json.loads(dp.read_text(encoding="utf-8"))
        rid0 = next(iter(D["modeller"]))
        D["modeller"][rid0]["best_pt_sha256"] = "0" * 64
        dp.write_text(json.dumps(D), encoding="utf-8")
        with self.assertRaises(OD.OnayHatasi):
            kos(sahte_fn())
        self.assertFalse((self.o.onay / "KILIT_c4.json").exists())

    def test_c4_disi_etapta_tekrar_hala_red(self):
        self.o.kos(sahte_fn())
        d2 = self.o.td / "d2kb.json"
        d2.write_text(json.dumps({"etap": "d2kb", "modeller": self.o.modeller}), encoding="utf-8")
        with self.assertRaises(OD.OnayHatasi):
            OD.degerlendir("d2kb", d2, runs=self.o.runs, onay_dizini=self.o.onay, liste_dizini=self.o.lists,
                           onay_json=self.o.onay_json, beklenen_sha=self.o.sha, degerlendir_fn=sahte_fn(),
                           gt_fn=lambda a, b: b.write_bytes(b""))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    unittest.main(verbosity=2)
