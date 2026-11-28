# -*- coding: utf-8 -*-
"""Çalışma 4 (hipotezler/K4-protokol-ek-F-calisma4.md) araçlarının testleri — SENTETİK, CPU, GPU/gerçek veri YOK.
(Ç4, Ek F — deney-gelistirici, 2026-10-12)

Gerçek runs/, kuyruk/, sonuclar/, varyantlar/ dosyalarına YAZMAZ: k4_ortak yollarını geçici dizine yamalar (politika kaydı
geçici KOPYA; Ek F geçici kopya + sahte mühür). Korunan gerçek dosyaların sha256'sı testten önce/sonra karşılaştırılır.
Kullanım: env/.venv/Scripts/python.exe -I scripts/testler/test_c4.py -v
"""
import argparse
import gzip
import io
import json
import os
import shutil
import stat
import statistics as st
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(WS / "scripts"), str(Path(__file__).resolve().parent), str(WS / "varyantlar" / "B2_tune"),
                str(WS / "varyantlar" / "_ortak"), str(WS / "varyantlar" / "A3_llm")]
import arama_uzayi as AU  # noqa: E402
import c4_olcek_dilim as CD  # noqa: E402
import harici_degerlendir as HD  # noqa: E402
import harici_kilit as HK  # noqa: E402
import k4_karar as KR  # noqa: E402
import k4_kuyruk_uret as KU  # noqa: E402
import k4_mekanik_kapi as MK  # noqa: E402
import k4_ortak as O  # noqa: E402
import rakip_kos as RK  # noqa: E402
import surucu as S  # noqa: E402
import surucu_a3 as A3  # noqa: E402
from k4_sahte import kosum, metrik, run_dizini_yaz  # noqa: E402

S3 = AU.SURUM_3
KORUNAN = [O.POLITIKA_KAYDI, O.EK_F, O.A3_C4_SABLON, O.M04_POLITIKA, WS / "sonuclar" / "hata-analizi.md",
           WS / "varyantlar" / "B2_tune" / "durum.json", WS / "varyantlar" / "A3_llm" / "durum.json",
           WS / "sonuclar" / "d2kb-esikler.json", WS / "scripts" / "rakip_kos.py",
           WS / "data" / "splits" / "ccpd_c4_val_olcek_seed0.json", WS / "data" / "splits" / "ccpd_c4_onay_olcek_seed1.json",
           WS / "data" / "yolo" / "lists" / "val_olcek_s0.txt", WS / "data" / "data_manifest.md"]


def parmak_izi():
    return {str(p): (O.sha256_dosya(p) if p.exists() else None) for p in KORUNAN}


def sessiz(fn, *a, **k):
    buf = io.StringIO()
    with redirect_stdout(buf):
        try:
            r = fn(*a, **k)
        except SystemExit as e:
            r = ("SystemExit", str(e))
    return r, buf.getvalue()


# ───────────── sentetik metrikler ─────────────
def c4_metrik(s: int, d: float = 0.0, olcek_ceza: float = 0.0, val_ek: float = 0.0) -> dict:
    j = 0.0002 * ((s * 7) % 5 - 2)  # tohum gürültüsü (küçük)
    m = metrik(blur=0.955 + j + d, weather=0.966 + j + d, val=0.9815 + j + 0.3 * d + val_ek, tilt=0.982 + j + d,
               db=0.9755 + j + d, map50=0.995, egitim_sure_sn=2600.0)
    m["val_olcek_mAP50_95"] = 0.940 + j + d - olcek_ceza
    m["val_olcek_mAP50"] = 0.995
    return m


A3_DELTA = {1: 0.003, 2: -0.001, 3: 0.0045, 4: 0.0025, 5: 0.0052, 6: 0.0015}
B2_DELTA = {1: 0.0012, 2: 0.0035, 3: -0.002, 4: 0.0028, 5: 0.0010, 6: 0.0022}
A3S_DELTA = {j: v - 0.001 for j, v in A3_DELTA.items()}
M04_DELTA = 0.002


def politika_metrik(varyant: str, s: int) -> dict:
    kol, pid = KR.c4_kol_bul(varyant)
    if kol == "B0" or varyant.startswith("baseline"):
        return c4_metrik(s)
    if kol == "m04" or varyant == "B2_tune_m04":
        return c4_metrik(s, M04_DELTA)
    if varyant.startswith(O.C4_DUMAN_ONEK):
        return c4_metrik(s, -0.05)
    j = int(pid[1:])
    d = {"A3": A3_DELTA, "B2": B2_DELTA, "A3s": A3S_DELTA}[kol][j]
    ceza = 0.02 if (kol == "B2" and j == 3) else 0.0
    return c4_metrik(s, d, olcek_ceza=ceza)


def a3_yanit(j: int, kirp: bool = False) -> str:
    p = AU.varsayilan_politika(S3)
    p.update({"close_mosaic": 10 + j, "mosaic": round(1.0 - 0.05 * j, 3), "gauss_blur_p": 0.1 * (j % 3)})
    if kirp:
        p.update({"close_mosaic": 31, "flipud": 1.4, "motion_blur_k_max": 12})
    return f"Önerim:\n```json\n{json.dumps(p, indent=1)}\n```\nGerekçe: sentetik (tur {j}).\n"


