# -*- coding: utf-8 -*-
"""
test_ortak.py — varyantlar/_ortak birim testleri (CPU; GPU KULLANMAZ). unittest (venv'de pytest yok):

  env/.venv/Scripts/python.exe varyantlar/_ortak/test_ortak.py -v

Sınananlar:
  A) arama_uzayi: varsayılan aug_json == default.yaml.snapshot (ve kurulu ultralytics DEFAULT_CFG);
     yerel aralıklar == kurulu ultralytics Tuner.space; rastgele politikalar aralıkta ve seed'le deterministik;
     dogrula reddeder; fark() tek-değişken denetimi; aug_json anahtarları rakip_kos.AUG_ANAHTARLARI içinde.
  B) ek_aug_bozulum.EkBozulum: sentetik 640x640 görüntü + bbox → her bozulum görüntüyü DEĞİŞTİRİR, bbox/cls'yi
     DEĞİŞTİRMEZ; içerik ağırlık merkezi kaymaz (bulanıklık simetrik/merkezli); p=0 → kimlik; tohumla
     deterministik; global random/np.random/torch akışını tüketmez; pickle (Windows spawn) gidiş-dönüş.
  C) parametre okuma: EK_AUG_JSON (dizge/dosya), --aug-json `_ek_aug`, parametresiz → SystemExit.
  D) GERÇEK ultralytics 8.4.174 YOLODataset (sentetik mini veri): uygula() sonrası train zincirinde EkBozulum
     tam 1 kez ve Format'tan hemen önce; close_mosaic yeniden kurulumunda kalır; VAL zincirinde
     (build_yolo_dataset mode=val, DetectionTrainer.build_dataset mode=val, DetectionValidator.build_dataset)
     YOK; aynı tohumla train örneğinde bbox/cls ek-aug'suz zincirle birebir aynı, görüntü farklı; val örneği
     ek-aug öncesi/sonrası bit-bit aynı; gerçek DataLoader 2 spawn işçisinde bbox aynı / her görüntü farklı.
  E) rastgele_arama: n politika + komutlar.txt/json; politika dosyası rakip_kos.aug_oku ve
     ek_aug_bozulum.param_oku tarafından kabul edilir; komut satırı kuyruk.py ekle'ye (geçici --kok) yazılabilir.
"""
from __future__ import annotations

import copy
import io
import json
import math
import os
import pickle
import random
import re
import shlex
import subprocess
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

PY = WS / "env" / ".venv" / "Scripts" / "python.exe"
SNAPSHOT = WS / "rakip" / "default.yaml.snapshot"
GRUPLAR = list(EB.ZINCIR_SIRASI)


def tum_kapali():
    return AU.bol(AU.varsayilan_politika())[1]


def tek_acik(grup, **ek):
    """p=1 (uzay DIŞI, yalnız test: EkBozulum'u doğrudan kurar; uzay sınırı p<=0.5 dogrula'da sınanır)."""
    e = tum_kapali()
    e[grup]["p"] = 1.0
    e[grup].update(ek)
    return e


def hepsi_acik():
    e = tum_kapali()
    for g in GRUPLAR:
        e[g]["p"] = 1.0
    return e


def sentetik_labels(seed=0, h=640, w=640):
    """Doku + plaka benzeri dikdörtgen (koyu zemin, açık karakter blokları) + Instances bbox."""
    from ultralytics.utils.instance import Instances

    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w]
    taban = (60 + 40 * np.sin(xx / 23.0) + 30 * np.cos(yy / 17.0)).astype(np.float32)
    img = np.stack([taban, taban * 0.9 + 10, taban * 0.8 + 20], -1)
    img += r.normal(0, 8, img.shape)
    x1, y1, x2, y2 = 250, 300, 390, 345
    img[y1:y2, x1:x2] = (150, 60, 20)  # mavi plaka (BGR)
    for i in range(7):
        cx = x1 + 8 + i * 19
        img[y1 + 8:y2 - 8, cx:cx + 9] = (235, 235, 235)
    img = np.clip(img, 0, 255).astype(np.uint8)
    bb = np.array([[x1, y1, x2, y2]], dtype=np.float32)
    inst = Instances(bb.copy(), segments=np.zeros((0, 1000, 2), dtype=np.float32), bbox_format="xyxy",
                     normalized=False)
    return {"img": img, "cls": np.array([[0.0]], dtype=np.float32), "instances": inst,
            "ori_shape": (h, w), "resized_shape": (h, w), "im_file": "sentetik.jpg"}, bb


