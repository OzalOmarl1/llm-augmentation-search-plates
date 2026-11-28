# -*- coding: utf-8 -*-
"""
test_uzay2.py — arama_uzayi/2 birim testleri (CPU; GPU KULLANMAZ; ≤ birkaç küçük sentetik görüntü). unittest:

  env/.venv/Scripts/python.exe -I varyantlar/_ortak/test_uzay2.py -v

Sınananlar:
  V) uzay/1 BİT-BİT AYNI: (1) uzay/2 eklenmeden önce alınan parmak izi (_v1_parmak_izi.py: EkBozulum görüntü baytları,
     bbox, cls, sayaç; B1 politika dizisi; politika dosyaları; bol/fark/özet) sabitlerle aynı; (2) yedek dosyalar
     (*.uzay2_oncesi.bak) varsa eski modüllerle rastgele uzay/1 politikalarında çıktı birebir aynı; (3) uzay/1
     politikası uzay/2'ye yükseltilince (yeni boyutlar kapalı) EkBozulum çıktısı birebir aynı.
  U) uzay/2 tanımı: tam üst küme (21 boyut aynı sıra/tanım + 6), yeni varsayılanlar kapalı, sürüm çıkarımı,
     doğrulama, tek-değişken fark(), politika dosyası (rakip_kos.aug_oku + ek_aug_bozulum.param_oku), uygula kaydı.
  Y) yeni işlemler: p=0 → uygulanmaz (zincire kurulmaz, çıktı kimlik); p=1 → görüntü değişir; alt_ornek ve sis
     bbox'u değiştirmez (ağırlık merkezi < 0.5 px; sis piksel-yerel: delta-piksel sınaması); dikey ölçek sentetik
     kutu testi (formül, görüntüdeki dikdörtgenin yeni yeri, kırpma, süzme + cls, xywh/normalize geri dönüşü,
     segment); örnekleme aralıkları; RNG yalıtımı; pickle; GERÇEK ultralytics YOLODataset zincirinde dikey ölçek.
  B) adalet: B1 rastgele_arama --uzay arama_uzayi/2 (27 boyut, kapsama, determinizm, dosya arayüzü);
     B2 tune_uzayi (Tuner.space kaynağıyla birebir) + GERÇEK Tuner._mutate uzay/2 üzerinde → tune_politika_dosyasi
     → rakip_kos.aug_oku + param_oku; B2 varsayılanı = B0.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import io
import json
import math
import os
import pickle
import random
import re
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import torch

BURASI = Path(__file__).resolve().parent
WS = BURASI.parents[1]
for k in (str(BURASI), str(WS / "scripts")):
    if k not in sys.path:
        sys.path.insert(0, k)
os.environ.setdefault("YOLO_AUTOINSTALL", "False")
os.environ.setdefault("YOLO_OFFLINE", "True")

import arama_uzayi as AU  # noqa: E402
import ek_aug_bozulum as EB  # noqa: E402
from test_ortak import agirlik_merkezi, mini_veri, sentetik_labels  # noqa: E402

V1, V2 = AU.SURUM_1, AU.SURUM_2
YENI_GRUPLAR = ("alt_ornek_buyut", "sis", "dikey_olcek")

# uzay/2 kodu yazılmadan ÖNCE (orijinal dosyalarla) _v1_parmak_izi.py çıktısı — 2026-10-08, iki koşum özdeş.
V1_PARMAK_IZI = {
    "ekbozulum:tek_dusuk_isik_gama": "cacc2220a652485ca253cdf8765c3a941125b5c627eee427c197fbc647d4401a",
    "ekbozulum:tek_motion_blur": "a40d3211b41c9ae9385f39ec870a18bb2f1bc5a86873f154ef997c5684278a21",
    "ekbozulum:tek_gauss_blur": "597db317faece9c03603a5b85210c5f0d0b0ce7ade97ccf73da1823c33deca74",
    "ekbozulum:tek_gurultu": "e86f287b79f86e0e30c035878396b137124a79ca109acbe5924ca46d493c3e8f",
    "ekbozulum:tek_jpeg": "97dab067d939737f61388137ec956bedb5ac116301ee8fe37db4adc97e0d1d8a",
    "ekbozulum:hepsi_p1": "f070df05db9b2d831378c9c2b84a9375b45dd084cc2898145467663de52cc57c",
    "ekbozulum:karisik_gecerli": "dc3dfbc4b2f37b208125696db4c58eed22e2acca4199ef0b47253c920005bb10",
    "ekbozulum:akis12": "b0374cd3f6be2b9c106697457c67977c67d705237e852fc463bf2e5ef51adc6d",
    "ekbozulum:repr": "5c878ea70bb8a131f2ccb1ae8ae06cd574e74312841216414dc616ce5362c87c",
    "b1:politikalar_seed0_n9": "607deec16fc14d0229210aa63cbdca9e5fbb85185be0b2d700cf8857784cd94f",
    "b1:politika_dosyalari": "484cac430a23c178bd0a839d8691dd78932d0a98ecc3d30de48f8ac81cea8d86",
    "b1:ozetler": "da05afdefc47012cc64c79f9f73cc40ab813fcb3204159bd89776a5cc45e70ad",
    "uzay:bol_varsayilan": "64b6e6ca4f86b98b47e5392b5319271be6f76f81d670ce9f3699c291255201f2",
    "uzay:tablo": "98c1b6b57d505cdfb9b120c34b736d36aee3d3eabb75f20bf20aa1ee8a0fa07b",
    "uzay:fark_ozet": "7b186e59645dc434f2630c762fec1313d3fbc6ef5ca2507d6bdaec5f5c473f2f",
    "uzay:surum": "arama_uzayi/1",
    "eb:zincir_sirasi": ["dusuk_isik_gama", "motion_blur", "gauss_blur", "gurultu", "jpeg"],
}


def kapali(surum=V2):
    e = AU.bol(AU.varsayilan_politika(surum))[1]
    return e


def tek_acik(grup, surum=V2, **ek):
    """p=1 (uzay DIŞI, yalnız test; EkBozulum doğrudan kurulur)."""
    e = kapali(surum)
    e[grup]["p"] = 1.0
    e[grup].update(ek)
    return e


def hepsi_acik(surum=V2):
    e = kapali(surum)
    for g in e:
        e[g]["p"] = 1.0
    return e


def uygula_eb(ek, labels, seed=0):
    torch.manual_seed(seed)
    d = EB.EkBozulum(ek)
    return d(labels), d


def _modul_yukle(ad, yol: Path):
    yukleyici = importlib.machinery.SourceFileLoader(ad, str(yol))
    spec = importlib.util.spec_from_loader(ad, yukleyici)
    m = importlib.util.module_from_spec(spec)
    sys.modules[ad] = m  # dataclass çözümlemesi modülü sys.modules'ta arar
    yukleyici.exec_module(m)
    return m


# ════════════════════════ V) uzay/1 bit-bit aynı ════════════════════════
class V_Uzay1BitBit(unittest.TestCase):
    def test_parmak_izi_degismedi(self):
        import _v1_parmak_izi

        simdi = _v1_parmak_izi.parmak_izi()
        self.assertEqual(set(simdi), set(V1_PARMAK_IZI))
        for k, v in V1_PARMAK_IZI.items():
            self.assertEqual(simdi[k], v, f"uzay/1 davranışı değişti: {k}")

    @unittest.skipUnless((BURASI / "ek_aug_bozulum.py.uzay2_oncesi.bak").exists() and
                         (BURASI / "arama_uzayi.py.uzay2_oncesi.bak").exists(), "yedek dosyalar yok")
    def test_eski_modullerle_birebir(self):
        eski_eb = _modul_yukle("ek_aug_bozulum_v1ref", BURASI / "ek_aug_bozulum.py.uzay2_oncesi.bak")
        eski_au = _modul_yukle("arama_uzayi_v1ref", BURASI / "arama_uzayi.py.uzay2_oncesi.bak")
        r_eski, r_yeni = random.Random(99), random.Random(99)
        for i in range(200):  # B1 dizisi
            a, b = eski_au.rastgele_politika(r_eski), AU.rastgele_politika(r_yeni)
            self.assertEqual(json.dumps(a), json.dumps(b), i)
            self.assertEqual(json.dumps(eski_au.politika_dosyasi(a), ensure_ascii=False),
                             json.dumps(AU.politika_dosyasi(b), ensure_ascii=False))
            self.assertEqual(eski_au.politika_ozeti(a), AU.politika_ozeti(b))
        r = random.Random(5)
        for i in range(25):  # rastgele uzay/1 politikalarının EkBozulum çıktısı (p'ler büyütülmüş + geçerli)
            pol = AU.rastgele_politika(r)
            ek = AU.bol(pol)[1]
            if i % 2:
                for g in ek:
                    ek[g]["p"] = min(1.0, ek[g]["p"] * 2)
            torch.manual_seed(i)
            de, dy = eski_eb.EkBozulum(ek), EB.EkBozulum(ek)
            for j in range(4):
                la, _ = sentetik_labels(j, 96, 128)
                lb, _ = sentetik_labels(j, 96, 128)
                torch.manual_seed(100 * i + j)
                de._rng = None
                oa = de(la)
                torch.manual_seed(100 * i + j)
                dy._rng = None
                ob = dy(lb)
                np.testing.assert_array_equal(oa["img"], ob["img"])
                np.testing.assert_array_equal(oa["instances"].bboxes, ob["instances"].bboxes)
            self.assertEqual(de.sayac, dy.sayac)
            self.assertEqual(repr(de), repr(dy))

    def test_yukseltilmis_v1_politika_ayni_cikti(self):
        pol1 = AU.tamamla({"motion_blur_p": 0.4, "jpeg_p": 0.3, "gurultu_p": 0.5, "dusuk_isik_gama_p": 0.2,
                           "gauss_blur_p": 0.35})
        pol2 = AU.yukselt(pol1)
        self.assertEqual(AU.surum_bul(pol2), V2)
        self.assertEqual(AU.fark(pol1, pol2), [])
        e1, e2 = AU.bol(pol1)[1], AU.bol(pol2)[1]
        self.assertEqual(set(e2) - set(e1), set(YENI_GRUPLAR))
        torch.manual_seed(4)
        d1, d2 = EB.EkBozulum(e1), EB.EkBozulum(e2)
        for j in range(10):
            a, _ = sentetik_labels(j, 96, 128)
            b, _ = sentetik_labels(j, 96, 128)
            np.testing.assert_array_equal(d1(a)["img"], d2(b)["img"])
        self.assertEqual({g: d2.sayac[g] for g in d1.sayac}, d1.sayac)
        self.assertTrue(all(d2.sayac[g] == 0 for g in YENI_GRUPLAR))

    def test_v1_uygula_kaydi_eskisi_gibi(self):
        with tempfile.TemporaryDirectory() as td:
            yol = Path(td) / "p.json"
            yol.write_text(json.dumps(AU.politika_dosyasi(AU.varsayilan_politika())), encoding="utf-8")
            kayit = self._uygula_kaydi(yol, td)
        self.assertEqual(set(kayit), {"tur", "modul", "kaynak", "ek_aug", "etkin", "konum", "zincir_sirasi"})
        self.assertEqual(kayit["zincir_sirasi"], list(EB.ZINCIR_SIRASI))

    @staticmethod
    def _uygula_kaydi(yol, td):
        import ek_aug_yardim

        eski = {k: os.environ.get(k) for k in ("EK_AUG_JSON", "RUN_DIR")}
        os.environ["EK_AUG_JSON"] = str(yol)
        os.environ["RUN_DIR"] = td
        n0 = len(ek_aug_yardim._KAYIT)
        try:
            with redirect_stdout(io.StringIO()):
                EB.uygula(None)
        finally:
            for k, v in eski.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        assert len(ek_aug_yardim._KAYIT) == n0, "p=0 iken dönüşüm kaydedilmemeliydi"
        return json.loads((Path(td) / "ek_aug.json").read_text(encoding="utf-8"))[-1]


# ════════════════════════ U) uzay/2 tanımı ════════════════════════
class U_Uzay2Tanimi(unittest.TestCase):
    def test_tam_ust_kume(self):
        self.assertEqual(AU.UZAY_2[:len(AU.UZAY)], AU.UZAY)
        self.assertEqual(len(AU.UZAY), 21)
        self.assertEqual(len(AU.UZAY_2), 27)
        self.assertEqual([b.ad for b in AU.UZAY_2_EK],
                         ["alt_ornek_buyut_p", "alt_ornek_oran", "sis_p", "sis_yogunluk_max", "dikey_olcek_p",
                          "dikey_olcek_oran_max"])
        for b in AU.UZAY_2_EK:
            self.assertEqual(b.hedef, "ek_aug")
            self.assertTrue(b.kaynak and b.aciklama, b.ad)  # gerekçe dosyada
            self.assertTrue(b.alt <= b.varsayilan <= b.ust, b.ad)
            if b.alan == "p":
                self.assertEqual((b.alt, b.ust, b.varsayilan), (0.0, 0.5, 0.0), b.ad)
        self.assertEqual(AU.BOYUTLAR, {b.ad: b for b in AU.UZAY})  # modül düzeyi adlar uzay/1 kaldı
        self.assertEqual(AU.SURUM, V1)
        self.assertEqual(tuple(EB.ZINCIR_SIRASI_2), tuple(AU.ZINCIR_SIRASI_2))
        self.assertEqual(set(AU.tanim(V2).ek_gruplar), set(EB.ZINCIR_SIRASI_2))

    def test_varsayilan_b0_ile_ayni(self):
        a1, e1 = AU.bol(AU.varsayilan_politika(V1))
        a2, e2 = AU.bol(AU.varsayilan_politika(V2))
        self.assertEqual(a1, a2)
        self.assertFalse(AU.ek_aug_etkin(e2))
        for g in YENI_GRUPLAR:
            self.assertEqual(e2[g]["p"], 0.0)
        lab, bb = sentetik_labels(0)
        orj = lab["img"].copy()
        out, d = uygula_eb(e2, lab)
        np.testing.assert_array_equal(out["img"], orj)
        np.testing.assert_array_equal(out["instances"].bboxes, bb)
        self.assertEqual(d._ops, [])

    def test_surum_cikarimi_ve_dogrulama(self):
        k = AU.tamamla({"sis_p": 0.3})
        self.assertEqual(AU.surum_bul(k), V2)
        self.assertEqual(len(k), 27)
        self.assertEqual(AU.surum_bul(AU.tamamla({"motion_blur_p": 0.3})), V1)
        self.assertEqual(AU.surum_bul(AU.tamamla({"motion_blur_p": 0.3, "_surum": V2})), V2)
        with self.assertRaises(ValueError):
            AU.tamamla({"sis_p": 0.3}, surum=V1)
        with self.assertRaises(ValueError):
            AU.tamamla({"sis_p": 0.3, "_surum": V1})
        v = AU.varsayilan_politika(V2)
        for bozuk in ({**v, "sis_p": 0.6}, {**v, "alt_ornek_oran": 0.2}, {**v, "alt_ornek_oran": 0.8},
                      {**v, "sis_yogunluk_max": 0.8}, {**v, "dikey_olcek_oran_max": 1.0},
                      {**v, "dikey_olcek_oran_max": 1.6}, {**v, "dikey_olcek_p": -0.1},
                      {k_: x for k_, x in v.items() if k_ != "dikey_olcek_p"}, {**v, "sis_p": True}):
            with self.assertRaises(ValueError):
                AU.dogrula(bozuk)
        with self.assertRaises(ValueError):
            AU.dogrula(v, surum=V1)  # uzay/2 boyutları uzay/1'de bilinmez
        with self.assertRaises(ValueError):
            AU.ek_aug_dogrula({"sis": {"p": 0.2}})  # `_surum`suz uzay/2 grubu reddedilir (sessiz tahmin yok)
        e = AU.ek_aug_dogrula({"_surum": V2, "sis": {"p": 0.2}})
        self.assertEqual(e["sis"], {"p": 0.2, "yogunluk_max": 0.5})
        self.assertEqual(set(e), set(EB.ZINCIR_SIRASI_2))
        with self.assertRaises(ValueError):
            AU.ek_aug_dogrula({"_surum": V1, "sis": {"p": 0.2}}, surum=V2)
        with self.assertRaises(ValueError):
            AU.ek_aug_dogrula({"_surum": V2, "sis": {"p": 0.2, "renk": 1}})
        with self.assertRaises(ValueError):
            AU.yukselt(AU.varsayilan_politika(V2), V1)

    def test_fark_tek_degisken_v2(self):
        v1, v2 = AU.varsayilan_politika(V1), AU.varsayilan_politika(V2)
        for g, alan in (("alt_ornek_buyut", "alt_ornek_oran"), ("sis", "sis_yogunluk_max"),
                        ("dikey_olcek", "dikey_olcek_oran_max")):
            kart = AU.tamamla({f"{g}_p": 0.25})
            self.assertEqual(AU.fark(v2, kart, etkin=True), [f"{g}_p"])
            self.assertEqual(AU.fark(v1, kart, etkin=True), [f"{g}_p"])  # sürümler arası (v1 yükseltilir)
            ikincil = AU.tamamla({alan: AU.BOYUTLAR.get(alan, AU.tanim(V2).boyutlar[alan]).alt})
            self.assertEqual(AU.fark(v2, ikincil), [alan])
            self.assertEqual(AU.fark(v2, ikincil, etkin=True), [])
        k = AU.tamamla({"dikey_olcek_p": 0.3})
        self.assertEqual(AU.bol(k)[0]["scale"], 0.5)  # ultralytics izotropik `scale` dokunulmadı
        self.assertEqual(AU.politika_ozeti(k), "dikey_olcek_p=0.3")
        self.assertTrue(AU.politika_ozeti(AU.varsayilan_politika(V2)).startswith("varsayilan"))

    def test_politika_dosyasi_ve_okuma(self):
        import argparse

        import rakip_kos

        pol = AU.tamamla({"sis_p": 0.4, "alt_ornek_buyut_p": 0.2, "dikey_olcek_p": 0.3, "degrees": 2.0})
        d = AU.politika_dosyasi(pol)
        self.assertEqual(d["_surum"], V2)
        self.assertEqual(d["_ek_aug"]["_surum"], V2)
        self.assertEqual(AU.dogrula(d["_politika"]), pol)
        beklenen = AU.bol(pol)[1]
        with tempfile.TemporaryDirectory() as td:
            yol = Path(td) / "politika.json"
            yol.write_text(json.dumps(d), encoding="utf-8")
            aug = rakip_kos.aug_oku(argparse.Namespace(aug_json=str(yol)))
            self.assertEqual(aug, AU.bol(pol)[0])
            eski = os.environ.pop("EK_AUG_JSON", None)
            try:
                ek, kaynak = EB.param_oku(argv=["rakip_kos.py", "--aug-json", str(yol)])
                self.assertEqual(ek, beklenen)
                self.assertIn("--aug-json", kaynak)
                os.environ["EK_AUG_JSON"] = json.dumps(d["_ek_aug"])  # yalnız _ek_aug (dizge) → sürüm içinde
                self.assertEqual(EB.param_oku(argv=[])[0], beklenen)
                os.environ["EK_AUG_JSON"] = json.dumps({k: v for k, v in d["_ek_aug"].items() if k != "_surum"})
                with self.assertRaises(ValueError):  # sürümsüz uzay/2 sözlüğü sessizce kabul edilmez
                    EB.param_oku(argv=[])
                bozuk = dict(d)
                bozuk["_surum"] = V1
                os.environ["EK_AUG_JSON"] = json.dumps(bozuk)
                with self.assertRaises(SystemExit):  # üst `_surum` ile `_ek_aug._surum` çelişkisi
                    EB.param_oku(argv=[])
            finally:
                os.environ.pop("EK_AUG_JSON", None)
                if eski is not None:
                    os.environ["EK_AUG_JSON"] = eski
            # uzay/1 dosyası hâlâ 5 gruplu okunur
            yol1 = Path(td) / "p1.json"
            yol1.write_text(json.dumps(AU.politika_dosyasi(AU.tamamla({"jpeg_p": 0.2}))), encoding="utf-8")
            self.assertEqual(set(EB.param_oku(argv=["x", "--aug-json", str(yol1)])[0]), set(EB.ZINCIR_SIRASI))

    def test_v2_uygula_kaydi(self):
        with tempfile.TemporaryDirectory() as td:
            yol = Path(td) / "p.json"
            yol.write_text(json.dumps(AU.politika_dosyasi(AU.varsayilan_politika(V2))), encoding="utf-8")
            kayit = V_Uzay1BitBit._uygula_kaydi(yol, td)
        self.assertEqual(kayit["uzay_surum"], V2)
        self.assertEqual(kayit["zincir_sirasi"], list(EB.ZINCIR_SIRASI_2))
        self.assertEqual(kayit["etkin"], [])

    def test_ekbozulum_eksik_grup_reddedilir(self):
        e = kapali(V2)
        e.pop("sis")
        with self.assertRaises(ValueError):
            EB.EkBozulum(e)


# ════════════════════════ Y) yeni işlemler ════════════════════════
def dikdortgen_goruntu(h=640, w=640, kutular=((200, 280, 440, 360),), arka=40, on=220):
    from ultralytics.utils.instance import Instances

    img = np.full((h, w, 3), arka, np.uint8)
    for x1, y1, x2, y2 in kutular:
        img[y1:y2, x1:x2] = on
    bb = np.array(kutular, dtype=np.float32)
    inst = Instances(bb.copy(), segments=np.zeros((0, 1000, 2), dtype=np.float32), bbox_format="xyxy",
                     normalized=False)
    cls = np.arange(len(kutular), dtype=np.float32).reshape(-1, 1)
    return {"img": img, "cls": cls, "instances": inst}, bb


def beklenen_dikey(bb, s, h, w):
    """y' = s·y + (1−s)·H/2, kırp, ultralytics box_candidates (alan oranı > 0.1, kenar > 2 px)."""
    ham = bb.astype(np.float64).copy()
    ham[:, [1, 3]] = ham[:, [1, 3]] * s + (1 - s) * h / 2
    kirp = ham.copy()
    kirp[:, [0, 2]] = kirp[:, [0, 2]].clip(0, w)
    kirp[:, [1, 3]] = kirp[:, [1, 3]].clip(0, h)
    w1, h1 = ham[:, 2] - ham[:, 0], ham[:, 3] - ham[:, 1]
    w2, h2 = kirp[:, 2] - kirp[:, 0], kirp[:, 3] - kirp[:, 1]
    tut = (w2 > 2) & (h2 > 2) & (w2 * h2 / (w1 * h1) > 0.1)
    return kirp[tut], tut


