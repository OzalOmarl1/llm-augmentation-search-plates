# -*- coding: utf-8 -*-
"""
arama_uzayi.py — ORTAK augmentation arama uzayının TEK tanımı (konu.md "Deney tasarımı kararı").

Bütün arama kolları bu dosyadan beslenir:
  B1  rastgele arama (rastgele_arama.py → rastgele_politika)       — aynı uzay, uniform örnekleme
  B2  ultralytics Tuner._mutate (genetik; K4-protokol §7.2)        — tune_uzayi(): Tuner.space'in aug alt kümesi
                                                                      (ultralytics-yerel boyutlarımızla BİREBİR aynı
                                                                      aralık) + isteğe bağlı aynı ek bozulum boyutları
  Ajan hipotez kartları (K4)                                        — varsayılan + tek değişken (fark() ile denetlenir)

Politika = DÜZ sözlük {boyut_adi: değer}; bütün boyutlar dolu (tamamla() eksikleri varsayılanla doldurur).
bol(politika) → (aug_json, ek_aug):
  aug_json  → rakip_kos.py --aug-json (yalnız ultralytics-yerel anahtarlar; rakip_kos.AUG_ANAHTARLARI alt kümesi)
  ek_aug    → ek_aug_bozulum.py parametreleri (albumentations 2.0.8 bozulum zinciri, yalnız TRAIN)

Varsayılan politika = ultralytics 8.4.174 default.yaml (WS/rakip/default.yaml.snapshot) + bütün ek bozulumlar
KAPALI (p=0). Ek bozulumların p'si 0 iken ek_aug_bozulum.uygula() zincire HİÇBİR dönüşüm eklemez →
varsayılan politika B0 baseline ile aynı veri yolu (RNG akışı dahil).

SÜRÜMLER (politika dosyasının `_surum` anahtarı; sürüm verilmeyen her çağrı uzay/1'dir → eski davranış bit-bit aynı):
  arama_uzayi/1  UZAY    21 boyut (11 yerel + 5 ek bozulum × {p, yoğunluk})
  arama_uzayi/2  UZAY_2  27 boyut = UZAY (aynı sıra, aynı tanım) + 3 ek işlem × {p, yoğunluk}:
                 alt_ornek_buyut (düşük çözünürlük), sis (Koschmieder pus), dikey_olcek (anizotropik, bbox dönüşür).
  Sürüm seçimi: tam/kısmi politikada `_surum` ya da uzay/2'ye özgü boyut adı → uzay/2 (surum_bul); ek_aug
  sözlüğünde YALNIZ `_surum` (uzay/2 grubu `_surum`suz reddedilir). B1: rastgele_politika(rng, surum),
  rastgele_arama.py --uzay. B2: tune_uzayi(surum, ek_aug_dahil) + tune_politika_dosyasi(hyp, surum).
  arama_uzayi/3  UZAY_3  32 boyut = UZAY_2 (aynı sıra, aynı tanım) + B2'ye özgü 5 ultralytics-yerel anahtar
                 (flipud, bgr, cutmix, copy_paste, close_mosaic). (Ç4, Ek F §5.2 — deney-gelistirici, 2026-10-12)
                 close_mosaic AYRIK {0..25} (Tuner'ın (0,10) aralığı [0,25]'e genişletildi; şef kararı K3), vars. 10.
                 Varsayılan politika = B0 (ultralytics default.yaml; ek bozulum yok). İki arama kolu (A3' ve B2')
                 AYNI 32 boyutu arar: tune_uzayi('arama_uzayi/3') = ortak_uzay_sozlugu() iki kola aynı sözlük.
                 Uzay/3'e özgü boyut adı (`_surum`suz) → surum_bul uzay/3 döner. uzay/1–2 davranışı DEĞİŞMEDİ.

KAYNAK KISALTMALARI (künyeler notlar/references-cekirdek.bib):
  [TUNE]  ultralytics 8.4.174 engine/tuner.py `Tuner.space` (kurulu paket, satır 99-112) =
          docs.ultralytics.com/guides/hyperparameter-tuning (`ultralytics_2026_tuning`)
  [DEF]   WS/rakip/default.yaml.snapshot (ultralytics 8.4.174 cfg/default.yaml; `jocher_2023_yolov8`)
  [UALB]  ultralytics 8.4.174 data/augment.py `Albumentations` varsayılan listesi: Blur/MedianBlur blur_limit
          (3,7) p=0.01, ImageCompression quality_range=(75,100) p=0.0, RandomGamma p=0.0
          (notlar/literatur-cipa.md §3)
  [MICH]  Michaelis et al. 2019 (`michaelis_2019_benchmarking`) COCO-C / `imagecorruptions` paketi =
          ImageNet-C şiddet tablosu (Hendrycks & Dietterich 2019). Şiddet 1-3 kabaca: gauss gürültü std
          0.08-0.18, JPEG kalite 25-15, gauss blur sigma 1-3, motion blur yarıçap 10-15 (224 px ölçeğinde).
          NOT: bu sayılar bu oturumda paketten yeniden doğrulanmadı (paket venv'de yok) → K1.5 teyidi önerilir.
  [CCPD]  Xu et al. 2018 (`xu_2018_ccpd`): Blur alt kümesi "hand jitter", DB alt kümesi "dark, uneven or
          extremely bright illumination"; görüntü 720x1160 → imgsz 640'ta plaka ≈ 50-140 px eni, 20-45 px boyu.
  [SAYED] Sayed & Brostow 2021 (`sayed_2021_motionblur`): el/araç ego-hareket bulanıklığı → sentetik PSF ile
          eğitim dayanıklılığı artırır (motion blur boyutunun gerekçesi).
  [HEND]  Hendrycks & Dietterich 2019 (`hendrycks_2019_imagenetc`; makale_workspace references.bib): ImageNet-C
          fog (çıktı = (x + c·P)/(1+c), c = 1.5/2/2.5/2.5/3) ve pixelate (ölçek 0.6/0.5/0.4/0.3/0.25), şiddet 1-5.
          NOT: [MICH] gibi bu sabitler de bu oturumda paketten yeniden doğrulanmadı (imagecorruptions venv'de yok).
  [BUSL]  Buslaev et al. 2020 (`buslaev_2020_albumentations`): albumentations 2.0.8 Downscale/RandomFog (yalnız
          referans; ikisi de KULLANILMADI, gerekçe ilgili boyutun kaynak notunda).
  [K35]   sonuclar/hata-analizi.md (K3.5 hata analizi) §2.4, §3.1, §6 F1-F4.
  [TASARIM] şef/varyant tasarım kararı (kaynaksız; README'de beyan edilir).
"""
from __future__ import annotations

