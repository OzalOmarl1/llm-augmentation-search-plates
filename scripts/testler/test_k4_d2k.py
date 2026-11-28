# -*- coding: utf-8 -*-
"""Çalışma 2 (D2k, hipotezler/K4-protokol-ek-C-calisma2.md) araçlarının testleri — SENTETİK, CPU, GPU/veri yok.
(Ç2, Ek C — deney-gelistirici, 2026-10-10)

Gerçek runs/, kuyruk/, sonuclar/, varyantlar/ dosyalarına YAZMAZ: uçtan uca test k4_ortak yollarını geçici dizine
yamalar (politika kaydı geçici KOPYA). Ç1 dosyalarının sha256'sı testten önce/sonra karşılaştırılır.
Kullanım: env/.venv/Scripts/python.exe -I scripts/testler/test_k4_d2k.py -v
"""
import io
import json
import os
import shutil
import stat
import statistics as st
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(WS / "scripts"), str(Path(__file__).resolve().parent), str(WS / "varyantlar" / "B2_tune"),
                str(WS / "varyantlar" / "_ortak")]
import k4_karar as KR  # noqa: E402
import k4_kartlar as KK  # noqa: E402
import k4_kuyruk_uret as KU  # noqa: E402
import k4_mekanik_kapi as MK  # noqa: E402
import k4_ortak as O  # noqa: E402
import onay_degerlendir as OD  # noqa: E402
import surucu as S  # noqa: E402
from k4_sahte import kosum, metrik, run_dizini_yaz  # noqa: E402

# Ç1 dosyaları: test boyunca DEĞİŞMEMELİ
C1_KORUNAN = [O.POLITIKA_KAYDI, WS / "varyantlar" / "B2_tune" / "durum.json",
              WS / "varyantlar" / "H08_doz" / "politika.json", WS / "varyantlar" / "H08_doz" / "secim.json",
              WS / "varyantlar" / "H09_birlesim" / "politika.json", WS / "varyantlar" / "H09_birlesim" / "secim.json",
              WS / "sonuclar" / "k4-tarama.json", WS / "sonuclar" / "k4-dogrulama.json",
              WS / "sonuclar" / "k4-istatistik.json", WS / "sonuclar" / "k4-dondurma-proxy.json"]


def c1_parmak_izi():
    return {str(p): (O.sha256_dosya(p) if p.exists() else None) for p in C1_KORUNAN}


# ───────────── sentetik D2k dünyası ─────────────
B0_SBH = {1: 0.9180, 2: 0.9210, 3: 0.9230, 4: 0.9195, 5: 0.9220}
DELTA = {"H01": 0.004, "H02": -0.003, "H03": 0.002, "H04": 0.0065, "H05": 0.001, "H08": 0.0075, "H09": 0.0085,
         "m01": 0.001, "m02": 0.003, "m03": -0.010, "m04": 0.005, "m05": -0.002, "m06": 0.0005}
KORUMA_IHLAL = {"m03"}  # + bütün B1 politikaları


def b0_d2k_metrik(s: int, sbh=None) -> dict:
    sbh = B0_SBH[s] if sbh is None else sbh
    j = (s - 3) * 0.0005
    w = sbh + 0.005
    return metrik(blur=2 * sbh - w, weather=w, val=0.940 + j, tilt=0.942 + j, db=0.930 + j, map50=0.990,
                  egitim_sure_sn=600.0)


def politika_metrik(varyant: str, s: int) -> dict:
    kol, pid = KR.kol_bul(varyant)
    if kol == "B0":
        return b0_d2k_metrik(s)
    d = -0.030 if kol == "B1" else DELTA[pid]
    gurultu = 0.0004 * ((s * 7 + len(varyant)) % 3 - 1)
    ihlal = kol == "B1" or pid in KORUMA_IHLAL
    m = b0_d2k_metrik(s, B0_SBH[s] + d + gurultu)
    off = -0.02 if ihlal else 0.0003
    for k in ("val_mAP50_95", "val_tilt_mAP50_95", "val_db_mAP50_95"):
        m[k] += off
    return m


def sessiz(fn, *a, **k):
    buf = io.StringIO()
    with redirect_stdout(buf):
        try:
            r = fn(*a, **k)
        except SystemExit as e:
            r = ("SystemExit", str(e))
    return r, buf.getvalue()


