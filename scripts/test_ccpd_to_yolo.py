# -*- coding: utf-8 -*-
"""ccpd_to_yolo.py birim/uçtan uca testi — SENTETİK CCPD ağacı (geçici dizin), gerçek veriye dokunmaz.
Koşum: env/.venv/Scripts/python.exe -I scripts/test_ccpd_to_yolo.py
"""
import importlib.util
import json
import os
import random
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("ccpd_to_yolo", HERE / "ccpd_to_yolo.py")
cy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cy)

SONUC = []
ENJEKTE = {}   # sentetik ağaçta test ile bayt-özdeş yapılan val/weather görüntüleri


def kontrol(ad, kosul, detay=""):
    SONUC.append((ad, bool(kosul)))
    print(("GEÇTİ " if kosul else "KALDI ") + ad + (f" — {detay}" if detay else ""), flush=True)


def test_ayristir():
    ad = "025-95_113-154&383_386&473-386&473_177&454_154&383_363&402-0_0_22_27_27_33_16-37-15.jpg"  # README örneği
    m = cy.ayristir(ad)
    kontrol("ayristir: README örneği", m and m["bbox"] == (154, 383, 386, 473) and m["egim_h"] == 95
            and m["egim_v"] == 113 and m["plaka"] == "0_0_22_27_27_33_16" and m["parlaklik"] == 37
            and m["bulaniklik"] == 15 and len(m["kose"]) == 4, str(m and m["bbox"]))
    s = cy.yolo_satiri(m["bbox"], 720, 1160)
    kontrol("yolo_satiri: 720x1160 normalize", s == "0 0.375000 0.368966 0.322222 0.077586", s)
    kontrol("yolo_satiri: kırpma (taşan bbox)", cy.yolo_satiri((-10, 1100, 50, 1200), 720, 1160) ==
            "0 0.034722 0.974138 0.069444 0.051724")
    kontrol("yolo_satiri: dejenere → None", cy.yolo_satiri((10, 10, 10, 50), 720, 1160) is None)
    kontrol("ayristir: ccpd_np tarzı ad → None", cy.ayristir("ccpd_np/1005.jpg") is None)
    kontrol("etiket_kutusu: README örneğinde zarf = bbox", cy.etiket_kutusu(m) == (154, 383, 386, 473)
            and cy.etiket_kutusu(m, "bbox") == m["bbox"])
    m2 = cy.ayristir("ccpd_base/0092816091954-94_82-181&490_358&548-363&554_189&540_190&484_364&498-0_0_28_29_16_29_32-133-13.jpg")
    kontrol("etiket_kutusu: base örneğinde zarf ≠ bbox (köşelerden)", cy.etiket_kutusu(m2) == (189, 484, 364, 554)
            and cy.etiket_kutusu(m2, "bbox") == (181, 490, 358, 548), str(cy.etiket_kutusu(m2)))
    kontrol("egim_sapma", cy.egim_sapma({"egim_h": 70, "egim_v": 95}) == 20)
    a = cy.sirala_seedli([f"x{i}" for i in range(50)], 0)
    kontrol("sirala_seedli deterministik + seed'e duyarlı", a == cy.sirala_seedli([f"x{i}" for i in reversed(range(50))], 0)
            and a != cy.sirala_seedli([f"x{i}" for i in range(50)], 1))
    kontrol("spearman", abs(cy.spearman([1, 2, 3, 4], [10, 20, 30, 40]) - 1) < 1e-9
            and abs(cy.spearman([1, 2, 3, 4], [4, 3, 2, 1]) + 1) < 1e-9)