import json
import math
import random
from dataclasses import asdict, dataclass

SURUM = "arama_uzayi/1"  # VARSAYILAN sürüm (geri uyum); politika dosyalarına `_surum` olarak yazılır


@dataclass(frozen=True)
class Boyut:
    ad: str            # politika anahtarı
    tur: str           # "surekli" | "ayrik"
    alt: float         # kapalı aralık alt sınırı
    ust: float         # kapalı aralık üst sınırı
    varsayilan: float  # ultralytics varsayılanı ya da "kapalı" (p=0)
    hedef: str         # "aug_json" (ultralytics-yerel) | "ek_aug" (ek_aug_bozulum.py)
    grup: str          # aug_json: ultralytics anahtarı · ek_aug: bozulum adı
    alan: str          # aug_json: ultralytics anahtarı · ek_aug: bozulum içindeki parametre adı
    adim: int = 1      # ayrık boyut için ızgara adımı (alt'tan başlar)
    ondalik: int = 4   # sürekli örnekleme yuvarlaması (JSON kararlılığı/okunabilirlik)
    aciklama: str = ""
    kaynak: str = ""

    def degerler(self):
        """Ayrık boyutun izinli değerleri."""
        if self.tur != "ayrik":
            raise ValueError(f"{self.ad} ayrık değil")
        return list(range(int(self.alt), int(self.ust) + 1, int(self.adim)))


# ───────────────────────── UZAY ─────────────────────────
# Ultralytics-yerel boyutlar: aralıklar [TUNE] ile BİREBİR (B2'nin uzayı bu boyutlarda bizimkiyle aynı);
# varsayılanlar [DEF]. Spesifikasyonda olmayan yerel anahtarlar (flipud, bgr, cutmix, copy_paste,
# close_mosaic, multi_scale) uzay DIŞI → her kolda ultralytics varsayılanında sabit.
UZAY: tuple[Boyut, ...] = (
    Boyut("hsv_h", "surekli", 0.0, 0.1, 0.015, "aug_json", "hsv_h", "hsv_h",
          aciklama="HSV ton oynatma (kesir)", kaynak="[TUNE] (0,0.1) · [DEF] 0.015"),
    Boyut("hsv_s", "surekli", 0.0, 0.9, 0.7, "aug_json", "hsv_s", "hsv_s",
          aciklama="HSV doygunluk oynatma (kesir)", kaynak="[TUNE] (0,0.9) · [DEF] 0.7"),
    Boyut("hsv_v", "surekli", 0.0, 0.9, 0.4, "aug_json", "hsv_v", "hsv_v",
          aciklama="HSV parlaklık oynatma (kesir) — aydınlatma", kaynak="[TUNE] (0,0.9) · [DEF] 0.4"),
    Boyut("degrees", "surekli", 0.0, 45.0, 0.0, "aug_json", "degrees", "degrees", ondalik=3,
          aciklama="döndürme ±derece (CCPD Rotate)", kaynak="[TUNE] (0,45) · [DEF] 0"),
    Boyut("translate", "surekli", 0.0, 0.9, 0.1, "aug_json", "translate", "translate",
          aciklama="öteleme ±kesir", kaynak="[TUNE] (0,0.9) · [DEF] 0.1"),
    Boyut("scale", "surekli", 0.0, 0.95, 0.5, "aug_json", "scale", "scale",
          aciklama="ölçek ±kazanç (CCPD FN: uzak/yakın)", kaynak="[TUNE] (0,0.95) · [DEF] 0.5"),
    Boyut("shear", "surekli", 0.0, 10.0, 0.0, "aug_json", "shear", "shear", ondalik=3,
          aciklama="kesme ±derece (CCPD Tilt)", kaynak="[TUNE] (0,10) · [DEF] 0"),
    Boyut("perspective", "surekli", 0.0, 0.001, 0.0, "aug_json", "perspective", "perspective", ondalik=6,
          aciklama="perspektif ±kesir (CCPD Tilt)", kaynak="[TUNE] (0,0.001) · [DEF] 0"),
    Boyut("fliplr", "surekli", 0.0, 1.0, 0.5, "aug_json", "fliplr", "fliplr",
          aciklama="yatay çevirme olasılığı", kaynak="[TUNE] (0,1) · [DEF] 0.5"),
    Boyut("mosaic", "surekli", 0.0, 1.0, 1.0, "aug_json", "mosaic", "mosaic",
          aciklama="mosaic olasılığı", kaynak="[TUNE] (0,1) · [DEF] 1.0"),
    Boyut("mixup", "surekli", 0.0, 1.0, 0.0, "aug_json", "mixup", "mixup",
          aciklama="MixUp olasılığı", kaynak="[TUNE] (0,1) · [DEF] 0.0"),

    # ── Ek bozulumlar (ek_aug_bozulum.py; albumentations 2.0.8; yalnız train; geometri DEĞİŞMEZ → bbox korunur)
    # Olasılık üst sınırı 0.5 [TASARIM]: bozulum train görüntülerinin en fazla yarısına; temiz dağılım
    # (CCPD-Base val, mAP50≈0.99 doygun) çoğunlukta kalsın. Varsayılan p=0 = "kapalı".
    # Yoğunluk örneklemesi [TASARIM]: uygulandığında yoğunluk [max/2, max] (motion: [3, k_max];
    # JPEG: [kalite_alt, 95]) → kimliğe yakın etkisiz örnekler p'nin anlamını bulandırmasın.
    Boyut("motion_blur_p", "surekli", 0.0, 0.5, 0.0, "ek_aug", "motion_blur", "p",
          aciklama="el titremesi hareket bulanıklığı olasılığı",
          kaynak="[CCPD] Blur='hand jitter' · [SAYED] · üst 0.5 [TASARIM]"),
    Boyut("motion_blur_k_max", "ayrik", 5, 25, 11, "ek_aug", "motion_blur", "k_max", adim=2,
          aciklama="motion PSF çekirdek boyu üst sınırı (tek, px @imgsz640); çekirdek U{3..k_max}, açı U(0,360), "
                   "simetrik (direction=0) ve merkezli (allow_shifted=False) → içerik kaymaz, bbox geçerli",
          kaynak="alt: [UALB] Blur (3,7) üstü · üst 25 px ≈ plaka boyunun ~1x'i [CCPD] · [MICH] yarıçap 10-15 "
                 "(224 px) ölçek farkı nedeniyle doğrudan aktarılmadı [TASARIM]"),
    Boyut("gauss_blur_p", "surekli", 0.0, 0.5, 0.0, "ek_aug", "gauss_blur", "p",
          aciklama="odak kaçması (defocus) yaklaşığı Gauss bulanıklığı olasılığı",
          kaynak="[CCPD] Blur · [MICH] defocus/gaussian_blur · üst 0.5 [TASARIM]"),
    Boyut("gauss_blur_sigma_max", "surekli", 0.5, 3.0, 1.5, "ek_aug", "gauss_blur", "sigma_max", ondalik=3,
          aciklama="Gauss sigma üst sınırı (px); sigma U[sigma_max/2, sigma_max], çekirdek sigma'dan",
          kaynak="[MICH] gaussian_blur sigma 1-3 (şiddet 1-3) · albumentations GaussianBlur sigma_limit (0.5,3.0)"),
    Boyut("jpeg_p", "surekli", 0.0, 0.5, 0.0, "ek_aug", "jpeg", "p",
          aciklama="JPEG sıkıştırma artefaktı olasılığı (POS cihazı kaydı)",
          kaynak="[UALB] ImageCompression p=0 (varsayılanda kapalı) · üst 0.5 [TASARIM]"),
    Boyut("jpeg_kalite_alt", "ayrik", 15, 75, 40, "ek_aug", "jpeg", "kalite_alt", adim=5,
          aciklama="JPEG kalite alt sınırı; kalite U{kalite_alt..95}",
          kaynak="üst 75 = [UALB] quality_range alt ucu · alt 15 ≈ [MICH] jpeg şiddet 3"),
    Boyut("dusuk_isik_gama_p", "surekli", 0.0, 0.5, 0.0, "ek_aug", "dusuk_isik_gama", "p",
          aciklama="düşük ışık gama karartması olasılığı",
          kaynak="[CCPD] DB (karanlık/düzensiz aydınlatma) · [UALB] RandomGamma p=0 · üst 0.5 [TASARIM]"),
    Boyut("dusuk_isik_gama_max", "surekli", 1.2, 3.0, 2.0, "ek_aug", "dusuk_isik_gama", "gama_max", ondalik=3,
          aciklama="gama üst sınırı (>1 karartır, I=I^g); g U[(1+gama_max)/2, gama_max]",
          kaynak="alt 1.2 = albumentations RandomGamma gamma_limit (80,120) üst ucu · üst 3.0 [TASARIM] "
                 "(orta gri 0.5 → 0.125; hsv_v'nin doğrusal karartmasından farklı, gölgeleri ezer)"),
    Boyut("gurultu_p", "surekli", 0.0, 0.5, 0.0, "ek_aug", "gurultu", "p",
          aciklama="sensör (Gauss) gürültüsü olasılığı — düşük ışıkta artan",
          kaynak="[MICH] gaussian_noise · [CCPD] DB · üst 0.5 [TASARIM]"),
    Boyut("gurultu_std_max", "surekli", 0.02, 0.18, 0.08, "ek_aug", "gurultu", "std_max", ondalik=4,
          aciklama="gürültü std üst sınırı (255'in kesri); std U[std_max/2, std_max], kanal başına",
          kaynak="[MICH] gaussian_noise std 0.08/0.12/0.18 (şiddet 1-3); albumentations GaussNoise std_range "
                 "varsayılanı (0.2,0.44) bilinçli olarak daha hafif"),
)

