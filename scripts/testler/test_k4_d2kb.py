# -*- coding: utf-8 -*-
"""Çalışma 3 (D2k-b, hipotezler/K4-protokol-ek-E-calisma3.md) araçlarının testleri — SENTETİK, CPU, GPU/veri yok.
(Ç3, Ek E — deney-gelistirici, 2026-10-11)

Gerçek runs/, kuyruk/, sonuclar/, varyantlar/ dosyalarına YAZMAZ: k4_ortak yollarını geçici dizine yamalar (politika kaydı
geçici KOPYA; A3 dizini geçici). Ç1/Ç2 dosyalarının ve gerçek Ç3 dosyalarının sha256'sı testten önce/sonra karşılaştırılır.
Kullanım: env/.venv/Scripts/python.exe -I scripts/testler/test_k4_d2kb.py -v
"""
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
import k4_karar as KR  # noqa: E402
import k4_kuyruk_uret as KU  # noqa: E402
import k4_mekanik_kapi as MK  # noqa: E402
import k4_ortak as O  # noqa: E402
import onay_degerlendir as OD  # noqa: E402
import surucu as S  # noqa: E402
import surucu_a3 as A3  # noqa: E402
from k4_sahte import kosum, metrik, run_dizini_yaz  # noqa: E402

# Test boyunca DEĞİŞMEMESİ gereken gerçek dosyalar (Ç1, Ç2, Ç3 ön-kayıtlı girdiler)
KORUNAN = [O.POLITIKA_KAYDI, WS / "varyantlar" / "B2_tune" / "durum.json", WS / "varyantlar" / "B2_tune_d2k" / "durum.json",
           WS / "sonuclar" / "d2k-esikler.json", WS / "sonuclar" / "k4-d2k-tarama.json",
           WS / "sonuclar" / "k4-d2k-istatistik.json", WS / "sonuclar" / "k4-istatistik.json",
           WS / "varyantlar" / "H08_doz_d2k" / "secim.json", WS / "varyantlar" / "A3_llm" / "istem.md",
           WS / "sonuclar" / "hata-analizi.md", WS / "varyantlar" / "B1_rastgele_d2kb" / "SHA256SUMS",
           *[WS / "varyantlar" / "B1_rastgele_d2kb" / f"politika_{k:02d}.json" for k in (8, 9, 10, 11)],
           WS / "varyantlar" / "A3_llm" / "durum.json", WS / "sonuclar" / "d2kb-esikler.json",
           WS / "varyantlar" / "B2_tune_d2kb" / "durum.json"]


def parmak_izi():
    return {str(p): (O.sha256_dosya(p) if p.exists() else None) for p in KORUNAN}


# ───────────── sentetik D2k-b dünyası ─────────────
B0_SBH = {1: 0.9150, 2: 0.9185, 3: 0.92017, 4: 0.9170, 5: 0.9195}
DELTA = {"j01": 0.004, "j02": -0.002, "j03": 0.006, "j04": 0.003, "j05": 0.008, "j06": 0.001,
         "m01": 0.001, "m02": 0.003, "m03": -0.010, "m04": 0.005, "m05": -0.002, "m06": 0.0005}
KORUMA_IHLAL = {"m03"}  # + bütün B1 politikaları
A3_POL = {1: {"motion_blur_p": 0.3}, 2: {"sis_p": 0.25, "sis_yogunluk_max": 0.6},
          3: {"alt_ornek_buyut_p": 0.3, "gauss_blur_p": 0.2}, 4: {"dikey_olcek_p": 0.2},
          5: {"motion_blur_p": 0.35, "alt_ornek_buyut_p": 0.3, "sis_p": 0.2}, 6: {"jpeg_p": 0.2, "jpeg_kalite_alt": 30}}


def b0_metrik(s: int, sbh=None) -> dict:
    sbh = B0_SBH[s] if sbh is None else sbh
    j = (s - 3) * 0.0005
    w = sbh + 0.005
    return metrik(blur=2 * sbh - w, weather=w, val=0.935 + j, tilt=0.938 + j, db=0.925 + j, map50=0.989,
                  egitim_sure_sn=600.0)


def politika_metrik(varyant: str, s: int) -> dict:
    kol, pid = KR.kol_bul(varyant)
    if kol == "B0":
        return b0_metrik(s)
    d = -0.030 if kol == "B1" else DELTA[pid]
    gurultu = 0.0004 * ((s * 7 + len(varyant)) % 3 - 1)
    ihlal = kol == "B1" or pid in KORUMA_IHLAL
    m = b0_metrik(s, B0_SBH[s] + d + gurultu)
    off = -0.02 if ihlal else 0.0003 + 0.05 * d  # val de politikaya bağlı (beklenti kapısı plasebo denetimi)
    for k in ("val_mAP50_95", "val_tilt_mAP50_95", "val_db_mAP50_95"):
        m[k] += off
    return m


def a3_yanit(j: int, kirp=False) -> str:
    p = AU.varsayilan_politika(O.V2)
    p.update(A3_POL[j])
    if kirp:
        p.update({"motion_blur_p": 0.9, "motion_blur_k_max": 12, "hsv_h": -0.2})
    return f"Önerim aşağıda.\n```json\n{json.dumps(p, indent=1)}\n```\nGerekçe: sentetik test yanıtı (tur {j}).\n"


def sessiz(fn, *a, **k):
    buf = io.StringIO()
    with redirect_stdout(buf):
        try:
            r = fn(*a, **k)
        except SystemExit as e:
            r = ("SystemExit", str(e))
    return r, buf.getvalue()