class Y_YeniIslemler(unittest.TestCase):
    def test_p_sifir_uygulanmaz(self):
        asiri = {"alt_ornek_buyut": {"oran": 0.25}, "sis": {"yogunluk_max": 0.75}, "dikey_olcek": {"oran_max": 1.5}}
        for g in YENI_GRUPLAR:
            with self.subTest(islem=g):
                e = kapali(V2)
                e[g].update(asiri[g])  # p=0, yoğunluk en uçta
                self.assertEqual(e[g]["p"], 0.0)
                for s in range(3):
                    lab, bb = sentetik_labels(s, 200, 240)
                    orj = lab["img"].copy()
                    out, d = uygula_eb(e, lab, seed=s)
                    np.testing.assert_array_equal(out["img"], orj)
                    np.testing.assert_array_equal(out["instances"].bboxes, bb)
                    self.assertEqual(d._ops, [])
                    self.assertEqual(sum(d.sayac.values()), 0)
        # olasılık: p=0.3 → oran ≈ 0.3; p=0 → asla
        for g in YENI_GRUPLAR:
            e = kapali(V2)
            e[g]["p"] = 0.3
            torch.manual_seed(2)
            d = EB.EkBozulum(AU.ek_aug_dogrula({"_surum": V2, **e}))
            for _ in range(600):
                d({"img": np.full((24, 24, 3), 90, np.uint8)})
            self.assertAlmostEqual(d.sayac[g] / 600, 0.3, delta=0.06, msg=g)

    def test_p_bir_goruntuyu_degistirir(self):
        for g in YENI_GRUPLAR:
            with self.subTest(islem=g):
                lab, bb = sentetik_labels(0)
                orj = lab["img"].copy()
                out, d = uygula_eb(tek_acik(g), lab, seed=1)
                self.assertEqual(out["img"].shape, orj.shape)
                self.assertEqual(out["img"].dtype, np.uint8)
                self.assertGreater(np.abs(out["img"].astype(int) - orj.astype(int)).mean(), 0.5, g)
                self.assertEqual(d.sayac[g], 1)
                self.assertEqual(sum(d.sayac.values()), 1)
                if g != "dikey_olcek":  # fotometrik: bbox/cls birebir
                    np.testing.assert_array_equal(out["instances"].bboxes, bb)
                    np.testing.assert_array_equal(out["cls"], np.array([[0.0]], dtype=np.float32))

    def test_alt_ornek_icerigi_otelemez_ve_cozunurlugu_dusurur(self):
        """Doğrusal birinci moment (arka plan 0, kırpmasız ağırlık merkezi): alt-örnekle-büyüt içeriği ötelemez.
        NOT: test_ortak'taki eşikli/medyan-çıkarmalı ölçü burada uygun değil — kesirli ölçekte örnekleme fazı
        (aliasing) eşikli ölçüyü 0.7 px'e kadar oynatır, ama doğrusal moment kayması ≤0.03 px'tir (ölçüldü)."""
        yy, xx = np.mgrid[0:640, 0:640] + 0.5
        g = np.random.default_rng(0)
        for oran in (0.25, 0.5, 0.75):
            for s in range(6):
                with self.subTest(oran=oran, seed=s):
                    x0, y0 = int(g.integers(20, 481)), int(g.integers(20, 576))  # kenara yakın konumlar dahil
                    img = np.zeros((640, 640, 3), np.uint8)
                    img[y0:y0 + 45, x0:x0 + 140] = (150, 60, 20)
                    for i in range(7):
                        img[y0 + 8:y0 + 37, x0 + 8 + 19 * i:x0 + 17 + 19 * i] = 235
                    orj = img.copy()
                    out, d = uygula_eb(tek_acik("alt_ornek_buyut", oran=oran), {"img": img}, seed=s)
                    self.assertEqual(d.sayac["alt_ornek_buyut"], 1)
                    a0, a1 = orj.astype(np.float64).mean(-1), out["img"].astype(np.float64).mean(-1)
                    c0 = ((a0 * xx).sum() / a0.sum(), (a0 * yy).sum() / a0.sum())
                    c1 = ((a1 * xx).sum() / a1.sum(), (a1 * yy).sum() / a1.sum())
                    self.assertLess(math.hypot(c1[0] - c0[0], c1[1] - c0[1]), 0.1, f"{c0} -> {c1}")
                    hf = lambda im: np.square(np.diff(im.astype(np.float32), axis=1)).mean()  # noqa: E731 (gradyan enerjisi)
                    self.assertLess(hf(out["img"]), hf(orj))  # yüksek frekans enerjisi düşer
        t = EB.EkBozulum(tek_acik("alt_ornek_buyut", oran=0.25))
        t._kur()
        self.assertEqual(t._ops[0][2].scale_range, (0.25, 0.625))

    def test_sis_piksel_yerel_ve_fiziksel(self):
        sis = EB.SisKoschmieder(0.75)
        siyah = np.zeros((120, 160, 3), np.uint8)
        delta = siyah.copy()
        delta[60, 80] = 255
        sis.set_random_state(np.random.default_rng(11))
        a = sis(image=siyah)["image"].astype(int)
        sis.set_random_state(np.random.default_rng(11))
        b = sis(image=delta)["image"].astype(int)
        fark_ = np.argwhere(np.abs(b - a).sum(-1) > 0)
        self.assertEqual(fark_.tolist(), [[60, 80]], "sis komşu pikselleri karıştırdı (geometri bozulur)")
        # I = J·t + A·(1−t): kontrast düşer, ortalama hava ışığına yaklaşır, y aralıkta
        lab, bb = sentetik_labels(3)
        ys = []
        for s in range(40):
            sis.set_random_state(np.random.default_rng(s))
            out = sis(image=lab["img"])["image"]
            y, A = sis.son
            ys.append(y)
            self.assertTrue(0.375 <= y <= 0.75 and 200 <= A <= 240)
            self.assertLess(out.astype(float).std(), lab["img"].astype(float).std())
            self.assertGreater(out.mean(), lab["img"].mean())
        self.assertLess(min(ys), 0.375 + 0.05)
        self.assertGreater(max(ys), 0.75 - 0.05)
        out, d = uygula_eb(tek_acik("sis", yogunluk_max=0.75), sentetik_labels(3)[0], seed=0)
        np.testing.assert_array_equal(out["instances"].bboxes, bb)
        with self.assertRaises(RuntimeError):  # üreticisiz çağrı (global RNG'ye sessiz düşüş yok)
            EB.SisKoschmieder(0.5)(image=siyah)

    def test_dikey_olcek_sentetik_kutu(self):
        H = W = 640
        kutular = ((200, 280, 440, 360),   # A: merkezde, her s'de içeride
                   (60, 60, 180, 160),      # B: üstte; s>1'de kısmen dışarı taşar → kırpılır, tutulur
                   (300, 575, 420, 640))    # C: altta; s>1'de 1.25 px'e kadar içeride kalır → süzülür (cls de)
        for s in (0.7, 0.8, 1.25, 1.4):
            with self.subTest(s=s):
                lab, bb = dikdortgen_goruntu(H, W, kutular)
                out = EB.DikeyOlcek(1.5).olcekle(lab, s)
                bek, tut = beklenen_dikey(bb, s, H, W)
                np.testing.assert_allclose(out["instances"].bboxes, bek, atol=1e-3)
                np.testing.assert_array_equal(out["cls"].ravel(), np.arange(len(kutular))[tut].astype(np.float32))
                self.assertEqual(out["instances"]._bboxes.format, "xyxy")
                self.assertFalse(out["instances"].normalized)
                np.testing.assert_array_equal(out["instances"].bboxes[:, [0, 2]], bb[tut][:, [0, 2]])  # x aynı
                # görüntüdeki dikdörtgen A gerçekten yeni kutuya taşındı: x=220 sütununda yarı-yoğunluk (130)
                # geçişleri (piksel merkezi → kenar koordinatı +0.5) beklenen kutu kenarlarına ±0.75 px
                kol = out["img"][:, 220, 0].astype(float)
                ic = np.where(kol > 130)[0]
                j, k_ = ic.min(), ic.max()
                ust_kenar = (j - 1) + (130 - kol[j - 1]) / (kol[j] - kol[j - 1]) + 0.5
                alt_kenar = k_ + (kol[k_] - 130) / (kol[k_] - kol[k_ + 1]) + 0.5
                self.assertAlmostEqual(ust_kenar, bek[0, 1], delta=0.75)
                self.assertAlmostEqual(alt_kenar, bek[0, 3], delta=0.75)
                if s < 1:  # boş kalan bant 114 gri
                    bant = int((1 - s) * H / 2) - 2
                    self.assertTrue((out["img"][:bant] == 114).all() and (out["img"][H - bant:] == 114).all())
                if s == 1.4:
                    self.assertEqual(tut.tolist(), [True, True, False])
                    self.assertEqual(out["instances"].bboxes[1, 1], 0.0)  # B kırpıldı
                self.assertTrue((out["instances"].bboxes >= 0).all() and (out["instances"].bboxes <= H).all())

    def test_dikey_olcek_bicim_ve_segment_geri_doner(self):
        from ultralytics.utils.instance import Instances

        H, W, s = 480, 640, 1.3
        bb = np.array([[100, 150, 300, 230]], dtype=np.float32)
        xywh = np.array([[(bb[0, 0] + bb[0, 2]) / 2 / W, (bb[0, 1] + bb[0, 3]) / 2 / H,
                          (bb[0, 2] - bb[0, 0]) / W, (bb[0, 3] - bb[0, 1]) / H]], dtype=np.float32)
        seg = np.array([[[100, 150], [300, 150], [300, 230], [100, 230]]], dtype=np.float32) / [W, H]
        inst = Instances(xywh.copy(), segments=seg.astype(np.float32).copy(), bbox_format="xywh", normalized=True)
        lab = {"img": np.full((H, W, 3), 50, np.uint8), "cls": np.zeros((1, 1), np.float32), "instances": inst}
        out = EB.DikeyOlcek(1.5).olcekle(lab, s)
        oi = out["instances"]
        self.assertEqual(oi._bboxes.format, "xywh")
        self.assertTrue(oi.normalized)
        bek, _ = beklenen_dikey(bb, s, H, W)
        bek_xywh = np.array([[(bek[0, 0] + bek[0, 2]) / 2 / W, (bek[0, 1] + bek[0, 3]) / 2 / H,
                              (bek[0, 2] - bek[0, 0]) / W, (bek[0, 3] - bek[0, 1]) / H]])
        np.testing.assert_allclose(oi.bboxes, bek_xywh, atol=1e-5)
        bek_seg_y = (seg[0, :, 1] * H * s + (1 - s) * H / 2) / H
        np.testing.assert_allclose(oi.segments[0, :, 1], bek_seg_y, atol=1e-5)
        np.testing.assert_allclose(oi.segments[0, :, 0], seg[0, :, 0], atol=1e-6)

    def test_dikey_olcek_ornekleme_araligi(self):
        t = EB.DikeyOlcek(1.25)
        g = np.random.default_rng(0)
        ss = np.array([t.olcek_ornekle(g) for _ in range(4000)])
        lr = math.log(1.25)
        la = np.abs(np.log(ss))
        self.assertTrue((la >= lr / 2 - 1e-12).all() and (la <= lr + 1e-12).all())
        self.assertAlmostEqual((ss > 1).mean(), 0.5, delta=0.03)  # basma/uzatma simetrik
        self.assertLess(la.min(), lr / 2 + 0.005)
        self.assertGreater(la.max(), lr - 0.005)

    def test_v2_hepsi_acik_rng_pickle_determinizm(self):
        a = uygula_eb(hepsi_acik(), sentetik_labels(1)[0], seed=9)
        b = uygula_eb(hepsi_acik(), sentetik_labels(1)[0], seed=9)
        c = uygula_eb(hepsi_acik(), sentetik_labels(1)[0], seed=10)
        np.testing.assert_array_equal(a[0]["img"], b[0]["img"])
        np.testing.assert_array_equal(a[0]["instances"].bboxes, b[0]["instances"].bboxes)
        self.assertFalse(np.array_equal(a[0]["img"], c[0]["img"]))
        self.assertEqual(a[1].sayac, {g: 1 for g in EB.ZINCIR_SIRASI_2})
        self.assertEqual([g for g, _, _ in a[1]._ops], list(EB.ZINCIR_SIRASI_2))
        random.seed(5)
        np.random.seed(5)
        torch.manual_seed(5)
        r0, n0, t0 = random.getstate(), np.random.get_state()[1].copy(), torch.get_rng_state().clone()
        d = EB.EkBozulum(hepsi_acik())
        for i in range(4):
            d(sentetik_labels(i, 128, 128)[0])
        self.assertEqual(random.getstate(), r0)
        np.testing.assert_array_equal(np.random.get_state()[1], n0)
        self.assertTrue(torch.equal(torch.get_rng_state(), t0))
        d2 = pickle.loads(pickle.dumps(d))
        self.assertIsNone(d2._ops)
        torch.manual_seed(3)
        x = d2(sentetik_labels(2)[0])["img"]
        torch.manual_seed(3)
        y = EB.EkBozulum(hepsi_acik())(sentetik_labels(2)[0])["img"]
        np.testing.assert_array_equal(x, y)

    def test_gercek_ultralytics_zinciri_dikey_olcek(self):
        """GERÇEK YOLODataset (train, mosaic=0): Format'tan önce takılan EkBozulum(dikey_olcek p=1) çıktı bbox'ları,
        ek-aug'suz aynı örneğin bbox'larına formül uygulanmış hâliyle aynı; görüntü boyutu aynı."""
        from ultralytics.cfg import get_cfg
        from ultralytics.data import build_yolo_dataset

        with tempfile.TemporaryDirectory() as td, redirect_stdout(io.StringIO()):
            img_dir = mini_veri(Path(td) / "veri")
            data = {"names": {0: "plaka"}, "nc": 1, "channels": 3}
            cfg = get_cfg(overrides={"imgsz": 640, "mosaic": 0.0, "workers": 0})
            ds0 = build_yolo_dataset(cfg, img_dir, 2, data, mode="train")
            ds1 = build_yolo_dataset(cfg, img_dir, 2, data, mode="train")
            eb = EB.EkBozulum(tek_acik("dikey_olcek", oran_max=1.5))
            ds1.transforms.transforms.insert(len(ds1.transforms.transforms) - 1, eb)
            hepsi = EB.EkBozulum(hepsi_acik())
            ds2 = build_yolo_dataset(cfg, img_dir, 2, data, mode="train")
            ds2.transforms.transforms.insert(len(ds2.transforms.transforms) - 1, hepsi)

            def ornek(ds, i, s):
                random.seed(s)
                np.random.seed(s)
                torch.manual_seed(s)
                return ds[i]

            for i in range(len(ds0)):
                for s in (0, 1):
                    a, b = ornek(ds0, i, s), ornek(ds1, i, s)
                    H, W = a["img"].shape[1:]
                    self.assertEqual(tuple(b["img"].shape), tuple(a["img"].shape))
                    sy = eb._ops[0][2].son_olcek
                    xywh = a["bboxes"].numpy().astype(np.float64)
                    xyxy = np.stack([(xywh[:, 0] - xywh[:, 2] / 2) * W, (xywh[:, 1] - xywh[:, 3] / 2) * H,
                                     (xywh[:, 0] + xywh[:, 2] / 2) * W, (xywh[:, 1] + xywh[:, 3] / 2) * H], 1)
                    bek, tut = beklenen_dikey(xyxy, sy, H, W)
                    bek_xywh = np.stack([(bek[:, 0] + bek[:, 2]) / 2 / W, (bek[:, 1] + bek[:, 3]) / 2 / H,
                                         (bek[:, 2] - bek[:, 0]) / W, (bek[:, 3] - bek[:, 1]) / H], 1)
                    np.testing.assert_allclose(b["bboxes"].numpy(), bek_xywh, atol=2e-5)
                    self.assertEqual(len(b["cls"]), int(tut.sum()))
                    self.assertFalse(torch.equal(a["img"], b["img"]))
                    c = ornek(ds2, i, s)  # bütün uzay/2 işlemleri birlikte
                    self.assertTrue(((c["bboxes"] >= 0) & (c["bboxes"] <= 1)).all())
                    self.assertEqual(len(c["cls"]), len(c["bboxes"]))
            self.assertEqual(hepsi.sayac, {g: 2 * len(ds0) for g in EB.ZINCIR_SIRASI_2})