# ───────────────────────── UZAY/2 (arama_uzayi/2) ─────────────────────────
# uzay/1'in TAM ÜST KÜMESİ: UZAY'ın 21 boyutu AYNI sırada ve AYNI tanımla başta durur, ardından K3.5'in önerdiği
# (sonuclar/hata-analizi.md §6 F1/F2/F3) ama uzay/1'de bulunmayan üç işlem gelir: 3 işlem × {p, yoğunluk} = 6 boyut,
# toplam 27. Hepsinin varsayılan p'si 0 (kapalı) → uzay/2 varsayılan politikası B0 ile aynı veri yoludur.
# Olasılık üst sınırı ve yoğunluk örneklemesi uzay/1 ile aynı kural [TASARIM]: p ≤ 0.5; uygulandığında yoğunluk
# [max/2, max] (kayıp/şiddet ölçeğinde) aralığından örneklenir.
UZAY_2_EK: tuple[Boyut, ...] = (
    # F1/F4 — düşük çözünürlük: küçült (INTER_AREA = sensör/piksel tümlemesi) → geri büyüt (INTER_LINEAR).
    # Görüntü boyutu ve içerik konumu değişmez → bbox aynen kalır (test: ağırlık merkezi < 0.5 px kayar).
    Boyut("alt_ornek_buyut_p", "surekli", 0.0, 0.5, 0.0, "ek_aug", "alt_ornek_buyut", "p",
          aciklama="alt-örnekle-büyüt (düşük çözünürlük + yeniden örnekleme bulanıklığı) olasılığı",
          kaynak="[K35] F1 (bulanıklık ≤14, en büyük hata kütlesi) + F4 (plaka <75 px) önerisi · "
                 "[BUSL] albumentations Downscale karşılığı · üst 0.5 [TASARIM]"),
    Boyut("alt_ornek_oran", "surekli", 0.25, 0.75, 0.5, "ek_aug", "alt_ornek_buyut", "oran", ondalik=3,
          aciklama="en küçük ölçek çarpanı s_alt; uygulandığında s U[s_alt, (1+s_alt)/2] (çözünürlük kaybı 1-s "
                   "[(1-s_alt)/2, 1-s_alt] → [max/2,max] kuralı); küçültme INTER_AREA, büyütme INTER_LINEAR",
          kaynak="[HEND]/[MICH] pixelate ölçek çarpanı 0.6/0.5/0.4/0.3/0.25 (şiddet 1-5): alt 0.25 = şiddet 5, "
                 "varsayılan 0.5 = şiddet 2, üst 0.75 şiddet 1'in altı (hafif) [TASARIM] · [BUSL] Downscale "
                 "scale_range varsayılanı (0.25, 0.25) · [CCPD] @640 plaka boyu 20-45 px → s=0.25'te 5-11 px "
                 "(karakterler okunmaz, plaka kenarı seçilebilir) · uygulama ek_aug_bozulum.AltOrnekBuyut "
                 "(albumentations Downscale kesirli s'de içeriği 1.4 px'e kadar kaydırıyor — ölçüldü)"),
    # F2 — sis/pus: Koschmieder atmosferik saçılma modeli I = J·t + A·(1−t), t(x) = 1 − y·m(x).
    # Piksel-yerel (komşu karışımı yok) → geometri değişmez → bbox aynen kalır (test: delta-piksel sınaması).
    Boyut("sis_p", "surekli", 0.0, 0.5, 0.0, "ek_aug", "sis", "p",
          aciklama="sis/pus (kontrast kaybı + hava ışığı) olasılığı",
          kaynak="[K35] F2 (weather_dev alan kayması) önerisi · [CCPD] Weather (sis/yağmur/kar) · "
                 "[MICH] COCO-C fog · üst 0.5 [TASARIM]"),
    Boyut("sis_yogunluk_max", "surekli", 0.2, 0.75, 0.5, "ek_aug", "sis", "yogunluk_max", ondalik=3,
          aciklama="pus oranı y = 1−t üst sınırı; uygulandığında y U[y_max/2, y_max]; m(x) ∈ [0.6, 1] düşük "
                   "frekanslı rastgele alan (4x4 ızgara, bikübik) → homojen olmayan sis; hava ışığı A U[200, 240] "
                   "(gri-beyaz, kanal-eşit)",
          kaynak="[HEND] ImageNet-C fog: çıktı = (x + c·P)/(1 + c), c = 1.5/2/2.5/2.5/3 (şiddet 1-5) → pus oranı "
                 "c/(1+c) = 0.60-0.75; üst 0.75 = şiddet 5, alt 0.2 hafif pus [TASARIM] · albumentations "
                 "RandomFog KULLANILMADI: her çağrıda min(H,W)/30 px Gauss bulanıklığı ekler (sisi F1 bulanıklık "
                 "ailesiyle karıştırır, tek-değişken yorumu bozulur) ve 640x640'ta ≈0.75-1.9 s/görüntü sürer "
                 "(bu oturumda ölçüldü)"),
    # F3 — anizotropik (yalnız dikey) ölçek: görüntü merkezine göre y' = (y − H/2)·s + H/2, x değişmez.
    # ultralytics `scale` (izotropik, RandomPerspective) boyutundan AYRIDIR; bbox/segment/keypoint dönüştürülür,
    # görüntüye kırpılır, ultralytics box_candidates ölçütüyle (genişlik/yükseklik > 2 px, alan oranı > 0.1) süzülür.
    Boyut("dikey_olcek_p", "surekli", 0.0, 0.5, 0.0, "ek_aug", "dikey_olcek", "p",
          aciklama="yalnız dikey (anizotropik) ölçek olasılığı — plaka en-boy oranı/kamera eğimi (pitch) oynatma",
          kaynak="[K35] F3: IoU<0.9 örneklerin %80'inde kutu fazla uzun, dikey hata yatayın 2.3 katı, en-boy ≥3 "
                 "tabakası zayıf · üst 0.5 [TASARIM]"),
    Boyut("dikey_olcek_oran_max", "surekli", 1.05, 1.5, 1.25, "ek_aug", "dikey_olcek", "oran_max", ondalik=3,
          aciklama="dikey ölçek çarpanı üst sınırı r; uygulandığında |ln s| U[ln(r)/2, ln(r)], işaret ±1 eşit "
                   "olasılıklı (basma ve uzatma simetrik, log ölçekte); boş kalan bant 114 gri (ultralytics dolgu)",
          kaynak="[CCPD] Çin plakası 440x140 mm (en-boy 3.14); [K35] §2.4 gözlenen zarf en-boy 2.0-3.5 → r=1.25 "
                 "en-boy 2.5'i 2.0-3.1 aralığına taşır · üst 1.5 ≈ eğim cos θ = 1/1.5 (θ≈48°) · alt 1.05 ≈ kimlik "
                 "[TASARIM] · yaygın en-boy oynatma aralığı [3/4, 4/3] (Inception RandomResizedCrop; künye bib'de "
                 "YOK — makalede kullanılırsa eklenmeli) r = 4/3 olarak aralığın içinde"),
)
UZAY_2: tuple[Boyut, ...] = UZAY + UZAY_2_EK
assert UZAY_2[:len(UZAY)] == UZAY  # tam üst küme, uzay/1 boyutları aynı sırada ve aynı tanımla