class D2kOrtam:
    """k4_ortak yollarını geçici dizine yamalar; gerçek dosyalara yazılmaz."""
    YAMA = ("RUNS", "SONUCLAR", "KUYRUK_DIZINI", "POLITIKA_KAYDI", "ONAY_DIZINI", "D2K_ESIK_YOLU", "B2_D2K_DIZINI",
            "D2K_H08_DIZINI", "D2K_H09_DIZINI")

    def __init__(self):
        self.td = Path(tempfile.mkdtemp(prefix="k4_d2k_test_"))
        self.eski = {k: getattr(O, k) for k in self.YAMA}
        kayit = self.td / "k4_politikalar.json"
        shutil.copy(O.POLITIKA_KAYDI, kayit)
        yeni = dict(RUNS=self.td / "runs", SONUCLAR=self.td / "sonuclar", KUYRUK_DIZINI=self.td / "kuyruk",
                    POLITIKA_KAYDI=kayit, ONAY_DIZINI=self.td / "sonuclar" / "onay",
                    D2K_ESIK_YOLU=self.td / "sonuclar" / "d2k-esikler.json", B2_D2K_DIZINI=self.td / "B2_tune_d2k",
                    D2K_H08_DIZINI=self.td / "H08_doz_d2k", D2K_H09_DIZINI=self.td / "H09_birlesim_d2k")
        for k, v in yeni.items():
            setattr(O, k, v)
        for d in ("runs", "kuyruk", "sonuclar"):
            (self.td / d).mkdir()
        self.n = 0
        self.gunluk = []

    def satirlar(self, ad):
        return [json.loads(x) for x in (O.KUYRUK_DIZINI / f"{ad}.jsonl").read_text(encoding="utf-8").splitlines()
                if x.strip()]

    def kos_satir(self, satir, kuyruk, alt_sha="a" * 64):
        """Kuyruk satırını 'koşar': sahte run klasörü (config.json + .done + ek_aug.json + alt_kume.json + best.pt)."""
        self.n += 1
        v, s, komut = satir["varyant"], int(satir["seed"]), satir["komut"]
        aug = O._arg(komut, "--aug-json")
        etkin = None
        if aug and "--ek-aug" in komut:
            etkin = O.politika_beklenen_etkin(json.loads(Path(aug).read_text(encoding="utf-8")))
        rid = f"20261011-{self.n:06d}_{v}_s{s}"
        rd = run_dizini_yaz(O.RUNS, rid, v, s, politika_metrik(v, s), komut=komut, etkin=etkin, kuyruk=kuyruk,
                            baslangic=f"2026-10-11T{self.n // 3600:02d}:{(self.n // 60) % 60:02d}:{self.n % 60:02d}",
                            best_pt=rid.encode())
        if O.rejim_bul(komut) == "d2k":
            (rd / "alt_kume.json").write_text(json.dumps({"n": 2000, "alt_kume_seed": 0, "sha256": alt_sha}),
                                              encoding="utf-8")
        return rid

    def kos_kuyruk(self, ad):
        L = [x for x in self.satirlar(ad) if x["varyant"] != "k4_mekanik_kapi"]
        for x in L:
            self.kos_satir(x, ad)
        self.gunluk.append((ad, [(x["varyant"], int(x["seed"])) for x in L]))
        return L

    def b2_oku(self):
        dz = S.Durum(O.B2_D2K_DIZINI, O.B2_D2K_ONEK, "d2k").yukle()
        S.oku(dz, O.RUNS, O.POLITIKA_KAYDI)
        return dz

    def sil(self):
        for k, v in self.eski.items():
            setattr(O, k, v)
        for kok, _, dosyalar in os.walk(self.td):
            for f in dosyalar:
                os.chmod(os.path.join(kok, f), stat.S_IWRITE | stat.S_IREAD)
        shutil.rmtree(self.td, ignore_errors=True)


def esik_sozlugu(sbh=None):
    b0 = {s: b0_d2k_metrik(s, None if sbh is None else sbh[s]) for s in O.D2K_P0_SEEDLERI}
    return KR.d2k_esikler_hesapla(b0, {s: f"r_b0_s{s}" for s in O.D2K_P0_SEEDLERI})


# ───────────── birim testleri ─────────────
class RejimBul(unittest.TestCase):
    def test_dort_rejim(self):
        for r in ("proxy", "duman", "d2k", "tam"):
            self.assertEqual(O.rejim_bul(O.ortak_komut(1, rejim=r)), r)

    def test_d2k_komutu_proxy_arti_fraction(self):
        """Ek C §1: d2k komutu = proxy komutu + --fraction 2000 --alt-kume-seed 0 (başka fark yok)."""
        d, p = O.ortak_komut(3, rejim="d2k"), O.ortak_komut(3, rejim="proxy")
        i = d.index("--fraction")
        self.assertEqual(d[i:i + 4], ["--fraction", "2000", "--alt-kume-seed", "0"])
        self.assertEqual(d[:i] + d[i + 4:], p)
        for a, v in (("--epochs", "30"), ("--workers", "4"), ("--batch", "16"), ("--imgsz", "640")):
            self.assertEqual(O._arg(d, a), v)
        self.assertNotIn("onay_", O._arg(d, "--eval-listeler"))
        self.assertEqual(O._arg(d, "--eval-listeler"), O.EVAL_LISTELER)

    def test_karisma_yok(self):
        d = O.ortak_komut(1, rejim="d2k")
        e3 = list(d)
        e3[e3.index("--epochs") + 1] = "3"
        self.assertEqual(O.rejim_bul(e3), "duman")  # 3 epoch = duman (k3/k4 duman)
        f = list(d)
        f[f.index("--data") + 1] = "x/full_s0.yaml"
        self.assertEqual(O.rejim_bul(f), "duman")  # fraction + full → d2k DEĞİL (eski davranış)
        self.assertEqual(O.rejim_bul(O.ortak_komut(1, rejim="proxy")), "proxy")

    def test_gercek_duman_kosumlari_hala_duman(self):
        """Gerçek runs/ (yalnız okuma): --fraction'lı mevcut koşumlardan Ç2/Ç3 adı taşımayanlar (k3/k4 duman) duman
        kalır; Ç2 adlılar d2k, Ç3 adlılar d2kb. (c4 uyarlaması, deney-gelistirici 2026-10-12: test Ç2 koşumları yokken
        yazılmıştı; 'd2k yok' varsayımı Ç2/Ç3 tamamlanınca bayatladı — denetlenen özellik aynı.)"""
        K = O.kosumlari_tara(O.RUNS)
        fr = [k for k in K if O._arg(k["komut"], "--fraction") is not None]
        bek = {"d2kb": "d2kb", "d2k": "d2k", "c1": "duman"}
        self.assertTrue(all(k["rejim"] == bek[O.calisma_adi(k["varyant"])] for k in fr),
                        [(k["varyant"], k["rejim"]) for k in fr if k["rejim"] != bek[O.calisma_adi(k["varyant"])]])