def agirlik_merkezi(img, kutu):
    x1, y1, x2, y2 = kutu
    g = img.astype(np.float64).mean(-1)
    pay = 30
    alt = g[y1 - pay:y2 + pay, x1 - pay:x2 + pay]
    alt = alt - np.median(alt)
    alt = np.clip(alt, 0, None)
    yy, xx = np.mgrid[0:alt.shape[0], 0:alt.shape[1]]
    s = alt.sum()
    return (xx * alt).sum() / s, (yy * alt).sum() / s


# ════════════════════════ A) arama uzayı ════════════════════════
class A_AramaUzayi(unittest.TestCase):
    def test_varsayilan_snapshot_ile_birebir(self):
        import yaml

        snap = yaml.safe_load(SNAPSHOT.read_text(encoding="utf-8"))
        aug, ek = AU.bol(AU.varsayilan_politika())
        self.assertEqual(set(aug), set(AU.YEREL_ANAHTARLAR))
        for k, v in aug.items():
            self.assertEqual(v, snap[k], f"{k}: politika {v} != snapshot {snap[k]}")
            self.assertIsInstance(v, float, k)
        self.assertFalse(AU.ek_aug_etkin(ek), "varsayılan politikada ek bozulum KAPALI olmalı")

    def test_varsayilan_kurulu_ultralytics_ile_birebir(self):
        from ultralytics.utils import DEFAULT_CFG_DICT

        aug, _ = AU.bol(AU.varsayilan_politika())
        for k, v in aug.items():
            self.assertEqual(v, DEFAULT_CFG_DICT[k], k)

    def test_yerel_araliklar_tune_uzayi_ile_birebir(self):
        import inspect

        from ultralytics.engine.tuner import Tuner

        src = inspect.getsource(Tuner.__init__)
        for ad in AU.YEREL_ANAHTARLAR:
            m = re.search(rf'"{ad}":\s*\(([^)]*)\)', src)
            self.assertIsNotNone(m, f"{ad} Tuner.space'te yok")
            alt, ust = [float(x) for x in m.group(1).split(",")[:2]]
            b = AU.BOYUTLAR[ad]
            self.assertEqual((b.alt, b.ust), (alt, ust), f"{ad}: uzay {(b.alt, b.ust)} != tune {(alt, ust)}")

    def test_aug_json_rakip_kos_izinli_anahtarlar(self):
        import rakip_kos

        aug, _ = AU.bol(AU.rastgele_politika(1))
        self.assertTrue(set(aug) <= rakip_kos.AUG_ANAHTARLARI, set(aug) - rakip_kos.AUG_ANAHTARLARI)

    def test_rastgele_aralikta(self):
        r = random.Random(123)
        for _ in range(500):
            p = AU.rastgele_politika(r)
            self.assertEqual(AU.dogrula(p), p)
            for b in AU.UZAY:
                v = p[b.ad]
                self.assertTrue(b.alt <= v <= b.ust, f"{b.ad}={v}")
                if b.tur == "ayrik":
                    self.assertIsInstance(v, int)
                    self.assertIn(v, b.degerler())
                else:
                    self.assertIsInstance(v, float)

    def test_rastgele_kapsar(self):
        r = random.Random(0)
        ps = [AU.rastgele_politika(r) for _ in range(400)]
        for b in AU.UZAY:
            vs = [p[b.ad] for p in ps]
            genislik = b.ust - b.alt
            self.assertLess(min(vs), b.alt + 0.1 * genislik, b.ad)
            self.assertGreater(max(vs), b.ust - 0.1 * genislik, b.ad)

    def test_rastgele_deterministik(self):
        r1, r2 = random.Random(42), random.Random(42)
        a = [AU.rastgele_politika(r1) for _ in range(20)]
        b = [AU.rastgele_politika(r2) for _ in range(20)]
        self.assertEqual(json.dumps(a), json.dumps(b))
        self.assertEqual(AU.rastgele_politika(7), AU.rastgele_politika(7))
        self.assertNotEqual(AU.rastgele_politika(7), AU.rastgele_politika(8))

    def test_dogrula_reddeder(self):
        v = AU.varsayilan_politika()
        for bozuk in ({**v, "degrees": 46.0}, {**v, "motion_blur_p": -0.1}, {**v, "motion_blur_k_max": 6},
                      {**v, "jpeg_kalite_alt": 12}, {**v, "hsv_v": float("nan")}, {**v, "mosaic": True},
                      {**v, "flipud": 0.0}, {k: x for k, x in v.items() if k != "scale"}, {**v, "hsv_h": "0.1"}):
            with self.assertRaises(ValueError):
                AU.dogrula(bozuk)
        with self.assertRaises(ValueError):
            AU.ek_aug_dogrula({"motion_blur": {"p": 0.2, "bilinmeyen": 1}})
        with self.assertRaises(ValueError):
            AU.ek_aug_dogrula({"sis": {"p": 0.2}})

    def test_fark_tek_degisken(self):
        v = AU.varsayilan_politika()
        k = AU.tamamla({"motion_blur_p": 0.3})
        self.assertEqual(AU.fark(v, k), ["motion_blur_p"])
        k2 = AU.tamamla({"motion_blur_k_max": 21})  # p=0 iken çekirdek değişimi davranışa etkisiz
        self.assertEqual(AU.fark(v, k2), ["motion_blur_k_max"])
        self.assertEqual(AU.fark(v, k2, etkin=True), [])
        k3 = AU.tamamla({"motion_blur_p": 0.3, "motion_blur_k_max": 21, "shear": 5.0})
        self.assertEqual(AU.fark(v, k3), ["shear", "motion_blur_p", "motion_blur_k_max"])
        self.assertEqual(AU.fark(k, k3, etkin=True), ["shear", "motion_blur_k_max"])
        self.assertEqual(AU.fark(v, v), [])

    def test_ozet(self):
        self.assertTrue(AU.politika_ozeti(AU.varsayilan_politika()).startswith("varsayilan"))
        self.assertEqual(AU.politika_ozeti(AU.tamamla({"gurultu_p": 0.25, "degrees": 5})),
                         "degrees=5 gurultu_p=0.25")

    def test_ek_aug_dogrula_doldurur(self):
        e = AU.ek_aug_dogrula({"jpeg": {"p": 0.2}})
        self.assertEqual(e["jpeg"], {"p": 0.2, "kalite_alt": 40})
        self.assertEqual(set(e), set(GRUPLAR))
        self.assertEqual(e["motion_blur"]["p"], 0.0)