# ───────────────────────── UZAY/3 (arama_uzayi/3) — Ç4, Ek F §5.2 (deney-gelistirici, 2026-10-12) ─────────────────────────
# uzay/2'nin TAM ÜST KÜMESİ: 27 boyut aynı sırada/aynı tanımla + Ç1–Ç3'te YALNIZ B2'nin aradığı 5 ultralytics-yerel
# anahtar (Tuner.space; aralıklar [TUNE], varsayılanlar [DEF]). close_mosaic aralığı Tuner'ın (0, 10)'undan [0, 25]'e
# genişletildi [TASARIM; Ek F §5.2, şef kararı K3]: 30 epoch'luk rejimde 25 → ilk 5 epoch mosaic açık ("erken çok-ölçekli
# bağlam, geç temiz lokalizasyon" basamak çizelgesi). ultralytics close_mosaic'i YEREL destekler (engine/trainer.py
# 505–508; data/dataset.py 384–394 mosaic/copy_paste/mixup/cutmix → 0). Varsayılanlar B0 ile aynı → uzay/3 varsayılan
# politikası B0 ile aynı eğitim (test_uzay3.py bit-bit sınar).
UZAY_3_EK: tuple[Boyut, ...] = (
    Boyut("flipud", "surekli", 0.0, 1.0, 0.0, "aug_json", "flipud", "flipud",
          aciklama="dikey (üst-alt) çevirme olasılığı", kaynak="[TUNE] (0,1) · [DEF] 0.0"),
    Boyut("bgr", "surekli", 0.0, 1.0, 0.0, "aug_json", "bgr", "bgr",
          aciklama="RGB↔BGR kanal değişimi olasılığı", kaynak="[TUNE] (0,1) · [DEF] 0.0"),
    Boyut("cutmix", "surekli", 0.0, 1.0, 0.0, "aug_json", "cutmix", "cutmix",
          aciklama="CutMix olasılığı (son close_mosaic epoch'unda kapanır)", kaynak="[TUNE] (0,1) · [DEF] 0.0"),
    Boyut("copy_paste", "surekli", 0.0, 1.0, 0.0, "aug_json", "copy_paste", "copy_paste",
          aciklama="kopyala-yapıştır nesne oranı (segment etiketi gerektirir; bu veride yalnız kutu var → etkisiz "
                   "kalabilir; eşitlik için uzayda)",
          kaynak="[TUNE] (0,1) · [DEF] 0.0 · copy_paste_mode uzay dışı (vars. flip)"),
    Boyut("close_mosaic", "ayrik", 0, 25, 10, "aug_json", "close_mosaic", "close_mosaic", adim=1,
          aciklama="son N epoch'ta mosaic, mixup, cutmix ve copy_paste KAPANIR (basamak çizelgesi; 0 = hiç kapanmaz; "
                   "30 epoch'ta 25 → yalnız ilk 5 epoch mosaic açık)",
          kaynak="[TUNE] (0,10) → [0,25] [TASARIM, Ek F §5.2 / K3] · [DEF] 10 · YOLOX son 15/300 epoch (Ge 2021 §2.1)"),
)
UZAY_3: tuple[Boyut, ...] = UZAY_2 + UZAY_3_EK
assert UZAY_3[:len(UZAY_2)] == UZAY_2  # tam üst küme, uzay/2 boyutları aynı sırada ve aynı tanımla

