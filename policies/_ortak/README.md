# varyantlar/_ortak — ortak augmentation arama uzayı (B1 / B2 / ajan)

Bu klasör bir varyant değildir. Bütün arama kollarının kullandığı **tek uzay tanımı**, ek bozulum eklentisi ve
B1 sürücüsü buradadır. Rakip koduna (`WS/rakip/`, `scripts/rakip_kos.py`, `scripts/ek_aug_yardim.py`)
dokunulmaz; yalnız arayüzleri kullanılır (`--aug-json`, `--ek-aug` → `uygula(trainer)` → `donusum_ekle`).

| Dosya | Görev |
|---|---|
| `arama_uzayi.py` | Uzayın TEK tanımı (`UZAY`). `varsayilan_politika`, `rastgele_politika(rng)`, `dogrula`, `tamamla`, `bol → (aug_json, ek_aug)`, `politika_ozeti`, `fark(p1,p2[,etkin])`, `politika_dosyasi`, `ek_aug_dogrula` |
| `ek_aug_bozulum.py` | `--ek-aug` eklentisi: albumentations 2.0.8 zinciri, yalnız TRAIN, `format_oncesi` konumu |
| `rastgele_arama.py` | B1 sürücüsü: `--n --seed --cikti` → `politika_<k>.json`, `komutlar.txt` (`kuyruk.py ekle` satırları), `komutlar.json`, `rastgele_arama.json`. Koşturmaz. |
| `test_ortak.py` | CPU birim testleri (unittest): `env/.venv/Scripts/python.exe varyantlar/_ortak/test_ortak.py -v` |
| `test_uzay2.py` | uzay/2 testleri (CPU): uzay/1 bit-bit parmak izi, yeni işlemler, dikey ölçek bbox, B1/B2 uyumu |
| `_v1_parmak_izi.py` | uzay/1 davranışının deterministik özeti (uzay/2 öncesi alındı; test_uzay2 sabitleri) |
| `ornekler_uzay2.py` → `ornekler_uzay2/` | göz denetimi PNG'leri (6 val görüntüsü; makale için DEĞİL) |
| `*.uzay2_oncesi.bak` | uzay/2 öncesi yedekler (geri alma + test_uzay2 eski-modül karşılaştırması) |

## Uzay (`arama_uzayi.SURUM = "arama_uzayi/1"`)

Varsayılan politika = ultralytics 8.4.174 `default.yaml` (`rakip/default.yaml.snapshot` ile birebir, test edildi)
+ bütün ek bozulumlar kapalı. Bütün p=0 iken eklenti zincire hiçbir şey eklemez. Bu durumda veri yolu B0 ile aynıdır.

### Ultralytics-yerel boyutlar (`--aug-json`'a gider)
Aralıklar kurulu ultralytics 8.4.174 `engine/tuner.py` `Tuner.space` ile **birebir** aynı (test bunu kaynaktan
okuyarak doğruluyor). B2 (`model.tune()`) bu 11 boyutta bizimle aynı uzayı arar.

| Boyut | Tür | Aralık | Varsayılan | Kaynak |
|---|---|---|---|---|
| hsv_h | sürekli | [0, 0.1] | 0.015 | TUNE · DEF |
| hsv_s | sürekli | [0, 0.9] | 0.7 | TUNE · DEF |
| hsv_v | sürekli | [0, 0.9] | 0.4 | TUNE · DEF (aydınlatma) |
| degrees | sürekli | [0, 45] | 0 | TUNE · DEF (CCPD Rotate) |
| translate | sürekli | [0, 0.9] | 0.1 | TUNE · DEF |
| scale | sürekli | [0, 0.95] | 0.5 | TUNE · DEF (CCPD FN) |
| shear | sürekli | [0, 10] | 0 | TUNE · DEF (CCPD Tilt) |
| perspective | sürekli | [0, 0.001] | 0 | TUNE · DEF (CCPD Tilt) |
| fliplr | sürekli | [0, 1] | 0.5 | TUNE · DEF |
| mosaic | sürekli | [0, 1] | 1.0 | TUNE · DEF |
| mixup | sürekli | [0, 1] | 0.0 | TUNE · DEF |

Uzay dışındaki yerel anahtarlar (flipud, bgr, cutmix, copy_paste, close_mosaic, multi_scale) her kolda
ultralytics varsayılanında sabit kalır.