class D2kbOrtam:
    """k4_ortak yollarını geçici dizine yamalar; gerçek dosyalara yazılmaz. B1_D2KB_DIZINI YAMALANMAZ (gerçek k08–k11
    dosyaları yalnız okunur; parmak izi testte sınanır)."""
    YAMA = ("RUNS", "SONUCLAR", "KUYRUK_DIZINI", "POLITIKA_KAYDI", "ONAY_DIZINI", "D2K_ESIK_YOLU", "B2_D2K_DIZINI",
            "D2KB_ESIK_YOLU", "B2_D2KB_DIZINI", "A3_DIZINI")

    def __init__(self):
        self.td = Path(tempfile.mkdtemp(prefix="k4_d2kb_test_"))
        self.eski = {k: getattr(O, k) for k in self.YAMA}
        kayit = self.td / "k4_politikalar.json"
        shutil.copy(O.POLITIKA_KAYDI, kayit)
        # (c4 uyarlaması, deney-gelistirici 2026-10-12) Gerçek Ç3 tamamlandığı için kayıtta A3_llm_jNN_d2kb girdileri var;
        # sentetik A3 akışı bunları sıfırdan üretir → geçici KOPYADAN çıkarılır (gerçek kayıt değişmez).
        _k = json.loads(kayit.read_text(encoding="utf-8"))
        _k["politikalar"] = {v: r for v, r in _k["politikalar"].items()
                             if not (v.startswith(O.A3_ONEK) and v.endswith(O.D2KB_SONEK))}
        kayit.write_text(json.dumps(_k, ensure_ascii=False, indent=2), encoding="utf-8")
        yeni = dict(RUNS=self.td / "runs", SONUCLAR=self.td / "sonuclar", KUYRUK_DIZINI=self.td / "kuyruk",
                    POLITIKA_KAYDI=kayit, ONAY_DIZINI=self.td / "sonuclar" / "onay",
                    D2K_ESIK_YOLU=self.td / "sonuclar" / "d2k-esikler.json", B2_D2K_DIZINI=self.td / "B2_tune_d2k",
                    D2KB_ESIK_YOLU=self.td / "sonuclar" / "d2kb-esikler.json", B2_D2KB_DIZINI=self.td / "B2_tune_d2kb",
                    A3_DIZINI=self.td / "A3_llm")
        for k, v in yeni.items():
            setattr(O, k, v)
        for d in ("runs", "kuyruk", "sonuclar", "A3_llm"):
            (self.td / d).mkdir()
        self.n = 0
        self.gunluk = []

    def satirlar(self, ad):
        return [json.loads(x) for x in (O.KUYRUK_DIZINI / f"{ad}.jsonl").read_text(encoding="utf-8").splitlines()
                if x.strip()]

    def kos_satir(self, satir, kuyruk, rc=0):
        self.n += 1
        v, s, komut = satir["varyant"], int(satir["seed"]), satir["komut"]
        aug = O._arg(komut, "--aug-json")
        etkin = None
        if aug and "--ek-aug" in komut:
            etkin = O.politika_beklenen_etkin(json.loads(Path(aug).read_text(encoding="utf-8")))
        rid = f"20261012-{self.n:06d}_{v}_s{s}"
        rd = run_dizini_yaz(O.RUNS, rid, v, s, politika_metrik(v, s) if rc == 0 else None, rc=rc, komut=komut,
                            etkin=etkin, kuyruk=kuyruk,
                            baslangic=f"2026-10-12T{self.n // 3600:02d}:{(self.n // 60) % 60:02d}:{self.n % 60:02d}",
                            best_pt=rid.encode())
        r = O.rejim_bul(komut)
        if r in ("d2k", "d2kb"):
            sd = int(O._arg(komut, "--alt-kume-seed"))
            (rd / "alt_kume.json").write_text(json.dumps({"n": 2000, "alt_kume_seed": sd,
                                                          "sha256": ("b" if sd == 1 else "a") * 64}), encoding="utf-8")
        return rid

    def kos_kuyruk(self, ad):
        L = [x for x in self.satirlar(ad) if x["varyant"] != "k4_mekanik_kapi"]
        for x in L:
            self.kos_satir(x, ad)
        self.gunluk.append((ad, [(x["varyant"], int(x["seed"])) for x in L]))
        return L

    def b2_oku(self):
        dz = S.Durum(O.B2_D2KB_DIZINI, O.B2_D2KB_ONEK, "d2kb").yukle()
        S.oku(dz, O.RUNS, O.POLITIKA_KAYDI)
        return dz

    def p0(self):
        for s in O.D2KB_P0_SEEDLERI:
            self.kos_satir(O.kuyruk_satiri(O.B0_D2KB_VARYANT, s, O.ortak_komut(s, rejim="d2kb")), "k4-d2kb-p0")
        r, cikti = sessiz(KR.main, ["--calisma", "d2kb", "esikler"])
        assert r == 0, cikti
        return json.loads(O.D2KB_ESIK_YOLU.read_text(encoding="utf-8"))

    def yanit_dosyasi(self, metin, ad="yanit.md"):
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


def esik_sozlugu(sbh=None):
    b0 = {s: b0_metrik(s, None if sbh is None else sbh[s]) for s in O.D2KB_P0_SEEDLERI}
    return KR.d2kb_esikler_hesapla(b0, {s: f"r_b0_s{s}" for s in O.D2KB_P0_SEEDLERI})


# ───────────── rejim / adlar ─────────────
class RejimD2kb(unittest.TestCase):
    def test_komut_d2k_arti_alt_kume_seed_1(self):
        """Ek E §1: d2kb komutu = d2k komutu, TEK fark --alt-kume-seed 1 (Ç2: 0)."""
        b, d = O.ortak_komut(3, rejim="d2kb"), O.ortak_komut(3, rejim="d2k")
        self.assertEqual(len(b), len(d))
        fark = [(i, x, y) for i, (x, y) in enumerate(zip(b, d)) if x != y]
        self.assertEqual(len(fark), 1)
        i, x, y = fark[0]
        self.assertEqual((b[i - 1], x, y), ("--alt-kume-seed", "1", "0"))
        self.assertEqual(O.rejim_bul(b), "d2kb")
        self.assertEqual(O.rejim_bul(d), "d2k")
        for r in ("proxy", "duman", "d2k", "tam", "d2kb"):
            self.assertEqual(O.rejim_bul(O.ortak_komut(1, rejim=r)), r)

    def test_gercek_kosumlar_rejim_regresyonu(self):
        """Gerçek runs/ (yalnız okuma): Ç2 adlı bütün koşumlar d2k, Ç1/duman koşumları eski rejimde; d2kb'ye kayan yok."""
        K = O.kosumlari_tara(O.RUNS)
        for k in K:
            if O.d2k_adi_mi(k["varyant"]):
                self.assertEqual(k["rejim"], "d2k", k["run_id"])
            if O.calisma_adi(k["varyant"]) != "d2kb":
                self.assertNotEqual(k["rejim"], "d2kb", k["run_id"])

    def test_kol_bul_adlar(self):
        for v, b in (("baseline_d2kb", ("B0", "B0")), ("A3_llm_j01_d2kb", ("ajan", "j01")),
                     ("A3_llm_j06_d2kb", ("ajan", "j06")), ("B1_rs_k06_d2kb", ("B1", "k06")),
                     ("B1_rs_k11_d2kb", ("B1", "k11")), ("B2_tune_d2kb_m01", ("B2", "m01"))):
            self.assertEqual(KR.kol_bul(v), b, v)
            self.assertTrue(O.d2kb_adi_mi(v), v)
            self.assertFalse(O.d2k_adi_mi(v), v)
            self.assertEqual(O.calisma_adi(v), "d2kb")
        for v, b in (("baseline_d2k", ("B0", "B0")), ("H01_altornek_d2k", ("ajan", "H01")),
                     ("B1_rs_k00_d2k", ("B1", "k00")), ("B2_tune_d2k_m01", ("B2", "m01")),
                     ("baseline_proxy", ("B0", "B0")), ("B1_rs_k03", ("B1", "k03")), ("B2_tune_m04", ("B2", "m04")),
                     ("A3_llm_j01", (None, None)), ("A3_llm_j01_d2k", (None, None)), ("B2_tune_d2kbx_m01", (None, None))):
            self.assertEqual(KR.kol_bul(v), b, v)
            self.assertFalse(O.d2kb_adi_mi(v), v)
        self.assertEqual(O.a3_varyant(3), "A3_llm_j03_d2kb")
        self.assertEqual(O.b1_d2kb_varyant(11), "B1_rs_k11_d2kb")

    def test_tablolar_ayri(self):
        K = [kosum("H01_altornek", 1, metrik()), kosum("baseline_d2k", 1, metrik(), rejim="d2k"),
             kosum("baseline_d2kb", 1, metrik(), rejim="d2kb"), kosum("A3_llm_j01_d2kb", 1, metrik(), rejim="d2kb"),
             kosum("B2_tune_d2kb_m01", 1, metrik(), rejim="d2kb"), kosum("B2_tune_d2k_m01", 1, metrik(), rejim="d2k")]
        self.assertEqual(sorted(KR.tablo_kur(K, "d2kb")), ["A3_llm_j01_d2kb", "B2_tune_d2kb_m01", "baseline_d2kb"])
        self.assertEqual(sorted(KR.tablo_kur(K, "d2k")), ["B2_tune_d2k_m01", "baseline_d2k"])
        self.assertEqual(sorted(KR.tablo_kur(K, "proxy")), ["H01_altornek"])
        for v, r in (("A3_llm_j01_d2kb", "d2k"), ("baseline_d2k", "d2kb"), ("B1_rs_k06_d2kb", "proxy")):
            with self.assertRaises(ValueError):
                KR.tablo_kur([kosum(v, 1, metrik(), rejim=r)], r)