BOYUTLAR: dict[str, Boyut] = {b.ad: b for b in UZAY}
YEREL_ANAHTARLAR = [b.ad for b in UZAY if b.hedef == "aug_json"]
EK_GRUPLAR = list(dict.fromkeys(b.grup for b in UZAY if b.hedef == "ek_aug"))  # sıra korunur
# ek_aug_bozulum zincir sırası (fiziksel çekim sırası): aydınlatma → bulanıklık → sensör gürültüsü → kodlama
ZINCIR_SIRASI = ("dusuk_isik_gama", "motion_blur", "gauss_blur", "gurultu", "jpeg")
assert set(ZINCIR_SIRASI) == set(EK_GRUPLAR)
# uzay/2 zinciri: sahne geometrisi → atmosfer → aydınlatma → optik/hareket bulanıklığı → sensör örneklemesi
# (çözünürlük) → sensör gürültüsü → kodlama. uzay/1 gruplarının BİRBİRİNE GÖRE sırası korunur (bit-bit uyum).
ZINCIR_SIRASI_2 = ("dikey_olcek", "sis", "dusuk_isik_gama", "motion_blur", "gauss_blur", "alt_ornek_buyut",
                   "gurultu", "jpeg")
assert tuple(g for g in ZINCIR_SIRASI_2 if g in ZINCIR_SIRASI) == ZINCIR_SIRASI


# ───────────────────────── sürüm kaydı ─────────────────────────
SURUM_1 = SURUM
SURUM_2 = "arama_uzayi/2"
SURUM_3 = "arama_uzayi/3"  # (Ç4, Ek F §5.2)


@dataclass(frozen=True, eq=False)
class UzayTanimi:
    surum: str
    uzay: tuple
    boyutlar: dict
    yerel: list
    ek_gruplar: list
    zincir: tuple


def _tanim_kur(surum: str, uzay: tuple, zincir: tuple) -> UzayTanimi:
    gruplar = list(dict.fromkeys(b.grup for b in uzay if b.hedef == "ek_aug"))
    assert set(zincir) == set(gruplar), (surum, zincir, gruplar)
    for g in gruplar:  # fark(etkin=True) her grubun "<grup>_p" olasılık boyutunu bekler
        assert f"{g}_p" in {b.ad for b in uzay}, g
    return UzayTanimi(surum, uzay, {b.ad: b for b in uzay}, [b.ad for b in uzay if b.hedef == "aug_json"],
                      gruplar, zincir)


TANIMLAR: dict[str, UzayTanimi] = {SURUM_1: _tanim_kur(SURUM_1, UZAY, ZINCIR_SIRASI),
                                    SURUM_2: _tanim_kur(SURUM_2, UZAY_2, ZINCIR_SIRASI_2),
                                    SURUM_3: _tanim_kur(SURUM_3, UZAY_3, ZINCIR_SIRASI_2)}  # (Ç4) ek zincir uzay/2 ile aynı
SURUMLER = tuple(TANIMLAR)  # eski → yeni
YALNIZ_2_BOYUTLAR = frozenset(b.ad for b in UZAY_2_EK)
YALNIZ_2_GRUPLAR = frozenset(b.grup for b in UZAY_2_EK)
YALNIZ_3_BOYUTLAR = frozenset(b.ad for b in UZAY_3_EK)  # (Ç4) hepsi ultralytics-yerel; yeni ek grup YOK


def tanim(surum: str | None = None) -> UzayTanimi:
    """Sürüm tanımı. surum=None → SURUM (uzay/1; geri uyum: sürüm vermeyen bütün eski çağrılar uzay/1'dir)."""
    s = SURUM if surum is None else surum
    if s not in TANIMLAR:
        raise ValueError(f"bilinmeyen uzay sürümü: {s!r} (izinli: {list(SURUMLER)})")
    return TANIMLAR[s]


def surum_bul(politika: dict) -> str:
    """Düz (tam ya da kısmi) politikanın sürümü: `_surum` anahtarı varsa o; yoksa uzay/3'e özgü bir boyut (flipud,
    bgr, cutmix, copy_paste, close_mosaic) içeriyorsa uzay/3; uzay/2'ye özgü bir boyut içeriyorsa uzay/2; değilse
    uzay/1. (Ç4) uzay/3 adı içeren `_surum`suz sözlük eskiden her zaman 'bilinmeyen boyut' hatası verirdi."""
    if not isinstance(politika, dict):
        raise ValueError("politika dict olmalı")
    if "_surum" in politika:
        return tanim(politika["_surum"]).surum
    if any(k in YALNIZ_3_BOYUTLAR for k in politika):
        return SURUM_3
    return SURUM_2 if any(k in YALNIZ_2_BOYUTLAR for k in politika) else SURUM_1


def _surum_sec(politika: dict, surum: str | None) -> str:
    s = surum_bul(politika) if surum is None else tanim(surum).surum
    if "_surum" in politika and politika["_surum"] != s:
        raise ValueError(f"sürüm uyuşmazlığı: politika `_surum`={politika['_surum']!r}, istenen {s!r}")
    return s


# ───────────────────────── fonksiyonlar ─────────────────────────
def varsayilan_politika(surum: str | None = None) -> dict:
    """Ultralytics 8.4.174 varsayılanı + bütün ek bozulumlar kapalı (surum=None → uzay/1)."""
    return {b.ad: b.varsayilan for b in tanim(surum).uzay}


def tamamla(kismi: dict, surum: str | None = None) -> dict:
    """Kısmi politikayı (ör. kart: {"motion_blur_p": 0.3}) varsayılanla doldurur ve doğrular.
    surum=None: kısmi sözlükte `_surum` varsa o, uzay/2'ye özgü boyut varsa uzay/2, yoksa uzay/1."""
    s = _surum_sec(kismi, surum)
    T = tanim(s)
    p = varsayilan_politika(s)
    bilinmeyen = set(kismi) - set(T.boyutlar) - {"_surum", "_aciklama"}
    if bilinmeyen:
        raise ValueError(f"bilinmeyen boyut(lar): {sorted(bilinmeyen)} ({s})")
    p.update({k: v for k, v in kismi.items() if k in T.boyutlar})
    return dogrula(p, s)