### Ek bozulumlar (`ek_aug_bozulum.py`, albumentations 2.0.8, yalnız train, geometri değişmez → bbox korunur)
Zincir sırası fiziksel çekim sırasıdır: gama → motion → gauss → gürültü → JPEG. Her bozulum kendi p'siyle
bağımsız uygulanır. Uygulandığında yoğunluk [max/2, max] aralığından örneklenir (motion: U{3..k_max}, JPEG:
U{kalite_alt..95}).

| Boyut | Tür | Aralık | Varsayılan | Albumentations karşılığı | Kaynak |
|---|---|---|---|---|---|
| motion_blur_p | sürekli | [0, 0.5] | 0 (kapalı) | MotionBlur p | CCPD Blur "hand jitter" · SAYED · üst 0.5 TASARIM |
| motion_blur_k_max | ayrık (tek, adım 2) | {5..25} | 11 | blur_limit=(3,k_max), angle U(0,360), direction=0, allow_shifted=False | UALB Blur (3,7) üstü; 25 px ≈ plaka boyu @640 (CCPD) TASARIM |
| gauss_blur_p | sürekli | [0, 0.5] | 0 | GaussianBlur p | CCPD Blur · MICH defocus/gaussian_blur |
| gauss_blur_sigma_max | sürekli | [0.5, 3.0] | 1.5 | sigma_limit=(s/2, s), blur_limit=0 | MICH sigma 1–3 (şiddet 1–3) · albumentations vars. (0.5,3.0) |
| jpeg_p | sürekli | [0, 0.5] | 0 | ImageCompression p | UALB (vars. p=0) |
| jpeg_kalite_alt | ayrık (adım 5) | {15..75} | 40 | quality_range=(q, 95) | üst 75 = UALB alt ucu · alt 15 ≈ MICH jpeg şiddet 3 |
| dusuk_isik_gama_p | sürekli | [0, 0.5] | 0 | RandomGamma p | CCPD DB (karanlık/düzensiz ışık) · UALB (vars. p=0) |
| dusuk_isik_gama_max | sürekli | [1.2, 3.0] | 2.0 | gamma_limit=(100·(1+g)/2, 100·g) (g>1 karartır) | alt = albumentations vars. (80,120) üst ucu · üst 3.0 TASARIM |
| gurultu_p | sürekli | [0, 0.5] | 0 | GaussNoise p | MICH gaussian_noise · CCPD DB |
| gurultu_std_max | sürekli | [0.02, 0.18] | 0.08 | std_range=(s/2, s), mean 0, kanal başına | MICH std 0.08/0.12/0.18 (şiddet 1–3) |

Toplam 21 boyut: 11 yerel + 10 ek (5 bozulum × {p, yoğunluk}). B1 hepsini bağımsız-uniform örnekler.

**Kaynak kısaltmaları** (künyeler `notlar/references-cekirdek.bib`):
TUNE = `ultralytics_2026_tuning` + kurulu `tuner.py` (8.4.174) ·
DEF = `rakip/default.yaml.snapshot` (`jocher_2023_yolov8`) ·
UALB = ultralytics `Albumentations` varsayılan listesi (`notlar/literatur-cipa.md` §3) ·
CCPD = `xu_2018_ccpd` (Blur = el titremesi, DB = aydınlatma; 720×1160 → @640 plaka ≈ 50–140 px en, 20–45 px boy) ·
SAYED = `sayed_2021_motionblur` · MICH = `michaelis_2019_benchmarking` (COCO-C / `imagecorruptions` = ImageNet-C
şiddet tablosu; **bu sayılar bu oturumda paketten yeniden doğrulanmadı, K1.5 teyidi önerilir**) ·
TASARIM = kaynaksız tasarım kararı (makalede beyan edilir: p üst sınırı 0.5, yoğunluk [max/2,max] örneklemesi,
motion k_max üst 25 px, gama üst 3.0).

## Uzay/2 (`arama_uzayi.SURUM_2 = "arama_uzayi/2"`, 27 boyut) — 2026-10-08, K4 ön-hazırlık