# ───────────── M8 ─────────────
class MekanikM8d2kb(unittest.TestCase):
    def setUp(self):
        self.td = Path(tempfile.mkdtemp())
        self.kayit = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8"))

    def tearDown(self):
        shutil.rmtree(self.td, ignore_errors=True)

    def _k(self, rid, rejim="d2kb", alt=None):
        rd = run_dizini_yaz(self.td, rid, {"d2kb": "baseline_d2kb", "d2k": "baseline_d2k"}[rejim], 1, metrik(),
                            komut=O.ortak_komut(1, rejim=rejim))
        if alt is not None:
            (rd / "alt_kume.json").write_text(json.dumps(alt), encoding="utf-8")
        return O.kosum_oku(rd)

    def test_m8_d2kb(self):
        ok = {"n": 2000, "alt_kume_seed": 1, "sha256": "b" * 64}
        D = MK.kosum_denetle
        self.assertEqual(D(self._k("a", alt=ok), self.kayit, {}, alt_kume_ref="b" * 64, alt_kume_ref_d2k="a" * 64), [])
        self.assertTrue(any("M8 d2kb" in x and "yok" in x for x in D(self._k("b"), self.kayit, {})))
        self.assertTrue(any("beklenen 2000/1" in x for x in D(self._k("c", alt={**ok, "alt_kume_seed": 0}), self.kayit, {})))
        self.assertTrue(any("referans" in x for x in D(self._k("d", alt=ok), self.kayit, {}, alt_kume_ref="c" * 64)))
        # Ç2 alt kümesiyle AYNI sha → ihlal (Ek E §0 yeni veri)
        v = D(self._k("e", alt=ok), self.kayit, {}, alt_kume_ref="b" * 64, alt_kume_ref_d2k="b" * 64)
        self.assertTrue(any("Ç2 (d2k) alt kümesiyle AYNI" in x for x in v), v)

    def test_m8_d2k_degismedi(self):
        ok0 = {"n": 2000, "alt_kume_seed": 0, "sha256": "a" * 64}
        self.assertEqual(MK.kosum_denetle(self._k("f", "d2k", ok0), self.kayit, {}, alt_kume_ref="a" * 64), [])
        self.assertTrue(any("beklenen 2000/0" in x for x in
                            MK.kosum_denetle(self._k("g", "d2k", {**ok0, "alt_kume_seed": 1}), self.kayit, {})))

    def test_refler(self):
        for rid, rejim, alt in (("20261010-000001_baseline_d2k_s1", "d2k", {"n": 2000, "alt_kume_seed": 0, "sha256": "a" * 64}),
                                ("20261012-000001_baseline_d2kb_s1", "d2kb", {"n": 2000, "alt_kume_seed": 1, "sha256": "b" * 64})):
            rd = run_dizini_yaz(self.td, rid, "baseline_" + rejim, 1, metrik(), komut=O.ortak_komut(1, rejim=rejim))
            (rd / "alt_kume.json").write_text(json.dumps(alt), encoding="utf-8")
        self.assertEqual(MK.alt_kume_refleri("d2kb", self.td), {"alt_kume_ref": "b" * 64, "alt_kume_ref_d2k": "a" * 64})
        self.assertEqual(MK.alt_kume_refleri("d2k", self.td), {"alt_kume_ref": "a" * 64})
        self.assertEqual(MK.alt_kume_refleri("proxy", self.td), {})