class KolBul(unittest.TestCase):
    def test_d2k_adlari(self):
        for v, b in (("baseline_d2k", ("B0", "B0")), ("H01_altornek_d2k", ("ajan", "H01")),
                     ("H08_doz_H04_d2k", ("ajan", "H08")), ("H09_birlesim_H08_H01_d2k", ("ajan", "H09")),
                     ("B1_rs_k00_d2k", ("B1", "k00")), ("B1_rs_k05_d2k", ("B1", "k05")),
                     ("B2_tune_d2k_m01", ("B2", "m01")), ("B2_tune_d2k_m06", ("B2", "m06"))):
            self.assertEqual(KR.kol_bul(v), b, v)
            self.assertTrue(O.d2k_adi_mi(v), v)

    def test_c1_adlari_degismedi(self):
        for v, b in (("baseline_proxy", ("B0", "B0")), ("baseline", ("B0", "B0")), ("H04_sis", ("ajan", "H04")),
                     ("B1_rs_k03", ("B1", "k03")), ("B2_tune_m04", ("B2", "m04")), ("k4_duman_B2_m01", (None, None)),
                     ("B1_rs_k00_x", (None, None)), ("B2_tune_d2k_x", (None, None))):
            self.assertEqual(KR.kol_bul(v), b, v)
        for v in ("baseline_proxy", "H04_sis", "B1_rs_k03", "B2_tune_m04", "H08_doz_H04"):
            self.assertFalse(O.d2k_adi_mi(v))
        self.assertEqual(O.d2k_varyant("H01_altornek"), "H01_altornek_d2k")
        with self.assertRaises(ValueError):
            O.d2k_varyant("H01_altornek_d2k")


class TabloAyrisma(unittest.TestCase):
    def test_c1_c2_ayri(self):
        K = [kosum("H01_altornek", 1, metrik()), kosum("baseline_proxy", 4, metrik()),
             kosum("H01_altornek_d2k", 1, metrik(), rejim="d2k"), kosum("baseline_d2k", 1, metrik(), rejim="d2k"),
             kosum("B2_tune_d2k_m01", 1, metrik(), rejim="d2k"), kosum("k4_duman_B0", 1, metrik(), rejim="duman")]
        c1 = KR.tablo_kur(K, "proxy")
        c2 = KR.tablo_kur(K, "d2k")
        self.assertEqual(sorted(c1), ["H01_altornek", "baseline_proxy"])
        self.assertEqual(sorted(c2), ["B2_tune_d2k_m01", "H01_altornek_d2k", "baseline_d2k"])
        self.assertEqual((c2["H01_altornek_d2k"]["kol"], c2["H01_altornek_d2k"]["pid"]), ("ajan", "H01"))

    def test_ad_rejim_uyumsuz_gurultulu(self):
        with self.assertRaises(ValueError):  # Ç2 adı proxy rejiminde
            KR.tablo_kur([kosum("H01_altornek_d2k", 1, metrik())], "proxy")
        with self.assertRaises(ValueError):  # Ç1 adı d2k rejiminde
            KR.tablo_kur([kosum("H01_altornek", 1, metrik(), rejim="d2k")], "d2k")


class Esikler(unittest.TestCase):
    def test_formul(self):
        E = esik_sozlugu()
        b0 = {s: b0_d2k_metrik(s) for s in O.D2K_P0_SEEDLERI}
        for k in O.KORUMA_ALT:
            v = [b0[s][k] for s in O.D2K_P0_SEEDLERI]
            self.assertAlmostEqual(E["koruma_alt"][k], st.mean(v) - 2 * st.stdev(v), places=14)
        self.assertEqual(set(E["koruma_alt"]), set(O.KORUMA_ALT))
        for k in O.MAP50_ANAHTARLARI:
            self.assertAlmostEqual(E["map50_alt"][k], st.mean(b0[s][k] for s in O.D2K_P0_SEEDLERI) - 0.010, places=14)
        for s in O.D2K_P0_SEEDLERI:
            self.assertAlmostEqual(E["S_bh"][str(s)], B0_SBH[s], places=12)
        self.assertAlmostEqual(E["S_bh_ort"], st.mean(B0_SBH.values()), places=12)
        self.assertAlmostEqual(E["S_bh_sd"], st.stdev(B0_SBH.values()), places=12)
        self.assertIsNone(E["m2"])
        self.assertEqual((E["mod"], E["N"], E["tarama_seedleri"], E["dogrulama_seedleri"]), ("B", 7, [1, 2], [3]))
        self.assertEqual(E["ek_c_sha256"], O.EK_C_SHA256)
        with self.assertRaises(ValueError):
            KR.d2k_esikler_hesapla({s: b0[s] for s in (1, 2, 3)}, {})

    def test_futility(self):
        self.assertEqual(esik_sozlugu()["futility"]["karar"], "DEVAM")
        yuksek = {s: 0.960 + 0.001 * s for s in O.D2K_P0_SEEDLERI}  # ort 0.963 > 0.955
        self.assertEqual(esik_sozlugu(yuksek)["futility"]["karar"], "DUR")
        sinir = {1: 0.953, 2: 0.954, 3: 0.955, 4: 0.956, 5: 0.957}  # ort tam 0.955 → DEVAM (kural "> 0.955")
        E = esik_sozlugu(sinir)
        self.assertAlmostEqual(E["S_bh_ort"], 0.955, places=12)
        self.assertEqual(E["futility"]["karar"], "DEVAM" if E["S_bh_ort"] <= 0.955 else "DUR")

    def test_calisma_json_gidis_donus(self):
        E = json.loads(json.dumps(esik_sozlugu()))
        C = KR.Calisma.d2k(E)
        self.assertEqual((C.rejim, C.b0_varyant, C.sabit_mod, C.onek), ("d2k", "baseline_d2k", "B", "k4-d2k-"))
        self.assertEqual(sorted(C.s_bh_sabit), [1, 2, 3, 4, 5])
        self.assertAlmostEqual(KR.b0_s_bh({}, 2, C), B0_SBH[2], places=12)
        self.assertAlmostEqual(KR.b0_metrik({}, "val_tilt_mAP50_95", 5, C), 0.943, places=12)
        self.assertEqual(KR.b0_s_bh({}, 1), O.S_BH_B0[1])  # Ç1 varsayılanı değişmedi


