# -*- coding: utf-8 -*-
"""crpd_to_yolo.py testi — SENTETİK ağaç (geçici dizin), gerçek veriye dokunmaz.
(1) Birim: satır ayrıştırma, köşe→ZARF (elle hesaplanmış örnekler + bağımsız min/max), YOLO satırı (elle), kırpma,
    ccpd_to_yolo.etiket_kutusu ile birebir aynı kural.
(2) Uçtan uca: resmi → dogrula → sizinti → kur (--test'siz RED) → kur --test → istatistik.
    Enjeksiyon: CCPD2019 görüntüsünün bayt kopyası (sha1), yeniden kodlanmış + yeniden boyutlanmış kopyası (dHash),
    aynı plaka dizisini taşıyan FARKLI görüntü (çıkarılMAMALI), CRPD içi bayt tekrarı (yalnız birleşik listeden).
(3) rakip_kos test kilidi: KILITLI_crpd_test*.yaml, lists/crpd_test*.txt, images dizini → RED (masum dilim adıyla bile).
Koşum: env/.venv/Scripts/python.exe -I scripts/testler/test_crpd_to_yolo.py
"""
import hashlib
import importlib.util
import json
import random
import shutil
import sys
import tempfile
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    pass

SCR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCR))


def yukle(ad):
    spec = importlib.util.spec_from_file_location(ad, SCR / f"{ad}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


cr = yukle("crpd_to_yolo")
cy = cr.cy
import rakip_kos as rk  # noqa: E402

SONUC = []


def kontrol(ad, kosul, detay=""):
    SONUC.append((ad, bool(kosul)))
    print(("GEÇTİ " if kosul else "KALDI ") + ad + (f" — {detay}" if detay else ""), flush=True)


def birim():
    m = cr.satir_ayristir("1124 919 1231 917 1232 956 1122 956 0 沪KA9986")
    kontrol("ayrıştırma: README biçimi", m and m["kose"] == [(1124, 919), (1231, 917), (1232, 956), (1122, 956)]
            and m["tip"] == 0 and m["icerik"] == "沪KA9986", str(m))
    kontrol("ayrıştırma: 9 alan → None", cr.satir_ayristir("1 2 3 4 5 6 7 8 0") is None)
    kontrol("ayrıştırma: sayı değil → None", cr.satir_ayristir("a 2 3 4 5 6 7 8 0 X") is None)
    # elle: zarf = (min x, min y, max x, max y)
    kontrol("zarf elle #1 (gerçek CRPD satırı 37_0078 #1)", cr.zarf(m["kose"]) == (1122, 917, 1232, 956), str(cr.zarf(m["kose"])))
    k2 = cr.satir_ayristir("100 50 200 80 190 120 90 90 0 X")["kose"]          # döndürülmüş dörtgen
    kontrol("zarf elle #2 (döndürülmüş)", cr.zarf(k2) == (90, 50, 200, 120), str(cr.zarf(k2)))
    # elle: W=1920, H=1080 → cx=1177/1920, cy=936.5/1080, w=110/1920, h=39/1080
    s, g = cr.yolo_satirlari([m], 1920, 1080)
    kontrol("YOLO satırı elle", s == ["0 0.613021 0.867130 0.057292 0.036111"] and g == 0, str(s))
    k3 = cr.satir_ayristir("-10 5 50 5 50 25 -10 25 0 X")
    s3, _ = cr.yolo_satirlari([k3], 100, 100)
    kontrol("kırpma: görüntü dışı köşe → 0'a kırpılır", s3 == ["0 0.250000 0.150000 0.500000 0.200000"], str(s3))
    k4 = cr.satir_ayristir("150 5 160 5 160 25 150 25 0 X")
    s4, g4 = cr.yolo_satirlari([k4], 100, 100)
    kontrol("kırpma: tamamen dışarıda → geçersiz sayılır", s4 == [] and g4 == 1)
    rnd = random.Random(0)
    ok = True
    for _ in range(1000):
        k = [(rnd.uniform(-50, 900), rnd.uniform(-50, 700)) for _ in range(4)]
        bag = (min(p[0] for p in k), min(p[1] for p in k), max(p[0] for p in k), max(p[1] for p in k))
        ok &= cr.zarf(k) == bag == cy.etiket_kutusu({"kose": k}, "kose_zarfi")
    kontrol("zarf = bağımsız min/max = ccpd_to_yolo.etiket_kutusu (1000 rastgele dörtgen)", ok)
    kontrol("köşe sırası denetimi", cr.kose_sirasi_ok(m["kose"]) and not cr.kose_sirasi_ok(list(reversed(m["kose"]))))


def jpg(yol: Path, W, H, tohum, kalite=95):
    import cv2
    import numpy as np
    r = np.random.default_rng(tohum)
    kucuk = r.integers(0, 255, (max(2, H // 40), max(2, W // 40), 3), dtype=np.uint8)
    im = cv2.resize(kucuk, (W, H), interpolation=cv2.INTER_CUBIC)
    yol.parent.mkdir(parents=True, exist_ok=True)
    ok, b = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, kalite])
    yol.write_bytes(b.tobytes())
    return im


def agac(kok: Path):
    import cv2
    veri = kok / "data"
    # CCPD2019 / CCPD2020 referansları
    c19 = veri / "raw" / "CCPD2019" / "ccpd_base"
    ad19 = "0100-90_90-100&500_300&560-300&560_100&560_100&500_300&500-0_0_22_27_27_33_16-100-50.jpg"   # 皖AY339S
    im19 = jpg(c19 / ad19, 720, 1160, 1)
    ad19b = "0100-90_90-110&500_310&560-310&560_110&560_110&500_310&500-0_0_3_27_27_33_16-100-50.jpg"
    jpg(c19 / ad19b, 720, 1160, 2)
    c20 = veri / "raw" / "ccpd2020" / "CCPD2020" / "ccpd_green" / "test"
    ad20 = "0100-90_90-100&500_300&560-300&560_100&560_100&500_300&500-0_0_3_24_30_32_24_33-100-50.jpg"
    jpg(c20 / ad20, 720, 1160, 3)
    (veri / "hash").mkdir(parents=True, exist_ok=True)
    (veri / "hash" / "ccpd2019_sha1_dhash.tsv").write_text(
        "".join(f"ccpd_base/{a}\t{cy._sha1_dhash(c19 / a)}\n" for a in (ad19, ad19b)), encoding="utf-8")
    (veri / "hash" / "ccpd2020_sha1_dhash.tsv").write_text(
        f"ccpd_green/test/{ad20}\t{cy._sha1_dhash(c20 / ad20)}\n", encoding="utf-8")
    (veri / "splits" / "ccpd_official").mkdir(parents=True, exist_ok=True)
    (veri / "splits" / "ccpd_official" / "train.txt").write_text(f"ccpd_base/{ad19}\nccpd_base/{ad19b}\n", encoding="utf-8")
    (veri / "splits" / "ccpd_official" / "ccpd_fn.txt").write_text(f"ccpd_fn/{ad19}\n", encoding="utf-8")
    (veri / "yolo" / "lists").mkdir(parents=True, exist_ok=True)
    (veri / "yolo" / "lists" / "proxy_train_s0.txt").write_text("x.jpg\n", encoding="utf-8")
    # CRPD
    ham = veri / "raw" / "crpd"
    etiketler = {
        "single": {"s_kopya": ["100 500 300 500 300 560 100 560 0 皖AY339S"],                 # bayt kopyası
                   "s_yakin": ["100 500 300 500 300 560 100 560 0 皖AY339S"],                 # yeniden kodlanmış
                   "s_ayniplaka": ["1124 919 1231 917 1232 956 1122 956 0 皖AY339S"],         # farklı görüntü
                   "s_temiz": ["100 50 200 80 190 120 90 90 1 川A12345"]},
        "double": {"d_1": ["10 10 60 10 60 30 10 30 0 川A11111", "-10 5 50 5 50 25 -10 25 0 川A22222"],
                   "d_2": ["10 10 60 10 60 30 10 30 0 川A33333", "100 100 160 100 160 120 100 120 3 川A44444"]},
        "multi": {"m_1": ["10 10 60 10 60 30 10 30 0 A", "100 100 160 100 160 120 100 120 0 B",
                          "200 200 260 200 260 220 200 220 2 C"],
                  "m_tekrar": ["10 10 60 10 60 30 10 30 0 川A11111", "-10 5 50 5 50 25 -10 25 0 川A22222"]}}
    boyut = {"s_ayniplaka": (1920, 1080), "s_temiz": (1280, 720)}
    tohum = 100
    for alt, d in etiketler.items():
        uyeler = []
        for ad, satirlar in d.items():
            ip = ham / f"CRPD_{alt}" / "test" / "images" / f"{ad}.jpg"
            lp = ham / f"CRPD_{alt}" / "test" / "labels" / f"{ad}.txt"
            ip.parent.mkdir(parents=True, exist_ok=True)
            lp.parent.mkdir(parents=True, exist_ok=True)
            if ad == "s_kopya":
                shutil.copyfile(c19 / ad19, ip)
            elif ad == "s_yakin":
                b = cv2.imencode(".jpg", cv2.resize(im19, (700, 1130), interpolation=cv2.INTER_AREA),
                                 [cv2.IMWRITE_JPEG_QUALITY, 60])[1]
                ip.write_bytes(b.tobytes())
            elif ad == "m_tekrar":
                shutil.copyfile(ham / "CRPD_double" / "test" / "images" / "d_1.jpg", ip)
            else:
                tohum += 1
                W, H = boyut.get(ad, (640, 480))
                jpg(ip, W, H, tohum)
            lp.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
            uyeler += [{"ad": f"CRPD_{alt}/test/images/{ad}.jpg", "dizin": False},
                       {"ad": f"CRPD_{alt}/test/labels/{ad}.txt", "dizin": False}]
        (ham / f"uyeler_{alt}.json").write_text(json.dumps(
            {"uyeler": uyeler, "merkez_dizin_sha256": "x", "boyut": 0, "last_modified": "x"}), encoding="utf-8")
    return veri


def uctan_uca():
    tmp = Path(tempfile.mkdtemp(prefix="crpd_test_"))
    try:
        veri = agac(tmp)
        A = ["--veri", str(veri), "--uzun-yol"]
        kontrol("resmi rc=0", cr.main(A + ["resmi"]) == 0)
        kontrol("resmi: single listesi 4 görüntü",
                len((veri / "splits" / "crpd_official" / "single_test.txt").read_text(encoding="utf-8").split()) == 4)
        kontrol("dogrula rc=0", cr.main(A + ["dogrula"]) == 0)
        dg = json.loads((veri / "splits" / "crpd_dogrulama.json").read_text(encoding="utf-8"))
        kontrol("dogrula: plaka sayıları 4/4/5", [dg["altlar"][a]["plaka"] for a in ("single", "double", "multi")] == [4, 4, 5])
        kontrol("dogrula: görüntü dışı köşeli plaka (double 1 + multi 1)",
                dg["altlar"]["double"].get("goruntu_disi_koseli_plaka") == 1
                and dg["altlar"]["multi"].get("goruntu_disi_koseli_plaka") == 1)
        kontrol("dogrula: 720x1160 boyutu okundu", dg["goruntuler"]["CRPD_single/test/images/s_kopya.jpg"]["W"] == 720)
        kontrol("sizinti rc=0", cr.main(A + ["sizinti", "--isci", "2"]) == 0)
        sz = json.loads((veri / "splits" / "crpd_sizinti.json").read_text(encoding="utf-8"))
        kontrol("sizinti: sha1 eş = 1 (s_kopya)", sz["sha1_es"] == 1 and "CRPD_single/test/images/s_kopya.jpg" in sz["sha1_es_ayrinti"],
                str(sz["sha1_es"]))
        kontrol("sizinti: yeniden kodlanmış yakın kopya yakalandı",
                "CRPD_single/test/images/s_yakin.jpg" in sz["cikarilacak"], str(sz["kopya"].get("CRPD_single/test/images/s_yakin.jpg")))
        kontrol("sizinti: aynı plaka ama farklı görüntü ÇIKARILMADI",
                "CRPD_single/test/images/s_ayniplaka.jpg" not in sz["cikarilacak"] and sz["ayni_plaka_crpd_goruntu"] >= 3,
                f"ayni_plaka_crpd_goruntu={sz['ayni_plaka_crpd_goruntu']}")
        kontrol("sizinti: temiz görüntü çıkarılmadı", "CRPD_single/test/images/s_temiz.jpg" not in sz["cikarilacak"])
        kontrol("sizinti: çıkarılacak = 2", len(sz["cikarilacak"]) == 2, str(sz["cikarilacak"]))
        kontrol("sizinti: CRPD içi sha1 tekrar grubu = 1", sz["crpd_ici_sha1_tekrar_grup"] == 1)
        try:
            cr.main(A + ["kur"])
            kontrol("kur --test'siz REDDEDER", False)
        except SystemExit:
            kontrol("kur --test'siz REDDEDER", True)
        kontrol("kur --test rc=0", cr.main(A + ["kur", "--test", "--isci", "2"]) == 0)
        kr = json.loads((veri / "yolo" / "crpd_kurulum_raporu.json").read_text(encoding="utf-8"))
        b = kr["bolumler"]
        kontrol("kur: single 4−2 kopya = 2 görüntü", b["crpd_test_single"]["yazilan"] == 2)
        kontrol("kur: double 2 görüntü / 4 kutu", b["crpd_test_double"]["yazilan"] == 2 and b["crpd_test_double"]["kutu"] == 4)
        kontrol("kur: multi 2 görüntü / 5 kutu (tekrar alt kümede kalır)",
                b["crpd_test_multi"]["yazilan"] == 2 and b["crpd_test_multi"]["kutu"] == 5)
        kontrol("kur: birleşik = 2+2+2−1 iç tekrar = 5", b["crpd_test"]["yazilan"] == 5, str(b["crpd_test"]["yazilan"]))
        lab = veri / "yolo" / "crpd_test_double" / "labels" / "test__crpd_double__d_1.txt"
        kontrol("kur: çok plakalı etiket + kırpma (elle)", lab.read_text(encoding="ascii").splitlines() ==
                ["0 0.054688 0.041667 0.078125 0.041667", "0 0.039062 0.031250 0.078125 0.041667"],
                lab.read_text(encoding="ascii"))
        img = veri / "yolo" / "crpd_test" / "images" / "test__crpd_single__s_temiz.jpg"
        kontrol("kur: hardlink (st_nlink ≥ 2) + ad öneki test__crpd_", img.exists() and img.stat().st_nlink >= 2)
        lab2 = veri / "yolo" / "crpd_test" / "labels" / "test__crpd_single__s_temiz.txt"
        # elle: zarf (90,50,200,120), W=1280,H=720 → cx=145/1280, cy=85/720, w=110/1280, h=70/720
        kontrol("kur: döndürülmüş dörtgen zarfı (elle)",
                lab2.read_text(encoding="ascii").strip() == "0 0.113281 0.118056 0.085938 0.097222", lab2.read_text(encoding="ascii"))
        # kilit
        for ad in ("crpd_test", "crpd_test_single", "crpd_test_double", "crpd_test_multi"):
            y = veri / "yolo" / "yaml" / f"KILITLI_{ad}.yaml"
            lst = veri / "yolo" / "lists" / f"{ad}.txt"
            kontrol(f"kilit RED: KILITLI_{ad}.yaml", rk.test_nedeni("harici", y) is not None)
            kontrol(f"kilit RED: lists/{ad}.txt (masum dilim adı)", rk.test_nedeni("harici", lst) is not None,
                    str(rk.test_nedeni("harici", lst))[:90])
            kontrol(f"kilit RED: {ad}/images dizini", rk.test_nedeni("harici", veri / "yolo" / ad / "images") is not None)
        kontrol("istatistik rc=0", cr.main(A + ["istatistik"]) == 0)
        ist = json.loads((veri / "splits" / "crpd_istatistik.json").read_text(encoding="utf-8"))
        kontrol("istatistik: birleşik plaka = 2+4+5−2 = 9", ist["crpd"]["crpd_test"]["plaka"] == 9, str(ist["crpd"]["crpd_test"]["plaka"]))
        # CCPD referansı adın köşelerinden: zarf 200×60 px, 720×1160 → göreli alan 12000/835200
        kontrol("istatistik: CCPD fn referansı addan (elle)",
                abs(ist["ccpd"]["ccpd2019_fn"]["goreli_alan"]["p50"] - round(12000 / 835200, 6)) < 1e-9,
                str(ist["ccpd"]["ccpd2019_fn"]["goreli_alan"]["p50"]))
        kontrol("istatistik: eksik referans listeleri raporlandı", "ccpd2019_blur" in ist["ccpd_eksik_liste"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    birim()
    uctan_uca()
    k = sum(not ok for _, ok in SONUC)
    print(f"\nSONUÇ: {len(SONUC) - k}/{len(SONUC)} GEÇTİ" + ("" if k == 0 else f" — {k} KALDI"))
    sys.exit(1 if k else 0)