# ───────────── eşikler ve istatistik ─────────────
class EsiklerIstatistik(unittest.TestCase):
    def test_esikler_d2k_formuluyle_ayni(self):
        b0 = {s: b0_metrik(s) for s in O.D2KB_P0_SEEDLERI}
        Eb = KR.d2kb_esikler_hesapla(b0, {s: f"r{s}" for s in b0})
        Ec = KR.d2k_esikler_hesapla(b0, {s: f"r{s}" for s in b0})
        for k in ("S_bh", "S_bh_ort", "S_bh_sd", "koruma_alt", "map50_alt", "incele_olcek", "metrikler", "mod", "N",
                  "tarama_seedleri", "dogrulama_seedleri", "b0_runlar"):
            self.assertEqual(Eb[k], Ec[k], k)
        self.assertEqual((Eb["ek_e_sha256"], Eb["calisma"], Eb["rejim"], Eb["b0_varyant"], Eb["alt_kume_seed"]),
                         (O.EK_E_SHA256, "d2kb", "d2kb", "baseline_d2kb", 1))
        self.assertNotIn("ek_c_sha256", Eb)
        self.assertIsNone(Eb["m3"])
        self.assertGreater(Eb["incele_olcek"], 1.0)  # Ek C-1 formülü: tavan payı büyük
        self.assertAlmostEqual(Eb["incele_olcek"], (0.995 - st.mean(B0_SBH.values())) / (0.995 - 0.96551), places=12)
        self.assertEqual(Eb["futility"]["karar"], "DEVAM")
        self.assertEqual(esik_sozlugu({s: 0.962 for s in O.D2KB_P0_SEEDLERI})["futility"]["karar"], "DUR")
        C = KR.Calisma.d2kb(json.loads(json.dumps(Eb)))
        self.assertEqual((C.ad, C.rejim, C.b0_varyant, C.sabit_mod, C.onek), ("d2kb", "d2kb", "baseline_d2kb", "B",
                                                                              "k4-d2kb-"))

    def test_birincil_h3(self):
        b0 = {s: 0.920 + 0.001 * s for s in range(1, 6)}
        S_ = {"baseline_d2kb": b0, "A3_llm_j05_d2kb": {s: b0[s] + 0.004 + 0.0002 * (s % 2) for s in b0},
              "B2_tune_d2kb_m04": {s: b0[s] + 0.0015 for s in b0}}
        fin = {"ajan": "A3_llm_j05_d2kb", "B1": "B0", "B2": "B2_tune_d2kb_m04"}
        r = KR.d2kb_birincil(S_, fin)
        self.assertEqual(set(r["testler"]), {"H3_A", "H3_B", "H3_C"})
        self.assertAlmostEqual(r["m3"], 0.0021)  # SD 0.00158 < taban
        ref = KR.d2k_birincil(S_, fin, b0_varyant="baseline_d2kb")
        for a, b in (("H3_A", "H2_A"), ("H3_B", "H2_B"), ("H3_C", "H2_C")):
            for k in ("p", "p_holm", "anlamli", "ort", "t", "df", "n"):
                self.assertEqual(r["testler"][a][k], ref["testler"][b][k], (a, k))
        self.assertEqual(r["testler"]["H3_C"]["rakip"], "baseline_d2kb")
        self.assertTrue(r["testler"]["H3_A"]["anlamli"])
        b0g = {s: 0.920 + 0.003 * s for s in range(1, 6)}
        r3 = KR.d2kb_birincil({"baseline_d2kb": b0g}, {"ajan": "B0", "B1": "B0", "B2": "B0"})
        self.assertIn("atlandi", r3["testler"]["H3_A"])
        self.assertAlmostEqual(r3["m3"], st.stdev(b0g.values()))

    def test_ikincil_h3(self):
        def x(v, d, gecti):
            return {"varyant": v, "karar": "ADAY" if gecti and d > 0 else "ÖLDÜR", "delta_T": d,
                    "koruma": {"gecti": gecti}}
        tar = {"ajan": [x(f"A3_llm_j0{i}_d2kb", 0.004 + 0.001 * i, True) for i in range(1, 7)],
               "B1": [x(f"B1_rs_k{k:02d}_d2kb", -0.03, False) for k in range(6, 12)],
               "B2": [x(f"B2_tune_d2kb_m0{i}", 0.001 * (i - 3), i != 3) for i in range(1, 7)]}
        r = KR.d2kb_ikincil(tar)
        self.assertEqual(set(r["testler"]), {"H3_R1", "H3_R2", "H3_R3", "H3_R4"})
        self.assertEqual(r["testler"]["H3_R2"]["permutasyon"], 924)
        self.assertEqual(r["testler"]["H3_R1"]["karsilastirma"], "A3 > B2")
        ref = KR.d2k_ikincil(tar)
        for a in ("R1", "R2", "R3", "R4"):
            self.assertEqual(r["testler"][f"H3_{a}"]["p_holm"], ref["testler"][f"H2_{a}"]["p_holm"])
        self.assertIsNone(KR.d2kb_ikincil({"ajan": [{"varyant": "A3_llm_j01_d2kb", "karar": "BEKLİYOR"}], "B1": [],
                                           "B2": []})["testler"])


# ───────────── A3: yanıt ayrıştırma / kırpma ─────────────
class A3Ayristirma(unittest.TestCase):
    def test_gecerli_ve_kirpma(self):
        r = A3.yanit_ayristir(a3_yanit(1, kirp=True))
        self.assertTrue(r["gecerli"], r["hatalar"])
        p = r["politika"]
        self.assertEqual((p["motion_blur_p"], p["motion_blur_k_max"], p["hsv_h"]), (0.5, 11, 0.0))
        k = {x["boyut"]: x for x in r["kirpmalar"]}
        self.assertEqual(set(k), {"motion_blur_p", "motion_blur_k_max", "hsv_h"})
        self.assertEqual((k["motion_blur_p"]["tur"], k["motion_blur_k_max"]["tur"], k["hsv_h"]["tur"]),
                         ("aralik_disi", "izgara_disi", "aralik_disi"))
        self.assertEqual(AU.dogrula(p, O.V2), p)
        r2 = A3.yanit_ayristir(a3_yanit(2))
        self.assertTrue(r2["gecerli"])
        self.assertEqual(r2["kirpmalar"], [])
        q = AU.varsayilan_politika(O.V2)
        q.update({"jpeg_kalite_alt": 99, "motion_blur_k_max": 1})
        r3 = A3.yanit_ayristir("```json\n" + json.dumps(q) + "\n```")
        self.assertEqual((r3["politika"]["jpeg_kalite_alt"], r3["politika"]["motion_blur_k_max"]), (75, 5))

    def test_gecersiz(self):
        p = AU.varsayilan_politika(O.V2)
        blok = "```json\n" + json.dumps(p) + "\n```"
        self.assertFalse(A3.yanit_ayristir("json yok")["gecerli"])
        self.assertFalse(A3.yanit_ayristir(blok + "\n" + blok)["gecerli"])           # iki blok
        self.assertFalse(A3.yanit_ayristir("```json\n{bozuk\n```")["gecerli"])
        self.assertFalse(A3.yanit_ayristir("```json\n[1, 2]\n```")["gecerli"])
        q = dict(p)
        q.pop("sis_p")
        self.assertIn("eksik", A3.yanit_ayristir("```json\n" + json.dumps(q) + "\n```")["hatalar"][0])
        q = {**p, "flipud": 0.1}
        self.assertIn("bilinmeyen", A3.yanit_ayristir("```json\n" + json.dumps(q) + "\n```")["hatalar"][0])
        q = {**p, "mosaic": True}
        self.assertFalse(A3.yanit_ayristir("```json\n" + json.dumps(q) + "\n```")["gecerli"])
        q = {**p, "mosaic": "0.5"}
        self.assertFalse(A3.yanit_ayristir("```json\n" + json.dumps(q) + "\n```")["gecerli"])
        r = A3.yanit_ayristir("```json\n" + json.dumps({**p, "_not": "x"}) + "\n```")
        self.assertTrue(r["gecerli"])
        self.assertEqual(r["yok_sayilan"], ["_not"])