class TaramaD2k(unittest.TestCase):
    def setUp(self):
        self.E = esik_sozlugu()
        self.C = KR.Calisma.d2k(self.E)

    def _tb(self, *K):
        return KR.tablo_kur(list(K), "d2k")

    def _pol(self, v, seedler=(1, 2)):
        return [kosum(v, s, politika_metrik(v, s), rejim="d2k") for s in seedler]

    def test_mod_b_sabit(self):
        tb = self._tb(*self._pol("H01_altornek_d2k"))
        with self.assertRaises(ValueError):
            KR.tarama_karari(tb, "A", C=self.C)
        with self.assertRaises(ValueError):
            KR.tarama_karari(tb, None, C=self.C)
        x = KR.tarama_karari(tb, "B", C=self.C)["ajan"][0]
        self.assertEqual(x["seedler"], [1, 2])
        d = [O.s_bh(politika_metrik("H01_altornek_d2k", s)) - B0_SBH[s] for s in (1, 2)]
        self.assertAlmostEqual(x["delta_T"], st.mean(d), places=12)
        self.assertEqual(x["karar"], "ADAY")

    def test_d2k_korumalari_ve_bekliyor(self):
        tb = self._tb(*self._pol("H01_altornek_d2k"), *self._pol("B1_rs_k00_d2k"), *self._pol("H03_dikey_d2k", (1,)),
                      *self._pol("B2_tune_d2k_m03"))
        T = KR.tarama_karari(tb, "B", C=self.C)
        b1 = T["B1"][0]
        self.assertEqual(b1["karar"], "ÖLDÜR")
        self.assertIn("(b)", b1["neden"])
        self.assertEqual(T["B2"][0]["karar"], "ÖLDÜR")
        self.assertEqual({x["varyant"]: x["karar"] for x in T["ajan"]}["H03_dikey_d2k"], "BEKLİYOR")
        # Ç1 korumalarıyla (0.97907 …) aynı H01 d2k koşumu ihlal sayılırdı → d2k eşikleri gerçekten kullanılıyor
        m = politika_metrik("H01_altornek_d2k", 1)
        self.assertFalse(KR.koruma([m])["gecti"])
        self.assertTrue(KR.koruma([m], self.C)["gecti"])

    def test_map50_d2k_esigi(self):
        m = politika_metrik("H01_altornek_d2k", 1)
        m["val_db_mAP50"] = 0.985  # B0 ort 0.990 − 0.010 = 0.980 → geçer (Ç1'de 0.990 altı = boru şüphesi)
        self.assertTrue(KR.koruma([m], self.C)["gecti"])
        self.assertFalse(KR.koruma([m])["gecti"])
        m["val_db_mAP50"] = 0.975
        k = KR.koruma([m], self.C)
        self.assertFalse(k["gecti"])
        self.assertTrue(k["boru_hatti_suphesi"])


