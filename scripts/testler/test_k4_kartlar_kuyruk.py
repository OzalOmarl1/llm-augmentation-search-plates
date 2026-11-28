# -*- coding: utf-8 -*-
"""Kart politikaları (§0 M2), K4 kuyruk dosyaları (§6.1/§6.3), beklenti dosyaları ve mekanik kapı (§11.6) testleri.
CPU; gerçek kuyruk/ ve varyantlar/ dosyalarını yalnız OKUR, sentetik koşumları geçici dizine yazar.
Kullanım: env/.venv/Scripts/python.exe -I scripts/testler/test_k4_kartlar_kuyruk.py -v"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(WS / "scripts"), str(Path(__file__).resolve().parent), str(WS / "varyantlar" / "_ortak")]
import arama_uzayi as AU  # noqa: E402
import k4_kartlar as KK  # noqa: E402
import k4_mekanik_kapi as MK  # noqa: E402
import k4_ortak as O  # noqa: E402
from k4_sahte import metrik, run_dizini_yaz  # noqa: E402


def satirlar(ad):
    p = O.KUYRUK_DIZINI / f"{ad}.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


V3 = json.loads((O.KUYRUK_DIZINI / "k3-baseline-v3.jsonl").read_text(encoding="utf-8").splitlines()[0])


class Kartlar(unittest.TestCase):
    def test_m2_hepsi(self):
        for k, K in KK.KARTLAR.items():
            p = KK.kart_politikasi(k)
            d = KK.m2_denetle(p, K["fark"])
            self.assertTrue(d["gecti"], (k, d))
            self.assertEqual(d["gruplar"], [K["grup"]])

    def test_m2_iki_grup_ve_uc_boyut_reddedilir(self):
        p = AU.tamamla({"sis_p": 0.5, "motion_blur_p": 0.5}, surum=O.V2)
        self.assertFalse(KK.m2_denetle(p)["gecti"])
        p = AU.tamamla({"hsv_v": 0.6, "scale": 0.6}, surum=O.V2)
        self.assertFalse(KK.m2_denetle(p)["gecti"])

    def test_kayitli_dosyalar_sha_ve_icerik(self):
        kayit = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8"))["politikalar"]
        for k, K in KK.KARTLAR.items():
            r = kayit[K["varyant"]]
            yol = O.WS / r["yol"]
            self.assertEqual(O.sha256_dosya(yol), r["sha256"])
            self.assertEqual(yol.with_name("politika.json.sha256").read_text(encoding="utf-8").split()[0], r["sha256"])
            d = json.loads(yol.read_text(encoding="utf-8"))
            self.assertEqual(d["_surum"], O.V2)
            self.assertEqual(d["_ek_aug"]["_surum"], O.V2)
            self.assertEqual(d["_politika"], KK.kart_politikasi(k))
        self.assertFalse(kayit["H07_scale09"]["ek_aug_gerek"])
        for i in range(8):
            r = kayit[f"B1_rs_k{i:02d}"]
            self.assertEqual(O.sha256_dosya(O.WS / r["yol"]), r["sha256"])

    def test_h08_h09_politika_dosyalari_c1_tamamlandi(self):
        """(Ç2, Ek C — deney-gelistirici, 2026-10-10) GÜNCELLEME: eski test (test_h08_h09_politika_dosyalari_simdi_yok)
        K4-ÖNCESİ anlık durumu sınıyordu (H08/H09 dosyaları henüz yok). Ç1 tamamlandı: dosyalar k4_karar h08/h09 kural
        çıktısıdır (Mod B; H08 E=H04, H09 R1=H04 R2=H01) ve kayıttaki sha256 ile AYNI kalmalı (M4). Ç2 bunlara
        DOKUNMAZ (Ç2 dosyaları varyantlar/H08_doz_d2k, H09_birlesim_d2k)."""
        kayit = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8"))["politikalar"]
        for dizin, v in (("H08_doz", "H08_doz_H04"), ("H09_birlesim", "H09_birlesim_H04_H01")):
            pol = O.WS / "varyantlar" / dizin / "politika.json"
            sec = json.loads((pol.parent / "secim.json").read_text(encoding="utf-8"))
            self.assertEqual((sec["varyant"], sec["mod"]), (v, "B"))
            self.assertEqual(O.sha256_dosya(pol), kayit[v]["sha256"])
            self.assertEqual(json.loads(pol.read_text(encoding="utf-8"))["_politika"], sec["politika"])

    def test_b1_yeniden_uretim_ayni(self):
        import random
        man = json.loads((O.WS / "varyantlar" / "B1_rastgele" / "rastgele_arama.json").read_text(encoding="utf-8"))
        r = random.Random(0)
        for p in man["politikalar"]:
            pol = AU.rastgele_politika(r, O.V2)
            d = json.loads((O.WS / "varyantlar" / "B1_rastgele" / p["dosya"]).read_text(encoding="utf-8"))
            self.assertEqual(d["_politika"], pol)


class Kuyruklar(unittest.TestCase):
    def _on_ek(self, r):
        """§6.1: v3 satırıyla seed dışındaki ilk argümanlar birebir, sonra yalnız --aug-json/--ek-aug."""
        c, ref = r["komut"], V3["komut"]
        on = c[:len(ref)]
        i = ref.index("--seed") + 1
        self.assertEqual([x for j, x in enumerate(on) if j != i], [x for j, x in enumerate(ref) if j != i])
        ek = c[len(ref):]
        self.assertTrue(all(x in ("--aug-json", "--ek-aug") or x.endswith(".json") or x.endswith(".py") for x in ek), ek)
        return ek

    def test_tur1_icerik_ve_sira(self):
        L = satirlar("k4-tur1")
        self.assertEqual(len(L), 15)
        egitim = [(r["varyant"], int(r["seed"])) for r in L if r["varyant"] != "k4_mekanik_kapi"]
        self.assertEqual(egitim, [("H01_altornek", 1), ("B1_rs_k00", 1), ("B2_tune_m01", 1), ("H02_motion", 1),
                                  ("B1_rs_k01", 1), ("H03_dikey", 1), ("B1_rs_k02", 1), ("H01_altornek", 2),
                                  ("B1_rs_k00", 2), ("B2_tune_m01", 2), ("H02_motion", 2), ("B1_rs_k01", 2),
                                  ("baseline_proxy", 4), ("baseline_proxy", 5)])
        kayit = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8"))["politikalar"]
        for r in L:
            self.assertEqual(list(r), list(V3))  # kuyruk.py ekle anahtar sırası
            if r["varyant"] == "k4_mekanik_kapi":
                self.assertEqual(r["asama"], 3)
                self.assertFalse(r["gpu_zorunlu"])
                continue
            self.assertEqual((r["asama"], r["gpu_zorunlu"], r["kural"], r["zaman_siniri_dk"]),
                             (2, True, V3["kural"], V3["zaman_siniri_dk"]))
            ek = self._on_ek(r)
            self.assertIn("--workers", r["komut"])
            self.assertEqual(O._arg(r["komut"], "--workers"), "4")
            self.assertNotIn("onay_", O._arg(r["komut"], "--eval-listeler"))
            if r["varyant"] == "baseline_proxy":
                self.assertEqual(ek, [])
                continue
            pol = Path(O._arg(r["komut"], "--aug-json"))
            self.assertEqual(O.sha256_dosya(pol), kayit[r["varyant"]]["sha256"])
            self.assertEqual("--ek-aug" in r["komut"], kayit[r["varyant"]]["ek_aug_gerek"])

    def test_duman_icerik(self):
        L = satirlar("k4-duman")
        self.assertEqual([r["varyant"] for r in L], ["k4_duman_B0", "k4_duman_hepsi8", "k4_duman_B1_k00",
                                                    "k4_duman_B2_m01", "k4_mekanik_kapi"])
        for r in L[:4]:
            self.assertEqual((r["asama"], r["seed"]), (1, "1"))
            for x, v in (("--fraction", "2000"), ("--epochs", "3"), ("--workers", "4"), ("--alt-kume-seed", "0")):
                self.assertEqual(O._arg(r["komut"], x), v)
        pol = json.loads(Path(O._arg(L[1]["komut"], "--aug-json")).read_text(encoding="utf-8"))
        self.assertEqual(O.politika_beklenen_etkin(pol), list(AU.ZINCIR_SIRASI_2))  # 8 grubun hepsi
        self.assertEqual(L[4]["asama"], 2)

    def test_beklenti_dosyalari(self):
        for ad, asamalar in (("k4-tur1", {"2", "3"}), ("k4-duman", {"1", "2"})):
            B = json.loads((O.KUYRUK_DIZINI / f"{ad}.beklenti.json").read_text(encoding="utf-8"))
            self.assertEqual(set(B["asama"]), asamalar)
            for k, a in B["asama"].items():
                for r in a["kurallar"]:
                    if r["tur"] in ("aralik", "tavan"):
                        self.assertIn("kaynak", r)
            satir_asamalari = {str(r["asama"]) for r in satirlar(ad)}
            self.assertEqual(satir_asamalari, asamalar)

    def test_b2_durumu_c1_tamamlandi(self):
        """(Ç2, Ek C — deney-gelistirici, 2026-10-10) GÜNCELLEME: eski test (test_b2_durumu_m01_bekliyor) K4-ÖNCESİ
        anlık durumu (1 mutasyon, m01 s1+s2 istekli) sınıyordu. Ç1 tamamlandı: Mod B, 6 mutasyon (MAKS), hepsi s1+s2
        istekli ve uygunluğu bilinir; RNG durumu kayıtlı. Ç2 bu durumu AÇMAZ (Ç2 = varyantlar/B2_tune_d2k)."""
        d = json.loads((O.WS / "varyantlar" / "B2_tune" / "durum.json").read_text(encoding="utf-8"))
        self.assertEqual((d["mod"], d["rejim"], d["varyant_onek"]), ("B", "proxy", "B2_tune_m"))
        self.assertEqual([m["varyant"] for m in d["mutasyonlar"]], [f"B2_tune_m{j:02d}" for j in range(1, 7)])
        for m in d["mutasyonlar"]:
            self.assertEqual(sorted(int(x["seed"]) for x in m["istekler"]), [1, 2])
            self.assertIsNotNone(m["uygunluk"])
        self.assertIsNotNone(d["rng_durumu"])


class MekanikKapi(unittest.TestCase):
    def setUp(self):
        self.td = Path(tempfile.mkdtemp())
        self.runs = self.td / "runs"
        self.kayit = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8"))
        self.pol = O.WS / self.kayit["politikalar"]["H01_altornek"]["yol"]

    def tearDown(self):
        shutil.rmtree(self.td, ignore_errors=True)

    def _k(self, rid, varyant="H01_altornek", metrics=None, etkin=("alt_ornek_buyut",), ek=True, pol=None, rc=0):
        komut = O.ortak_komut(1, aug_json=pol or self.pol, ek_aug=ek)
        rd = run_dizini_yaz(self.runs, rid, varyant, 1, metrics or metrik(), rc=rc, komut=komut,
                            etkin=list(etkin) if etkin is not None else None)
        return O.kosum_oku(rd)

    def test_gecer(self):
        self.assertEqual(MK.kosum_denetle(self._k("a"), self.kayit, {}), [])

    def test_etkin_uyusmaz_ve_eksik(self):
        self.assertTrue(any("M5" in x for x in MK.kosum_denetle(self._k("a", etkin=("sis",)), self.kayit, {})))
        self.assertTrue(any("ek_aug.json yok" in x for x in MK.kosum_denetle(self._k("b", etkin=None), self.kayit, {})))
        self.assertTrue(any("--ek-aug verilmemiş" in x for x in MK.kosum_denetle(self._k("c", ek=False), self.kayit, {})))

    def test_sha_degisimi(self):
        kopya = self.td / "politika.json"
        d = json.loads(self.pol.read_text(encoding="utf-8"))
        d["_aciklama"] = "değişti"
        kopya.write_text(json.dumps(d), encoding="utf-8")
        self.assertTrue(any("M4" in x for x in MK.kosum_denetle(self._k("a", pol=kopya), self.kayit, {})))

    def test_map50_nan_rc_sizinti_plasebo(self):
        self.assertTrue(any("M3" in x for x in MK.kosum_denetle(self._k("a", metrics=metrik(**{"val_mAP50": 0.4})),
                                                                 self.kayit, {})))
        m = metrik()
        m["weather_dev_mAP50_95"] = float("nan")
        self.assertTrue(any("NaN" in x for x in MK.kosum_denetle(self._k("b", metrics=m), self.kayit, {})))
        self.assertTrue(any("rc=1" in x for x in MK.kosum_denetle(self._k("c", rc=1), self.kayit, {})))
        self.assertTrue(any("M7" in x for x in MK.kosum_denetle(self._k("d", metrics=metrik(onay_x=0.9)), self.kayit,
                                                                 {})))
        self.assertTrue(any("M6" in x for x in MK.kosum_denetle(self._k("e"), self.kayit, {("proxy", 1): [0.981]})))

    def test_ek_augsuz_politika(self):
        h07 = O.WS / self.kayit["politikalar"]["H07_scale09"]["yol"]
        k = self._k("a", varyant="H07_scale09", etkin=None, ek=False, pol=h07)
        self.assertEqual(MK.kosum_denetle(k, self.kayit, {}), [])

    def test_beklenti_kontrol_sentetik_kuyruk(self):
        """Gerçek beklenti_kontrol.py ile k4-tur1.beklenti.json aşama 2 kapısı sentetik koşumlarda GEÇER."""
        kok = self.td / "ws"
        (kok / "kuyruk").mkdir(parents=True)
        shutil.copy(O.KUYRUK_DIZINI / "k4-tur1.beklenti.json", kok / "kuyruk" / "k4-tur1.beklenti.json")
        for i, (v, s, val) in enumerate([("baseline_proxy", 4, 0.9811), ("baseline_proxy", 5, 0.9822),
                                         ("H01_altornek", 1, 0.9805), ("H01_altornek", 2, 0.9809)]):
            rd = kok / "runs" / f"r{i}"
            rd.mkdir(parents=True)
            (rd / "config.json").write_text(json.dumps({"run_id": f"r{i}", "varyant": v, "seed": str(s),
                                                        "kuyruk": "k4-tur1", "asama": 2}), encoding="utf-8")
            (rd / ".done").write_text(json.dumps({"rc": 0, "sure_sn": 2600, "metrics": metrik(
                val=val, egitim_sure_sn=2500.0, val_mAP50=0.995)}), encoding="utf-8")
        B = json.loads((kok / "kuyruk" / "k4-tur1.beklenti.json").read_text(encoding="utf-8"))
        B["asama"]["2"]["kurallar"] = [r for r in B["asama"]["2"]["kurallar"] if r["tur"] != "min_kosum"] + [
            {"tur": "min_kosum", "n": 4}]
        (kok / "kuyruk" / "k4-tur1.beklenti.json").write_text(json.dumps(B), encoding="utf-8")
        r = subprocess.run([sys.executable, str(O.SKILL_SCRIPTS / "beklenti_kontrol.py"), "--kok", str(kok),
                            "--kuyruk", "k4-tur1", "--asama", "2"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout[-1500:])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    unittest.main(verbosity=2)