def _rng(rng):
    if isinstance(rng, random.Random):
        return rng
    if isinstance(rng, int) and not isinstance(rng, bool):
        return random.Random(rng)
    raise TypeError("rng random.Random örneği ya da int seed olmalı")


def rastgele_politika(rng, surum: str | None = None) -> dict:
    """Uzaydan bağımsız-uniform örnek (B1). rng: random.Random ya da int seed. Aynı rng durumu → aynı politika.
    surum=None → uzay/1 (eski B1 dizileri bit-bit aynı kalır)."""
    T = tanim(surum)
    r = _rng(rng)
    p = {}
    for b in T.uzay:  # sıra sabit (UZAY tuple) → determinizm
        if b.tur == "ayrik":
            p[b.ad] = r.choice(b.degerler())
        else:
            v = round(r.uniform(b.alt, b.ust), b.ondalik)
            p[b.ad] = min(max(v, b.alt), b.ust)
    return dogrula(p, T.surum)


def dogrula(politika: dict, surum: str | None = None) -> dict:
    """Tam ve geçerli politika mı? Geçerliyse normalleştirilmiş KOPYA döner (int/float türleri), değilse ValueError.
    surum=None: sürüm anahtarlardan çıkarılır (surum_bul)."""
    if not isinstance(politika, dict):
        raise ValueError("politika dict olmalı")
    s = _surum_sec(politika, surum)
    T = tanim(s)
    anahtarlar = {k for k in politika if not k.startswith("_")}
    eksik = set(T.boyutlar) - anahtarlar
    fazla = anahtarlar - set(T.boyutlar)
    if eksik:
        raise ValueError(f"eksik boyut(lar): {sorted(eksik)} (kısmi politika için tamamla() kullan; {s})")
    if fazla:
        raise ValueError(f"bilinmeyen boyut(lar): {sorted(fazla)} ({s})")
    out = {}
    for b in T.uzay:
        v = politika[b.ad]
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError(f"{b.ad}: sayı olmalı, {type(v).__name__} geldi")
        if not math.isfinite(v):
            raise ValueError(f"{b.ad}: sonlu değil ({v})")
        if b.tur == "ayrik":
            if float(v) != int(v):
                raise ValueError(f"{b.ad}: tamsayı olmalı ({v})")
            v = int(v)
            if v not in b.degerler():
                raise ValueError(f"{b.ad}={v} izinli değil: {b.degerler()}")
        else:
            v = float(v)
            if not (b.alt <= v <= b.ust):
                raise ValueError(f"{b.ad}={v} aralık dışı [{b.alt}, {b.ust}]")
        out[b.ad] = v
    return out


def yukselt(politika: dict, hedef: str = SURUM_2) -> dict:
    """Eski sürüm politikasını üst sürüme taşır: yeni boyutlar varsayılanda (kapalı) → davranış aynı kalır."""
    ps, hs = surum_bul(politika), tanim(hedef).surum
    if SURUMLER.index(ps) > SURUMLER.index(hs):
        raise ValueError(f"alt sürüme indirilemez: {ps} → {hs}")
    p = dogrula(politika, ps)
    if ps == hs:
        return p
    v = varsayilan_politika(hs)
    v.update(p)
    return dogrula(v, hs)


def bol(politika: dict, surum: str | None = None) -> tuple[dict, dict]:
    """→ (aug_json, ek_aug). aug_json: rakip_kos.py --aug-json sözlüğü (yalnız ultralytics-yerel, hepsi açık).
    ek_aug: {grup: {alan: değer}} — ek_aug_bozulum.py'nin beklediği biçim."""
    s = _surum_sec(politika, surum)
    T = tanim(s)
    p = dogrula(politika, s)
    aug = {b.alan: p[b.ad] for b in T.uzay if b.hedef == "aug_json"}
    ek: dict[str, dict] = {g: {} for g in T.ek_gruplar}
    for b in T.uzay:
        if b.hedef == "ek_aug":
            ek[b.grup][b.alan] = p[b.ad]
    return aug, ek


def ek_aug_surumu(ek_aug: dict) -> str:
    """ek_aug sözlüğünün sürümü: `_surum` anahtarı (uzay/2 politika dosyaları yazar) yoksa uzay/1."""
    if not isinstance(ek_aug, dict):
        raise ValueError("ek_aug dict olmalı")
    return tanim(ek_aug.get("_surum", SURUM_1)).surum


def ek_aug_dogrula(ek_aug: dict, surum: str | None = None) -> dict:
    """ek_aug sözlüğünü ({grup: {alan: değer}}) doğrular; eksik grup/alan varsayılanla dolar, bilinmeyen reddedilir.
    Sürüm: surum argümanı → ek_aug["_surum"] → uzay/1. Uzay/2 grubu (sis, ...) `_surum` olmadan REDDEDİLİR
    (sessiz sürüm tahmini yok). Dönüş: tam, normalleştirilmiş ek_aug (bol() ile aynı biçim, `_surum`suz)."""
    if not isinstance(ek_aug, dict):
        raise ValueError("ek_aug dict olmalı")
    s = ek_aug_surumu(ek_aug) if surum is None else tanim(surum).surum
    if "_surum" in ek_aug and ek_aug["_surum"] != s:
        raise ValueError(f"sürüm uyuşmazlığı: ek_aug `_surum`={ek_aug['_surum']!r}, istenen {s!r}")
    T = tanim(s)
    harita = {(b.grup, b.alan): b.ad for b in T.uzay if b.hedef == "ek_aug"}
    p = varsayilan_politika(s)
    for g, d in ek_aug.items():
        if g.startswith("_"):
            continue
        if g not in T.ek_gruplar:
            ipucu = " — uzay/2 grubu; `\"_surum\": \"arama_uzayi/2\"` gerekir" if g in YALNIZ_2_GRUPLAR else ""
            raise ValueError(f"bilinmeyen ek bozulum: {g} (izinli: {T.ek_gruplar}){ipucu}")
        if not isinstance(d, dict):
            raise ValueError(f"{g}: dict olmalı")
        for alan, v in d.items():
            if (g, alan) not in harita:
                raise ValueError(f"{g}.{alan}: bilinmeyen parametre")
            p[harita[(g, alan)]] = v
    return bol(p, s)[1]


def ek_aug_etkin(ek_aug: dict) -> bool:
    """En az bir ek bozulumun p>0 olup olmadığı."""
    return any(float(v.get("p", 0)) > 0 for k, v in ek_aug.items() if not k.startswith("_"))