class Istatistik(unittest.TestCase):
    def test_permutasyon_kesin(self):
        r = KR.permutasyon_tek_yonlu([4.0, 5.0, 6.0], [1.0, 2.0, 3.0])
        self.assertEqual(r["permutasyon"], 20)
        self.assertAlmostEqual(r["p"], 1 / 20)
        r = KR.permutasyon_tek_yonlu([1.0, 2.0, 3.0], [4.0, 5.0, 6.0])
        self.assertAlmostEqual(r["p"], 1.0)
        r6 = KR.permutasyon_tek_yonlu([0.01] * 6, [0.0] * 6)
        self.assertEqual(r6["permutasyon"], 924)
        self.assertAlmostEqual(r6["p"], 1 / 924)
        e = KR.permutasyon_tek_yonlu([1.0, 1.0], [1.0, 1.0])  # eşitlikler ≥ sayılır
        self.assertAlmostEqual(e["p"], 1.0)

    def test_fisher(self):
        from scipy import stats

        r = KR.fisher_tek_yonlu(6, 6, 0, 6)
        self.assertAlmostEqual(r["p"], 1 / 924, places=12)
        r = KR.fisher_tek_yonlu(4, 6, 3, 6)
        self.assertAlmostEqual(r["p"], stats.fisher_exact([[4, 2], [3, 3]], alternative="greater")[1], places=14)
        self.assertEqual(r["tablo"], [[4, 2], [3, 3]])

    def test_eslestirilmis_t_scipy(self):
        from scipy import stats

        a = [0.931, 0.928, 0.935, 0.930, 0.933]
        b = [0.925, 0.927, 0.929, 0.926, 0.930]
        r = KR.eslestirilmis_t([x - y for x, y in zip(a, b)])
        ref = stats.ttest_rel(a, b)
        self.assertAlmostEqual(r["t"], ref.statistic, places=9)
        self.assertAlmostEqual(r["p"], ref.pvalue, places=9)
        self.assertEqual(r["df"], 4)

    def test_birincil_m2_ve_atlama(self):
        b0 = {s: 0.920 + 0.001 * s for s in range(1, 6)}  # SD 0.00158 < 0.0021 → m2 = 0.0021
        S = {"baseline_d2k": b0, "H09_x_d2k": {s: b0[s] + 0.004 + 0.0002 * (s % 2) for s in b0},
             "B2_tune_d2k_m04": {s: b0[s] + 0.0015 for s in b0}}
        r = KR.d2k_birincil(S, {"ajan": "H09_x_d2k", "B1": "B0", "B2": "B2_tune_d2k_m04"})
        self.assertAlmostEqual(r["m2"], 0.0021)
        T = r["testler"]
        self.assertEqual((T["H2_A"]["rakip"], T["H2_C"]["rakip"]), ("baseline_d2k", "baseline_d2k"))
        self.assertEqual(T["H2_B"]["rakip"], "B2_tune_d2k_m04")
        self.assertEqual(T["H2_A"]["n"], 5)
        self.assertEqual(KR.holm({k: T[k]["p"] for k in T}), {k: T[k]["p_holm"] for k in T})
        self.assertTrue(T["H2_A"]["anlamli"])  # +0.004 ≥ m2, p küçük
        self.assertEqual(T["H2_B"]["anlamli"], T["H2_B"]["p_holm"] < 0.05 and abs(T["H2_B"]["ort"]) >= 0.0021)
        # etki m2'nin altında ama p küçük → anlamlı DEĞİL
        S2 = {"baseline_d2k": b0, "a_d2k": {s: b0[s] + 0.0015 + 0.00001 * s for s in b0}}
        r2 = KR.d2k_birincil(S2, {"ajan": "a_d2k", "B1": "B0", "B2": "B0"})
        self.assertLess(r2["testler"]["H2_A"]["p_holm"], 0.05)
        self.assertFalse(r2["testler"]["H2_A"]["anlamli"])
        # ajan finalisti B0 → H2_A atlanır; m2 SD tabanı aşılınca SD
        b0g = {s: 0.920 + 0.003 * s for s in range(1, 6)}
        r3 = KR.d2k_birincil({"baseline_d2k": b0g}, {"ajan": "B0", "B1": "B0", "B2": "B0"})
        self.assertIn("atlandi", r3["testler"]["H2_A"])
        self.assertAlmostEqual(r3["m2"], st.stdev(b0g.values()))

    def test_ikincil_eksikse_test_yok(self):
        tar = {"ajan": [{"varyant": "H01_altornek_d2k", "karar": "BEKLİYOR"}], "B1": [], "B2": []}
        self.assertIsNone(KR.d2k_ikincil(tar)["testler"])


class SurucuD2k(unittest.TestCase):
    def setUp(self):
        self.o = D2kOrtam()
        self.iz = c1_parmak_izi()
        for s in O.D2K_P0_SEEDLERI:
            self.o.kos_satir(O.kuyruk_satiri("baseline_d2k", s, O.ortak_komut(s, rejim="d2k")), "k4-d2k-p0")
        r, _ = sessiz(KR.main, ["--calisma", "d2k", "esikler"])
        self.assertEqual(r, 0)

    def tearDown(self):
        self.o.sil()
        self.assertEqual(c1_parmak_izi(), self.iz)

    def test_baslat_oner_uygunluk(self):
        dz = S.Durum(O.B2_D2K_DIZINI, O.B2_D2K_ONEK, "d2k")
        S.baslat(dz)
        E = json.loads(O.D2K_ESIK_YOLU.read_text(encoding="utf-8"))
        h = [json.loads(x) for x in dz.tune_file.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(h), 1)
        self.assertEqual(h[0]["fitness"], E["S_bh"]["1"])
        self.assertEqual((dz.d["mod"], dz.d["tohum"], dz.d["rng_durumu"]), ("B", 0, None))
        L = S.oner(dz, "q", O.POLITIKA_KAYDI)
        self.assertEqual([(x["varyant"], x["seed"]) for x in L], [("B2_tune_d2k_m01", "1"), ("B2_tune_d2k_m01", "2")])
        for x in L:
            self.assertEqual(O.rejim_bul(x["komut"]), "d2k")
            self.assertEqual((x["kural"], x["zaman_siniri_dk"], x["ebeveyn"]), (O.D2K_KURAL, 60.0, E["b0_runlar"]["1"]))
        with self.assertRaises(S.SurucuHatasi):
            S.oner(dz, "q", O.POLITIKA_KAYDI)  # geri besleme zorunlu
        for x in L:
            self.o.kos_satir(x, "q")
        dz = self.o.b2_oku()
        m = dz.mutasyon(1)
        d = [O.s_bh(politika_metrik("B2_tune_d2k_m01", s)) - B0_SBH[s] for s in (1, 2)]
        self.assertAlmostEqual(m["uygunluk"], E["S_bh"]["1"] + st.mean(d), places=10)  # Ç2 B0 + Mod B Δ̄_T
        with self.assertRaises(S.SurucuHatasi):
            S.mod_ayarla(dz, "A")  # Mod B SABİT
        # eşik dosyası sonradan değişirse sürücü durur
        E["koruma_alt"]["val_mAP50_95"] = 0.5
        O.D2K_ESIK_YOLU.write_text(json.dumps(E), encoding="utf-8")
        with self.assertRaises(S.SurucuHatasi):
            S.oner(dz, "q", O.POLITIKA_KAYDI)

    def test_maks_6_mutasyon(self):
        self.assertEqual(S.MAKS_MUTASYON["B"], 6)