uzay/1'in TAM üst kümesi: `UZAY_2 = UZAY + UZAY_2_EK` (ilk 21 boyut aynı sıra ve tanım). Sürüm verilmeyen her çağrı
hâlâ uzay/1'dir (`SURUM` değişmedi). uzay/1 politikası, dosyası, B1 dizisi ve EkBozulum çıktısı bit-bit aynı kalır
(test_uzay2 V: parmak izi + yedek modüllerle 200 B1 politikası + 25 rastgele bozulum zinciri karşılaştırması).
Yeni işlemlerin hepsi varsayılan p=0 (kapalı) → uzay/2 varsayılanı = B0. K3.5 (`sonuclar/hata-analizi.md` §6) kaynağı:

| Boyut | Aralık | Vars. | Uygulama | Gerekçe (ayrıntı `arama_uzayi.py` kaynak alanında) |
|---|---|---|---|---|
| alt_ornek_buyut_p | [0, 0.5] | 0 | `AltOrnekBuyut` | K3.5 F1 (bulanıklık) + F4 (küçük plaka) |
| alt_ornek_oran | [0.25, 0.75] | 0.5 | s U[oran, (1+oran)/2]; INTER_AREA küçült → INTER_LINEAR büyüt, tamsayı dsize | ImageNet-C pixelate 0.6…0.25 (şiddet 1–5): alt = şiddet 5, vars. = şiddet 2 |
| sis_p | [0, 0.5] | 0 | `SisKoschmieder` | K3.5 F2 (weather_dev kayması), CCPD Weather |
| sis_yogunluk_max | [0.2, 0.75] | 0.5 | I = J·t + A(1−t), 1−t = y·m(x), y U[ymax/2, ymax], m ∈ [0.6,1] düşük frekans, A U[200,240] | ImageNet-C fog c/(1+c) = 0.60–0.75 (şiddet 1–5) |
| dikey_olcek_p | [0, 0.5] | 0 | `DikeyOlcek` (GEOMETRİK) | K3.5 F3: dikey hata yatayın 2.3 katı, kötü kuyrukta kutu %80 fazla uzun |
| dikey_olcek_oran_max | [1.05, 1.5] | 1.25 | \|ln s\| U[ln r/2, ln r], işaret ±; y' = s·y + (1−s)H/2, kırp, box_candidates süz | gözlenen en-boy 2.0–3.5; [3/4, 4/3] en-boy oynatması aralıkta |

- Zincir (`ZINCIR_SIRASI_2`): dikey_olcek → sis → gama → motion → gauss → alt_ornek → gürültü → JPEG. uzay/1 gruplarının
  göreli sırası ve özel RNG tüketimi değişmez.
- **dikey_olcek ultralytics `scale`'ından ayrıdır** (o izotropik; RandomPerspective içinde). bbox + segment + keypoint
  dönüşür, görüntüye kırpılır, ultralytics `box_candidates` ölçütüyle süzülür (cls satırı da), kutu biçimi/normalize
  durumu geri verilir. Gerçek YOLODataset zincirinde test edildi.
- **albumentations kullanılmayan iki yer (ölçülmüş gerekçe):** `Downscale` kesirli s'de `fx` ile küçültüp dsize ile
  büyüttüğü için içeriği orijine göre ölçekliyor (s=0.2537'de x=560'taki nesne 1.36 px kayıyor → bbox bozulur);
  `RandomFog` her çağrıda ~21 px Gauss bulanıklığı ekliyor (sis ≠ bulanıklık, tek-değişken bozulur) ve 640²'de
  0.75–1.9 s/görüntü. CPU maliyeti (640², ölçüldü): alt_ornek 4 ms, dikey 5 ms, sis 12 ms (uzay/1 motion 16 ms).
- **Sürüm seçimi:** düz politikada `_surum` ya da uzay/2'ye özgü boyut adı → uzay/2 (`surum_bul`). ek_aug sözlüğünde
  yalnız `_surum` (uzay/2 politika dosyası `_ek_aug._surum` yazar); `_surum`suz uzay/2 grubu REDDEDİLİR.
  `yukselt(p)`: uzay/1 → uzay/2 (yeni boyutlar kapalı; davranış aynı). `fark()` sürümler arası çalışır.