def politika_dosyasi(politika: dict, aciklama: str = "", surum: str | None = None) -> dict:
    """politika_<k>.json içeriği: rakip_kos.py --aug-json ile DOĞRUDAN verilebilir. rakip_kos `_` önekli
    anahtarları yok sayar; ek_aug_bozulum.py `_ek_aug` anahtarını okur (sys.argv'deki --aug-json yolundan).
    uzay/2 dosyasında `_ek_aug` da `_surum` taşır (EK_AUG_JSON ile yalnız `_ek_aug` verilse bile sürüm bilinsin).
    uzay/1 dosyası bit-bit eskisiyle aynıdır."""
    s = _surum_sec(politika, surum)
    p = dogrula(politika, s)
    aug, ek = bol(p, s)
    d = dict(aug)
    d["_surum"] = s
    d["_aciklama"] = aciklama or politika_ozeti(p)
    d["_politika"] = p
    d["_ek_aug"] = ek if s == SURUM_1 else {"_surum": s, **ek}
    return d


def politika_ozeti(politika: dict) -> str:
    """Tek satır: varsayılandan farklı boyutlar (etkin olmayan bozulumların ikincil parametreleri gizlenir)."""
    s = surum_bul(politika)
    p = dogrula(politika, s)
    farklar = fark(varsayilan_politika(s), p, etkin=True)
    if not farklar:
        return "varsayilan (ultralytics 8.4.174 default + ek bozulum yok)"
    parcalar = []
    for ad in farklar:
        v = p[ad]
        parcalar.append(f"{ad}={v:g}" if isinstance(v, float) else f"{ad}={v}")
    return " ".join(parcalar)


def fark(p1: dict, p2: dict, etkin: bool = False) -> list[str]:
    """İki politika arasında değişen boyutlar (UZAY sırasıyla). Tek-değişken kuralı (M2): len(fark(...)) == 1.
    etkin=True: iki politikada da p=0 olan bozulumun ikincil parametre farkları SAYILMAZ (davranışa etkisiz).
    Sürümler farklıysa eski olan üst sürüme yükseltilerek (yeni boyutlar kapalı) karşılaştırılır."""
    s1, s2 = surum_bul(p1), surum_bul(p2)
    s = s1 if SURUMLER.index(s1) >= SURUMLER.index(s2) else s2
    T = tanim(s)
    a, b = yukselt(p1, s), yukselt(p2, s)
    degisen = [x.ad for x in T.uzay if a[x.ad] != b[x.ad]]
    if not etkin:
        return degisen
    kapali = {g for g in T.ek_gruplar if a[f"{g}_p"] == 0 and b[f"{g}_p"] == 0}
    return [d for d in degisen if not (T.boyutlar[d].hedef == "ek_aug" and T.boyutlar[d].grup in kapali)]


def uzay_tablosu(surum: str | None = None) -> list[dict]:
    """README/rapor için uzay tablosu (JSON'a uygun)."""
    return [asdict(b) for b in tanim(surum).uzay]


# ───────────────────────── B2 (ultralytics Tuner) uzayı ─────────────────────────
# K4-protokol §7.2: B2 uzayı = kurulu 8.4.174 Tuner.space'in augmentation alt kümesi (16 anahtar, aralıklar
# birebir; test_uzay2.py kaynaktan okuyarak doğrular). Bunların 11'i UZAY'ın yerel boyutlarıdır (aynı aralık);
# kalan 5'i ortak uzayın DIŞINDADIR (B0/B1/ajan'da ultralytics varsayılanında sabit) ve aşağıda tanımlıdır.
# tune_uzayi(surum, ek_aug_dahil=True): seçilen sürümün ek bozulum boyutları (uzay/1: 10, uzay/2: 16) da B1 ile
# AYNI aralıklarla eklenir → ADALET: B1 ve B2 aynı ek bozulum uzayını arar. ek_aug_dahil=False, protokol
# §7.2'nin yazıldığı hâlidir (16 yerel anahtar, ek bozulum yok). Hangisinin koşulacağı şef/protokol kararıdır.
B2_TUNE_YEREL_SIRASI = ("hsv_h", "hsv_s", "hsv_v", "degrees", "translate", "scale", "shear", "perspective",
                        "flipud", "fliplr", "bgr", "mosaic", "mixup", "cutmix", "copy_paste", "close_mosaic")
B2_YALNIZ_YEREL: dict[str, tuple[float, float, float]] = {  # ad: (alt, üst, varsayılan) — [TUNE] · [DEF]
    "flipud": (0.0, 1.0, 0.0),
    "bgr": (0.0, 1.0, 0.0),
    "cutmix": (0.0, 1.0, 0.0),
    "copy_paste": (0.0, 1.0, 0.0),
    "close_mosaic": (0.0, 10.0, 10),  # ultralytics CFG_INT_KEYS → Tuner tamsayıya yuvarlar
}
assert set(B2_TUNE_YEREL_SIRASI) == set(YEREL_ANAHTARLAR) | set(B2_YALNIZ_YEREL)


def tune_uzayi(surum: str | None = None, ek_aug_dahil: bool = True) -> dict[str, tuple[float, float]]:
    """ultralytics Tuner(space=...) biçimi {anahtar: (alt, üst)}. Ayrık ek boyutlar (motion k_max, JPEG kalite)
    Tuner'da sürekli mutasyona girer; tune_politika_dosyasi en yakın izinli değere yuvarlar."""
    T = tanim(surum)
    out: dict[str, tuple[float, float]] = {}
    for k in B2_TUNE_YEREL_SIRASI:
        if k in T.boyutlar:
            out[k] = (float(T.boyutlar[k].alt), float(T.boyutlar[k].ust))
        else:
            out[k] = (float(B2_YALNIZ_YEREL[k][0]), float(B2_YALNIZ_YEREL[k][1]))
    if ek_aug_dahil:
        for b in T.uzay:
            if b.hedef == "ek_aug":
                out[b.ad] = (float(b.alt), float(b.ust))
    return out


def tune_varsayilan(surum: str | None = None, ek_aug_dahil: bool = True) -> dict:
    """tune_uzayi anahtarlarının varsayılan değerleri (= B0). B2 sürücüsü bunu Tuner.args / geçmişin 1. satırı
    (B0 s1) için kullanır."""
    T = tanim(surum)
    v = varsayilan_politika(T.surum)
    return {k: (v[k] if k in v else B2_YALNIZ_YEREL[k][2]) for k in tune_uzayi(T.surum, ek_aug_dahil)}