class MekanikM8(unittest.TestCase):
    def setUp(self):
        self.td = Path(tempfile.mkdtemp())
        self.kayit = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8"))

    def tearDown(self):
        shutil.rmtree(self.td, ignore_errors=True)

    def _k(self, rid, rejim="d2k", alt=None):
        rd = run_dizini_yaz(self.td, rid, "baseline_d2k" if rejim == "d2k" else "baseline_proxy", 1, metrik(),
                            komut=O.ortak_komut(1, rejim=rejim))
        if alt is not None:
            (rd / "alt_kume.json").write_text(json.dumps(alt), encoding="utf-8")
        return O.kosum_oku(rd)

    def test_m8(self):
        ok = {"n": 2000, "alt_kume_seed": 0, "sha256": "b" * 64}
        self.assertEqual(MK.kosum_denetle(self._k("a", alt=ok), self.kayit, {}, alt_kume_ref="b" * 64), [])
        self.assertTrue(any("M8" in x for x in MK.kosum_denetle(self._k("b"), self.kayit, {})))
        self.assertTrue(any("M8" in x and "referans" in x
                            for x in MK.kosum_denetle(self._k("c", alt=ok), self.kayit, {}, alt_kume_ref="c" * 64)))
        self.assertTrue(any("M8" in x for x in MK.kosum_denetle(self._k("d", alt={**ok, "n": 1999}), self.kayit, {})))
        self.assertEqual(MK.kosum_denetle(self._k("e", rejim="proxy"), self.kayit, {}), [])  # Ç1'de M8 yok