def sentetik_agac(kok: Path):
    from PIL import Image, ImageFilter, ImageDraw
    rnd = random.Random(7)
    ham = kok / "raw" / "CCPD2019"
    resmi = kok / "splits" / "ccpd_official"
    resmi.mkdir(parents=True)
    listeler = {k: [] for k in ["train", "val"] + cy.TEST_ALT}
    plaka_havuzu = [f"0_0_{i}_{i+1}_{i+2}_{i+3}_{i+4}" for i in range(200)]

    def uret(alt, i, blur, egim, parlak, plaka=None):
        x1, y1 = rnd.randint(100, 400), rnd.randint(300, 800)
        x2, y2 = x1 + rnd.randint(150, 250), y1 + rnd.randint(50, 90)
        kose = f"{x2}&{y2}_{x1}&{y2}_{x1}&{y1}_{x2}&{y1}"
        plaka = plaka or rnd.choice(plaka_havuzu)
        ad = f"0{rnd.randint(10**11, 10**12)}-{egim[0]}_{egim[1]}-{x1}&{y1}_{x2}&{y2}-{kose}-{plaka}-{parlak}-{blur}.jpg"
        im = Image.new("L", (720, 1160), 120)
        d = ImageDraw.Draw(im)
        kare = 12
        for yy in range(y1, y2, kare):
            for xx in range(x1, x2, kare):
                if ((xx - x1) // kare + (yy - y1) // kare) % 2 == 0:
                    d.rectangle([xx, yy, xx + kare - 1, yy + kare - 1], fill=250)
        if blur > 5:   # SENTETİK SÖZLEŞME: alan değeri arttıkça bulanıklaşır → kalibrasyon "yüksek=bulanık" bulmalı
            kr = im.crop((x1 - 30, y1 - 30, x2 + 30, y2 + 30)).filter(ImageFilter.GaussianBlur(blur / 10))
            im.paste(kr, (x1 - 30, y1 - 30))
        (ham / alt).mkdir(parents=True, exist_ok=True)
        im.convert("RGB").save(ham / alt / ad, quality=90)
        return f"{alt}/{ad}"

    for i in range(40):
        listeler["train"].append(uret("ccpd_base", i, rnd.randint(2, 60), (90 + rnd.randint(-20, 20), 88), rnd.randint(20, 220)))
    for i in range(60):
        listeler["val"].append(uret("ccpd_base", i, rnd.randint(2, 60), (90 + rnd.randint(-30, 30), 90 + rnd.randint(-10, 10)),
                                    rnd.randint(20, 220)))
    for t in cy.TEST_ALT:
        for i in range(3):
            listeler[t].append(uret(t, i, rnd.randint(2, 60), (90, 90), 100))
    # SIZINTI ENJEKSİYONU: (1) bir test görüntüsü bir train görüntüsüyle bayt-özdeş (farklı ad)
    src = ham / listeler["train"][0]
    m0 = cy.ayristir(listeler["train"][0])
    kopya = f"ccpd_blur/9999-90_90-{'_'.join(f'{a}&{b}' for a, b in [m0['bbox'][:2], m0['bbox'][2:]])}-" \
            f"{'_'.join(f'{a}&{b}' for a, b in m0['kose'])}-{m0['plaka']}-100-3.jpg"
    shutil.copy(src, ham / kopya)
    listeler["ccpd_blur"].append(kopya)
    # (2) bir val görüntüsü train ile aynı plaka dizisini taşır
    listeler["val"].append(uret("ccpd_base", 99, 10, (90, 90), 100, plaka=m0["plaka"]))
    weather = [uret("ccpd_weather", i, 20, (90, 90), 100) for i in range(5)]

    def test_kopyasi(kaynak_rel, alt, no):
        m = cy.ayristir(kaynak_rel)
        ad = (f"{alt}/{no}-90_90-{'_'.join(f'{a}&{b}' for a, b in [m['bbox'][:2], m['bbox'][2:]])}-"
              f"{'_'.join(f'{a}&{b}' for a, b in m['kose'])}-{m['plaka']}-100-3.jpg")
        shutil.copy(ham / kaynak_rel, ham / ad)
        listeler[alt].append(ad)
        return ad
    # (3) DEV↔TEST ENJEKSİYONU: seed-0 sırasında İLK val görüntüsü (→ proxy_val ⊂ val5k ⊂ val_sec içinde) ve bir weather
    #     görüntüsü, test alt kümelerinde FARKLI adla bayt-özdeş kopyaya sahip (temizle bunları çıkarmalı)
    v0 = cy.sirala_seedli(listeler["val"], 0)[0]
    ENJEKTE["val"] = v0
    ENJEKTE["val_test_kopya"] = test_kopyasi(v0, "ccpd_db", 9998)
    ENJEKTE["weather"] = weather[0]
    ENJEKTE["weather_test_kopya"] = test_kopyasi(weather[0], "ccpd_fn", 9997)
    (ham / "ccpd_np").mkdir()
    for i in range(2):
        Image.new("RGB", (720, 1160)).save(ham / "ccpd_np" / f"{1000+i}.jpg")
    listeler["test"] = [x for t in cy.TEST_ALT for x in listeler[t]]
    for k, v in listeler.items():
        (resmi / f"{k}.txt").write_text("\n".join(v) + "\n", encoding="utf-8")
    return listeler, weather


def test_uctan_uca():
    tmp = Path(tempfile.mkdtemp(prefix="ccpd_yolo_test_"))
    veri = tmp / "data"
    L, weather = sentetik_agac(veri)
    V = ["--veri", str(veri)]

    rc = cy.main(V + ["dogrula", "--boyut-adim", "1"])
    dg = json.loads((veri / "splits" / "ccpd_dogrulama.json").read_text(encoding="utf-8"))
    kontrol("dogrula: eksik yok, boyut 720x1160, np/weather sayıldı", rc == 0
            and dg["bolumler"]["train"]["boyut_dagilimi"] == {"720x1160": 40}
            and dg["disk_alt_kumeler"]["ccpd_np"] == {"jpg": 2, "ayristirilamayan": 2}
            and dg["disk_alt_kumeler"]["ccpd_weather"]["jpg"] == 5, json.dumps(dg["disk_alt_kumeler"]))

    rc = cy.main(V + ["proxy", "--n", "20", "--v", "30", "--m", "10"])
    pj = json.loads((veri / "splits" / "ccpd_proxy_seed0.json").read_text(encoding="utf-8"))
    B = pj["bolumler"]
    kontrol("proxy: sayılar + ⊂ ilişkileri", pj["sayilar"] == {"proxy_train_s0": 20, "val_sec_s0": 30, "proxy_val_s0": 10}
            and set(B["proxy_train_s0"]) <= set(L["train"]) and set(B["proxy_val_s0"]) <= set(B["val_sec_s0"])
            and set(B["val_sec_s0"]) <= set(L["val"]), str(pj["sayilar"]))
    try:
        cy.main(V + ["proxy", "--n", "20", "--v", "30", "--m", "10"])
        kontrol("proxy: üzerine yazma reddi", False)
    except SystemExit:
        kontrol("proxy: üzerine yazma reddi (--zorla yok)", True)

    rc = cy.main(V + ["valalt", "--m", "20"])
    vj = json.loads((veri / "splits" / "ccpd_valalt_val5k_seed0.json").read_text(encoding="utf-8"))
    v5 = set(vj["bolumler"]["val5k_s0"])
    kontrol("valalt: proxy_val ⊂ val5k ⊂ val_sec", rc == 0 and len(v5) == 20 and set(B["proxy_val_s0"]) <= v5
            and v5 <= set(B["val_sec_s0"]), str(vj["ic_ice_denetim"]))

    rc = cy.main(V + ["dilimle", "--oran", "0.2", "--m", "5", "--kalibre-n", "61"])
    dj = json.loads((veri / "splits" / "ccpd_dilimler_seed0.json").read_text(encoding="utf-8"))
    kal = dj["kalibrasyon"]
    kontrol("dilimle: blur yön kalibrasyonu sentetik sözleşmeyi buldu (yüksek=bulanık, rho<0)",
            kal["yuksek_deger_bulanik"] and kal["spearman_rho"] < -0.5, str(kal))
    tum_test = set(L["test"])
    kontrol("dilimle: dilimler yalnız val/weather, test ile kesişim 0",
            all(not (set(v) & tum_test) for v in dj["bolumler"].values())
            and set(dj["bolumler"]["val_tilt"]) <= set(L["val"]) and dj["sayilar"]["weather_dev"] == 5,
            str(dj["sayilar"]))

    rc = cy.main(V + ["kur"])
    yolo = cy.kisa_yol(veri) / "yolo"
    lst = (yolo / "lists" / "proxy_train_s0.txt").read_text(encoding="utf-8").split()
    ilk = Path(lst[0])
    etiket = Path(str(ilk).replace(os.sep + "images" + os.sep, os.sep + "labels" + os.sep)[:-4] + ".txt")
    alt, taban = B["proxy_train_s0"][0].split("/")
    beklenen = cy.yolo_satiri(cy.etiket_kutusu(cy.ayristir(taban)), 720, 1160)
    kontrol("kur: rc=0, liste 20 satır, ASCII kısa yol", rc == 0 and len(lst) == 20 and all(s.isascii() for s in lst)
            and max(map(len, lst)) < cy.YOL_SINIRI, f"maks yol={max(map(len, lst))}")
    kontrol("kur: hardlink (kopya değil)", os.stat(ilk).st_nlink >= 2 and os.path.samefile(ilk, veri / "raw" / "CCPD2019" / alt / taban))
    kontrol("kur: etiket içeriği = bbox'tan YOLO", etiket.read_text(encoding="ascii").strip() == beklenen, beklenen)
    kontrol("kur: test bölümü kurulmadı (kilit)", not (yolo / "test").exists() and not (yolo / "yaml" / "KILITLI_test.yaml").exists())
    try:
        cy.main(V + ["kur", "--bolumler", "test"])
        kontrol("kur: --test'siz test reddi", False)
    except SystemExit:
        kontrol("kur: --test'siz test reddi", True)
    rc2 = cy.main(V + ["kur", "--bolumler", "proxy_train_s0"])
    rp = json.loads((yolo / "kurulum_raporu.json").read_text(encoding="utf-8"))
    kontrol("kur: ikinci çağrı idempotent (yeni hardlink 0)", rc2 == 0 and rp["proxy_train_s0"]["yeni_hardlink"] == 0)
    yamllar = sorted(p.name for p in (yolo / "yaml").iterdir())
    fy = (yolo / "yaml" / "full_s0.yaml").read_text(encoding="utf-8")
    kontrol("kur: full_s0.yaml val = val5k_s0", "lists/val5k_s0.txt" in fy, fy.splitlines()[-4])
    kontrol("kur: yaml'lar", {"proxy_s0.yaml", "full_s0.yaml", "dev_val_blur_s0.yaml", "dev_weather_dev_s0.yaml"} <= set(yamllar), str(yamllar))

    # Ultralytics gerçekten okuyabiliyor mu: check_det_dataset + YOLODataset (etiket bulma + cache yeri)
    from ultralytics.data.utils import check_det_dataset
    from ultralytics.data.dataset import YOLODataset
    d = check_det_dataset(str(yolo / "yaml" / "proxy_s0.yaml"))
    ds = YOLODataset(img_path=d["train"], imgsz=320, augment=False, data=d, task="detect", cache=False)
    nl = sum(len(lb["bboxes"]) for lb in ds.labels)
    kontrol("ultralytics: proxy_train 20 görüntü, 20 kutu, cache bölüm dizininde", len(ds.labels) == 20 and nl == 20
            and (yolo / "proxy_train_s0" / "labels.cache").exists(), f"nc={d['nc']} names={d['names']} train={d['train']}")
    ds2 = YOLODataset(img_path=d["val"], imgsz=320, augment=False, data=d, task="detect", cache=False)
    kontrol("ultralytics: proxy_val ayrı cache", len(ds2.labels) == 10 and (yolo / "proxy_val_s0" / "labels.cache").exists())

    # ── temizle: dev listelerinden testle bayt-özdeşleri çıkar, boyut + iç içe korunur, train değişmez
    import hashlib
    sha = lambda q: hashlib.sha256(Path(q).read_bytes()).hexdigest()
    train_lst_once = sha(yolo / "lists" / "train.txt")
    pv_once = (yolo / "lists" / "proxy_val_s0.txt").read_text(encoding="utf-8").split()
    kontrol("temizle ön koşul: enjekte val görüntüsü proxy_val_s0'da, labels.cache var",
            any(Path(x).name == "ccpd_base__" + ENJEKTE["val"].split("/")[1] for x in pv_once)
            and (yolo / "proxy_val_s0" / "labels.cache").exists())
    rc = cy.main(V + ["temizle", "--isci", "2"])
    tj = json.loads((veri / "splits" / "ccpd_temiz_seed0.json").read_text(encoding="utf-8"))
    TB = tj["bolumler"]
    kontrol("temizle: rc=0, kirli havuz val 1 + weather 1", rc == 0 and tj["kirli_havuz"] == {"val": 1, "weather": 1},
            str(tj["kirli_havuz"]))
    kontrol("temizle: enjekte görüntüler HİÇBİR dev listesinde yok",
            all(ENJEKTE["val"] not in v and ENJEKTE["weather"] not in v for v in TB.values()))
    kontrol("temizle: boyut korundu (proxy_val 10, val5k 20, val_sec 30)",
            tj["sayilar"]["proxy_val_s0"] == 10 and tj["sayilar"]["val5k_s0"] == 20 and tj["sayilar"]["val_sec_s0"] == 30
            and all(tj["boyut_sabit"].values()), str(tj["sayilar"]))
    kontrol("temizle: iç içe proxy_val ⊂ val5k ⊂ val_sec", all(tj["ic_ice"].values())
            and set(TB["proxy_val_s0"]) <= set(TB["val5k_s0"]) <= set(TB["val_sec_s0"]))
    kontrol("temizle: çıkarılan 1 / eklenen 1 (proxy_val), yeni aday aynı seed sırasında sıradaki temiz val",
            tj["cikarilan_n"]["proxy_val_s0"] == 1 and tj["eklenen_n"]["proxy_val_s0"] == 1
            and set(TB["proxy_val_s0"]) == set(cy.sirala_seedli([r for r in L["val"] if r != ENJEKTE["val"]], 0)[:10]))
    kontrol("temizle: testle bayt-özdeş kalan 0, train kesişimi 0, proxy_train listede yok",
            not any(tj["test_ile_bayt_ozdes_kalan"].values()) and not any(tj["train_kesisim"].values())
            and "proxy_train_s0" not in TB)
    try:
        cy.main(V + ["temizle"])
        kontrol("temizle: üzerine yazma reddi (--zorla yok)", False)
    except SystemExit:
        kontrol("temizle: üzerine yazma reddi (--zorla yok)", True)
    rc = cy.main(V + ["kur"])
    rp = json.loads((yolo / "kurulum_raporu.json").read_text(encoding="utf-8"))
    pv = (yolo / "lists" / "proxy_val_s0.txt").read_text(encoding="utf-8").split()
    kontrol("temizle→kur: proxy_val listesi/dizini 10, enjekte yok, artık dosya silindi, labels.cache silindi",
            rc == 0 and len(pv) == 10 and len(list((yolo / "proxy_val_s0" / "images").iterdir())) == 10
            and len(list((yolo / "proxy_val_s0" / "labels").glob("*.txt"))) == 10
            and not any(ENJEKTE["val"].split("/")[1] in x for x in pv)
            and rp["proxy_val_s0"]["silinen_artik"] == 2 and rp["proxy_val_s0"]["labels_cache_silindi"]
            and not (yolo / "proxy_val_s0" / "labels.cache").exists(), str(rp["proxy_val_s0"]))
    kontrol("temizle→kur: weather_dev_s0'dan enjekte weather çıktı",
            not any(ENJEKTE["weather"].split("/")[1] in x for x in (yolo / "lists" / "weather_dev_s0.txt").read_text(encoding="utf-8").split()))
    kontrol("temizle→kur: train listesi DEĞİŞMEDİ (sha256)", sha(yolo / "lists" / "train.txt") == train_lst_once)
    kontrol("temizle→kur: yaml adları/yolları aynı", (yolo / "yaml" / "proxy_s0.yaml").read_text(encoding="utf-8").count("lists/proxy_val_s0.txt") == 1)

    rc = cy.main(V + ["kur", "--test"])
    kontrol("kur --test: 21 test görüntüsü + KILITLI yaml", rc == 0 and len((yolo / "lists" / "test.txt").read_text().split()) == 21
            and (yolo / "yaml" / "KILITLI_test_blur.yaml").exists())

    rc = cy.main(V + ["sizinti", "--dhash", "--isci", "4"])
    sz = json.loads((veri / "splits" / "ccpd_sizinti.json").read_text(encoding="utf-8"))
    kontrol("sizinti: enjekte bayt-özdeş train∩test = 1 bulundu", sz["bayt_ozdes"]["train∩test"] == 1
            and sz["bayt_ozdes"]["train∩val"] == 0, str(sz["bayt_ozdes"]))
    kontrol("sizinti: ad çakışması 0", all(v["yol"] == 0 for v in sz["ad_cakisma"].values()))
    yk = sz["yakin_kopya_dhash"]["train→test"]
    kontrol("sizinti: dHash yakın-kopya (Hamming 0) test'te ≥1", yk["min_hamming_hist"].get("0", 0) >= 1, str(yk))
    kontrol("sizinti: aynı plaka val∩train ≥1", sz["ayni_plaka"]["train∩val"]["ortak_plaka_dizisi"] >= 1)
    print(f"(geçici dizin: {tmp})")


if __name__ == "__main__":
    test_ayristir()
    test_uctan_uca()
    n = sum(ok for _, ok in SONUC)
    print(f"\nÖZET: {n}/{len(SONUC)} geçti")
    sys.exit(0 if n == len(SONUC) else 1)