# ───────────── A3: istem ve yasaklı-dizgi denetimi ─────────────
class A3Istem(unittest.TestCase):
    def setUp(self):
        self.iz = parmak_izi()
        self.o = D2kbOrtam()
        self.E = self.o.p0()

    def tearDown(self):
        self.o.sil()
        self.assertEqual(parmak_izi(), self.iz, "gerçek dosyalar değişti!")

    def test_istem_tur1_icerik_ve_denetim(self):
        r = A3.istem(1)
        yol = O.A3_DIZINI / "turlar" / "j01_istem.md"
        metin = yol.read_text(encoding="utf-8")
        self.assertEqual(r["sha256"], O.sha256_dosya(yol))
        self.assertEqual((O.A3_DIZINI / "turlar" / "j01_istem.md.sha256").read_text(encoding="utf-8").split()[0],
                         r["sha256"])
        ha = O.HATA_ANALIZI.read_text(encoding="utf-8").rstrip("\n")
        self.assertIn(ha, metin)                                 # (c) AYNEN
        self.assertNotIn("ŞABLON BAŞLIĞI", metin)                # bakım yorumu istemde yok
        for b in AU.tanim(O.V2).uzay:                            # (b) 27 boyut
            self.assertIn(f"`{b.ad}`", metin)
        self.assertIn(f"{self.E['koruma_alt']['val_mAP50_95']:.5f}", metin)  # (d) eşikler
        self.assertIn(f"{B0_SBH[1]:.5f}", metin)                 # (d) B0 s1 S_bh
        self.assertIn("Henüz önceki tur yok", metin)             # (e)
        genel = metin.replace(ha, "")
        self.assertEqual(A3.yasakli_tara(genel, A3.YASAKLI_GENEL), [])
        self.assertEqual(A3.yasakli_tara(ha, A3.YASAKLI_HATA_ANALIZI), [])
        iz = r["izinli_hata_analizi_eslesmeleri"]
        self.assertGreater(iz["test"], 0)   # istisna gerçekten kullanılıyor (belgeli)
        self.assertGreater(iz["onay"], 0)
        d = A3.durum_oku()
        self.assertTrue(d["turlar"]["1"]["denetim"]["gecti"])
        self.assertTrue(d["turlar"]["1"]["denetim"]["hata_analizi_istisnasi"]["bayt_bayt_ayni"])
        self.assertEqual(A3.istem(1)["sha256"], r["sha256"])     # deterministik / idempotent
        # B0'ın diğer seed'leri ve rakip kollar istemde yok
        self.assertNotIn(f"{B0_SBH[3]:.5f}", metin)

    def test_yasakli_dizgi_ihlalinde_dur(self):
        eski = A3.uzay_tablosu_md
        for sizinti in ("B2_tune_d2kb_m01 politikası", "onay sonucu", "test kümesi", "H03 kartı", "Ç2 sonucu", "B1 kolu"):
            A3.uzay_tablosu_md = lambda s=sizinti: eski() + "\n" + s
            try:
                with self.assertRaises(A3.A3Hatasi) as c:
                    A3.istem(1)
                self.assertIn("BİLGİ SIZINTISI", str(c.exception))
            finally:
                A3.uzay_tablosu_md = eski
            self.assertFalse((O.A3_DIZINI / "turlar" / "j01_istem.md").exists(), sizinti)
            ih = json.loads((O.A3_DIZINI / "turlar" / "j01_istem_IHLAL.json").read_text(encoding="utf-8"))
            self.assertTrue(ih["denetim"]["genel_ihlal"])
        # hata analizi bloğuna Ç2/Ç3 sonucu karışsa yakalanır (istisna yalnız meşru kelimeler için)
        self.assertTrue(A3.yasakli_tara("... B2_tune_d2k_m04 ...", A3.YASAKLI_HATA_ANALIZI))
        self.assertTrue(A3.yasakli_tara("... H09 ...", A3.YASAKLI_HATA_ANALIZI))
        self.assertTrue(A3.yasakli_tara("... S_onay ...", A3.YASAKLI_HATA_ANALIZI))
        self.assertEqual(A3.yasakli_tara("test listelerine dokunulmadı; onay seti önerisi", A3.YASAKLI_HATA_ANALIZI), [])

    def test_hata_analizi_degisirse_dur(self):
        eski = A3.HATA_ANALIZI_SHA256
        A3.HATA_ANALIZI_SHA256 = "0" * 64
        try:
            with self.assertRaises(A3.A3Hatasi):
                A3.istem(1)
        finally:
            A3.HATA_ANALIZI_SHA256 = eski

    def test_sablon_degisirse_dur(self):
        self.assertEqual(A3.SABLON_SHA256_SABIT, O.sha256_dosya(O.A3_SABLON))  # sabitli şablon = dosya
        eski = A3.SABLON_SHA256_SABIT
        A3.SABLON_SHA256_SABIT = "0" * 64
        try:
            with self.assertRaises(A3.A3Hatasi) as c:
                A3.istem(1)
            self.assertIn("şablonu değişmiş", str(c.exception))
        finally:
            A3.SABLON_SHA256_SABIT = eski

    def test_sira_ve_geri_besleme(self):
        with self.assertRaises(A3.A3Hatasi):
            A3.istem(2)                                          # tur 1 politikası yok
        A3.istem(1)
        A3.kaydet(1, self.o.yanit_dosyasi(a3_yanit(1)))
        with self.assertRaises(A3.A3Hatasi) as c:
            A3.istem(2)                                          # tur 1 sonucu yok (geri besleme zorunlu)
        self.assertIn("sonucu yok", str(c.exception))


class A3Kaydet(unittest.TestCase):
    def setUp(self):
        self.iz = parmak_izi()
        self.o = D2kbOrtam()
        self.o.p0()
        A3.istem(1)

    def tearDown(self):
        self.o.sil()
        self.assertEqual(parmak_izi(), self.iz)

    def test_iki_gecersiz_sonra_b0_yedek(self):
        with self.assertRaises(A3.A3Hatasi):
            A3.kaydet(1, b0_yedek=True)                          # önce iki geçersiz deneme gerekir
        with self.assertRaises(A3.A3Hatasi) as c:
            A3.kaydet(1, self.o.yanit_dosyasi("bozuk yanıt", "y1.md"))
        self.assertIn("BİR kez yeniden", str(c.exception))
        with self.assertRaises(A3.A3Hatasi) as c:
            A3.kaydet(1, self.o.yanit_dosyasi("```json\n{}\n```", "y2.md"))
        self.assertIn("--b0-yedek", str(c.exception))
        with self.assertRaises(A3.A3Hatasi):
            A3.kaydet(1, self.o.yanit_dosyasi(a3_yanit(1), "y3.md"))  # üçüncü deneme yok
        r = A3.kaydet(1, b0_yedek=True)
        self.assertTrue(r["b0_yedek"])
        kayit = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8"))["politikalar"]["A3_llm_j01_d2kb"]
        pol = json.loads((O.WS / kayit["yol"]).read_text(encoding="utf-8"))
        self.assertEqual(pol["_politika"], AU.varsayilan_politika(O.V2))
        self.assertTrue(kayit["b0_yedek"])
        T = O.A3_DIZINI / "turlar"
        for f in ("j01_yanit.md", "j01_yanit.md.sha256", "j01_yanit_2.md", "j01_arac.json", "j01_arac_2.json"):
            self.assertTrue((T / f).exists(), f)
        d = A3.durum_oku()
        self.assertEqual([x["gecerli"] for x in d["turlar"]["1"]["denemeler"]], [False, False])

    def test_gecerli_kayit_ve_arac(self):
        ar = self.o.td / "arac.json"
        ar.write_text(json.dumps([{"ad": "Read"}]), encoding="utf-8")
        with self.assertRaises(A3.A3Hatasi) as c:
            A3.kaydet(1, self.o.yanit_dosyasi(a3_yanit(1), "y1.md"), arac_kaydi=ar)
        self.assertIn("araç", str(c.exception))
        with self.assertRaises(A3.A3Hatasi):
            A3.kaydet(1, self.o.yanit_dosyasi(a3_yanit(1), "y2.md"), model="baska-model")
        r = A3.kaydet(1, self.o.yanit_dosyasi(a3_yanit(1, kirp=True), "y3.md"))
        self.assertEqual(r["deneme"], 2)
        self.assertEqual(len(r["kirpmalar"]), 3)
        k = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8"))["politikalar"]["A3_llm_j01_d2kb"]
        self.assertEqual(k["sha256"], O.sha256_dosya(O.WS / k["yol"]))
        self.assertEqual(k["kol"], "A3")
        self.assertEqual(len(k["kirpmalar"]), 3)
        self.assertTrue(k["ek_aug_gerek"])
        with self.assertRaises(A3.A3Hatasi):
            A3.kaydet(1, self.o.yanit_dosyasi(a3_yanit(1), "y4.md"))  # politika zaten kayıtlı
        arac = json.loads((O.A3_DIZINI / "turlar" / "j01_arac_2.json").read_text(encoding="utf-8"))
        self.assertEqual(arac["arac_cagrilari"], [])