class C4Ortam:
    YAMA = ("RUNS", "SONUCLAR", "KUYRUK_DIZINI", "POLITIKA_KAYDI", "ONAY_DIZINI", "HARICI_DIZINI", "C4_ESIK_YOLU",
            "C4_R_YOLU", "C4_P0_YOLU", "C4_DONDURMA_YOLU", "B2_C4_DIZINI", "A3_DIZINI", "EK_F",
            "PROXY_TRAIN_S0_SHA256")

    def __init__(self, muhurlu=True):
        self.td = Path(tempfile.mkdtemp(prefix="k4_c4_test_"))
        self.eski = {k: getattr(O, k) for k in self.YAMA}
        kayit = self.td / "k4_politikalar.json"
        shutil.copy(O.POLITIKA_KAYDI, kayit)
        ekf = self.td / "hipotezler" / "ek_f.md"
        ekf.parent.mkdir(parents=True)
        shutil.copy(O.EK_F, ekf)
        if muhurlu:
            (ekf.parent / "ek_f.md.sha256").write_text(f"{O.sha256_dosya(ekf)}  ek_f.md\n", encoding="utf-8")
        self.train = self.td / "proxy_train_s0.txt"
        self.train.write_text("a.jpg\nb.jpg\n", encoding="utf-8")
        son = self.td / "sonuclar"
        yeni = dict(RUNS=self.td / "runs", SONUCLAR=son, KUYRUK_DIZINI=self.td / "kuyruk", POLITIKA_KAYDI=kayit,
                    ONAY_DIZINI=son / "onay", HARICI_DIZINI=son / "harici", C4_ESIK_YOLU=son / "c4-esikler.json",
                    C4_R_YOLU=son / "c4-r-karari.json", C4_P0_YOLU=son / "c4-p0" / "val_olcek_p0.json",
                    C4_DONDURMA_YOLU=son / "c4-dondurma.json", B2_C4_DIZINI=self.td / "B2_tune_c4",
                    A3_DIZINI=self.td / "A3_llm", EK_F=ekf, PROXY_TRAIN_S0_SHA256=O.sha256_dosya(self.train))
        for k, v in yeni.items():
            setattr(O, k, v)
        for d in ("runs", "kuyruk", "sonuclar", "A3_llm"):
            (self.td / d).mkdir(exist_ok=True)
        self.n = 0
        self.gunluk = []

    def kos(self, varyant, seed, komut, kuyruk="c4-test", rc=0, metrics=None, run_id=None):
        self.n += 1
        aug = O._arg(komut, "--aug-json")
        pol = json.loads(Path(aug).read_text(encoding="utf-8")) if aug else {}
        etkin = O.politika_beklenen_etkin(pol) if aug and "--ek-aug" in komut else None
        rid = run_id or f"20261013-{self.n:06d}_{varyant}_s{seed}"
        m = (metrics or politika_metrik(varyant, seed)) if rc == 0 else None
        rd = run_dizini_yaz(O.RUNS, rid, varyant, seed, m, rc=rc, komut=komut, etkin=etkin, kuyruk=kuyruk,
                            baslangic=f"2026-10-13T{self.n // 3600:02d}:{(self.n // 60) % 60:02d}:{self.n % 60:02d}",
                            best_pt=rid.encode())
        snap = {"flipud": 0.0, "bgr": 0.0, "cutmix": 0.0, "copy_paste": 0.0, "close_mosaic": 10}
        snap.update({k: pol[k] for k in snap if k in pol})
        ep = int(O._arg(komut, "--epochs") or 30)
        (rd / "ul" / "train").mkdir(parents=True, exist_ok=True)
        import yaml
        (rd / "ul" / "train" / "args.yaml").write_text(yaml.safe_dump({**snap, "epochs": ep}), encoding="utf-8")
        cm = int(snap["close_mosaic"])
        log = "basla\n"
        for e in range(1, ep + 1):
            if cm and e - 1 == max(0, ep - cm):
                log += "Closing dataloader mosaic\n"
            log += f"\x1b[K      {e}/{ep}      2.03G     0.3996     0.2208\n"
        (rd / "stdout.log").write_text(log, encoding="utf-8")
        (rd / "data_kos.yaml").write_text(f"train: '{self.train.as_posix()}'\nval: b.txt\nnc: 1\n", encoding="utf-8")
        if O._arg(komut, "--fraction"):
            (rd / "alt_kume.json").write_text(json.dumps({"n": 2000, "alt_kume_seed": 0, "sha256": "a" * 64}),
                                              encoding="utf-8")
        return rid

    def satirlar(self, ad):
        return [json.loads(x) for x in (O.KUYRUK_DIZINI / f"{ad}.jsonl").read_text(encoding="utf-8").splitlines()
                if x.strip()]

    def kos_kuyruk(self, ad):
        L = [x for x in self.satirlar(ad) if x["varyant"] not in ("k4_mekanik_kapi", "c4_p0_olcek")]
        for x in L:
            self.kos(x["varyant"], int(x["seed"]), x["komut"], kuyruk=ad)
        self.gunluk.append((ad, [(x["varyant"], int(x["seed"])) for x in L]))
        return L

    def c1_runlari_ve_p0(self):
        """Ç1 B0/m04 s1–s5 (proxy rejimi, val_olcek YOK) + P0 val_olcek dosyası (sahte)."""
        p0 = {"liste_sha256": O.C4_VAL_OLCEK_LISTE_SHA256, "modeller": {}}
        m04y = O.M04_POLITIKA
        for pol, tablo in (("B0", O.C4_C1_B0_RUNLAR), ("m04", O.C4_C1_M04_RUNLAR)):
            for s, r in tablo.items():
                komut = O.ortak_komut(s, aug_json=None if pol == "B0" else m04y, ek_aug=pol == "m04")
                m = c4_metrik(s, 0.0 if pol == "B0" else M04_DELTA)
                olcek = {k: m.pop(k) for k in ("val_olcek_mAP50_95", "val_olcek_mAP50")}
                self.kos("baseline_proxy" if pol == "B0" else "B2_tune_m04", s, komut, metrics=m, run_id=r)
                pt = O.RUNS / r / "ul" / "train" / "weights" / "best.pt"
                p0["modeller"][r] = {"best_pt_sha256": O.sha256_dosya(pt), **olcek}
        O.atomik_json(O.C4_P0_YOLU, p0)

    def p0(self, r_val=0.98022, r_sbh=0.96315):
        self.c1_runlari_ve_p0()
        m = c4_metrik(1)
        m.update({"val_mAP50_95": r_val, "val_blur_mAP50_95": r_sbh - 0.004, "weather_dev_mAP50_95": r_sbh + 0.004})
        self.kos(O.B0_C4_VARYANT, 1, O.ortak_komut(1, rejim="c4"), kuyruk="c4-p0", metrics=m)
        return sessiz(KR.main, ["--calisma", "c4", "esikler"])

    def yanit(self, metin, ad="yanit.md"):
        p = self.td / ad
        p.write_text(metin, encoding="utf-8")
        return p

    def sil(self):
        for k, v in self.eski.items():
            setattr(O, k, v)
        for kok, _, dosyalar in os.walk(self.td):
            for f in dosyalar:
                os.chmod(os.path.join(kok, f), stat.S_IWRITE | stat.S_IREAD)
        shutil.rmtree(self.td, ignore_errors=True)