# ════════════════════════ B) bozulumlar ════════════════════════
class B_Bozulum(unittest.TestCase):
    def _uygula(self, ek, seed=0, labels_seed=0):
        lab, bb = sentetik_labels(labels_seed)
        orj = lab["img"].copy()
        torch.manual_seed(seed)
        d = EB.EkBozulum(ek)
        out = d(lab)
        return orj, out, bb, d

    def _bbox_korunur(self, out, bb):
        np.testing.assert_array_equal(out["instances"].bboxes, bb)
        np.testing.assert_array_equal(out["cls"], np.array([[0.0]], dtype=np.float32))
        self.assertEqual(out["instances"]._bboxes.format, "xyxy")
        self.assertFalse(out["instances"].normalized)

    def test_her_bozulum_goruntuyu_degistirir_bboxu_degistirmez(self):
        for g in GRUPLAR:
            with self.subTest(bozulum=g):
                orj, out, bb, d = self._uygula(tek_acik(g))
                img = out["img"]
                self.assertEqual(img.shape, orj.shape)
                self.assertEqual(img.dtype, np.uint8)
                fark = np.abs(img.astype(int) - orj.astype(int)).mean()
                self.assertGreater(fark, 0.5, f"{g}: görüntü değişmedi (ort. fark {fark:.3f})")
                self.assertEqual(d.sayac[g], 1)
                self.assertEqual(sum(d.sayac.values()), 1)
                self._bbox_korunur(out, bb)

    def test_zincir_hepsi_acik(self):
        orj, out, bb, d = self._uygula(hepsi_acik())
        self.assertGreater(np.abs(out["img"].astype(int) - orj.astype(int)).mean(), 2.0)
        self.assertEqual(d.sayac, {g: 1 for g in GRUPLAR})
        self._bbox_korunur(out, bb)

    def test_bulaniklik_icerigi_otelemez(self):
        """Simetrik/merkezli PSF: plaka parlaklık ağırlık merkezi < 0.5 px kayar → bbox etiketi geçerli kalır."""
        x1, y1, x2, y2 = 250, 300, 390, 345
        for g, ek in (("motion_blur", {"k_max": 25}), ("gauss_blur", {"sigma_max": 3.0})):
            for s in range(8):
                with self.subTest(bozulum=g, seed=s):
                    orj, out, _, _ = self._uygula(tek_acik(g, **ek), seed=s)
                    c0 = agirlik_merkezi(orj, (x1, y1, x2, y2))
                    c1 = agirlik_merkezi(out["img"], (x1, y1, x2, y2))
                    self.assertLess(math.hypot(c1[0] - c0[0], c1[1] - c0[1]), 0.5, f"{c0} → {c1}")

    def test_p_sifir_kimlik(self):
        orj, out, bb, d = self._uygula(tum_kapali())
        np.testing.assert_array_equal(out["img"], orj)
        self.assertEqual(sum(d.sayac.values()), 0)
        self._bbox_korunur(out, bb)

    def test_olasilik_yaklasik(self):
        ek = tum_kapali()
        ek["jpeg"]["p"] = 0.3
        d = EB.EkBozulum(AU.ek_aug_dogrula(ek))
        torch.manual_seed(1)
        lab, _ = sentetik_labels(0, 64, 64)
        for _ in range(2000):
            d({"img": lab["img"][:64, :64].copy()})
        self.assertAlmostEqual(d.sayac["jpeg"] / 2000, 0.3, delta=0.04)

    def test_tohumla_deterministik(self):
        a = self._uygula(hepsi_acik(), seed=11)[1]["img"]
        b = self._uygula(hepsi_acik(), seed=11)[1]["img"]
        c = self._uygula(hepsi_acik(), seed=12)[1]["img"]
        np.testing.assert_array_equal(a, b)
        self.assertFalse(np.array_equal(a, c))

    def test_global_rng_akisini_tuketmez(self):
        """Ek bozulum global random/np.random/torch akışını değiştirmez → B0 ile aynı geometrik/HSV örnekleri."""
        random.seed(5)
        np.random.seed(5)
        torch.manual_seed(5)
        r0, n0, t0 = random.getstate(), np.random.get_state()[1].copy(), torch.get_rng_state().clone()
        d = EB.EkBozulum(hepsi_acik())
        for i in range(5):
            d(sentetik_labels(i, 128, 128)[0])
        self.assertEqual(random.getstate(), r0)
        np.testing.assert_array_equal(np.random.get_state()[1], n0)
        self.assertTrue(torch.equal(torch.get_rng_state(), t0))

    def test_pickle_spawn(self):
        d = EB.EkBozulum(hepsi_acik())
        lab, _ = sentetik_labels()
        torch.manual_seed(0)
        d(lab)  # _ops kuruldu
        d2 = pickle.loads(pickle.dumps(d))
        self.assertIsNone(d2._ops)
        torch.manual_seed(3)
        a = d2(sentetik_labels()[0])["img"]
        torch.manual_seed(3)
        b = EB.EkBozulum(hepsi_acik())(sentetik_labels()[0])["img"]
        np.testing.assert_array_equal(a, b)