def _izdusum(b: Boyut, v) -> float | int:
    """Tuner çıktısını boyutun geçerli kümesine izdüşürür: ayrık → en yakın izinli değer (eşitlikte küçük olan),
    sürekli → [alt, üst]'e kırpma."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError(f"{b.ad}: sonlu sayı olmalı ({v!r})")
    if b.tur == "ayrik":
        return min(b.degerler(), key=lambda x: (abs(x - v), x))
    return min(max(float(v), float(b.alt)), float(b.ust))


def tune_politika_dosyasi(hyp: dict, surum: str | None = None, aciklama: str = "") -> dict:
    """B2: Tuner._mutate çıktısı (düz {anahtar: değer}) → rakip_kos.py --aug-json + ek_aug_bozulum.py'nin okuduğu
    politika dosyası (politika_dosyasi ile aynı biçim + B2'ye özgü 5 yerel anahtar üst düzeyde ve `_b2_yerel`).
    hyp'te olmayan ortak-uzay boyutu varsayılanda kalır (ek_aug_dahil=False B2'si → ek bozulum kapalı)."""
    T = tanim(surum)
    bilinmeyen = {k for k in hyp if not str(k).startswith("_")} - set(T.boyutlar) - set(B2_YALNIZ_YEREL)
    if bilinmeyen:
        raise ValueError(f"tune hyp: bilinmeyen anahtar(lar) {sorted(bilinmeyen)} ({T.surum})")
    p = varsayilan_politika(T.surum)
    for k, v in hyp.items():
        if k in T.boyutlar:
            p[k] = _izdusum(T.boyutlar[k], v)
    p = dogrula(p, T.surum)
    b2: dict = {}
    for k, (alt, ust, _vars) in B2_YALNIZ_YEREL.items():
        if k in T.boyutlar:  # (Ç4) uzay/3: 5 anahtar uzayın boyutu → izdüşüm yukarıda (close_mosaic [0,25]); yalnız kayıt
            b2[k] = p[k]
            continue
        if k in hyp:
            v = hyp[k]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                raise ValueError(f"{k}: sonlu sayı olmalı ({v!r})")
            v = min(max(float(v), alt), ust)
            b2[k] = int(round(v)) if k == "close_mosaic" else v
    d = politika_dosyasi(p, aciklama=aciklama, surum=T.surum)
    yerel = {k: d[k] for k in d if not k.startswith("_")}
    yerel.update(b2)
    out = {k: yerel[k] for k in B2_TUNE_YEREL_SIRASI if k in yerel}
    out.update({k: d[k] for k in d if k.startswith("_")})
    out["_b2_yerel"] = b2
    return out


# ───────────────────────── Ç4 (Ek F §5.2) yardımcıları — deney-gelistirici, 2026-10-12 ─────────────────────────
def ortak_uzay_sozlugu(surum: str = SURUM_3) -> dict[str, tuple[float, float]]:
    """İki arama kolunun (A3' ve B2') ORTAK uzay sözlüğü {boyut: (alt, üst)}. uzay/3'te tune_uzayi(..., ek_aug_dahil=True)
    ile AYNI nesne içeriği (B2' Tuner.space'i; A3' istem tablosu ve kırpması aynı aralıkları kullanır). Anahtar kümesi =
    tanim(surum).boyutlar (32)."""
    T = tanim(surum)
    if T.surum != SURUM_3:
        raise ValueError(f"ortak uzay yalnız {SURUM_3} için tanımlı (Ek F §5.2); gelen {T.surum}")
    d = tune_uzayi(T.surum, ek_aug_dahil=True)
    assert set(d) == set(T.boyutlar), (sorted(set(d) ^ set(T.boyutlar)))
    for k, (a, u) in d.items():
        assert (a, u) == (float(T.boyutlar[k].alt), float(T.boyutlar[k].ust)), k
    return d


def b2_dosyasindan_politika(icerik: dict, hedef: str = SURUM_3) -> dict:
    """uzay/1–2 B2 politika DOSYASI (tune_politika_dosyasi çıktısı: `_politika` + `_b2_yerel` + üst düzey yerel
    anahtarlar) → hedef sürümün (uzay/3) TAM politikası. Ç4 ortak sıcak başlangıcı (Ç1 B2_tune_m04) için: eğitimde
    etkili değerler (aug_json + ek_aug) BİREBİR korunur (test_uzay3.py sınar). Üst düzey anahtar ≠ `_b2_yerel` → hata."""
    if tanim(hedef).surum != SURUM_3:
        raise ValueError("hedef uzay/3 olmalı")
    if "_politika" not in icerik or "_b2_yerel" not in icerik:
        raise ValueError("B2 politika dosyası değil (`_politika` ve `_b2_yerel` gerekli)")
    kaynak = icerik.get("_surum", SURUM_1)
    p = yukselt(dogrula(icerik["_politika"], kaynak), hedef)
    for k, v in icerik["_b2_yerel"].items():
        if k not in YALNIZ_3_BOYUTLAR:
            raise ValueError(f"_b2_yerel bilinmeyen anahtar: {k}")
        if k in icerik and icerik[k] != v:
            raise ValueError(f"{k}: üst düzey {icerik[k]!r} ≠ _b2_yerel {v!r}")
        p[k] = v
    for k in YALNIZ_3_BOYUTLAR:  # _b2_yerel'de olmayan ama üst düzeyde olan (olmamalı) ya da hiç olmayan → varsayılan
        if k not in icerik["_b2_yerel"] and k in icerik:
            p[k] = icerik[k]
    return dogrula(p, hedef)


def egitim_parmak_izi(dosya: dict) -> dict:
    """Politika dosyasının EĞİTİMİ belirleyen kısmı: rakip_kos'un okuduğu üst düzey aug anahtarları (`_` önekliler
    hariç) + ek_aug_bozulum'un okuduğu `_ek_aug` grupları (`_surum` hariç). İki dosya bu sözlükte eşitse ultralytics
    train_kw'si ve ek bozulum zinciri aynıdır (sürüm etiketi ek_aug.json kaydında farklı olabilir)."""
    aug = {k: v for k, v in dosya.items() if not str(k).startswith("_")}
    ek = {k: v for k, v in (dosya.get("_ek_aug") or {}).items() if not str(k).startswith("_")}
    return {"aug": aug, "ek_aug": ek}


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _s = sys.argv[1] if len(sys.argv) > 1 else None  # ör. arama_uzayi/2
    _T = tanim(_s)
    print(f"# {_T.surum} — {len(_T.uzay)} boyut")
    print(f"{'boyut':24} {'tur':8} {'aralik':>18} {'vars.':>8}  hedef")
    for b in _T.uzay:
        print(f"{b.ad:24} {b.tur:8} {f'[{b.alt:g}, {b.ust:g}]':>18} {b.varsayilan:>8g}  {b.hedef}")
    print(json.dumps(bol(varsayilan_politika(_T.surum)), ensure_ascii=False))