# ═════════════ birim testleri ═════════════
class Rejim(unittest.TestCase):
    def test_komut_ve_rejim(self):
        k, p = O.ortak_komut(3, rejim="c4"), O.ortak_komut(3, rejim="proxy")
        fark = [(i, x, y) for i, (x, y) in enumerate(zip(k, p)) if x != y]
        self.assertEqual(len(k), len(p))
        self.assertEqual(len(fark), 1)
        self.assertEqual(k[fark[0][0] - 1], "--eval-listeler")
        self.assertTrue(fark[0][1].endswith(",val_olcek=data/yolo/yaml/dev_val_olcek_s0.yaml"))
        for r in ("proxy", "duman", "d2k", "d2kb", "tam", "c4"):
            self.assertEqual(O.rejim_bul(O.ortak_komut(1, rejim=r)), r)
        self.assertEqual(O.rejim_bul(O.ortak_komut(1, rejim="c4_duman")), "duman")

    def test_gercek_kosumlar_c4_degil(self):
        for k in O.kosumlari_tara(O.RUNS):
            if not O.c4_adi_mi(k["varyant"]):
                self.assertNotEqual(k["rejim"], "c4", k["run_id"])

    def test_adlar_cakismaz(self):
        for v, b in (("baseline_c4", ("B0", "B0")), ("B2_tune_m04_c4", ("m04", "m04")), ("A3_llm_c4_j03", ("A3", "j03")),
                     ("A3_soguk_c4_j02", ("A3s", "j02")), ("B2_tune_c4_m05", ("B2", "m05"))):
            self.assertEqual(KR.c4_kol_bul(v), b)
            self.assertEqual(KR.kol_bul(v), (None, None), v)  # Ç1–Ç3 tablolarına girmez
            self.assertTrue(O.c4_adi_mi(v))
        for v in ("baseline_proxy", "B2_tune_m04", "A3_llm_j01_d2kb", "B2_tune_d2kb_m01"):
            self.assertEqual(KR.c4_kol_bul(v), (None, None))
        K = [kosum("baseline_c4", 1, metrik(), rejim="c4"), kosum("baseline_proxy", 1, metrik())]
        self.assertEqual(sorted(KR.tablo_kur(K, "proxy")), ["baseline_proxy"])

    def test_okuma_izni_harici(self):
        for rol in ("ajan", "B2"):
            for yol in (O.HARICI_DIZINI / "x.json", WS / "notlar" / "harici_rapor.md"):
                with self.assertRaises(O.BilgiAkisiIhlali):
                    O.okuma_izni(yol, rol)
        O.okuma_izni(O.HARICI_DIZINI / "x.json", "sef")
        O.okuma_izni(WS / "sonuclar" / "c4-esikler.json", "ajan")

    def test_ek_f_muhur(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "ek.md"
            p.write_text("x", encoding="utf-8")
            with self.assertRaises(O.EkFMuhurHatasi):
                O.ek_f_dogrula(p)
            (Path(td) / "ek.md.sha256").write_text(O.sha256_dosya(p) + "  ek.md\n", encoding="utf-8")
            self.assertEqual(O.ek_f_dogrula(p), O.sha256_dosya(p))
            p.write_text("y", encoding="utf-8")
            with self.assertRaises(O.EkFMuhurHatasi):
                O.ek_f_dogrula(p)


class Esikler(unittest.TestCase):
    """Ek F §1.3 tablosunun ham değerleriyle §3.2 'bilgi amaçlı eşikler' tablosu yeniden üretilir."""
    B0 = {"val": [.98019, .98149, .98250, .98278, .98297], "val_blur": [.95826, .96200, .96240, .96161, .96106],
          "weather_dev": [.96800, .97082, .97160, .96977, .97337], "val_tilt": [.98137, .98266, .98355, .98276, .98367],
          "val_db": [.97418, .97592, .97601, .97502, .97567]}
    M04 = {"val": [.98278, .98354, .98332, .98342, .98278], "val_blur": [.96258, .96297, .96272, .96458, .96283],
           "weather_dev": [.97308, .97110, .97151, .97195, .97228], "val_tilt": [.98352, .98255, .98416, .98488, .98335],
           "val_db": [.97658, .97559, .97620, .97681, .97552]}

    def _m(self, T, s, olcek):
        m = {f"{d}_mAP50_95": T[d][s - 1] for d in T}
        m.update({f"{d}_mAP50": 0.995 for d in ("val",) + O.C4_DILIMLER})
        m["val_olcek_mAP50_95"] = olcek
        return m

    def test_ek_f_3_2_tablosu(self):
        b0 = {s: self._m(self.B0, s, 0.94) for s in range(1, 6)}
        m04 = {s: self._m(self.M04, s, 0.945 + 0.0001 * (s % 2)) for s in range(1, 6)}
        E = KR.c4_esikler_hesapla(b0, m04, {"B0": {}, "m04": {}}, {"yeniden_kullanim": True})
        bek = {"val_blur": (0.96314, 0.00130, 0.00260, 0.96054), "weather_dev": (0.97198, 0.00152, 0.00303, 0.96895),
               "val_tilt": (0.98369, 0.00090, 0.00180, 0.98189), "val_db": (0.97614, 0.00068, 0.00136, 0.97478)}
        for d, (ref, sig, marj, alt) in bek.items():
            b = E["koruma_bilgi"][f"{d}_mAP50_95"]
            self.assertAlmostEqual(b["ref_m04_ort"], ref, places=5)
            self.assertAlmostEqual(b["sigma_havuz"], sig, places=5)
            self.assertAlmostEqual(b["marj"], marj, delta=1.2e-5)
            self.assertAlmostEqual(b["alt"], alt, delta=1.2e-5)
        self.assertAlmostEqual(E["genel_val_alt"], 0.97968, delta=1.2e-5)
        b = E["koruma_bilgi"]["val_olcek_mAP50_95"]
        self.assertEqual(b["marj"], 0.0010)  # SD küçük → taban
        self.assertEqual(E["futility"]["karar"], "DEVAM")
        s4 = st.mean(st.mean(self.B0[d]) for d in ("val_blur", "weather_dev", "val_tilt", "val_db"))
        self.assertAlmostEqual(s4, 0.97249, places=5)  # Ek F §6.2 4-dilim B0 ortalaması
        self.assertEqual(E["incele_olcek"], max(1.0, (0.995 - E["S_genis_ort"]["B0"]) / (0.995 - 0.96551)))
        self.assertAlmostEqual(E["incele_esik"], 0.0094 * E["incele_olcek"], places=12)

    def test_futility_ve_sef_karari(self):
        b0 = {s: self._m(self.B0, s, 0.991) for s in range(1, 6)}
        m04 = {s: self._m(self.M04, s, 0.992) for s in range(1, 6)}
        E = KR.c4_esikler_hesapla(b0, m04, {"B0": {}, "m04": {}}, {})
        self.assertEqual(E["futility"]["karar"], "SEF_KARARI_GEREKLI")
        Ea = KR.c4_esikler_hesapla(b0, m04, {"B0": {}, "m04": {}}, {}, sef_karari="a")
        self.assertEqual((Ea["futility"]["karar"], len(Ea["dilimler"])), ("DEVAM_4_DILIM", 4))
        self.assertIn("val_olcek_mAP50_95", Ea["koruma_alt"])  # koruma 5 dilimde kalır
        self.assertEqual(KR.c4_esikler_hesapla(b0, m04, {"B0": {}, "m04": {}}, {}, sef_karari="b")["futility"]["karar"],
                         "DUR")

    def test_r_karari(self):
        m = c4_metrik(1)
        m.update({"val_mAP50_95": 0.98030, "val_blur_mAP50_95": 0.9585, "weather_dev_mAP50_95": 0.9680})
        r = KR.c4_r_karari(m, "r")
        self.assertTrue(r["E_gecti"] and r["yeniden_kullanim"])
        m["val_mAP50_95"] = 0.9810
        r = KR.c4_r_karari(m, "r")
        self.assertTrue(r["E_gecti"])
        self.assertFalse(r["yeniden_kullanim"])
        m["val_mAP50_95"] = 0.9770
        self.assertFalse(KR.c4_r_karari(m, "r")["E_gecti"])


class Istatistik(unittest.TestCase):
    def _H(self, d):
        return {k: {s: 0.40 + v + 0.002 * ((s * 3) % 4) for s in O.C4_FINAL_SEEDLERI} for k, v in d.items()}

    def test_birincil_holm_atlama_s1(self):
        H = self._H({"B0": 0.0, "A": 0.006, "Bx": 0.001})
        for k, s in zip(H["A"], range(10)):
            H["A"][k] += 0.0003 * (s % 2)
        kim = {"B0": "k0", "A": "kA", "Bx": "kB"}
        r = KR.c4_birincil(H, {"A3": "A", "B2": "Bx"}, kim, {"A": {"gecti": True}}, m04_kimlik="kM")
        self.assertEqual(set(r["testler"]), {"H4_A", "H4_B"})
        self.assertEqual(r["holm_m"], 2)
        self.assertAlmostEqual(r["m4"], max(st.stdev(H["B0"].values()), 0.0021))
        self.assertEqual(r["testler"]["H4_B"]["karar"], "TUT")
        self.assertFalse(r["testler"]["H4_B"]["ajan_vs_ayarlayici_kaniti"])
        # Ş1: A3' finalisti m04 kimliğinde
        r = KR.c4_birincil(H, {"A3": "A", "B2": "Bx"}, {**kim, "A": "kM"}, {}, m04_kimlik="kM")
        self.assertIn("Ş1", r["testler"]["H4_B"]["etiket"])
        self.assertIn("ortak başlangıç", r["testler"]["H4_B"]["etiket"])
        # aynı politika → H4_A atlanır, Holm m = 1
        r = KR.c4_birincil(H, {"A3": "A", "B2": "Bx"}, {**kim, "Bx": "kA"}, {})
        self.assertEqual(r["testler"]["H4_A"]["karar"], "ATLANDI")
        self.assertEqual(r["holm_m"], 1)
        # A3' finalisti B0 → H4_B atlanır
        r = KR.c4_birincil(H, {"A3": "B0", "B2": "Bx"}, kim, {})
        self.assertEqual(r["testler"]["H4_B"]["karar"], "ATLANDI")
        # final koruma ihlali → TUT verilmez
        r = KR.c4_birincil(H, {"A3": "A", "B2": "Bx"}, kim, {"A": {"gecti": False}})
        self.assertTrue(r["testler"]["H4_B"]["karar"].startswith("TUT VERİLMEDİ"))
        # İNCELE (|D̄| > 0.030)
        H2 = self._H({"B0": 0.0, "A": 0.05, "Bx": 0.0})
        r = KR.c4_birincil(H2, {"A3": "A", "B2": "Bx"}, kim, {})
        self.assertIn("İNCELE", r["testler"]["H4_B"]["karar"])
        with self.assertRaises(ValueError):  # eksik seed uydurulmaz
            H3 = self._H({"B0": 0.0, "A": 0.006, "Bx": 0.0})
            H3["A"].pop(7)
            KR.c4_birincil(H3, {"A3": "A", "B2": "Bx"}, kim, {})

    def test_bilgilendiricilik(self):
        H = {"B0": {s: 0.45 for s in O.C4_FINAL_SEEDLERI}}
        r = KR.c4_bilgilendiricilik(H)
        self.assertTrue(r["dusuk_bilgilendiricilik"])
        self.assertIn("alan dışı", r["etiket"])
        self.assertFalse(KR.c4_bilgilendiricilik({"B0": {s: 0.6 for s in O.C4_FINAL_SEEDLERI}})["dusuk_bilgilendiricilik"])

    def test_grup_bootstrap(self):
        import numpy as np

        self.assertEqual(KR.c4_grup_anahtari("test__crpd_single__41_0002"), "41")
        self.assertEqual(KR.c4_grup_anahtari("test__crpd_multi__07_x_y.jpg"), "07")
        gt, preds_a, preds_b = {}, [], []
        rng = np.random.default_rng(0)
        for g in range(7):
            for i in range(6):
                iid = f"test__crpd_single__{g:02d}_{i:04d}"
                gt[iid] = [[10, 10, 50, 30]]
                preds_a.append({"image_id": iid, "bbox": [10, 10, 40, 20], "score": 0.9, "category_id": 1})
                kay = float(rng.uniform(0, 6))
                preds_b.append({"image_id": iid, "bbox": [10 + kay, 10, 40, 20], "score": 0.9, "category_id": 1})
        A = [KR.goruntu_eslesme(preds_a, gt)] * 2
        B = [KR.goruntu_eslesme(preds_b, gt)] * 2
        r = KR.grup_bootstrap(A, B, B_n=50)
        self.assertEqual(r["n_grup"], 7)
        self.assertGreater(r["nokta"], 0)
        self.assertLessEqual(r["ga95"][0], r["ga95"][1])

    def test_kuculme_anytime_ikincil(self):
        def x(v, d, g, ortak=False):
            return {"varyant": v, "anahtar": v, "karar": "ADAY" if g and d > 0 else "ÖLDÜR", "delta_T": d,
                    "koruma": {"gecti": g}, "sira": v, **({"ortak": True} if ortak else {})}
        tar = {"A3": [x("m04", 0.002, True, True)] + [x(f"A3_llm_c4_j0{i}", 0.001 * i, True) for i in range(1, 7)],
               "B2": [x("m04", 0.002, True, True)] + [x(f"B2_tune_c4_m0{i}", 0.001 * (i - 3), i != 3) for i in range(1, 7)]}
        a = KR.c4_anytime(tar)
        self.assertEqual(a["A3"]["n"], 8)
        self.assertEqual(a["A3"]["kesit_son"], 0.006)
        r = KR.c4_ikincil_guvenilirlik(tar)
        self.assertEqual(r["testler"]["R1"]["permutasyon"], 924)
        self.assertEqual(r["kollar"]["A3"]["n_politika"], 6)

    def test_maliyet(self):
        K = [dict(kosum("A3_llm_c4_j01", s, {**c4_metrik(s), "toplam_sn": 3600.0}, rejim="c4"), kuyruk="c4-tur1")
             for s in (1, 2)]
        K += [dict(kosum("B2_tune_c4_m01", s, {**c4_metrik(s), "toplam_sn": 3600.0}, rejim="c4"), kuyruk="c4-tur1")
              for s in (1, 2)]
        r = KR.c4_maliyet(K)
        self.assertAlmostEqual(r["u_olc_sa"], 1.0)
        self.assertTrue(r["u_olc_gt_095"])
        self.assertEqual(r["dusme_adimlari"][0]["dusen"], "D1")


class A3Istem(unittest.TestCase):
    def test_kuru_d2_ve_yasakli(self):
        with tempfile.TemporaryDirectory() as td:
            eski = O.A3_DIZINI, O.C4_ESIK_YOLU
            O.A3_DIZINI, O.C4_ESIK_YOLU = Path(td), Path(td) / "yok.json"
            try:
                for mod in ("c4", "c4_soguk"):
                    r = A3.c4_istem(1, mod, kuru=True)
                    self.assertTrue(r["denetim_gecti"], r["genel_ihlal"][:3])
                    self.assertEqual(r["sablon_sha256"], A3.SABLON_C4_SHA256_SABIT)
                    metin = (Path(td) / "c4_kuru" / f"{mod}_j01_istem_KURU.md").read_text(encoding="utf-8")
                    self.assertIn("⟨P0 SONRASI DOLDURULUR", metin)
                    self.assertIn("`close_mosaic` | ayrık (adım 1) | {0, 1, …, 25}", metin)
                    b = metin.split("## (b)")[1].split("Notlar:")[0]
                    self.assertEqual(b.count("| `"), 32)  # 32 boyut satırı
                    self.assertEqual(("0.17461" in metin), mod == "c4")  # m04 JSON yalnız sıcak varyantta
                    self.assertNotIn("FN", metin.split("----- HATA ANALİZİ BAŞI -----")[0])
                self.assertFalse((Path(td) / "turlar_c4").exists())
            finally:
                O.A3_DIZINI, O.C4_ESIK_YOLU = eski

    def test_yasakli_desenler_yakalar(self):
        for s in ("CCPD FN alt kümesi", "challenge", "CCPD2020", "HARİCİ test", "harici", "CRPD", "crpd_test", "onay",
                  "K5", "B2'", "B2_tune_m04", "m04", "Ç3", "Ç4", "çalışma 4", "Ek F", "test", "kol", "c4"):
            self.assertTrue(A3.yasakli_tara(s, A3.YASAKLI_C4_GENEL), s)
        for s in ("val_olcek", "S_genis", "close_mosaic", "başlangıç politikası", "B0"):
            self.assertFalse(A3.yasakli_tara(s, A3.YASAKLI_C4_GENEL), s)

    def test_yanit_ayristir_c4(self):
        r = A3.yanit_ayristir_c4(a3_yanit(2, kirp=True))
        self.assertTrue(r["gecerli"], r["hatalar"])
        self.assertEqual((r["politika"]["close_mosaic"], r["politika"]["flipud"], r["politika"]["motion_blur_k_max"]),
                         (25, 1.0, 11))
        self.assertEqual({k["boyut"] for k in r["kirpmalar"]}, {"close_mosaic", "flipud", "motion_blur_k_max"})
        p = AU.varsayilan_politika(S3)
        p.pop("close_mosaic")
        self.assertIn("eksik", A3.yanit_ayristir_c4("```json\n" + json.dumps(p) + "\n```")["hatalar"][0])
        p = {**AU.varsayilan_politika(S3), "close_mosaic": 7.5}
        self.assertEqual(A3.yanit_ayristir_c4("```json\n" + json.dumps(p) + "\n```")["politika"]["close_mosaic"], 7)
        # Ç3 ayrıştırıcısı değişmedi: uzay/3 anahtarı Ç3'te bilinmeyen
        self.assertIn("bilinmeyen", A3.yanit_ayristir("```json\n" + json.dumps(AU.varsayilan_politika(S3)) +
                                                      "\n```")["hatalar"][0])

    def test_uzay_tablosu_ortak(self):
        satir = [x for x in A3.c4_uzay_tablosu_md().splitlines()[2:]]
        self.assertEqual(len(satir), len(AU.ortak_uzay_sozlugu()))


class MekanikM9(unittest.TestCase):
    def setUp(self):
        self.o = C4Ortam()

    def tearDown(self):
        self.o.sil()

    def _k(self, rid):
        return O.kosum_oku(O.RUNS / rid)

    def test_m9(self):
        rid = self.o.kos(O.B0_C4_VARYANT, 1, O.ortak_komut(1, rejim="c4"))
        self.assertEqual(MK.c4_denetle(self._k(rid)), [])
        ay = O.RUNS / rid / "ul" / "train" / "args.yaml"
        ay.write_text(ay.read_text(encoding="utf-8").replace("close_mosaic: 10", "close_mosaic: 7"), encoding="utf-8")
        self.assertTrue(any("close_mosaic" in x for x in MK.c4_denetle(self._k(rid))))
        rid2 = self.o.kos(O.B0_C4_VARYANT, 2, O.ortak_komut(2, rejim="c4"))
        (O.RUNS / rid2 / "stdout.log").write_text("Closing dataloader mosaic\n\x1b[K       5/30  2.0G 1 1\n",
                                                  encoding="utf-8")
        self.assertTrue(any("olayı" in x for x in MK.c4_denetle(self._k(rid2))))
        m = c4_metrik(3)
        m.pop("val_olcek_mAP50_95")
        m["harici_mAP50"] = 0.3
        rid3 = self.o.kos(O.B0_C4_VARYANT, 3, O.ortak_komut(3, rejim="c4"), metrics=m)
        v = MK.c4_denetle(self._k(rid3))
        self.assertTrue(any("dilim anahtarı" in x for x in v) and any("harici_" in x for x in v))
        self.o.train.write_text("baska\n", encoding="utf-8")
        self.assertTrue(any("proxy_train_s0" in x for x in MK.c4_denetle(self._k(rid))))
        # Ç1 koşumuna M9 uygulanmaz
        rid4 = self.o.kos("baseline_proxy", 1, O.ortak_komut(1))
        self.assertFalse(MK.c4_kosumu_mu(self._k(rid4)))

    def test_d1_duman_politikasi(self):
        p = KU.c4_d1_politikasi()
        self.assertEqual((p["close_mosaic"], p["flipud"], p["bgr"], p["cutmix"], p["copy_paste"], p["mosaic"]),
                         (2, 0.5, 0.1, 0.2, 0.1, 1.0))
        f = AU.politika_dosyasi(p, surum=S3)
        self.assertEqual(len(O.politika_beklenen_etkin(f)), 8)
        yol = self.o.td / "d1.json"
        yol.write_text(json.dumps(f), encoding="utf-8")
        rid = self.o.kos("c4_duman_D1", 1, O.ortak_komut(1, aug_json=yol, ek_aug=True, rejim="c4_duman"))
        k = self._k(rid)
        self.assertEqual(k["rejim"], "duman")
        self.assertTrue(MK.c4_kosumu_mu(k))
        self.assertEqual(MK.kapanis_epoch((O.RUNS / rid / "stdout.log").read_text(encoding="utf-8")), [1])
        self.assertEqual(MK.c4_denetle(k), [])


class HariciKilit(unittest.TestCase):
    def test_rakip_kos_ve_kanca_sahte_yol(self):
        with tempfile.TemporaryDirectory() as td:
            kok = Path(td) / "data" / "yolo" / "crpd_test" / "images"
            kok.mkdir(parents=True)
            im = kok / "test__crpd_single__41_0002.jpg"
            im.write_bytes(b"x")
            lst = Path(td) / "lists" / "crpd_test.txt"
            lst.parent.mkdir()
            lst.write_text(str(im) + "\n", encoding="utf-8")
            masum = Path(td) / "lists" / "masum.txt"
            masum.write_text(str(im) + "\n", encoding="utf-8")
            self.assertIsNotNone(RK.harici_nedeni("x", lst))
            self.assertIsNotNone(RK.harici_nedeni("x", masum))  # içerik denetimi
            for bayrak in (False, True):
                with self.assertRaises(SystemExit) as cm:
                    RK.dilimleri_coz(argparse.Namespace(eval_listeler=f"masum={masum}", test_kilidi_ac=bayrak))
                self.assertIn("HARİCİ", str(cm.exception))
            # parametrik katman: CRPD deseni taşımayan sahte HARİCİ kökü
            sahte = Path(td) / "dis_veri" / "set1"
            sahte.mkdir(parents=True)
            (sahte / "a.jpg").write_bytes(b"x")
            liste2 = Path(td) / "l2.txt"
            liste2.write_text(str(sahte / "a.jpg") + "\n", encoding="utf-8")
            self.assertIsNone(HK.harici_nedeni("x", liste2, {"kokler": []}))
            self.assertIsNotNone(HK.harici_nedeni("x", liste2, {"kokler": [str(Path(td) / "dis_veri")]}))
            self.assertIsNotNone(HK.harici_nedeni("x", liste2, {"adlar": ["set1"]}))
            with self.assertRaises(SystemExit):
                HK.rakip_kos_kancasi(eval_listeler=f"y={liste2}", tanim={"kokler": [str(sahte)]})
            self.assertIsNotNone(HK.harici_nedeni("harici_x", None))
            self.assertIsNone(HK.harici_nedeni("val_olcek", "data/yolo/yaml/dev_val_olcek_s0.yaml"))


class HariciDegerlendir(unittest.TestCase):
    def setUp(self):
        self.o = C4Ortam()
        td = self.o.td
        kok = td / "data" / "yolo"
        (kok / "crpd_test" / "images").mkdir(parents=True)
        (kok / "lists").mkdir()
        (kok / "yaml").mkdir()
        satir = []
        for g in ("41", "42"):
            for i in range(3):
                p = kok / "crpd_test" / "images" / f"test__crpd_single__{g}_{i:04d}.jpg"
                p.write_bytes(b"x")
                satir.append(str(p))
        self.liste = kok / "lists" / "crpd_test.txt"
        self.liste.write_text("\n".join(satir) + "\n", encoding="utf-8")
        self.yaml = kok / "yaml" / "KILITLI_crpd_test.yaml"
        self.yaml.write_text(f"path: '{kok.as_posix()}'\ntrain: lists/x.txt\nval: lists/crpd_test.txt\n", encoding="utf-8")
        self.tanim = td / "harici_crpd.json"
        self.tanim.write_text(json.dumps({"kume": {"crpd_test": {"goruntu": 6, "plaka": 6,
                                                                 "liste_sha256": O.sha256_dosya(self.liste)}}}),
                              encoding="utf-8")
        self.runs = []
        for s in O.C4_FINAL_SEEDLERI:
            self.runs.append(self.o.kos(O.B0_C4_VARYANT, s, O.ortak_komut(s, rejim="c4")))
        fm = {r: {"anahtar": "B0", "seed": s, "roller": ["B0"],
                  "best_pt_sha256": O.sha256_dosya(O.RUNS / r / "ul" / "train" / "weights" / "best.pt")}
              for r, s in zip(self.runs, O.C4_FINAL_SEEDLERI)}
        O.atomik_json(O.C4_DONDURMA_YOLU, {"etap": "c4", "final_modeller": fm, "finalistler": {"A3": "B0", "B2": "B0"}})
        self.cagri = []

    def tearDown(self):
        self.o.sil()

    def _a(self, **k):
        d = dict(ac=True, dondurma=str(O.C4_DONDURMA_YOLU), yaml=str(self.yaml), tanim=str(self.tanim),
                 kume="crpd_test", batch_1920=8, batch_640=32, devam=None, metrics_out=None, progress_out=None)
        d.update(k)
        return argparse.Namespace(**d)

    def _fn(self, durdur_run=None, oom_ustu=4):
        def fn(model_pt, liste, data_kos, ayar, cikti, ad, izin=None):
            HD.izin_denetle(izin, "test")
            run = Path(model_pt).parents[3].name
            self.cagri.append((run, ayar["imgsz"], ayar["batch"]))
            if run == durdur_run:
                raise RuntimeError("kesinti")
            if ayar["imgsz"] == 1920 and ayar["batch"] > oom_ustu:
                raise HD.BellekYetmedi("OOM")
            v = 0.3 + 0.001 * int(run.split("_s")[-1]) + (0.05 if ayar["imgsz"] == 1920 else 0.0)
            return {"mAP50": v + 0.2, "mAP50_95": v, "precision": 0.9, "recall": 0.8, "n_degerlendirilen": 6,
                    "alt_kumeler": {"crpd_single": {"mAP50": v, "mAP50_95": v, "precision": 1, "recall": 1,
                                                    "n_goruntu": 6}}}
        return fn

    def test_izin_kilit_devam_muhur_oom(self):
        gt = lambda l, h: h.write_bytes(gzip.compress(b"{}"))  # noqa: E731
        with self.assertRaises(HD.HariciHatasi):
            HD.degerlendir(argparse.Namespace(**{**vars(self._a()), "ac": False}), runs=O.RUNS, dizin=O.HARICI_DIZINI)
        self.assertFalse((O.HARICI_DIZINI / "KILIT_c4.json").exists())
        with self.assertRaises(RuntimeError):  # 4. modelde kesinti
            HD.degerlendir(self._a(), runs=O.RUNS, dizin=O.HARICI_DIZINI, degerlendir_fn=self._fn(self.runs[3]),
                           on_ucus_fn=lambda: {"gecti": True}, gt_fn=gt)
        tamam = {r for r, _, _ in self.cagri if r != self.runs[3]}
        with self.assertRaises(HD.HariciHatasi):  # --devam olmadan ikinci çağrı RED
            HD.degerlendir(self._a(), runs=O.RUNS, dizin=O.HARICI_DIZINI, degerlendir_fn=self._fn(),
                           on_ucus_fn=lambda: {"gecti": True}, gt_fn=gt)
        self.cagri.clear()
        r = HD.degerlendir(self._a(devam="test kesintisi"), runs=O.RUNS, dizin=O.HARICI_DIZINI,
                           degerlendir_fn=self._fn(), on_ucus_fn=lambda: {"gecti": True}, gt_fn=gt)
        self.assertEqual(r["n_model"], 10)
        self.assertEqual(set(r["arizada_yeniden_kullanilan"]), tamam)  # tamamlanan model yeniden değerlendirilmedi
        self.assertFalse({x for x, _, _ in self.cagri} & tamam)
        H = json.loads((O.HARICI_DIZINI / "harici_sonuclari.json").read_text(encoding="utf-8"))
        A = H["modeller"][self.runs[5]]
        self.assertEqual(A["imgsz_1920"]["crpd_test"]["batch"], 4)  # OOM → 8'den 4'e
        self.assertEqual(A["imgsz_640"]["crpd_test"]["batch"], 32)
        self.assertGreater(A["imgsz_1920"]["crpd_test"]["mAP50_95"], A["imgsz_640"]["crpd_test"]["mAP50_95"])
        self.assertTrue(HD.muhur_dogrula(O.HARICI_DIZINI)["gecti"])
        k = json.loads((O.HARICI_DIZINI / "KILIT_c4.json").read_text(encoding="utf-8"))
        self.assertEqual((k["durum"], len(k["denemeler"])), ("BITTI", 2))
        with self.assertRaises(HD.HariciHatasi):  # mühürden sonra asla
            HD.degerlendir(self._a(devam="tekrar"), runs=O.RUNS, dizin=O.HARICI_DIZINI, degerlendir_fn=self._fn(),
                           on_ucus_fn=lambda: {"gecti": True}, gt_fn=gt)

    def test_kume_ve_kuru(self):
        Kh = HD.kume_hazirla(self.yaml, self.tanim, "crpd_test")
        self.assertEqual((Kh["n"], Kh["sorun"]), (6, []))
        bozuk = self.o.td / "t2.json"
        bozuk.write_text(json.dumps({"kume": {"crpd_test": {"goruntu": 7, "liste_sha256": "0" * 64}}}), encoding="utf-8")
        self.assertEqual(len(HD.kume_hazirla(self.yaml, bozuk, "crpd_test")["sorun"]), 2)
        ks = HD.kilit_sinamasi(self.liste, self.yaml)
        self.assertTrue(ks["gecti"], ks)
        with self.assertRaises(HD.HariciHatasi):
            HD.izin_denetle(None, "x")
        self.assertEqual(HD.alt_kume_anahtari("test__crpd_double__12_0001.jpg"), "crpd_double")


class OlcekDilim(unittest.TestCase):
    @staticmethod
    def _ad(i, w, h, b=30, pr=100):
        x1, y1 = 100, 200
        x2, y2 = x1 + w, y1 + h
        return f"ccpd_base/{i:07d}-90_90-{x1}&{y1}_{x2}&{y2}-{x2}&{y2}_{x1}&{y2}_{x1}&{y1}_{x2}&{y1}-0_0_0_0_0_0_0-{pr}-{b}.jpg"

    def _dunya(self, n=90000):
        val = [self._ad(i, 50 + (i % 400), 20 + (i % 97)) for i in range(n)]
        sira = CD.CY.sirala_seedli(val, 0)
        temiz = {"kirli_liste": val[:3], "kirli_havuz": {"val": 3},
                 "bolumler": {"val_sec_s0": sira[3:10003], "val5k_s0": sira[3:5003], "proxy_val_s0": sira[3:2003],
                              "val_blur_s0": sira[20000:22000], "val_tilt_s0": sira[22000:24000],
                              "val_db_s0": sira[24000:26000]}}
        onay = {"bolumler": {"onay_val_blur_s1": sira[30000:31000], "onay_weather_s1": ["ccpd_weather/x.jpg"],
                             "onay_val_s1": sira[31000:32000]}}
        L = {"val": val, "train": [self._ad(10 ** 6 + i, 60, 30) for i in range(10)], "test": []}
        L.update({t: [] for t in CD.CY.TEST_ALT})
        return L, temiz, onay

    def test_kural_ve_denetimler(self):
        L, temiz, onay = self._dunya()
        R = CD.dilim_uret(L, temiz, onay, sha1_fn=lambda r: "h" + r, test_sha1={"yok"})
        dev, onl = R["dev"]["val_olcek_s0"], R["onay"]["onay_olcek_s1"]
        self.assertEqual((len(dev), len(onl)), (2000, 4000))
        self.assertEqual(R["esikler"]["V_n"], 90000 - 3)
        self.assertFalse(set(dev) & set(onl))
        ok = set(onay["bolumler"]["onay_val_blur_s1"]) | set(onay["bolumler"]["onay_val_s1"])
        self.assertFalse(set(dev) & ok)
        for k in ("val_blur_s0", "val_tilt_s0", "val_db_s0", "val_sec_s0"):
            self.assertFalse(set(onl) & set(temiz["bolumler"][k]))
        q1, q2 = R["esikler"]["q_alt"], R["esikler"]["q_ust"]
        al = {r: CD.alan_ve_kutu(r)[0] for r in dev}
        self.assertTrue(all(v <= q1 or v >= q2 for v in al.values()))
        self.assertEqual(sum(v <= q1 for v in al.values()), 1000)
        R2 = CD.dilim_uret(L, temiz, onay, sha1_fn=lambda r: "h" + r, test_sha1=set())
        self.assertEqual(R2["dev"], R["dev"])  # deterministik
        with self.assertRaises(CD.DilimHatasi):  # testle bayt-özdeş → DUR
            CD.dilim_uret(L, temiz, onay, sha1_fn=lambda r: "AYNI", test_sha1={"AYNI"})
        L2, t2, o2 = self._dunya(n=30000)
        with self.assertRaises(CD.DilimHatasi):  # uçta aday < 3000 → DUR
            CD.dilim_uret(L2, t2, o2, sha1_fn=lambda r: "h", test_sha1=set())


# ═════════════ uçtan uca (sentetik Ç4 dünyası) ═════════════
class UctanUca(unittest.TestCase):
    def setUp(self):
        self.iz = parmak_izi()
        self.o = C4Ortam()

    def tearDown(self):
        self.o.sil()
        self.assertEqual(parmak_izi(), self.iz, "gerçek dosyalar değişti!")

    def test_muhursuz_durur(self):
        self.o.sil()
        self.o = C4Ortam(muhurlu=False)
        r, cikti = sessiz(KR.main, ["--calisma", "c4", "tarama"])
        self.assertEqual(r, 2)
        self.assertIn("MÜHÜRLENMEMİŞ", cikti)
        r, _ = sessiz(KU.main, ["c4-p0"])
        self.assertEqual(r[0], "SystemExit")
        self.assertEqual(sessiz(S.main, ["--calisma", "c4", "baslat"])[0], 2)

    def test_r_e_ihlali_ve_yenile(self):
        r, cikti = self.o.p0(r_val=0.9760, r_sbh=0.963)
        self.assertEqual(r, 4, cikti)
        self.assertFalse(O.C4_ESIK_YOLU.exists())
        self.o.sil()
        self.o = C4Ortam()
        r, cikti = self.o.p0(r_val=0.9812, r_sbh=0.9631)  # E geçer, yeniden kullanım YOK
        self.assertEqual(r, 5, cikti)
        self.assertEqual(sessiz(KU.main, ["c4-r-yenile"])[0], 0)
        L = self.o.satirlar("c4-r-yenile")
        self.assertEqual(sorted((x["varyant"], int(x["seed"])) for x in L if x["varyant"] != "k4_mekanik_kapi"),
                         sorted([("baseline_c4", s) for s in (2, 3, 4, 5)] + [("B2_tune_m04_c4", s) for s in range(1, 6)]))
        self.o.kos_kuyruk("c4-r-yenile")
        r, cikti = sessiz(KR.main, ["--calisma", "c4", "esikler"])
        self.assertEqual(r, 0, cikti)
        E = json.loads(O.C4_ESIK_YOLU.read_text(encoding="utf-8"))
        self.assertTrue(all(v.startswith("2026101") and "_c4_s" in v for v in E["kaynak_runlar"]["B0"].values()))
        self.assertFalse(E["r_karari"]["yeniden_kullanim"])

    def test_tam_akis(self):
        r, cikti = self.o.p0()
        self.assertEqual(r, 0, cikti)
        E = json.loads(O.C4_ESIK_YOLU.read_text(encoding="utf-8"))
        self.assertTrue(E["r_karari"]["yeniden_kullanim"])
        self.assertEqual(E["kaynak_runlar"]["m04"]["3"], O.C4_C1_M04_RUNLAR[3])
        self.assertEqual(len(E["koruma_alt"]), 5)
        # A3'-soğuk ve A3' turları; B2' sürücüsü
        for j in range(1, O.C4_TUR_SAYISI + 1):
            for mod, kom in (("c4", "c4-tur"), ("c4_soguk", "c4-soguk-tur")):
                ist = A3.c4_istem(j, mod)
                self.assertTrue(ist["denetim_gecti"])
                metin = (O.WS / ist["istem"]).read_text(encoding="utf-8") if not Path(ist["istem"]).is_absolute() else ""
                kd = A3.c4_kaydet(j, mod, self.o.yanit(a3_yanit(j, kirp=(j == 2)), f"y_{mod}_{j}.md"))
                self.assertTrue(kd["gecerli"])
                r, cikti = sessiz(KU.main, [kom, "--tur", str(j)])
                self.assertEqual(r, 0, cikti)
                L = self.o.kos_kuyruk(f"c4-soguk-tur{j}" if mod == "c4_soguk" else f"c4-tur{j}")
                if mod == "c4":
                    self.assertEqual([x["varyant"] for x in L],
                                     [O.a3c4_varyant(j), f"B2_tune_c4_m{j:02d}", O.a3c4_varyant(j), f"B2_tune_c4_m{j:02d}"])
                    self.assertEqual([int(x["seed"]) for x in L], [1, 1, 2, 2])
                    dz = S.Durum(O.B2_C4_DIZINI, O.B2_C4_ONEK, "c4").yukle()
                    S.oku(dz, O.RUNS, O.POLITIKA_KAYDI)
                A3.c4_oku(mod)
        dz = S.Durum(O.B2_C4_DIZINI, O.B2_C4_ONEK, "c4").yukle()
        self.assertEqual((dz.d["tohum"], dz.d["surum"], len(dz.d["mutasyonlar"])), (2, S3, 6))
        satirlar = (O.B2_C4_DIZINI / "tune" / "tune_results.ndjson").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(satirlar), 8)
        self.assertEqual(json.loads(satirlar[1])["hyperparameters"]["close_mosaic"], 8)  # satır 2 = m04
        for m in dz.d["mutasyonlar"]:
            p = json.loads((O.WS / m["politika"]).read_text(encoding="utf-8")) if not Path(m["politika"]).is_absolute() \
                else json.loads(Path(m["politika"]).read_text(encoding="utf-8"))
            self.assertEqual(p["_surum"], S3)
            self.assertTrue(0 <= p["close_mosaic"] <= 25)
        # istem tur 2: tur 1 geri beslemesi + kırpma notu
        t2 = A3.c4_durum_oku("c4")["turlar"]["2"]["istem"]
        metin = Path(t2).read_text(encoding="utf-8") if Path(t2).is_absolute() else (O.WS / t2).read_text(encoding="utf-8")
        self.assertIn("### Tur 1", metin)
        self.assertIn("S_genis", metin)
        # tarama
        r, cikti = sessiz(KR.main, ["--calisma", "c4", "tarama"])
        self.assertEqual(r, 0, cikti)
        tar = json.loads((O.SONUCLAR / "k4-c4-tarama.json").read_text(encoding="utf-8"))
        self.assertEqual(set(tar), {"A3", "B2", "A3s"})
        self.assertTrue(tar["A3"][0]["ortak"] and tar["B2"][0]["anahtar"] == "m04")
        dogA3 = [x["anahtar"] for x in sorted((x for x in tar["A3"] if x["sonuc"] == "DOĞRULAMAYA"),
                                               key=lambda x: x["sira_no"])]
        self.assertEqual(dogA3, [O.a3c4_varyant(5), O.a3c4_varyant(3)])
        b2_m03 = next(x for x in tar["B2"] if x["anahtar"] == "B2_tune_c4_m03")
        self.assertIn("val_olcek", b2_m03["neden"])  # val_olcek koruması öldürdü
        self.assertTrue(all("W" in x for x in tar["A3"] if "delta_T" in x))
        r, cikti = sessiz(KR.main, ["--calisma", "c4", "tarama", "--rol", "ajan"])
        self.assertEqual(set(json.loads((O.SONUCLAR / "k4-c4-tarama-ajan.json").read_text(encoding="utf-8"))), {"A3"})
        # doğrulama
        r, cikti = sessiz(KU.main, ["c4-dogrulama"])
        self.assertEqual(r, 0, cikti)
        self.o.kos_kuyruk("c4-dogrulama")
        self.assertEqual(sessiz(KR.main, ["--calisma", "c4", "dogrulama"])[0], 0)
        dg = json.loads((O.SONUCLAR / "k4-c4-dogrulama.json").read_text(encoding="utf-8"))
        self.assertEqual(dg["A3"]["finalist"], O.a3c4_varyant(5))
        self.assertIn(dg["B2"]["finalist"], ("B2_tune_c4_m02", "B2_tune_c4_m04"))
        # final
        r, cikti = sessiz(KU.main, ["c4-final"])
        self.assertEqual(r, 0, cikti)
        L = self.o.kos_kuyruk("c4-final")
        self.assertEqual(len(L), 28)  # A3' 10 + B2' 10 + B0 s6–s13 8 (B0 s4,s5 Ç1'den)
        r, cikti = sessiz(KR.main, ["--calisma", "c4", "final"])
        fr = json.loads((O.SONUCLAR / "k4-c4-final.json").read_text(encoding="utf-8"))
        self.assertEqual(fr["durum"], "TAMAM", fr.get("eksik"))
        self.assertIn("kuculme", fr["politikalar"][O.a3c4_varyant(5)])
        r, cikti = sessiz(KR.main, ["--calisma", "c4", "dondur"])
        self.assertEqual(r, 0, cikti)
        dz_ = json.loads(O.C4_DONDURMA_YOLU.read_text(encoding="utf-8"))
        self.assertEqual(len(dz_["final_modeller"]), 30)
        self.assertEqual(sessiz(KR.main, ["--calisma", "c4", "dondur"])[0], 0)  # aynı → dokunmaz
        # HARİCİ (sahte değerlendirme) + istatistik
        td = self.o.td / "crpd"
        (td / "crpd_test" / "images").mkdir(parents=True)
        sat = []
        for i in range(4):
            p = td / "crpd_test" / "images" / f"test__crpd_single__4{i}_0001.jpg"
            p.write_bytes(b"x")
            sat.append(str(p))
        lst = td / "crpd_test.txt"
        lst.write_text("\n".join(sat) + "\n", encoding="utf-8")
        yml = td / "KILITLI_crpd_test.yaml"
        yml.write_text(f"path: '{td.as_posix()}'\ntrain: x.txt\nval: crpd_test.txt\n", encoding="utf-8")
        tan = td / "tanim.json"
        tan.write_text(json.dumps({"kume": {"crpd_test": {"goruntu": 4, "liste_sha256": O.sha256_dosya(lst)}}}),
                       encoding="utf-8")
        fm = dz_["final_modeller"]

        def fn(model_pt, liste, data_kos, ayar, cikti, ad, izin=None):
            HD.izin_denetle(izin, "t")
            run = Path(model_pt).parents[3].name
            key, s = fm[run]["anahtar"], int(fm[run]["seed"])
            v = 0.45 + (0.01 if key.startswith("A3") else 0.004 if key != "B0" else 0.0) + 0.001 * (s % 3)
            v += 0.0 if ayar["imgsz"] == 1920 else -0.2
            return {"mAP50": v + 0.1, "mAP50_95": v, "precision": 1.0, "recall": 1.0, "n_degerlendirilen": 4,
                    "alt_kumeler": {"crpd_single": {"mAP50": v, "mAP50_95": v, "precision": 1, "recall": 1,
                                                    "n_goruntu": 4}}}
        a = argparse.Namespace(ac=True, dondurma=str(O.C4_DONDURMA_YOLU), yaml=str(yml), tanim=str(tan), kume="crpd_test",
                               batch_1920=8, batch_640=32, devam=None, metrics_out=None, progress_out=None)
        HD.degerlendir(a, runs=O.RUNS, dizin=O.HARICI_DIZINI, degerlendir_fn=fn, on_ucus_fn=lambda: {"gecti": True},
                       gt_fn=lambda l, h: h.write_bytes(gzip.compress(b"{}")))
        r, cikti = sessiz(KR.main, ["--calisma", "c4", "istatistik"])
        self.assertEqual(r, 0, cikti)
        H = json.loads((O.HARICI_DIZINI / "c4_istatistik.json").read_text(encoding="utf-8"))["birincil_8_1"]
        self.assertIn("1920", H["aile"])
        self.assertEqual(set(H["testler"]), {"H4_A", "H4_B"})
        self.assertGreater(H["testler"]["H4_B"]["ort"], 0)
        self.assertFalse(H["bilgilendiricilik"]["dusuk_bilgilendiricilik"])  # B0 mAP50 ≈ 0.55
        self.assertIn("imgsz_640", H["ikincil_betimsel"])
        self.assertIn("crpd_single@1920", H["ikincil_betimsel"])
        Y = json.loads((O.SONUCLAR / "c4-istatistik.json").read_text(encoding="utf-8"))
        self.assertIn("ablasyon_A3s", Y)
        self.assertNotIn("harici_sonuclari", json.dumps(Y)[:0])
        self.assertEqual(Y["ikincil_I2"]["testler"]["R1"]["permutasyon"], 924)
        self.assertEqual(Y["anytime"]["A3"]["n"], 8)
        self.assertEqual(Y["anytime"]["A3s"]["n"], 7)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    unittest.main()