# ════════════════════════ C) parametre okuma ════════════════════════
class C_ParamOku(unittest.TestCase):
    def setUp(self):
        self._env = os.environ.pop("EK_AUG_JSON", None)

    def tearDown(self):
        os.environ.pop("EK_AUG_JSON", None)
        if self._env is not None:
            os.environ["EK_AUG_JSON"] = self._env

    def test_env_dizge(self):
        os.environ["EK_AUG_JSON"] = json.dumps({"gurultu": {"p": 0.2}})
        ek, kaynak = EB.param_oku(argv=[])
        self.assertEqual(ek["gurultu"], {"p": 0.2, "std_max": 0.08})
        self.assertIn("env", kaynak)

    def test_env_dosya_ve_argv_politika(self):
        with tempfile.TemporaryDirectory() as td:
            pol = AU.tamamla({"motion_blur_p": 0.4, "degrees": 3.0})
            yol = Path(td) / "politika.json"
            yol.write_text(json.dumps(AU.politika_dosyasi(pol)), encoding="utf-8")
            beklenen = AU.bol(pol)[1]
            ek, kaynak = EB.param_oku(argv=["rakip_kos.py", "--seed", "1", "--aug-json", str(yol)])
            self.assertEqual(ek, beklenen)
            self.assertIn("--aug-json", kaynak)
            ek2, _ = EB.param_oku(argv=["x", f"--aug-json={yol}"])
            self.assertEqual(ek2, beklenen)
            os.environ["EK_AUG_JSON"] = str(yol)  # env önceliklidir
            ek3, k3 = EB.param_oku(argv=[])
            self.assertEqual(ek3, beklenen)
            self.assertIn("env", k3)

    def test_parametresiz_reddeder(self):
        with self.assertRaises(SystemExit):
            EB.param_oku(argv=["rakip_kos.py", "--seed", "1"])
        with self.assertRaises(SystemExit):
            EB.param_oku(argv=["rakip_kos.py", "--aug-json", '{"degrees": 5}'])