# ───────────── kuyruk ─────────────
class KuyrukD2kb(unittest.TestCase):
    def setUp(self):
        self.iz = parmak_izi()
        self.o = D2kbOrtam()

    def tearDown(self):
        self.o.sil()
        self.assertEqual(parmak_izi(), self.iz)

    def test_p0_ve_tur1_donusum(self):
        self.assertEqual(sessiz(KU.main, ["d2kb-p0"])[0], 0)
        L = self.o.satirlar("k4-d2kb-p0")
        self.assertEqual([(r["varyant"], r["seed"]) for r in L],
                         [("baseline_d2kb", str(s)) for s in range(1, 6)] + [("k4_mekanik_kapi", "0")])
        for r in L[:5]:
            self.assertEqual(O.rejim_bul(r["komut"]), "d2kb")
            self.assertEqual(O._arg(r["komut"], "--alt-kume-seed"), "1")
        self.o.kos_kuyruk("k4-d2kb-p0")
        self.assertEqual(sessiz(KR.main, ["--calisma", "d2kb", "esikler"])[0], 0)
        # A3 politikası yokken: gerçek yazım reddedilir ve B2 isteği açılmaz
        r, _ = sessiz(KU.main, ["d2kb-tur", "--tur", "1"])
        self.assertEqual(r[0], "SystemExit")
        self.assertIn("A3 tur 1 politikası yok", r[1])
        self.assertFalse(O.B2_D2KB_DIZINI.exists())
        self.assertFalse((O.KUYRUK_DIZINI / "k4-d2kb-tur1.jsonl").exists())
        # kuru: uyarı + A3'süz plan, iz bırakmaz
        r, cikti = sessiz(KU.main, ["d2kb-tur", "--tur", "1", "--kuru"])
        self.assertEqual(r, 0)
        self.assertIn("UYARI (kuru)", cikti)
        self.assertIn("B1_rs_k06_d2kb", cikti)
        self.assertIn("B2_tune_d2kb_m01", cikti)
        self.assertFalse(O.B2_D2KB_DIZINI.exists())
        A3.istem(1)
        A3.kaydet(1, self.o.yanit_dosyasi(a3_yanit(1)))
        self.assertEqual(sessiz(KU.main, ["d2kb-tur", "--tur", "1"])[0], 0)
        L = self.o.satirlar("k4-d2kb-tur1")
        self.assertEqual([(r["varyant"], r["seed"]) for r in L],
                         [("A3_llm_j01_d2kb", "1"), ("B1_rs_k06_d2kb", "1"), ("B2_tune_d2kb_m01", "1"),
                          ("A3_llm_j01_d2kb", "2"), ("B1_rs_k06_d2kb", "2"), ("B2_tune_d2kb_m01", "2"),
                          ("k4_mekanik_kapi", "0")])
        for r in L[:-1]:
            self.assertEqual(O.rejim_bul(r["komut"]), "d2kb")
            self.assertEqual((r["kural"], r["zaman_siniri_dk"], r["asama"]), (O.D2KB_KURAL, O.D2KB_ZAMAN_DK, 2))
        self.assertEqual(L[0]["hipotez"], "A3")
        dz = S.Durum(O.B2_D2KB_DIZINI, O.B2_D2KB_ONEK, "d2kb").yukle()
        self.assertEqual((dz.d["tohum"], dz.d["mod"]), (1, "B"))
        h = [json.loads(x) for x in dz.tune_file.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(h[0]["fitness"], B0_SBH[1])            # geçmiş 1. satır = B0 d2kb s1
        B = json.loads((O.KUYRUK_DIZINI / "k4-d2kb-tur1.beklenti.json").read_text(encoding="utf-8"))
        self.assertIn(O.EK_E_SHA256[:12], B["_aciklama"])
        self.assertEqual(sessiz(KU.main, ["d2kb-tur", "--tur", "1"])[0][0], "SystemExit")  # ikinci kez yazılmaz

    def test_b2_tohum_1_tohum_0dan_farkli(self):
        """Ek E §3.1: Ç3 B2 Generator'ı tohum 1; aynı B0 geçmişiyle tohum 0 (Ç2) farklı ilk mutasyon verir."""
        self.o.p0()
        dz1 = S.Durum(O.B2_D2KB_DIZINI, O.B2_D2KB_ONEK, "d2kb")
        S.baslat(dz1)
        h1 = S.gercek_mutate(dz1)
        dz0 = S.Durum(self.o.td / "tohum0", O.B2_D2KB_ONEK, "d2kb")
        S.baslat(dz0)
        dz0.d["tohum"] = 0
        h0 = S.gercek_mutate(dz0)
        self.assertNotEqual(h1, h0)
        dz1b = S.Durum(self.o.td / "tohum1b", O.B2_D2KB_ONEK, "d2kb")
        S.baslat(dz1b)
        self.assertEqual(S.gercek_mutate(dz1b), h1)              # tekrarlanabilir


# ───────────── uçtan uca sentetik Ç3 ─────────────
def uctan_uca(o: D2kbOrtam, yazdir=False) -> dict:
    def adim(ad, fn, *a):
        r, cikti = sessiz(fn, *a)
        if yazdir:
            print(f"\n$ {ad}\n{cikti.strip()[:3000]}")
        return r, cikti

    out = {}
    out["p0"] = adim("k4_kuyruk_uret.py d2kb-p0", KU.main, ["d2kb-p0"])[0]
    o.kos_kuyruk("k4-d2kb-p0")
    out["esikler"] = adim("k4_karar.py --calisma d2kb esikler", KR.main, ["--calisma", "d2kb", "esikler"])[0]
    for j in range(1, 7):
        out[f"istem{j}"] = adim(f"surucu_a3.py istem --tur {j}", A3.main, ["istem", "--tur", str(j)])[0]
        if j == 2:  # bir geçersiz yanıt → aynı istemle yeniden
            out["gecersiz2"] = adim("surucu_a3.py kaydet --tur 2 (geçersiz)", A3.main,
                                    ["kaydet", "--tur", "2", "--yanit", str(o.yanit_dosyasi("JSON yok", "g2.md"))])[0]
        out[f"kaydet{j}"] = adim(f"surucu_a3.py kaydet --tur {j}", A3.main,
                                 ["kaydet", "--tur", str(j), "--yanit", str(o.yanit_dosyasi(a3_yanit(j, kirp=(j == 1)),
                                                                                           f"y{j}.md"))])[0]
        out[f"tur{j}"] = adim(f"k4_kuyruk_uret.py d2kb-tur --tur {j}", KU.main, ["d2kb-tur", "--tur", str(j)])[0]
        o.kos_kuyruk(f"k4-d2kb-tur{j}")
        o.b2_oku()
        out[f"oku{j}"] = adim("surucu_a3.py oku", A3.main, ["oku"])[0]
    out["tarama"] = adim("k4_karar.py --calisma d2kb tarama", KR.main, ["--calisma", "d2kb", "tarama"])[0]
    out["dogrulama_kuyruk"] = adim("k4_kuyruk_uret.py d2kb-dogrulama", KU.main, ["d2kb-dogrulama"])[0]
    o.kos_kuyruk("k4-d2kb-dogrulama")
    out["dogrulama"] = adim("k4_karar.py --calisma d2kb dogrulama", KR.main, ["--calisma", "d2kb", "dogrulama"])[0]
    out["e1"] = adim("k4_kuyruk_uret.py d2kb-e1", KU.main, ["d2kb-e1"])[0]
    o.kos_kuyruk("k4-d2kb-e1")
    out["anytime"] = adim("k4_karar.py --calisma d2kb anytime", KR.main, ["--calisma", "d2kb", "anytime"])[0]
    out["dondur"] = adim("k4_karar.py --calisma d2kb dondur", KR.main, ["--calisma", "d2kb", "dondur"])[0]
    dz = O.SONUCLAR / "k4-d2kb-dondurma.json"
    harita = {k["run_id"]: (k["varyant"], k["seed"]) for k in O.kosumlari_tara(O.RUNS)}
    liste = o.td / "lists"
    liste.mkdir()
    b = {}
    for ad in OD.ONAY_DILIMLERI:
        b[ad] = [f"ccpd_base/{ad}_{i:03d}.jpg" for i in range(3)]
        (liste / f"{ad}.txt").write_text("\n".join(f"C:/x/{ad}/images/ccpd_base__{Path(x).name}" for x in b[ad]) + "\n",
                                         encoding="utf-8")
    oj = o.td / "onay.json"
    oj.write_text(json.dumps({"bolumler": b}), encoding="utf-8")

    def fn(model_pt, lst, data_kos, ayar, cikti, ad):
        v, s = harita[model_pt.parent.parent.parent.parent.name]
        kol, pid = KR.kol_bul(v)
        d = 0.0 if kol == "B0" else DELTA.get(pid, -0.03) * 0.8
        x = 0.925 + 0.0015 * s + d + (0.0003 if ad == "onay_weather_s1" else 0.0)
        return {"mAP50": 0.99, "mAP50_95": x, "precision": 1.0, "recall": 1.0, "predictions": None}
    out["onay"] = OD.degerlendir("d2kb", dz, runs=O.RUNS, onay_dizini=O.ONAY_DIZINI, liste_dizini=liste, onay_json=oj,
                                 beklenen_sha=O.sha256_dosya(oj), degerlendir_fn=fn,
                                 on_ucus_fn=lambda: {"gecti": True, "fark": 0.0}, gt_fn=lambda l, h: h.write_bytes(b"gt"))
    out["istatistik"] = adim("k4_karar.py --calisma d2kb istatistik", KR.main, ["--calisma", "d2kb", "istatistik"])[0]
    out["gunluk"] = o.gunluk
    return out


class UctanUca(unittest.TestCase):
    def setUp(self):
        self.iz = parmak_izi()
        self.o = D2kbOrtam()

    def tearDown(self):
        self.o.sil()
        self.assertEqual(parmak_izi(), self.iz, "gerçek dosyalar değişti!")

    def test_tam_akis(self):
        r = uctan_uca(self.o)
        for k in (["p0", "esikler"] + [f"{a}{j}" for j in range(1, 7) for a in ("istem", "kaydet", "tur", "oku")]
                  + ["tarama", "dogrulama_kuyruk", "dogrulama", "e1", "anytime", "dondur", "istatistik"]):
            self.assertEqual(r[k], 0, (k, r[k]))
        self.assertEqual(r["gecersiz2"], 2)
        G = dict(r["gunluk"])
        for j in range(1, 7):
            self.assertEqual(G[f"k4-d2kb-tur{j}"],
                             [(O.a3_varyant(j), 1), (O.b1_d2kb_varyant(5 + j), 1), (f"B2_tune_d2kb_m{j:02d}", 1),
                              (O.a3_varyant(j), 2), (O.b1_d2kb_varyant(5 + j), 2), (f"B2_tune_d2kb_m{j:02d}", 2)])
        self.assertEqual(sum(len(L) for a, L in G.items() if a.startswith("k4-d2kb-tur")), 36)  # Ek E §6: tarama 36
        d = A3.durum_oku()
        self.assertEqual(d["turlar"]["2"]["politika"]["deneme"], 2)
        self.assertEqual(len(d["turlar"]["1"]["politika"]["kirpmalar"]), 3)
        self.assertTrue(all(d["turlar"][str(j)]["degerlendirme"]["durum"] == "TAMAM" for j in range(1, 7)))
        g5 = d["turlar"]["5"]["degerlendirme"]
        dl = [O.s_bh(politika_metrik("A3_llm_j05_d2kb", s)) - B0_SBH[s] for s in (1, 2)]
        self.assertAlmostEqual(g5["delta_T"], st.mean(dl), places=12)
        # istem j geri besleme içerir: tur 6 isteminde tur 1–5'in Δ̄_T'si var, kendi tur sonucu yok
        i6 = (O.A3_DIZINI / "turlar" / "j06_istem.md").read_text(encoding="utf-8")
        for j in range(1, 6):
            self.assertIn(f"### Tur {j}", i6)
            self.assertIn(f"Δ̄_T = {d['turlar'][str(j)]['degerlendirme']['delta_T']:+.5f}", i6)
        self.assertNotIn("### Tur 6", i6)
        self.assertIn("izinli kümeye çekildi", i6)               # tur 1 kırpması geri bildirildi
        for j in range(1, 7):
            self.assertTrue(d["turlar"][str(j)]["denetim"]["gecti"])
        tar = json.loads((O.SONUCLAR / "k4-d2kb-tarama.json").read_text(encoding="utf-8"))
        self.assertEqual({k: len(v) for k, v in tar.items()}, {"ajan": 6, "B1": 6, "B2": 6})
        self.assertEqual(sorted(x["varyant"] for x in tar["ajan"] if x["sonuc"] == "DOĞRULAMAYA"),
                         ["A3_llm_j03_d2kb", "A3_llm_j05_d2kb"])
        dg = json.loads((O.SONUCLAR / "k4-d2kb-dogrulama.json").read_text(encoding="utf-8"))
        self.assertEqual({k: v["finalist"] for k, v in dg.items()},
                         {"ajan": "A3_llm_j05_d2kb", "B1": "B0", "B2": "B2_tune_d2kb_m04"})
        dzm = json.loads((O.SONUCLAR / "k4-d2kb-dondurma.json").read_text(encoding="utf-8"))
        self.assertEqual((dzm["etap"], dzm["e1_eksik"]), ("d2kb", []))
        self.assertTrue((O.ONAY_DIZINI / "KILIT_d2kb.json").exists())
        self.assertTrue((O.ONAY_DIZINI / "d2kb" / "MUHUR.json").exists())
        ist = json.loads((O.SONUCLAR / "k4-d2kb-istatistik.json").read_text(encoding="utf-8"))
        T = ist["birincil_5_1"]["testler"]
        self.assertEqual(set(T), {"H3_A", "H3_B", "H3_C"})
        self.assertEqual(T["H3_A"]["n"], 5)
        self.assertEqual((T["H3_B"]["rakip"], T["H3_C"]["rakip"]), ("B2_tune_d2kb_m04", "baseline_d2kb"))
        self.assertIn("m3", ist["birincil_5_1"])
        I = ist["ikincil_5_2"]
        self.assertEqual(set(I["testler"]), {"H3_R1", "H3_R2", "H3_R3", "H3_R4"})
        self.assertEqual({k: v["n_politika"] for k, v in I["kollar"].items()}, {"ajan": 6, "B1": 6, "B2": 6})
        for ad in G:  # mekanik kapı (M1–M8) Ç3 kuyruklarında temiz
            s_, oz = MK.kuyruk_denetle(ad, O.RUNS)
            self.assertEqual(oz["ihlal"], 0, (ad, [x for x in s_ if x["ihlal"]]))
        self.assertEqual(KR._tablo("sef", "d2k"), {})            # Ç2 bağlamı Ç3 koşumlarını görmez
        self.assertEqual(KR._tablo("sef", "proxy"), {})
        self.assertEqual(sessiz(KR.main, ["--calisma", "d2kb", "h08"])[0], 2)  # H08/H09 YOK
        import subprocess  # beklenti kapısı (gerçek beklenti_kontrol.py) P0 ve tur 1 aşama 2'de geçer
        for ad in ("k4-d2kb-p0", "k4-d2kb-tur1"):
            p = subprocess.run([sys.executable, str(O.SKILL_SCRIPTS / "beklenti_kontrol.py"), "--kok", str(self.o.td),
                                "--kuyruk", ad, "--asama", "2"], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(p.returncode, 0, (ad, p.stdout[-1500:], p.stderr[-800:]))

    def test_futility_dur(self):
        eski = dict(B0_SBH)
        B0_SBH.update({s: 0.962 for s in B0_SBH})
        try:
            sessiz(KU.main, ["d2kb-p0"])
            self.o.kos_kuyruk("k4-d2kb-p0")
            self.assertEqual(sessiz(KR.main, ["--calisma", "d2kb", "esikler"])[0], 0)
            self.assertEqual(sessiz(KR.main, ["--calisma", "d2kb", "tarama"])[0], 4)
            self.assertEqual(sessiz(KU.main, ["d2kb-tur", "--tur", "1"])[0][0], "SystemExit")
            self.assertEqual(sessiz(A3.main, ["istem", "--tur", "1"])[0], 2)
            self.assertFalse(O.B2_D2KB_DIZINI.exists())
        finally:
            B0_SBH.clear()
            B0_SBH.update(eski)


# ───────────── gerçek P0 kuyruğu (YALNIZ okuma) ─────────────
class P0KuyrukDosyasi(unittest.TestCase):
    def test_icerik(self):
        p = O.KUYRUK_DIZINI / "k4-d2kb-p0.jsonl"
        if not p.exists():
            self.skipTest("k4-d2kb-p0 henüz üretilmedi")
        L = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        V = json.loads((O.KUYRUK_DIZINI / "k4-d2k-p0.jsonl").read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual([(r["varyant"], r["seed"]) for r in L],
                         [("baseline_d2kb", str(s)) for s in range(1, 6)] + [("k4_mekanik_kapi", "0")])
        for i, r in enumerate(L[:5]):
            self.assertEqual(list(r), list(V))
            k = r["komut"]
            self.assertEqual(O.rejim_bul(k), "d2kb")
            ref = json.loads((O.KUYRUK_DIZINI / "k4-d2k-p0.jsonl").read_text(encoding="utf-8").splitlines()[i])["komut"]
            fark = [(a, b) for a, b in zip(k, ref) if a != b]
            self.assertEqual(fark, [("1", "0")])                 # Ç2 P0 satırıyla tek fark: alt küme tohumu
            self.assertEqual((r["asama"], r["gpu_zorunlu"], r["kural"], r["zaman_siniri_dk"]),
                             (2, True, O.D2KB_KURAL, O.D2KB_ZAMAN_DK))
        self.assertEqual((L[5]["asama"], L[5]["gpu_zorunlu"], L[5]["komut"][-3]), (3, False, "k4-d2kb-p0"))
        B = json.loads((O.KUYRUK_DIZINI / "k4-d2kb-p0.beklenti.json").read_text(encoding="utf-8"))
        self.assertEqual(set(B["asama"]), {"2", "3"})
        self.assertIn(O.EK_E_SHA256[:12], B["_aciklama"])


class GercekB1Dosyalari(unittest.TestCase):
    def test_k08_k11_ayni_akis(self):
        """k08–k11 dosyaları rastgele_arama.politikalar_uret(12, 0, uzay/2) akışının devamı; k00–k07 Ç1 ile birebir."""
        pols = KU.b1_d2kb_politikalari()
        for k in (8, 9, 10, 11):
            p = O.B1_D2KB_DIZINI / f"politika_{k:02d}.json"
            if not p.exists():
                self.skipTest("d2kb-kaydet henüz koşulmadı")
            self.assertEqual(json.loads(p.read_text(encoding="utf-8"))["_politika"], pols[k])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    unittest.main(verbosity=2)