# ════════════════════════ B) adalet: B1 ve B2 uzay/2'yi okur ════════════════════════
class B_Adalet(unittest.TestCase):
    def test_b1_rastgele_politika_uzay2(self):
        r = random.Random(0)
        ps = [AU.rastgele_politika(r, V2) for _ in range(400)]
        for p in ps:
            self.assertEqual(len(p), 27)
            self.assertEqual(AU.dogrula(p), p)
        for b in AU.UZAY_2_EK:
            vs = [p[b.ad] for p in ps]
            gen = b.ust - b.alt
            self.assertLess(min(vs), b.alt + 0.1 * gen, b.ad)
            self.assertGreater(max(vs), b.ust - 0.1 * gen, b.ad)
        self.assertEqual(AU.rastgele_politika(7, V2), AU.rastgele_politika(7, V2))
        self.assertEqual(AU.rastgele_politika(7), AU.rastgele_politika(7, V1))  # varsayılan hâlâ uzay/1

    def test_b1_surucu_uzay2(self):
        import argparse

        import rakip_kos
        import rastgele_arama as RA

        with tempfile.TemporaryDirectory() as td:
            c1, c2, c0 = Path(td) / "a", Path(td) / "b", Path(td) / "v1"
            with redirect_stdout(io.StringIO()):
                m = RA.main(["--n", "4", "--seed", "3", "--cikti", str(c1), "--uzay", V2])
                RA.main(["--n", "4", "--seed", "3", "--cikti", str(c2), "--uzay", V2])
                m0 = RA.main(["--n", "2", "--seed", "3", "--cikti", str(c0)])
            self.assertEqual(m["uzay_surum"], V2)
            self.assertEqual(m0["uzay_surum"], V1)
            self.assertIn(f"uzay {V2}", (c1 / "komutlar.txt").read_text(encoding="utf-8"))
            argvler = json.loads((c1 / "komutlar.json").read_text(encoding="utf-8"))
            for k, av in enumerate(argvler):
                f = c1 / f"politika_{k:02d}.json"
                self.assertEqual(f.read_text(encoding="utf-8"), (c2 / f.name).read_text(encoding="utf-8"))
                d = json.loads(f.read_text(encoding="utf-8"))
                self.assertEqual(d["_surum"], V2)
                self.assertEqual(len(d["_politika"]), 27)
                self.assertEqual(d["_politika"], RA.politikalar_uret(4, 3, V2)[k])
                kom = av[av.index("--") + 1:]
                self.assertEqual(rakip_kos.aug_oku(argparse.Namespace(aug_json=str(f))), AU.bol(d["_politika"])[0])
                ek, _ = EB.param_oku(argv=["rakip_kos.py"] + kom[2:])
                self.assertEqual(ek, AU.bol(d["_politika"])[1])
                self.assertEqual(set(ek), set(EB.ZINCIR_SIRASI_2))
                self.assertEqual("--ek-aug" in kom, AU.ek_aug_etkin(ek))
            d0 = json.loads((c0 / "politika_00.json").read_text(encoding="utf-8"))
            self.assertEqual(d0["_surum"], V1)
            self.assertEqual(len(d0["_politika"]), 21)
            self.assertNotIn("_surum", d0["_ek_aug"])

    def test_b2_tune_uzayi_kaynakla_birebir(self):
        import inspect

        import yaml
        from ultralytics.engine.tuner import Tuner

        src = inspect.getsource(Tuner.__init__)
        snap = yaml.safe_load((WS / "rakip" / "default.yaml.snapshot").read_text(encoding="utf-8"))
        for surum in (V1, V2):
            yalniz = AU.tune_uzayi(surum, ek_aug_dahil=False)
            self.assertEqual(tuple(yalniz), AU.B2_TUNE_YEREL_SIRASI)
            for ad, (alt, ust) in yalniz.items():
                mm = re.search(rf'"{ad}":\s*\(([^)]*)\)', src)
                self.assertIsNotNone(mm, ad)
                self.assertEqual((alt, ust), tuple(float(x) for x in mm.group(1).split(",")[:2]), ad)
            tam = AU.tune_uzayi(surum)
            ek = [b for b in AU.tanim(surum).uzay if b.hedef == "ek_aug"]
            self.assertEqual(len(tam), 16 + len(ek))
            for b in ek:
                self.assertEqual(tam[b.ad], (float(b.alt), float(b.ust)))
            vs = AU.tune_varsayilan(surum)
            for k, (_a, _u, v) in AU.B2_YALNIZ_YEREL.items():
                self.assertEqual(vs[k], snap[k], k)
        self.assertEqual(len(AU.tune_uzayi(V2)), 32)
        for b in AU.UZAY_2_EK:
            self.assertIn(b.ad, AU.tune_uzayi(V2))

    def _sahte_tuner(self, td, uzay, vars_):
        from ultralytics.engine.tuner import Tuner

        t = object.__new__(Tuner)  # __init__ model/dizin kurar; _mutate yalnız bu alanları kullanır
        t.space = uzay
        t.mongodb = None
        t.tune_file = Path(td) / "tune_results.ndjson"
        t.args = types.SimpleNamespace(**vars_)
        t.prefix = "Tuner: "
        satir = {"iteration": 1, "fitness": 0.96313, "hyperparameters": vars_,
                 "datasets": {"proxy": {"S_bh": 0.96313}}}
        t.tune_file.write_text(json.dumps(satir) + "\n", encoding="utf-8")
        return t

    def test_b2_gercek_tuner_mutate_uzay2(self):
        import argparse

        import rakip_kos
        from ultralytics.engine import tuner as TM

        uzay, vars_ = AU.tune_uzayi(V2), AU.tune_varsayilan(V2)
        orj = TM.np.random.default_rng
        TM.np.random.default_rng = lambda *a, **k: orj(*(a or (0,)), **k)  # K4-protokol §7.2: tohum 0'lı sarma
        try:
            with tempfile.TemporaryDirectory() as td:
                t = self._sahte_tuner(td, uzay, vars_)
                hyps = []
                for i in range(12):
                    h = TM.Tuner._mutate(t)
                    hyps.append(h)
                    with open(t.tune_file, "a", encoding="utf-8") as f:  # geçmişe ekle (uygunluk sahte)
                        f.write(json.dumps({"iteration": i + 2, "fitness": 0.96 + 0.001 * i, "hyperparameters": h,
                                            "datasets": {"proxy": {"S_bh": 0.96}}}) + "\n")
                with tempfile.TemporaryDirectory() as td2:
                    tt = self._sahte_tuner(td2, uzay, vars_)
                    self.assertEqual(TM.Tuner._mutate(tt), hyps[0])  # tohumlu → deterministik
                for h in hyps:
                    self.assertEqual(list(h), list(uzay))
                    for k, (alt, ust) in uzay.items():
                        self.assertTrue(alt <= h[k] <= ust, (k, h[k]))
                yeni_p = [h[f"{g}_p"] for h in hyps for g in YENI_GRUPLAR]
                self.assertGreater(max(yeni_p), 0.0, "Tuner uzay/2'nin yeni p boyutlarını hiç oynatmadı")
                for i, h in enumerate(hyps):
                    d = AU.tune_politika_dosyasi(h, V2, aciklama=f"B2 mut {i}")
                    yol = Path(td) / f"b2_{i}.json"
                    yol.write_text(json.dumps(d), encoding="utf-8")
                    aug = rakip_kos.aug_oku(argparse.Namespace(aug_json=str(yol)))
                    self.assertEqual(set(aug), set(AU.B2_TUNE_YEREL_SIRASI))
                    self.assertTrue(set(aug) <= rakip_kos.AUG_ANAHTARLARI)
                    self.assertIsInstance(aug["close_mosaic"], int)
                    ek, _ = EB.param_oku(argv=["rakip_kos.py", "--aug-json", str(yol)])
                    self.assertEqual(set(ek), set(EB.ZINCIR_SIRASI_2))
                    p = AU.dogrula(d["_politika"])
                    self.assertEqual(AU.surum_bul(p), V2)
                    self.assertIn(p["motion_blur_k_max"], AU.BOYUTLAR["motion_blur_k_max"].degerler())
                    self.assertIn(p["jpeg_kalite_alt"], AU.BOYUTLAR["jpeg_kalite_alt"].degerler())
                    for g in YENI_GRUPLAR:
                        self.assertEqual(ek[g]["p"], h[f"{g}_p"])
        finally:
            TM.np.random.default_rng = orj

    def test_b2_ek_aug_dahil_degil_ve_varsayilan_b0(self):
        d = AU.tune_politika_dosyasi(AU.tune_varsayilan(V2), V2)
        aug = {k: v for k, v in d.items() if not k.startswith("_")}
        b0 = AU.bol(AU.varsayilan_politika(V2))[0]
        self.assertEqual({k: aug[k] for k in b0}, b0)
        self.assertEqual({k: aug[k] for k in AU.B2_YALNIZ_YEREL}, {k: v[2] for k, v in AU.B2_YALNIZ_YEREL.items()})
        self.assertFalse(AU.ek_aug_etkin(d["_ek_aug"]))
        h = {k: v for k, v in AU.tune_varsayilan(V2, ek_aug_dahil=False).items()}
        h["hsv_v"] = 0.65
        d2 = AU.tune_politika_dosyasi(h, V2)
        self.assertFalse(AU.ek_aug_etkin(d2["_ek_aug"]))
        self.assertEqual(AU.fark(AU.varsayilan_politika(V2), d2["_politika"]), ["hsv_v"])
        with self.assertRaises(ValueError):
            AU.tune_politika_dosyasi({"lr0": 0.01}, V2)  # optimizer anahtarı B2 aug uzayında yok
        izd = AU.tune_politika_dosyasi({"motion_blur_k_max": 12.2, "jpeg_kalite_alt": 77.0, "sis_p": 0.7}, V2)
        self.assertEqual(izd["_politika"]["motion_blur_k_max"], 13)
        self.assertEqual(izd["_politika"]["jpeg_kalite_alt"], 75)
        self.assertEqual(izd["_politika"]["sis_p"], 0.5)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    unittest.main(verbosity=2)