- **B1:** `rastgele_arama.py --uzay arama_uzayi/2` (varsayılan uzay/1). **B2:** `tune_uzayi(surum, ek_aug_dahil)` =
  Tuner.space'in 16 aug anahtarı (kaynakla birebir) + isteğe bağlı sürümün ek boyutları (uzay/2: 16 → toplam 32);
  `tune_varsayilan` = B0; `tune_politika_dosyasi(hyp)` Tuner çıktısını (ayrık boyutları ızgaraya izdüşürerek) politika
  dosyasına çevirir. Gerçek `Tuner._mutate` uzay/2 üzerinde test edildi. `ek_aug_dahil=False` = K4-protokol §7.2'nin
  bugünkü hâli; adalet için hangisinin koşulacağı protokol kararıdır (uzay/2'ye geçiş = K4-protokol-v2).

## Tasarım notları (adil karşılaştırma)
- **Tek değişken (M2):** `fark(varsayilan, kart_politikasi, etkin=True)` uzunluğu 1 olmalıdır. `etkin=True`,
  iki tarafta da p=0 olan bozulumun ikincil parametre farkını saymaz, çünkü bu fark davranışı değiştirmez.
- **RNG yalıtımı:** `EkBozulum` kendi `random.Random` akışını kullanır (tohum `"ek_aug:"+torch.initial_seed()`).
  Global random/np.random/torch akışını tüketmez. Bu sayede aynı eğitim seed'inde mosaic/perspektif/HSV/flip
  örnekleri B0 ile birebir aynı kalır. Test: spawn'lı gerçek DataLoader'da bbox'lar aynı, görüntüler farklı.
- **Val'e sızma yok:** eklenti yalnız `augment=True` dataset'ine girer. Test şu yollarla sınar:
  `build_yolo_dataset(mode=val)`, `DetectionTrainer.build_dataset(mode=val)`, `DetectionValidator.build_dataset`.
  Üçünde de zincir `[LetterBox, Format]` ve val örneği ek-aug öncesi/sonrası bit-bit aynı.
- **Bbox:** MotionBlur `direction=0` (simetrik) ve `allow_shifted=False` (merkezli) kullanır. Yön-yanlı ya da
  kaydırmalı PSF içeriği k/4 px'e kadar öteleyip etiketi bozardı. Test: plaka ağırlık merkezi < 0.5 px kayar.
- **B2 farkı (makalede beyan):** B2'nin uzayında ek bozulumlar (motion/gauss/JPEG/gama/gürültü) yok. Buna
  karşılık lr/momentum/box/cls gibi augmentation-dışı hiperparametreler, flipud/bgr/cutmix/copy_paste/close_mosaic
  var. Kurulu 8.4.174'te `perspective` (0, 0.001) ve `shear` (0, 10) **tune uzayında VAR**. `konu.md` ve
  `literatur-cipa.md` §3'teki "perspective yok" notu bu sürüm için geçersizdir.

## Kullanım

Politika dosyası tek başına yeterlidir: rakip_kos `_` önekli anahtarları yok sayar, eklenti `_ek_aug`'u okur.
```bash
# kısmi kart politikası → dosya (ajan kolu)
env/.venv/Scripts/python.exe -c "import sys; sys.path.insert(0,'varyantlar/_ortak'); import arama_uzayi as A, json; \
  print(json.dumps(A.politika_dosyasi(A.tamamla({'motion_blur_p': 0.3})), indent=2))" > varyantlar/H01_motion/politika.json
# koşum (kuyruk satırı içinde)
.../python.exe scripts/rakip_kos.py --data <proxy.yaml> --seed <s> --run-dir {RUN_DIR} \
  --aug-json varyantlar/H01_motion/politika.json --ek-aug varyantlar/_ortak/ek_aug_bozulum.py [proxy argümanları]
# B1: n politika + kuyruk satırları (KOŞTURMAZ)
.../python.exe varyantlar/_ortak/rastgele_arama.py --n <ajan bütçesi> --seed 0 --cikti varyantlar/B1_rastgele \
  --egitim-seed <B0 proxy seed> --proxy-yaml <mutlak proxy.yaml> --proxy-args "--epochs .. --fraction .. --eval-listeler .."
```
Parametre önceliği: `EK_AUG_JSON` ortam değişkeni (dizge ya da yol) → `--aug-json` dosyasındaki `_ek_aug` →
yoksa SystemExit (sessizce bozulumsuz koşulmaz). kuyruk.py/kosum.py satır başına ortam değişkeni taşımadığı
için kuyrukta ikinci yol kullanılır. Denetim kaydı: `{RUN_DIR}/ek_aug.json`.