# ════════════════════════ D) gerçek ultralytics zinciri — val sızıntısı ════════════════════════
def mini_veri(kok: Path, n=4):
    import cv2

    im, lb = kok / "images", kok / "labels"
    im.mkdir(parents=True)
    lb.mkdir(parents=True)
    for i in range(n):
        lab, bb = sentetik_labels(i, 400, 640)
        cv2.imwrite(str(im / f"s{i}.jpg"), lab["img"])
        x1, y1, x2, y2 = bb[0]
        (lb / f"s{i}.txt").write_text(f"0 {(x1 + x2) / 2 / 640:.6f} {(y1 + y2) / 2 / 400:.6f} "
                                      f"{(x2 - x1) / 640:.6f} {(y2 - y1) / 400:.6f}\n", encoding="utf-8")
    return str(im)


class D_UltralyticsZinciri(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import torch
        from ultralytics.cfg import get_cfg
        from ultralytics.data import build_yolo_dataset

        import ek_aug_yardim

        cls.td = tempfile.TemporaryDirectory()
        kok = Path(cls.td.name)
        cls.img_dir = mini_veri(kok / "veri")
        cls.data = {"names": {0: "plaka"}, "nc": 1, "channels": 3}
        cls.cfg_m0 = staticmethod(lambda: get_cfg(overrides={"imgsz": 640, "mosaic": 0.0, "workers": 0}))
        cls.cfg = staticmethod(lambda: get_cfg(overrides={"imgsz": 640, "workers": 0}))
        cls.build = build_yolo_dataset
        cls.torch = torch
        sessiz = io.StringIO()
        with redirect_stdout(sessiz):
            # ── ÖNCE: ek-aug yok (yama öncesi) referans veri kümeleri
            cls.tr_once = build_yolo_dataset(cls.cfg_m0(), cls.img_dir, 2, cls.data, mode="train")
            cls.val_once = build_yolo_dataset(cls.cfg(), cls.img_dir, 2, cls.data, mode="val", rect=True)
            # ── uygula(): hepsi p=1, RUN_DIR denetim kaydı
            cls.run_dir = kok / "run"
            cls.run_dir.mkdir()
            eski = {k: os.environ.get(k) for k in ("EK_AUG_JSON", "RUN_DIR")}
            os.environ["RUN_DIR"] = str(cls.run_dir)
            # p=1 uzay dışı (dogrula reddeder) → testte param_oku geçici olarak p=1 döndürür; okuma yolu C'de sınanır
            orj_oku = EB.param_oku
            EB.param_oku = lambda argv=None: (hepsi_acik(), "test:p=1")
            try:
                cls.kayit_once = len(ek_aug_yardim._KAYIT)
                EB.uygula(None)
                EB.uygula(None)  # ikinci çağrı çift ekleme yapmamalı
                cls.kayit_sonra = len(ek_aug_yardim._KAYIT)
            finally:
                EB.param_oku = orj_oku
            for k, v in eski.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
            # ── SONRA
            cls.tr_sonra = build_yolo_dataset(cls.cfg_m0(), cls.img_dir, 2, cls.data, mode="train")
            cls.tr_mosaic = build_yolo_dataset(cls.cfg(), cls.img_dir, 2, cls.data, mode="train")
            cls.val_sonra = build_yolo_dataset(cls.cfg(), cls.img_dir, 2, cls.data, mode="val", rect=True)
            from ultralytics.models.yolo.detect.train import DetectionTrainer
            from ultralytics.models.yolo.detect.val import DetectionValidator

            sahte_tr = types.SimpleNamespace(args=cls.cfg(), data=cls.data,
                                             model=types.SimpleNamespace(stride=torch.tensor([8.0, 16.0, 32.0])))
            cls.tr_yolu_train = DetectionTrainer.build_dataset(sahte_tr, cls.img_dir, mode="train", batch=2)
            cls.tr_yolu_val = DetectionTrainer.build_dataset(sahte_tr, cls.img_dir, mode="val", batch=2)
            sahte_val = types.SimpleNamespace(args=cls.cfg(), data=cls.data, stride=32)
            cls.validator_val = DetectionValidator.build_dataset(sahte_val, cls.img_dir, mode="val", batch=2)

    @classmethod
    def tearDownClass(cls):
        cls.td.cleanup()

    @staticmethod
    def ek_sayisi(ds):
        return sum(isinstance(t, EB.EkBozulum) for t in ds.transforms.transforms)

    def test_uygula_tek_kayit_ve_denetim_dosyasi(self):
        self.assertEqual(self.kayit_sonra - self.kayit_once, 1)
        kayit = json.loads((self.run_dir / "ek_aug.json").read_text(encoding="utf-8"))
        turler = [r["tur"] for r in kayit]
        self.assertIn("ek_aug_param", turler)
        self.assertIn("donusum", turler)
        self.assertEqual([r for r in kayit if r["tur"] == "donusum"][0]["konum"], "format_oncesi")

    def test_train_zincirinde_bir_kez_format_oncesi(self):
        from ultralytics.data.augment import Format

        for ds in (self.tr_sonra, self.tr_mosaic, self.tr_yolu_train):
            T = ds.transforms.transforms
            self.assertEqual(self.ek_sayisi(ds), 1, [type(t).__name__ for t in T])
            self.assertIsInstance(T[-1], Format)
            self.assertIsInstance(T[-2], EB.EkBozulum)
        self.assertEqual(self.ek_sayisi(self.tr_once), 0)

    def test_close_mosaic_sonrasi_kalir(self):
        hyp = self.cfg()
        self.tr_mosaic.close_mosaic(hyp)
        self.assertEqual(self.ek_sayisi(self.tr_mosaic), 1)

    def test_val_zincirine_sizmaz(self):
        from ultralytics.data.augment import Format, LetterBox

        for ad, ds in (("build_yolo_dataset(val)", self.val_sonra), ("DetectionTrainer.build_dataset(val)",
                       self.tr_yolu_val), ("DetectionValidator.build_dataset", self.validator_val)):
            with self.subTest(yol=ad):
                self.assertFalse(ds.augment)
                self.assertEqual(self.ek_sayisi(ds), 0)
                self.assertEqual([type(t) for t in ds.transforms.transforms], [LetterBox, Format])

    def test_val_ornegi_bit_bit_ayni(self):
        for i in range(len(self.val_once)):
            a, b = self.val_once[i], self.val_sonra[i]
            self.assertTrue(self.torch.equal(a["img"], b["img"]), i)
            self.assertTrue(self.torch.equal(a["bboxes"], b["bboxes"]), i)

    def test_train_ornegi_bbox_ayni_goruntu_farkli(self):
        def ornek(ds, i, s):
            random.seed(s)
            np.random.seed(s)
            self.torch.manual_seed(s)
            return ds[i]

        degisen = 0
        for i in range(len(self.tr_once)):
            for s in (0, 1):
                a, b = ornek(self.tr_once, i, s), ornek(self.tr_sonra, i, s)
                self.assertTrue(self.torch.equal(a["bboxes"], b["bboxes"]), f"bbox farklı i={i} s={s}")
                self.assertTrue(self.torch.equal(a["cls"], b["cls"]))
                self.assertEqual(a["img"].shape, b["img"].shape)
                degisen += int(not self.torch.equal(a["img"], b["img"]))
        self.assertEqual(degisen, 2 * len(self.tr_once), "p=1 iken her train örneği değişmeliydi")

    def test_spawn_iscilerinde_calisir(self):
        """Gerçek ultralytics DataLoader, 2 işçi (Windows spawn): EkBozulum işçilere pickle edilip uygulanır."""
        from ultralytics.data import build_dataloader

        def batchler(ds):
            random.seed(0)  # ultralytics init_seeds(seed) karşılığı (her eğitim koşumu başında)
            np.random.seed(0)
            self.torch.manual_seed(0)
            # batch=2, 4 görüntü → 2 batch; ultralytics tek-batch yükleyicide işçi açmaz (nw=0)
            dl = build_dataloader(ds, batch=2, workers=2, shuffle=False, rank=-1)
            self.assertEqual(dl.num_workers, 2)
            it = iter(dl)
            out = [next(it), next(it)]
            self.assertEqual(len(dl.iterator._workers), 2)  # gerçekten 2 işçi süreci (spawn)
            pids = {w.pid for w in dl.iterator._workers}
            self.assertNotIn(os.getpid(), pids)
            dl.iterator._shutdown_workers()
            del dl
            return out

        A, B = batchler(self.tr_once), batchler(self.tr_sonra)
        for a, b in zip(A, B):
            self.assertTrue(self.torch.equal(a["bboxes"], b["bboxes"]))
            self.assertTrue(self.torch.equal(a["cls"], b["cls"]))
            for i in range(a["img"].shape[0]):
                self.assertFalse(self.torch.equal(a["img"][i], b["img"][i]), f"örnek {i} işçide değişmedi")


# ════════════════════════ E) rastgele arama sürücüsü ════════════════════════
class E_RastgeleArama(unittest.TestCase):
    def test_uretim_ve_arayuz(self):
        import argparse

        import rakip_kos
        import rastgele_arama as RA

        with tempfile.TemporaryDirectory() as td:
            c1, c2 = Path(td) / "a", Path(td) / "b"
            with redirect_stdout(io.StringIO()):
                m1 = RA.main(["--n", "3", "--seed", "7", "--cikti", str(c1), "--proxy-args",
                              "--epochs 15 --fraction 10000", "--zaman-siniri-dk", "45"])
                RA.main(["--n", "3", "--seed", "7", "--cikti", str(c2), "--proxy-args",
                         "--epochs 15 --fraction 10000", "--zaman-siniri-dk", "45"])
            dosyalar = sorted(x.name for x in c1.glob("politika_*.json"))
            self.assertEqual(dosyalar, ["politika_00.json", "politika_01.json", "politika_02.json"])
            for f in dosyalar:  # determinizm
                self.assertEqual((c1 / f).read_text(encoding="utf-8"), (c2 / f).read_text(encoding="utf-8"))
            satirlar = [s for s in (c1 / "komutlar.txt").read_text(encoding="utf-8").splitlines()
                        if s and not s.startswith("#")]
            argvler = json.loads((c1 / "komutlar.json").read_text(encoding="utf-8"))
            self.assertEqual(len(satirlar), 3)
            self.assertEqual(len(m1["politikalar"]), 3)
            for k, (s, av) in enumerate(zip(satirlar, argvler)):
                self.assertEqual(shlex.split(s), av)
                kom = av[av.index("--") + 1:]
                self.assertTrue(kom[1].endswith("scripts/rakip_kos.py"))
                self.assertIn("{RUN_DIR}", kom)
                self.assertIn("{PROXY_YAML}", kom)
                self.assertIn("--ek-aug", kom)
                pol_yolu = kom[kom.index("--aug-json") + 1]
                # rakip_kos.aug_oku kabul eder ve yalnız yerel anahtarları geçirir
                aug = rakip_kos.aug_oku(argparse.Namespace(aug_json=pol_yolu))
                d = json.loads(Path(pol_yolu).read_text(encoding="utf-8"))
                self.assertEqual(aug, AU.bol(d["_politika"])[0])
                # ek_aug_bozulum aynı dosyadan _ek_aug'u okur
                ek, _ = EB.param_oku(argv=["rakip_kos.py"] + kom[2:])
                self.assertEqual(ek, AU.bol(d["_politika"])[1])
                self.assertEqual(AU.dogrula(d["_politika"]), d["_politika"])
            # kuyruk.py ekle satırı kabul eder (geçici --kok; WS'ye YAZMAZ)
            kok_tmp = Path(td) / "ws"
            (kok_tmp / "runs").mkdir(parents=True)
            av = list(argvler[0])
            av[av.index("--kok") + 1] = str(kok_tmp)
            r = subprocess.run(av, capture_output=True, text=True, encoding="utf-8", errors="replace",
                               env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            self.assertEqual(r.returncode, 0, f"{r.stdout}{r.stderr}")
            jl = [json.loads(x) for x in (kok_tmp / "kuyruk" / "turB1.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(jl[0]["komut"], av[av.index("--") + 1:])
            self.assertEqual(jl[0]["zaman_siniri_dk"], 45.0)
            self.assertTrue(jl[0]["gpu_zorunlu"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    unittest.main(verbosity=2)