class P0KuyrukDosyasi(unittest.TestCase):
    """Gerçek kuyruk/k4-d2k-p0.jsonl (deney-gelistirici üretti; YALNIZ okuma)."""

    def test_icerik(self):
        p = O.KUYRUK_DIZINI / "k4-d2k-p0.jsonl"
        if not p.exists():
            self.skipTest("k4-d2k-p0 henüz üretilmedi")
        L = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        V3 = json.loads((O.KUYRUK_DIZINI / "k3-baseline-v3.jsonl").read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual([(r["varyant"], r["seed"]) for r in L],
                         [("baseline_d2k", str(s)) for s in range(1, 6)] + [("k4_mekanik_kapi", "0")])
        for r in L[:5]:
            self.assertEqual(list(r), list(V3))
            k = r["komut"]
            self.assertEqual(O.rejim_bul(k), "d2k")
            for a, v in (("--fraction", "2000"), ("--alt-kume-seed", "0"), ("--epochs", "30"), ("--workers", "4"),
                         ("--seed", r["seed"])):
                self.assertEqual(O._arg(k, a), v)
            self.assertNotIn("--aug-json", k)
            self.assertNotIn("onay_", " ".join(k))
            self.assertNotIn("KILITLI", " ".join(k))
            self.assertEqual((r["asama"], r["gpu_zorunlu"], r["kural"], r["zaman_siniri_dk"]),
                             (2, True, O.D2K_KURAL, O.D2K_ZAMAN_DK))
        self.assertEqual((L[5]["asama"], L[5]["gpu_zorunlu"]), (3, False))
        B = json.loads((O.KUYRUK_DIZINI / "k4-d2k-p0.beklenti.json").read_text(encoding="utf-8"))
        self.assertEqual(set(B["asama"]), {"2", "3"})
        K2 = B["asama"]["2"]["kurallar"]
        self.assertIn({"tur": "aralik", "varyant": "baseline_d2k", "alt": 0.5, "ust": 1.0,
                       "kaynak": next(x["kaynak"] for x in K2 if x["tur"] == "aralik")}, K2)
        self.assertTrue(any(x["tur"] == "ikincil_aralik" and x["metrik"] == "val_mAP50" and x["alt"] == 0.5 for x in K2))
        self.assertFalse(any(x["tur"] in ("yon_vs", "tavan") for x in K2))  # bilimsel kural yok
        self.assertEqual({str(r["asama"]) for r in L}, set(B["asama"]))


# ───────────── uçtan uca sentetik Ç2 (kuru koşu: geçici dizin) ─────────────
def uctan_uca(o: D2kOrtam, yazdir=False) -> dict:
    """P0 → eşikler → tur1..4 (+H08/H09) → doğrulama(lar) → E1 → dondur → onay (sahte) → istatistik."""
    def adim(ad, fn, *a):
        r, cikti = sessiz(fn, *a)
        if yazdir:
            print(f"\n$ {ad}\n{cikti.strip()[:3000]}")
        return r, cikti

    out = {}
    out["p0"] = adim("k4_kuyruk_uret.py d2k-p0", KU.main, ["d2k-p0"])[0]
    o.kos_kuyruk("k4-d2k-p0")
    out["esikler"] = adim("k4_karar.py --calisma d2k esikler", KR.main, ["--calisma", "d2k", "esikler"])[0]
    out["kuru_tur1"] = adim("k4_kuyruk_uret.py d2k-tur --tur 1 --kuru", KU.main, ["d2k-tur", "--tur", "1", "--kuru"])[0]
    out["kuru_iz"] = (O.KUYRUK_DIZINI / "k4-d2k-tur1.jsonl").exists() or O.B2_D2K_DIZINI.exists()
    for tur in (1, 2, 3, 4):
        if tur == 3:
            out["h08"] = adim("k4_karar.py --calisma d2k h08", KR.main, ["--calisma", "d2k", "h08"])[0]
        if tur == 4:
            out["h09"] = adim("k4_karar.py --calisma d2k h09", KR.main, ["--calisma", "d2k", "h09"])[0]
        out[f"tur{tur}"] = adim(f"k4_kuyruk_uret.py d2k-tur --tur {tur}", KU.main, ["d2k-tur", "--tur", str(tur)])[0]
        o.kos_kuyruk(f"k4-d2k-tur{tur}")
        o.b2_oku()
    out["tarama"] = adim("k4_karar.py --calisma d2k tarama", KR.main, ["--calisma", "d2k", "tarama"])[0]
    for i, ad in enumerate(("k4-d2k-dogrulama", "k4-d2k-dogrulama2", "k4-d2k-dogrulama3")):
        out[ad] = adim(f"k4_kuyruk_uret.py d2k-dogrulama --ad {ad}", KU.main, ["d2k-dogrulama", "--ad", ad])[0]
        o.kos_kuyruk(ad)
        o.b2_oku()
    out["dogrulama"] = adim("k4_karar.py --calisma d2k dogrulama", KR.main, ["--calisma", "d2k", "dogrulama"])[0]
    out["e1"] = adim("k4_kuyruk_uret.py d2k-e1", KU.main, ["d2k-e1"])[0]
    o.kos_kuyruk("k4-d2k-e1")
    out["anytime"] = adim("k4_karar.py --calisma d2k anytime", KR.main, ["--calisma", "d2k", "anytime"])[0]
    out["dondur"] = adim("k4_karar.py --calisma d2k dondur", KR.main, ["--calisma", "d2k", "dondur"])[0]
    # onay (sahte değerlendirici; S_onay = B0 benzeri taban + politika Δ)
    dz = O.SONUCLAR / "k4-d2k-dondurma.json"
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
        rid = model_pt.parent.parent.parent.parent.name
        v, s = harita[rid]
        kol, pid = KR.kol_bul(v)
        d = 0.0 if kol == "B0" else DELTA.get(pid, -0.03) * 0.8
        x = 0.930 + 0.0015 * s + d + (0.0003 if ad == "onay_weather_s1" else 0.0)
        return {"mAP50": 0.99, "mAP50_95": x, "precision": 1.0, "recall": 1.0, "predictions": None}
    r = OD.degerlendir("d2k", dz, runs=O.RUNS, onay_dizini=O.ONAY_DIZINI, liste_dizini=liste, onay_json=oj,
                       beklenen_sha=O.sha256_dosya(oj), degerlendir_fn=fn,
                       on_ucus_fn=lambda: {"gecti": True, "fark": 0.0}, gt_fn=lambda l, h: h.write_bytes(b"gt"))
    out["onay"] = r
    if yazdir:
        print(f"\n$ onay_degerlendir.py degerlendir --etap d2k --dondurma sonuclar/k4-d2k-dondurma.json (sahte fn)\n{r}")
    out["istatistik"] = adim("k4_karar.py --calisma d2k istatistik", KR.main, ["--calisma", "d2k", "istatistik"])[0]
    out["gunluk"] = o.gunluk
    return out


class UctanUca(unittest.TestCase):
    def setUp(self):
        self.iz = c1_parmak_izi()
        self.o = D2kOrtam()

    def tearDown(self):
        self.o.sil()
        self.assertEqual(c1_parmak_izi(), self.iz, "Ç1 dosyaları değişti!")

    def test_tam_akis(self):
        r = uctan_uca(self.o)
        for k in ("p0", "esikler", "kuru_tur1", "tur1", "tur2", "tur3", "tur4", "h08", "h09", "tarama",
                  "k4-d2k-dogrulama", "k4-d2k-dogrulama2", "k4-d2k-dogrulama3", "dogrulama", "e1", "anytime", "dondur",
                  "istatistik"):
            self.assertEqual(r[k], 0, (k, r[k]))
        self.assertFalse(r["kuru_iz"], "kuru koşu dosya bıraktı")
        G = dict(r["gunluk"])
        self.assertEqual(G["k4-d2k-tur1"], [("H01_altornek_d2k", 1), ("B1_rs_k00_d2k", 1), ("B2_tune_d2k_m01", 1),
                                            ("H02_motion_d2k", 1), ("B1_rs_k01_d2k", 1), ("B2_tune_d2k_m01", 2),
                                            ("H01_altornek_d2k", 2), ("B1_rs_k00_d2k", 2), ("H02_motion_d2k", 2),
                                            ("B1_rs_k01_d2k", 2)])
        self.assertEqual([v for v, _ in G["k4-d2k-tur3"]][:3], ["H08_doz_H04_d2k", "B1_rs_k04_d2k", "B2_tune_d2k_m03"])
        self.assertEqual(G["k4-d2k-tur4"][0], ("H09_birlesim_H08_H01_d2k", 1))
        for ad, L in G.items():  # kuyrukta en çok bir B2 mutasyonu (yeni öneri)
            self.assertLessEqual(len({v for v, _ in L if v.startswith("B2_tune_d2k_m") and ad != "k4-d2k-dogrulama3"
                                      and ad != "k4-d2k-e1"}), 1, ad)
        # Ç1 H08/H09 dizinlerine değil Ç2 dizinlerine yazıldı
        self.assertTrue((O.D2K_H08_DIZINI / "politika.json").exists())
        self.assertTrue((O.D2K_H09_DIZINI / "politika.json").exists())
        dg = json.loads((O.SONUCLAR / "k4-d2k-dogrulama.json").read_text(encoding="utf-8"))
        self.assertEqual({k: v["finalist"] for k, v in dg.items()},
                         {"ajan": "H09_birlesim_H08_H01_d2k", "B1": "B0", "B2": "B2_tune_d2k_m04"})
        dz = json.loads((O.SONUCLAR / "k4-d2k-dondurma.json").read_text(encoding="utf-8"))
        self.assertEqual(dz["etap"], "d2k")
        self.assertEqual(dz["e1_eksik"], [])
        self.assertTrue((O.ONAY_DIZINI / "KILIT_d2k.json").exists())
        self.assertTrue((O.ONAY_DIZINI / "d2k" / "MUHUR.json").exists())
        ist = json.loads((O.SONUCLAR / "k4-d2k-istatistik.json").read_text(encoding="utf-8"))
        T = ist["birincil_6_1"]["testler"]
        self.assertEqual(T["H2_A"]["n"], 5)
        self.assertEqual((T["H2_B"]["rakip"], T["H2_C"]["rakip"]), ("B2_tune_d2k_m04", "baseline_d2k"))
        I = ist["ikincil_6_2"]
        self.assertEqual({k: v["n_politika"] for k, v in I["kollar"].items()}, {"ajan": 6, "B1": 6, "B2": 6})
        self.assertEqual(I["kollar"]["B1"]["gecen"], 0)
        self.assertEqual(I["testler"]["H2_R2"]["permutasyon"], 924)
        self.assertEqual(set(I["testler"]), {"H2_R1", "H2_R2", "H2_R3", "H2_R4"})
        # mekanik kapı (M1–M8) Ç2 kuyruklarında temiz
        for ad in G:
            s, oz = MK.kuyruk_denetle(ad, O.RUNS)
            self.assertEqual(oz["ihlal"], 0, (ad, [x for x in s if x["ihlal"]]))
        # Ç1 bağlamı bu dünyada d2k koşumlarını görmez
        self.assertEqual(KR._tablo("sef", "proxy"), {})
        # beklenti kapısı (gerçek beklenti_kontrol.py) P0 aşama 2'de geçer
        p = subprocess.run([sys.executable, str(O.SKILL_SCRIPTS / "beklenti_kontrol.py"), "--kok", str(self.o.td),
                            "--kuyruk", "k4-d2k-p0", "--asama", "2"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stdout[-1500:])

    def test_futility_dur(self):
        global B0_SBH
        eski = dict(B0_SBH)
        B0_SBH.update({s: 0.962 for s in B0_SBH})
        B0_SBH[1] = 0.961
        try:
            sessiz(KU.main, ["d2k-p0"])
            self.o.kos_kuyruk("k4-d2k-p0")
            self.assertEqual(sessiz(KR.main, ["--calisma", "d2k", "esikler"])[0], 0)
            self.assertEqual(json.loads(O.D2K_ESIK_YOLU.read_text(encoding="utf-8"))["futility"]["karar"], "DUR")
            self.assertEqual(sessiz(KR.main, ["--calisma", "d2k", "tarama"])[0], 4)
            r, _ = sessiz(KU.main, ["d2k-tur", "--tur", "1"])
            self.assertEqual(r[0], "SystemExit")
            self.assertFalse((O.KUYRUK_DIZINI / "k4-d2k-tur1.jsonl").exists())
            self.assertFalse(O.B2_D2K_DIZINI.exists())
        finally:
            B0_SBH.clear()
            B0_SBH.update(eski)

    def test_cli_mod_a_reddedilir_ve_esiksiz(self):
        self.assertEqual(sessiz(KR.main, ["--calisma", "d2k", "tarama"])[0], 3)  # eşik dosyası yok
        sessiz(KU.main, ["d2k-p0"])
        self.o.kos_kuyruk("k4-d2k-p0")
        sessiz(KR.main, ["--calisma", "d2k", "esikler"])
        self.assertEqual(sessiz(KR.main, ["--calisma", "d2k", "tarama", "--mod", "A"])[0], 2)
        self.assertEqual(sessiz(KR.main, ["--calisma", "d2k", "b0-dogrula"])[0], 2)
        self.assertEqual(sessiz(KR.main, ["--calisma", "d2k", "h08"])[0], 3)  # H01–H04 koşulmadı → kural girdisi yok
        # esikler yeniden: aynı içerik → dokunulmaz (rc 0); P0 kuyruğu ikinci kez yazılmaz
        self.assertEqual(sessiz(KR.main, ["--calisma", "d2k", "esikler"])[0], 0)
        self.assertEqual(sessiz(KU.main, ["d2k-p0"])[0][0], "SystemExit")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    unittest.main(verbosity=2)
