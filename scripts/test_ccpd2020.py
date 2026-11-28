# -*- coding: utf-8 -*-
"""ccpd_to_yolo.py CCPD2020 eklerinin (ccpd2020-dogrula / -sizinti / -kur) testi — SENTETİK ağaç (geçici dizin),
gerçek veriye dokunmaz. CCPD2019 sentetik ağacı test_ccpd_to_yolo.sentetik_agac ile kurulur.
Ayrıca: CCPD2020 komutları CCPD2019 YOLO çıktılarını (liste/yaml/rapor) bayt-bayt değiştirmemeli; rakip_kos test kilidi
CCPD2020 test listesini/yaml'ını/dizinini REDDETMELİ, val'i KABUL etmeli.
Koşum: env/.venv/Scripts/python.exe -I scripts/test_ccpd2020.py
"""
import hashlib
import importlib.util
import json
import random
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def yukle(ad):
    spec = importlib.util.spec_from_file_location(ad, HERE / f"{ad}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


cy = yukle("ccpd_to_yolo")
t19 = yukle("test_ccpd_to_yolo")
import rakip_kos as rk  # noqa: E402

SONUC = []


def kontrol(ad, kosul, detay=""):
    SONUC.append((ad, bool(kosul)))
    print(("GEÇTİ " if kosul else "KALDI ") + ad + (f" — {detay}" if detay else ""), flush=True)


def sha(p: Path):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def birim():
    kontrol("plaka_coz: README örneği (7 krk)", cy.plaka_coz("0_0_22_27_27_33_16") == "皖AY339S",
            cy.plaka_coz("0_0_22_27_27_33_16"))
    kontrol("plaka_coz: 8 krk yeşil plaka", cy.plaka_coz("0_0_3_24_30_32_24_33") == "皖AD06809",
            cy.plaka_coz("0_0_3_24_30_32_24_33"))
    kontrol("plaka_coz: geçersiz indeks → None", cy.plaka_coz("0_25_3_24_30_32_24_33") is None
            and cy.plaka_coz("x_1") is None)
    kontrol("kutu_iou: özdeş=1, ayrık=0, yarı", cy.kutu_iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0
            and cy.kutu_iou((0, 0, 10, 10), (20, 20, 30, 30)) == 0.0
            and abs(cy.kutu_iou((0, 0, 10, 10), (0, 0, 10, 5)) - 0.5) < 1e-12)
    import numpy as np
    dm, am = cy.min_hamming(np.array([0b1011, 0], dtype=np.uint64), np.array([0b1000, 0b1011, 0xFF], dtype=np.uint64))
    kontrol("min_hamming: değer + argmin", list(dm) == [0, 1] and list(am) == [1, 0], f"{list(dm)} {list(am)}")
    kontrol("hamming_hist kovaları", cy.hamming_hist([0, 3, 5, 12, 40]) == {"0": 1, "1-4": 1, "5-8": 1, "9-12": 1, ">12": 1})


def g_agac(veri: Path, L19):
    """CCPD2020 sentetik ağacı + enjeksiyonlar. Döner: beklenenler sözlüğü."""
    from PIL import Image, ImageDraw
    rnd = random.Random(11)
    ham = veri / "raw" / "ccpd2020" / "CCPD2020" / "ccpd_green"
    ham19 = veri / "raw" / "CCPD2019"
    n = {"train": 12, "val": 6, "test": 8}
    adlar = {b: [] for b in n}
    zarf_esit = {b: 0 for b in n}

    def ad_uret(x1, y1, x2, y2, kayma, plaka, no):
        kose = f"{x2}&{y2}_{x1}&{y2}_{x1}&{y1}_{x2}&{y1}"
        bb = f"{x1 - kayma}&{y1}_{x2}&{y2 + kayma}"
        return f"0{no:011d}-90_90-{bb}-{kose}-{plaka}-100-20.jpg"

    for b, k in n.items():
        (ham / b).mkdir(parents=True)
        for i in range(k):
            x1, y1 = rnd.randint(100, 400), rnd.randint(300, 800)
            x2, y2 = x1 + rnd.randint(150, 250), y1 + rnd.randint(50, 90)
            kayma = 0 if i % 2 == 0 else 12          # tek indekslerde bbox alanı zarftan sapar
            zarf_esit[b] += kayma == 0
            plaka = f"0_0_3_{24 + i % 10}_{24 + (i + 1) % 10}_{24 + (i + 2) % 10}_{24 + (i + 3) % 10}_{24 + (i + 4) % 10}"  # 皖AD+rakam
            if b == "train" and i == 1:
                plaka = "0_0_3_1_2_3_4_31"
            if b == "val" and i == 1:
                plaka = "0_0_3_1_2_3_4_31"           # (E4) val↔train aynı yeşil plaka
            ad = ad_uret(x1, y1, x2, y2, kayma, plaka, 1000 * len(b) + i)
            im = Image.new("RGB", (720, 1160), (rnd.randint(0, 255), 90, 30))
            ImageDraw.Draw(im).rectangle([x1, y1, x2, y2], fill=(40, 200, 60))
            im.save(ham / b / ad, quality=90)
            adlar[b].append(ad)
    # (E1) bir CCPD2020 val görüntüsü = CCPD2019 train görüntüsünün bayt-özdeş kopyası (farklı ad)
    shutil.copy(ham19 / L19["train"][0], ham / "val" / ad_uret(200, 400, 400, 470, 0, "0_0_3_9_9_9_9_29", 900001))
    zarf_esit["val"] += 1
    # (E2) bir CCPD2020 test görüntüsü = CCPD2020 train görüntüsünün bayt-özdeş kopyası
    shutil.copy(ham / "train" / adlar["train"][0], ham / "test" / ad_uret(200, 400, 400, 470, 0, "0_0_3_8_8_8_8_28", 900002))
    zarf_esit["test"] += 1
    # (E3) bir CCPD2020 test plakasının ilk 7 karakteri bir CCPD2019 val plakasına eşit (yalnız tanı)
    p19 = next(m["plaka"] for m in map(cy.ayristir, L19["val"]) if cy.plaka_coz(m["plaka"]))   # çözülebilir 2019 plakası
    im = Image.new("RGB", (720, 1160), (5, 5, 5))
    im.save(ham / "test" / ad_uret(200, 400, 400, 470, 0, p19 + "_30", 900003), quality=90)
    zarf_esit["test"] += 1
    return {"n": {"train": 12, "val": 7, "test": 10}, "zarf_esit": zarf_esit, "p19": p19}


def uctan_uca():
    tmp = Path(tempfile.mkdtemp(prefix="ccpd2020_test_"))
    veri = tmp / "data"
    L19, _ = t19.sentetik_agac(veri)
    V = ["--veri", str(veri)]
    # CCPD2019 tarafı: proxy + kur (yaml 'train' alanı proxy_train_s0'a gider)
    cy.main(V + ["proxy", "--n", "20", "--v", "30", "--m", "10"])
    cy.main(V + ["kur", "--bolumler", "proxy_train_s0,proxy_val_s0", "--isci", "2"])
    yolo = cy.kisa_yol(veri) / "yolo"
    once = {str(p.relative_to(yolo)): sha(p) for p in yolo.rglob("*") if p.is_file()}
    B = g_agac(veri, L19)

    # dogrula
    rc = cy.main(V + ["ccpd2020-dogrula", "--isci", "2"])
    dg = json.loads((veri / "splits" / "ccpd2020_dogrulama.json").read_text(encoding="utf-8"))
    bl = dg["bolumler"]
    kontrol("ccpd2020-dogrula: rc 0 + bölüm sayıları", rc == 0 and {b: bl[b]["jpg"] for b in bl} == B["n"],
            str({b: bl[b]["jpg"] for b in bl}))
    kontrol("ccpd2020-dogrula: plaka uzunluğu yalnız 8, çözülemeyen 0",
            all(bl[b]["plaka_uzunlugu"] == {"8": B["n"][b]} and bl[b]["plaka_cozulemeyen"] == 0 for b in bl)
            and all(bl[b]["ayristirilamayan"] == 0 for b in bl))
    kontrol("ccpd2020-dogrula: IoU=1 sayısı = bbox≡zarf enjekte sayısı",
            all(bl[b]["bbox_zarf_iou"]["iou_eq_1"] == B["zarf_esit"][b] for b in bl),
            str({b: (bl[b]["bbox_zarf_iou"]["iou_eq_1"], B["zarf_esit"][b]) for b in bl}))
    kontrol("ccpd2020-dogrula: >3px fark = sapan sayısı", all(bl[b]["bbox_kose_farki_gt3px"] == B["n"][b] - B["zarf_esit"][b]
                                                            for b in bl))
    kontrol("ccpd2020-dogrula: boyut 720x1160, köşe sırası README", all(bl[b]["boyut_dagilimi"] == {"720x1160": B["n"][b]}
                                                                       and bl[b]["kose_sirasi_readme_disi"] == 0 for b in bl))
    resmi = veri / "splits" / "ccpd2020_official"
    kontrol("ccpd2020-dogrula: resmî listeler yazıldı", all(len(cy.liste_oku(resmi / f"{b}.txt")) == B["n"][b] for b in B["n"]))
    rc2 = cy.main(V + ["ccpd2020-dogrula", "--isci", "2"])
    kontrol("ccpd2020-dogrula: ikinci koşum idempotent (rc 0, liste sha aynı)", rc2 == 0
            and json.loads((veri / "splits" / "ccpd2020_dogrulama.json").read_text(encoding="utf-8"))["resmi_liste_sha256"]
            == dg["resmi_liste_sha256"])
    (resmi / "val.txt").write_text("degisik\n", encoding="utf-8")
    try:
        cy.main(V + ["ccpd2020-dogrula", "--isci", "2"])
        kontrol("ccpd2020-dogrula: farklı mevcut liste --zorla olmadan reddedilir", False)
    except SystemExit:
        kontrol("ccpd2020-dogrula: farklı mevcut liste --zorla olmadan reddedilir", True)
    cy.main(V + ["ccpd2020-dogrula", "--isci", "2", "--zorla"])

    # dhash64_bayt ≡ dhash64
    g1 = cy.g_ham(type("A", (), {"ham2020": None})(), cy.Ortam(type("A", (), {"veri": str(veri), "ham": None,
                                                                             "uzun_yol": False, "seed": 0})()))
    ornek = [g1 / r for r in cy.liste_oku(resmi / "train.txt")[:5]]
    kontrol("dhash64_bayt ≡ dhash64 (5 dosya)", all(cy.dhash64(str(p)) == cy.dhash64_bayt(p.read_bytes()) for p in ornek))

    # sizinti
    rc = cy.main(V + ["ccpd2020-sizinti", "--isci", "2"])
    sz = json.loads((veri / "splits" / "ccpd2020_sizinti.json").read_text(encoding="utf-8"))
    kontrol("ccpd2020-sizinti: rc 0, okunamayan 0", rc == 0 and not any(sz["okunamayan"].values()))
    kontrol("ccpd2020-sizinti: (E1) val→CCPD2019 train bayt-özdeş = 1, diğerleri 0",
            sz["bayt_ozdes_ccpd2019"]["val→train"] == 1 and sz["bayt_ozdes_ccpd2019_tum"] == {"train": 0, "val": 1, "test": 0},
            str(sz["bayt_ozdes_ccpd2019_tum"]))
    kontrol("ccpd2020-sizinti: (E2) CCPD2020 train∩test bayt-özdeş = 1",
            sz["bayt_ozdes_ccpd2020_ici"] == {"train∩val": 0, "train∩test": 1, "val∩test": 0}, str(sz["bayt_ozdes_ccpd2020_ici"]))
    kontrol("ccpd2020-sizinti: (E3) ilk-7 tanısı test→val = 1; tam plaka eşleşmesi 0",
            sz["ilk7_ccpd2019_plakasi"]["test→val"] == 1 and not any(sz["ayni_plaka_ccpd2019"].values()),
            f"{sz['ilk7_ccpd2019_plakasi']['test→val']}")
    kontrol("ccpd2020-sizinti: (E4) CCPD2020 train∩val aynı plaka ≥1",
            sz["ayni_plaka_ccpd2020_ici"]["train∩val"]["ortak_plaka_dizisi"] >= 1)
    yk = sz["dhash_ccpd2019_kosulsuz"]["val"]
    kontrol("ccpd2020-sizinti: (E1) dHash koşulsuz val min Hamming 0 + çift listede sha1_ayni",
            yk["min"] == 0 and yk["ccpd2019_train"]["0"] >= 1
            and any(c["sha1_ayni"] for c in sz["dhash_yakin_ciftler_le4"]["val"]), str(yk))
    kontrol("ccpd2020-sizinti: CCPD2020 içi plaka-koşullu dHash raporu var",
            "train→test" in sz["dhash_ccpd2020_ici_plaka_kosullu"])
    kontrol("ccpd2020-sizinti: CCPD2019 plaka uzunluğu yalnız 7 (sentetik)", set(sz["ccpd2019_plaka_uzunlugu"]) == {"7"},
            str(sz["ccpd2019_plaka_uzunlugu"]))
    kontrol("ccpd2020-sizinti: önbellek dosyaları yeni adlarla", (veri / "hash" / "ccpd2020_sha1_dhash.tsv").exists()
            and (veri / "hash" / "ccpd2019_sha1_dhash.tsv").exists() and not (veri / "hash" / "ccpd_sha1.tsv").exists())

    # kur
    for arg, ad in ((["--bolumler", "train"], "train reddedilir"), (["--bolumler", "val,test"], "test --test olmadan reddedilir")):
        try:
            cy.main(V + ["ccpd2020-kur", "--isci", "2"] + arg)
            kontrol(f"ccpd2020-kur: {ad}", False)
        except SystemExit:
            kontrol(f"ccpd2020-kur: {ad}", True)
    rc = cy.main(V + ["ccpd2020-kur", "--isci", "2"])
    lv = yolo / "lists" / "ccpd2020_val.txt"
    satir = cy.liste_oku(lv)
    kontrol("ccpd2020-kur val: rc 0, liste = 7, test kurulmadı", rc == 0 and len(satir) == 7
            and not (yolo / "ccpd2020_test").exists() and not (yolo / "yaml" / "KILITLI_ccpd2020_test.yaml").exists())
    kontrol("ccpd2020-kur val: ad biçimi val__ccpd_green__ + hardlink", all(Path(s).name.startswith("val__ccpd_green__") for s in satir)
            and all(Path(s).stat().st_nlink >= 2 for s in satir))
    uy = 0
    for s in satir:
        p = Path(s)
        m = cy.ayristir(p.name.split("__", 2)[2])
        bek = cy.yolo_satiri(cy.etiket_kutusu(m), 720, 1160)
        uy += (yolo / "ccpd2020_val" / "labels" / (p.stem + ".txt")).read_text(encoding="ascii").strip() != bek
    kontrol("ccpd2020-kur val: etiketler = 4 köşe zarfı (uyumsuz 0)", uy == 0, str(uy))
    yv = (yolo / "yaml" / "ccpd2020_val.yaml").read_text(encoding="utf-8")
    kontrol("ccpd2020-kur val: yaml train=CCPD2019 proxy_train_s0, val=ccpd2020_val",
            "train: 'lists/proxy_train_s0.txt'" in yv and "val: 'lists/ccpd2020_val.txt'" in yv and f"path: '{yolo}'" in yv)
    rc = cy.main(V + ["ccpd2020-kur", "--isci", "2", "--bolumler", "val,test", "--test"])
    lt = yolo / "lists" / "ccpd2020_test.txt"
    kontrol("ccpd2020-kur --test: test 10 + KILITLI yaml", rc == 0 and len(cy.liste_oku(lt)) == 10
            and (yolo / "yaml" / "KILITLI_ccpd2020_test.yaml").exists()
            and all(Path(s).name.startswith("test__ccpd_green__") for s in cy.liste_oku(lt)))
    kontrol("ccpd2020-kur: ikinci koşum yeni hardlink 0", json.loads((yolo / "ccpd2020_kurulum_raporu.json").read_text(
        encoding="utf-8"))["ccpd2020_val"]["yeni_hardlink"] == 0)

    # test kilidi (rakip_kos değiştirilmeden)
    red = {"KILITLI_ccpd2020_test.yaml": ("ccpd2020", yolo / "yaml" / "KILITLI_ccpd2020_test.yaml"),
           "lists/ccpd2020_test.txt (masum dilim adı)": ("g2020", lt),
           "ccpd2020_test/images dizini": ("g2020", yolo / "ccpd2020_test" / "images"),
           "dilim adı test_ccpd2020": ("test_ccpd2020", lv)}
    for ad, (d, k) in red.items():
        n = rk.test_nedeni(d, k)
        kontrol(f"test kilidi RED: {ad}", n is not None, str(n)[:90])
    for ad, (d, k) in {"yaml/ccpd2020_val.yaml": ("ccpd2020_val", yolo / "yaml" / "ccpd2020_val.yaml"),
                       "lists/ccpd2020_val.txt": ("ccpd2020_val", lv)}.items():
        n = rk.test_nedeni(d, k)
        kontrol(f"test kilidi KABUL: {ad}", n is None, str(n))

    # CCPD2019 çıktıları değişmedi
    sonra = {str(p.relative_to(yolo)): sha(p) for p in yolo.rglob("*") if p.is_file()}
    degisen = [k for k in once if sonra.get(k) != once[k]]
    yeni = [k for k in sonra if k not in once]
    kontrol("CCPD2019 YOLO dosyaları bayt-bayt aynı (değişen 0)", not degisen, str(degisen[:5]))
    kontrol("yeni dosyaların hepsi ccpd2020 adlı", all("ccpd2020" in k for k in yeni), str([k for k in yeni if "ccpd2020" not in k][:5]))
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    birim()
    uctan_uca()
    n = sum(ok for _, ok in SONUC)
    print(f"\nÖZET: {n}/{len(SONUC)} geçti")
    sys.exit(0 if n == len(SONUC) else 1)
