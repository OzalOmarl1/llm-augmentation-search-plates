# Plaka tespiti için eğitim veri artırma politikası önerisi — tur 6 / 6

Bir nesne tespit modelinin eğitimi için veri artırma (augmentation) politikası tasarlıyorsun. Süreç sıralıdır: her
turda TEK bir tam politika önerirsin; politika gerçek bir eğitimle iki farklı eğitim tohumunda (s1, s2) değerlendirilir
ve sonuçları bir sonraki turda sana gösterilir. Toplam 6 tur vardır; bu tur 6. Dosya, araç ya da
internet kullanma; yalnız bu metindeki bilgiyle yanıt ver.

## (a) Görev ve alan

- Veri: CCPD (Çin şehir otoparkı plaka veri kümesi). Görüntüler 720×1160 piksel; tek sınıf: plaka. Etiket = plakanın
  dört köşesinin eksen hizalı zarf kutusu.
- Model: YOLOv8n (ultralytics 8.4.174), COCO ön-eğitimli `yolov8n.pt` ağırlıklarından ince ayar. Eğitim ayarları sabit:
  imgsz 640, batch 16, 30 epoch, aynı optimizasyon ayarları. Değişen TEK şey veri artırma politikasıdır.
- Eğitim verisi: CCPD-Base eğitim bölümünden sabit, rastgele seçilmiş 10 000 görüntü (bütün turlarda aynı görüntüler).
- Politika YALNIZ eğitim görüntülerine uygulanır; değerlendirme görüntüleri değişmez.
- Değerlendirme dilimleri (her biri 2 000 görüntü, eğitimde görülmez):
  - `val`: genel (CCPD-Base)
  - `val_blur`: bulanık plakalar (CCPD Blur)
  - `val_tilt`: eğik / döndürülmüş plakalar (CCPD Tilt, Rotate)
  - `val_db`: karanlık, düzensiz ya da aşırı parlak aydınlatma (CCPD DB)
  - `weather_dev`: yağmur, kar, sis (CCPD Weather)
  - `val_olcek`: plaka boyutunun iki ucu — genel değerlendirme havuzunda plaka zarf alanı en küçük %5 (uzak, küçük
    plakalar) ve en büyük %5 (yakın, büyük plakalar) olan görüntülerden her uçtan 1 000
- Metrikler: mAP50-95 (IoU 0.50–0.95 eşiklerinin ortalaması; 0.995 pratik tavan) ve mAP50.

## (b) Arama uzayı (32 boyut; politikanın HER boyutu dolu olmalı)

| boyut | tür | aralık | varsayılan | hedef | açıklama |
|---|---|---|---|---|---|
| `hsv_h` | sürekli | [0, 0.1] | 0.015 | ultralytics | HSV ton oynatma (kesir) |
| `hsv_s` | sürekli | [0, 0.9] | 0.7 | ultralytics | HSV doygunluk oynatma (kesir) |
| `hsv_v` | sürekli | [0, 0.9] | 0.4 | ultralytics | HSV parlaklık oynatma (kesir) — aydınlatma |
| `degrees` | sürekli | [0, 45] | 0 | ultralytics | döndürme ±derece (CCPD Rotate) |
| `translate` | sürekli | [0, 0.9] | 0.1 | ultralytics | öteleme ±kesir |
| `scale` | sürekli | [0, 0.95] | 0.5 | ultralytics | ölçek ±kazanç (uzak/yakın plaka boyutu oynatma) |
| `shear` | sürekli | [0, 10] | 0 | ultralytics | kesme ±derece (CCPD Tilt) |
| `perspective` | sürekli | [0, 0.001] | 0 | ultralytics | perspektif ±kesir (CCPD Tilt) |
| `fliplr` | sürekli | [0, 1] | 0.5 | ultralytics | yatay çevirme olasılığı |
| `mosaic` | sürekli | [0, 1] | 1 | ultralytics | mosaic olasılığı |
| `mixup` | sürekli | [0, 1] | 0 | ultralytics | MixUp olasılığı |
| `motion_blur_p` | sürekli | [0, 0.5] | 0 | ek bozulum (motion_blur) | el titremesi hareket bulanıklığı olasılığı |
| `motion_blur_k_max` | ayrık (adım 2) | {5, 7, …, 25} | 11 | ek bozulum (motion_blur) | motion PSF çekirdek boyu üst sınırı (tek, px @imgsz640); çekirdek U{3..k_max}, açı U(0,360), simetrik (direction=0) ve merkezli (allow_shifted=False) → içerik kaymaz, bbox geçerli |
| `gauss_blur_p` | sürekli | [0, 0.5] | 0 | ek bozulum (gauss_blur) | odak kaçması (defocus) yaklaşığı Gauss bulanıklığı olasılığı |
| `gauss_blur_sigma_max` | sürekli | [0.5, 3] | 1.5 | ek bozulum (gauss_blur) | Gauss sigma üst sınırı (px); sigma U[sigma_max/2, sigma_max], çekirdek sigma'dan |
| `jpeg_p` | sürekli | [0, 0.5] | 0 | ek bozulum (jpeg) | JPEG sıkıştırma artefaktı olasılığı (POS cihazı kaydı) |
| `jpeg_kalite_alt` | ayrık (adım 5) | {15, 20, …, 75} | 40 | ek bozulum (jpeg) | JPEG kalite alt sınırı; kalite U{kalite_alt..95} |
| `dusuk_isik_gama_p` | sürekli | [0, 0.5] | 0 | ek bozulum (dusuk_isik_gama) | düşük ışık gama karartması olasılığı |
| `dusuk_isik_gama_max` | sürekli | [1.2, 3] | 2 | ek bozulum (dusuk_isik_gama) | gama üst sınırı (>1 karartır, I=I^g); g U[(1+gama_max)/2, gama_max] |
| `gurultu_p` | sürekli | [0, 0.5] | 0 | ek bozulum (gurultu) | sensör (Gauss) gürültüsü olasılığı — düşük ışıkta artan |
| `gurultu_std_max` | sürekli | [0.02, 0.18] | 0.08 | ek bozulum (gurultu) | gürültü std üst sınırı (255'in kesri); std U[std_max/2, std_max], kanal başına |
| `alt_ornek_buyut_p` | sürekli | [0, 0.5] | 0 | ek bozulum (alt_ornek_buyut) | alt-örnekle-büyüt (düşük çözünürlük + yeniden örnekleme bulanıklığı) olasılığı |
| `alt_ornek_oran` | sürekli | [0.25, 0.75] | 0.5 | ek bozulum (alt_ornek_buyut) | en küçük ölçek çarpanı s_alt; uygulandığında s U[s_alt, (1+s_alt)/2] (çözünürlük kaybı 1-s [(1-s_alt)/2, 1-s_alt] → [max/2,max] kuralı); küçültme INTER_AREA, büyütme INTER_LINEAR |
| `sis_p` | sürekli | [0, 0.5] | 0 | ek bozulum (sis) | sis/pus (kontrast kaybı + hava ışığı) olasılığı |
| `sis_yogunluk_max` | sürekli | [0.2, 0.75] | 0.5 | ek bozulum (sis) | pus oranı y = 1−t üst sınırı; uygulandığında y U[y_max/2, y_max]; m(x) ∈ [0.6, 1] düşük frekanslı rastgele alan (4x4 ızgara, bikübik) → homojen olmayan sis; hava ışığı A U[200, 240] (gri-beyaz, kanal-eşit) |
| `dikey_olcek_p` | sürekli | [0, 0.5] | 0 | ek bozulum (dikey_olcek) | yalnız dikey (anizotropik) ölçek olasılığı — plaka en-boy oranı/kamera eğimi (pitch) oynatma |
| `dikey_olcek_oran_max` | sürekli | [1.05, 1.5] | 1.25 | ek bozulum (dikey_olcek) | dikey ölçek çarpanı üst sınırı r; uygulandığında |ln s| U[ln(r)/2, ln(r)], işaret ±1 eşit olasılıklı (basma ve uzatma simetrik, log ölçekte); boş kalan bant 114 gri (ultralytics dolgu) |
| `flipud` | sürekli | [0, 1] | 0 | ultralytics | dikey (üst-alt) çevirme olasılığı |
| `bgr` | sürekli | [0, 1] | 0 | ultralytics | RGB↔BGR kanal değişimi olasılığı |
| `cutmix` | sürekli | [0, 1] | 0 | ultralytics | CutMix olasılığı (son close_mosaic epoch'unda kapanır) |
| `copy_paste` | sürekli | [0, 1] | 0 | ultralytics | kopyala-yapıştır nesne oranı (segment etiketi gerektirir; bu veride yalnız kutu var → etkisiz kalabilir; eşitlik için uzayda) |
| `close_mosaic` | ayrık (adım 1) | {0, 1, …, 25} | 10 | ultralytics | son N epoch'ta mosaic, mixup, cutmix ve copy_paste KAPANIR (basamak çizelgesi; 0 = hiç kapanmaz; 30 epoch'ta 25 → yalnız ilk 5 epoch mosaic açık) |

Notlar:
- "ultralytics" hedefli 16 boyut ultralytics'in kendi artırmalarıdır (HSV, döndürme, öteleme, ölçek, kesme, perspektif,
  yatay ve dikey çevirme, kanal değişimi, mosaic, mixup, CutMix, kopyala-yapıştır, mosaic kapanış zamanı).
- `close_mosaic` (tamsayı, 0–25): eğitimin SON N epoch'unda mosaic, mixup, CutMix ve kopyala-yapıştır kapatılır; öncesinde
  kendi olasılıklarıyla açıktır. Böylece "erken dönemde çok-ölçekli bağlam, son dönemde temiz lokalizasyon" biçiminde bir
  basamak çizelgesi kurulabilir. 0 = hiç kapanmaz; 10 = varsayılan (son 10 epoch); 25 = yalnız ilk 5 epoch mosaic açık.
- `copy_paste` segment etiketi gerektirir; bu veride yalnız kutu etiketi olduğundan etkisiz kalabilir.
- "ek bozulum" hedefli 16 boyut 8 ek işlemdir (her biri bir olasılık `*_p` ve bir yoğunluk parametresi). Her işlem kendi
  olasılığıyla bağımsız uygulanır; uygulandığında yoğunluk [maks/2, maks] aralığından örneklenir (hareket bulanıklığı
  çekirdeği U{3..k_max}; JPEG kalitesi U{kalite_alt..95}; alt-örnekle-büyüt ölçeği U[oran, (1+oran)/2]).
- Zincir sırası: dikey_olcek → sis → düşük ışık gaması → hareket bulanıklığı → Gauss bulanıklığı → alt-örnekle-büyüt →
  gürültü → JPEG. `dikey_olcek` geometriktir (kutular birlikte dönüştürülür); diğerleri kutuyu değiştirmez.
- Bir işlemin `*_p` değeri 0 ise işlem kapalıdır ve yoğunluk parametresi etkisizdir.
- Ayrık boyutlar: `motion_blur_k_max` ∈ {5, 7, …, 25}; `jpeg_kalite_alt` ∈ {15, 20, …, 75}; `close_mosaic` ∈ {0, 1, …, 25}.
  İzinli olmayan bir değer en yakın izinli değere yuvarlanır.
- "varsayılan" sütunu = ultralytics varsayılanı + bütün ek işlemler kapalı. Bu politika karşılaştırma tabanıdır ve
  aşağıda **B0** diye anılır.

## (c) Ön bilgi: hata analizi

Aşağıdaki metin, B0 politikasıyla (daha çok veriyle) eğitilmiş modellerin hatalarının analizidir. Bu öneri sürecinden
ÖNCE yazıldı ve AYNEN aktarılıyor. Metindeki dosya yolları, betik adları ve süreç adları senin için önemsizdir (onlara
erişimin yok); içerikteki ölçümlere odaklan.

----- HATA ANALİZİ BAŞI -----
# K3.5 Hata Analizi — baseline (YOLOv8n, ultralytics 8.4.174 varsayılan aug) nerede yanılıyor?

*deney-tahlilci · mod 1 (hata analizi) · 2026-10-08 · yalnız CPU, salt-okur.*
*Betik: `scripts/testler/k35_hata_analizi.py` (komut: `env/.venv/Scripts/python.exe -I scripts/testler/k35_hata_analizi.py .`, ≈1 dk).*
*Çıktılar: `sonuclar/teshis/k35_hata_analizi.json` (tüm sayılar), `k35_tabaka.csv` (kırılım), `k35_iou_hist.csv` ve `k35_ap_esik.csv` (pgfplots için hazır). Bu dosyadaki her sayı bu JSON'dan alındı.*

**Girdi koşumları:** tam rejim `20261007-191756_baseline_s1` ve `20261008-012926_baseline_s2`. Tam s3 (`20261008-072544_baseline_s3`) analiz sırasında epoch 2/30'daydı; `metrics.json` yoktu, dahil edilmedi. Betik s3 bitince aynen yeniden koşulursa onu otomatik ekler. Proxy rejim: `baseline_proxy_s1/s2/s3`.
**Değerlendirilen veri:** val5k_s0 (proxy'de proxy_val_s0), val_blur_s0, val_tilt_s0, val_db_s0, weather_dev_s0. Hepsi `data/yolo/lists/*.txt` içinden okundu. **Test listelerine dokunulmadı** (betikte `assert "test" not in liste`).
**GT:** 4 köşenin eksen hizalı zarfı (data_manifest kararı).
**AP:** ultralytics `compute_ap` birebir yeniden yazıldı. Doğrulama: 25 koşum×dilim satırının 24'ünde metrics.json ile fark ≤0.0002. En büyük fark proxy_s3 val_blur'da 0.0007 (0.9631 / 0.9624). pycocotools tarzı 101-nokta AP de ikincil olarak JSON'da duruyor.

**Kapsam notları:**
- Tam rejim için yalnız **2 seed** vardı. Bu yüzden tam rejimdeki seed-SD tahminleri güvenilir değil. Gürültü ve sinyal-gürültü değerlendirmesinde yalnız **proxy (3 seed)** kullanıldı; K4 seçimi de zaten bu rejimde yapılır.
- Ajan tanımı `scripts/hata_kirilim.py` + `sonuclar/hata-kirilim.csv` adlarını öngörüyor. Şefin görev tanımına uyarak bu dosyaların yerine `scripts/testler/k35_hata_analizi.py` + `sonuclar/teshis/k35_tabaka.csv` yazıldı. K5'te aynı betik kazanan koşum için önce/sonra kıyası verir: `KOSUMLAR` sözlüğüne run id eklemek yeter.

---

## 0. Yönetici özeti

1. **Kaçırma da yinelenen tespit de yok. Hatanın tamamı yüksek IoU eşiklerinde lokalizasyon hatası.**
   - Tüm koşum×dilim kombinasyonlarında, IoU 0.5 eşiğinde kaçırılan görüntü yalnız 1 (proxy_s1 val_tilt, 2000 görüntüde 1). En kötü IoU 0.69. Görüntü başına ek kutu 0–5 adet ve hiçbiri GT ile IoU≥0.5 değil.
   - mAP50-95'te 0.995 tavanına (ultralytics interpolasyon üst sınırı) kalan kaybın **%80–94'ü yalnız AP@0.95'ten**, %6–19'u AP@0.90'dan geliyor (tam rejim, dilim başına; §1).
2. **En büyük sistematik hata kütlesi bulanıklıkta** (dosya-adı `bulaniklik` ≤14, düşük değer = bulanık):
   - ΔIoU −0.006 ile −0.011 arası. Hata kütlesi zenginleşmesi 1.7–2.6×.
   - Tüm seed'lerde, her iki rejimde aynı yönde.
   - Plaka boyutundan bağımsız bir etki (çapraz tablo, §2.3).
   - **Tavan payı:** bu tabaka tipik hale gelse val_blur mAP50-95 +0.014 (tam) / +0.017 (proxy), val +0.001–0.002 artar.
3. **Küçük plaka** (zarf yüksekliği <75 px): ΔIoU −0.004 ile −0.012 arası, zenginleşme 1.4–2.8×. Tavan payı küçük: dilim başına +0.001–0.004.
4. **Yassı en-boy oranı ≥3** (yatay uzun ya da dikeyde kısalmış görünen plaka): ΔIoU −0.003 ile −0.011 arası. Tahmin kutusu **sistematik olarak fazla uzun** (log_h +0.007 ile +0.014). Tavan payı: val +0.002, havuz AP@0.90 +0.006 (tam).
5. **weather_dev alan kayması:** ΔIoU −0.005 (tam) / −0.003 (proxy). Burada kutu **fazla kısa** (log_h −0.005), yani base'deki hatanın tersi yönde. Tavan payı: weather_dev +0.0074.
6. **Eğim (tilt) bir zayıflık DEĞİL.** egim 15–25° olan görüntüler ortalamadan *daha iyi* (ΔIoU +0.002 ile +0.003 arası); val_tilt en kolay dilim (0.988). Yalnız ≥20° kesme (n=365) hafif negatif (−0.0035) ve tutarlı değil.
7. **Sıralama kaybı:** skor ile IoU arasındaki Spearman ρ ≈ 0.29–0.31 (tam), 0.23–0.25 (proxy). Kusursuz sıralamaya göre kayıp val_blur'da 0.0087, yani blur açığının yaklaşık üçte biri. Bu kayıp augmentation dışı bir kaldıraç. K4'te karıştırıcı olarak izlenmeli (§3.3).
8. **Önerilen ön-kayıtlı dev sinyali:** `S_bh = ½(val_blur_s0 + weather_dev_s0) mAP50-95`. Seçilmiş tabaka iyileşmelerine duyarlılığı proxy seed-SD biriminde val mAP50-95'in yaklaşık 1.3–2.5 katı (§5). Yanında val, val_tilt ve val_db için eşitlik-altı (non-inferiority) koruması ve finalistler için dokunulmamış onay seti öneriliyor. Seçim iyimserliği riski nicel olarak verildi (§5.3).

---

## 1. Kayıp nerede: IoU eşiği ve dilim

**T1 — dilim düzeyi (seed ortalaması).** "kusursuz-sıralama" sütunu, skor yerine IoU ile sıralanmış mAP değeridir. "sıralama kaybı" = kusursuz-sıralama − gerçek.

| Rejim | Dilim | n | mAP50-95 (ul / bizim) | AP@0.90 | AP@0.95 | kusursuz-sıralama mAP | sıralama kaybı | IoU ort | IoU p05 | IoU<0.9 (adet) | ρ(skor,IoU) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tam (2 seed) | val | 5000 | 0.9862 / 0.9861 | 0.9815 | 0.9212 | 0.9890 | 0.0029 | 0.9757 | 0.9478 | 60.5 | 0.297 |
| tam (2 seed) | val_blur | 2000 | 0.9708 / 0.9708 | 0.9626 | 0.7889 | 0.9795 | 0.0087 | 0.9673 | 0.9236 | 53.0 | 0.298 |
| tam (2 seed) | val_tilt | 2000 | 0.9883 / 0.9882 | 0.9822 | 0.9406 | 0.9900 | 0.0018 | 0.9764 | 0.9516 | 23.0 | 0.313 |
| tam (2 seed) | val_db | 2000 | 0.9817 / 0.9817 | 0.9795 | 0.8789 | 0.9860 | 0.0043 | 0.9725 | 0.9402 | 31.5 | 0.309 |
| tam (2 seed) | weather_dev | 2000 | 0.9771 / 0.9771 | 0.9836 | 0.8277 | 0.9820 | 0.0049 | 0.9680 | 0.9348 | 21.5 | 0.288 |
| proxy (3 seed) | val | 2000 | 0.9814 / 0.9813 | 0.9799 | 0.8745 | 0.9860 | 0.0047 | 0.9719 | 0.9405 | 24.7 | 0.228 |
| proxy (3 seed) | val_blur | 2000 | 0.9609 / 0.9611 | 0.9452 | 0.7102 | 0.9740 | 0.0129 | 0.9629 | 0.9168 | 64.7 | 0.251 |
| proxy (3 seed) | val_tilt | 2000 | 0.9825 / 0.9825 | 0.9811 | 0.8850 | 0.9867 | 0.0041 | 0.9711 | 0.9427 | 25.7 | 0.248 |
| proxy (3 seed) | val_db | 2000 | 0.9754 / 0.9753 | 0.9774 | 0.8173 | 0.9827 | 0.0074 | 0.9686 | 0.9334 | 37.0 | 0.236 |
| proxy (3 seed) | weather_dev | 2000 | 0.9701 / 0.9702 | 0.9822 | 0.7600 | 0.9783 | 0.0081 | 0.9652 | 0.9293 | 29.0 | 0.245 |

**0.995 tavanına kalan kaybın eşiklere dağılımı (tam):**

| Dilim | AP@0.85 payı | AP@0.90 payı | AP@0.95 payı |
|---|---|---|---|
| val | 0.012 | 0.153 | 0.833 |
| val_blur | 0.014 | 0.134 | 0.851 |
| val_tilt | 0.009 | 0.189 | 0.802 |
| val_db | 0.009 | 0.116 | 0.871 |
| weather_dev | <0.001 | 0.064 | 0.935 |

AP@0.50–0.80 her dilimde 0.9946–0.995 aralığında, yani doygun. **mAP75 sinyal taşımıyor:** havuzdaki değer 0.9949–0.9950, proxy SD <0.0001.

**Piksel ölçeği (tam, 11 035 benzersiz görüntülük havuz):**
- GT zarf yüksekliğinin medyanı 102 px.
- Kenar başına mutlak hata medyanı 0.69–0.86 px, ortalaması 0.95–1.14 px.
- Her kenarı 1 px içeri çekilmiş bir zarfın GT ile IoU'su (medyan) 0.973.
- IoU<0.95 olan görüntülerin oranı %8.0–8.1; bunların %6.6–6.8'i 0.90–0.95 bandında, %1.3–1.4'ü <0.90.

→ AP@0.95, birkaç piksellik uyumu ölçüyor. Bu ölçek CCPD'nin tamsayı köşe etiketlerinin kendi duyarlılığına yakın; risk için bkz. §6.

**Seed tutarlılığı:**
- Görüntü başına IoU'nun seed'ler arası Spearman korelasyonu tam rejimde 0.85, proxy'de 0.68–0.72.
- Tam rejimde IoU<0.85 olan görüntülerden **46'sının 36'sı her iki seed'de** de <0.85.
- Görüntü başına IoU'nun seed-SD medyanı tam rejimde 0.0023, proxy'de 0.0059.

→ Hatalar büyük ölçüde görüntüye bağlı (sistematik), seed gürültüsü değil.

## 2. Tabakalara göre kırılım (dosya adı öznitelikleri)

Havuz: 5 dilimin benzersiz birleşimi. Tam rejimde 11 035, proxy'de 8 861 görüntü.

Sütunlar:
- **ΔIoU:** tabakanın ortalama IoU'su eksi havuz ortalaması, her seed için ayrı.
- **hata kütlesi payı:** kusursuz sıralama altında kaçırılan (görüntü × eşik) sayısında bu tabakanın payı.
- **zenginleşme:** hata kütlesi payı ÷ nüfus payı.
- **sistematik = EVET:** her seed'de Δ<0, |Δ| > 3×SE ve n≥30.
- **log_h:** tahmin yüksekliği ÷ GT yüksekliğinin logu; + değer kutunun fazla uzun olduğu anlamına gelir.

Köşe geometrisi alanları:
- `egim_max` = max(|h−90|, |v−90|), dosya adındaki eğimden. ccpd_weather'da eğim 0 merkezli kodlandığı için orada |h| ve |v| kullanıldı. weather değerleri: medyan h=2, v=4; base değerleri: medyan h=90.
- `kesme_deg` / `rot_deg`: köşelerden hesaplanan dikey kenar eğimi / yatay kenar dönmesi.
- `dolum`: dörtgen alanı ÷ zarf alanı.
- `en_boy`: zarf genişliği ÷ yüksekliği.
- `yukseklik_px`: zarf yüksekliği.

### 2.1 Bulanıklık (`bulaniklik`; data_manifest: düşük değer = bulanık, ρ=+0.867 Laplace varyansıyla)

| Kutu | n (tam) | IoU ort tam | ΔIoU tam (s1, s2) | IoU<0.85 % | hata kütlesi payı | zenginleşme | sistematik | log_h | ΔIoU proxy (s1–s3) | sistematik proxy |
|---|---|---|---|---|---|---|---|---|---|---|
| [0, 10) | 572 | 0.9625 | −0.0105, −0.0107 | 1.22 | 0.135 | 2.61 | EVET | +0.0023 | −0.0100, −0.0092, −0.0102 | EVET |
| [10, 14) | 1230 | 0.9673 | −0.0058, −0.0057 | 0.69 | 0.188 | 1.69 | EVET | +0.0022 | −0.0052, −0.0051, −0.0050 | EVET |
| [14, 20) | 1307 | 0.9705 | −0.0024, −0.0027 | 0.34 | 0.156 | 1.32 | EVET | +0.0007 | −0.0023, −0.0028, −0.0025 | EVET |
| [20, 40) | 3210 | 0.9727 | −0.0004, −0.0003 | 0.40 | 0.291 | 1.00 | - | −0.0001 | −0.0000, +0.0002, +0.0001 | - |
| [40, 80) | 3088 | 0.9763 | +0.0032, +0.0031 | 0.23 | 0.172 | 0.62 | - | −0.0009 | +0.0037, +0.0033, +0.0035 | - |
| [80, 150) | 1335 | 0.9778 | +0.0047, +0.0048 | 0.07 | 0.048 | 0.39 | - | −0.0009 | +0.0048, +0.0050, +0.0050 | - |
| [150, 1000) | 293 | 0.9775 | +0.0043, +0.0045 | 0.00 | 0.010 | 0.38 | - | −0.0019 | +0.0047, +0.0049, +0.0057 | - |

Monoton bir doz-yanıt ilişkisi görülüyor (Spearman(bulanıklık, IoU) = +0.23 tam / +0.22 proxy). Bu, tüm öznitelikler arasındaki en güçlü korelasyon. Bulanık tabakalarda (bulanıklık <20) kutu yüksekliği hafif fazla uzun (log_h +0.002); asıl etki hatanın saçılması (IoU p05: val_blur 0.924, val 0.948).

### 2.2 Plaka boyutu (`yukseklik_px`)

| Kutu | n (tam) | IoU ort tam | ΔIoU tam | IoU<0.85 % | hata kütlesi payı | zenginleşme | sistematik | log_h | ΔIoU proxy | sistematik proxy |
|---|---|---|---|---|---|---|---|---|---|---|
| [0, 60) | 416 | 0.9611 | −0.0119, −0.0120 | 0.84 | 0.106 | 2.80 | EVET | +0.0030 | −0.0125, −0.0131, −0.0129 | EVET |
| [60, 75) | 1197 | 0.9694 | −0.0037, −0.0036 | 0.46 | 0.148 | 1.36 | EVET | +0.0010 | −0.0039, −0.0038, −0.0035 | EVET |
| [75, 90) | 2017 | 0.9711 | −0.0019, −0.0020 | 0.55 | 0.218 | 1.19 | EVET | +0.0016 | −0.0009, −0.0008, −0.0008 | - |
| [90, 110) | 2879 | 0.9735 | +0.0005, +0.0004 | 0.40 | 0.248 | 0.95 | - | −0.0000 | +0.0009, +0.0002, +0.0006 | - |
| [110, 140) | 2703 | 0.9755 | +0.0023, +0.0025 | 0.20 | 0.174 | 0.71 | - | −0.0015 | +0.0018, +0.0021, +0.0020 | - |
| [140, 600) | 1823 | 0.9761 | +0.0031, +0.0030 | 0.22 | 0.106 | 0.64 | - | −0.0010 | +0.0024, +0.0030, +0.0025 | - |

### 2.3 Karışıklık denetimi: bulanıklık × boyut (tam; ΔIoU havuz ortalamasına göre)

val_blur plakaları daha küçük: yükseklik medyanı 80.5 px, val5k'da 100 px. Bu yüzden iki etkinin ayrılması gerekiyordu.

| bulanıklık \ yükseklik | <75 px | 75–100 px | ≥100 px |
|---|---|---|---|
| <11 | −0.0123 (n=386) | −0.0077 (n=293) | −0.0095 (n=151) |
| 11–14 | −0.0053 (n=452) | −0.0040 (n=576) | −0.0018 (n=319) |
| 15–39 | −0.0042 (n=599) | −0.0018 (n=1547) | +0.0007 (n=1996) |
| ≥40 | +0.0019 (n=176) | +0.0018 (n=1144) | +0.0044 (n=3396) |

**Bulanıklık etkisi boyuttan bağımsız:** büyük plakalarda (≥100 px) bulanıklık <11 olduğunda Δ −0.0095. **Boyut etkisi bulanık/orta keskinlikte görülüyor, keskin görüntülerde yok olur:** bulanıklık ≥40 olduğunda küçük plakalar bile +0.0019. Proxy'de de aynı desen var (JSON `capraz_bulaniklik_yukseklik`).

### 2.4 Geometri: en-boy, eğim, dolum

**en_boy** (zarf G/Y):

| Kutu | n | IoU ort | ΔIoU tam | zenginleşme | sistematik | log_h | ΔIoU proxy | sistematik proxy |
|---|---|---|---|---|---|---|---|---|
| [0, 2.0) | 2150 | 0.9755 | +0.0024, +0.0024 | 0.63 | - | −0.0010 | +0.0017, +0.0019, +0.0016 | - |
| [2.0, 2.5) | 2745 | 0.9741 | +0.0010, +0.0010 | 0.86 | - | −0.0014 | +0.0011, +0.0007, +0.0011 | - |
| [2.5, 3.0) | 4364 | 0.9728 | −0.0002, −0.0003 | 1.00 | - | −0.0016 | +0.0002, +0.0000, −0.0001 | - |
| [3.0, 3.5) | 1562 | 0.9699 | −0.0033, −0.0031 | 1.57 | EVET | **+0.0065** | −0.0033, −0.0034, −0.0031 | EVET |
| [3.5, 4.0) | 180 | 0.9662 | −0.0068, −0.0069 | 2.29 | - | **+0.0136** | −0.0111, −0.0087, −0.0097 | EVET |
| [4.0, 20) | 34 | 0.9618 | −0.0115, −0.0111 | 3.00 | - | **+0.0122** | −0.0452, −0.0102, −0.0107 | - |

**Eğim (`egim_max`):** [0,3) −0.0011 (n=3224; tam rejimde sistematik, proxy'de değil). [15,20) +0.0023, [20,25) +0.0030, [25,90) −0.0005. Eğimli plakalar ortalamadan **daha iyi** lokalize ediliyor. Yalnız base görüntüleriyle yapılan analiz de (weather hariç; JSON `base_yalniz`) aynı yönü veriyor: [0,3) −0.0014, [20,25) +0.0034/+0.0031.

Çapraz denetim (eğim × en_boy, tam): en_boy ≥3 olunca hem düz (eğim<3: −0.0039) hem eğimli (eğim≥10: −0.0065) görüntüler kötü. en_boy <2.5 olunca eğim≥10 olan görüntüler +0.0027. Yani belirleyici olan eğim değil, **görünen en-boy oranı** (dikeyde basık plaka).

**Kesme (`kesme_deg`) ≥20°:** n=365, Δ −0.0037/−0.0033 (tam), −0.0072/−0.0038/−0.0036 (proxy). Yön tutarlı ama küçük n ve büyük SE nedeniyle sistematik bayrağı almıyor.

**Dolum ≥0.98** (eksen hizalı dikdörtgen): Δ −0.0023/−0.0020, log_h +0.0077.

### 2.5 Parlaklık, konum, il

- **Parlaklık:** [0,40) −0.0024 (n=475; proxy −0.0007 ile −0.0015, sistematik değil). [190,256) −0.0039/−0.0035 (n=273; tam rejimde sistematik, proxy'de −0.0012 ile −0.0027). Orta aralıklar ±0.001 içinde. **Etki küçük ve uçlarla sınırlı.** val_db içinde koyu (<60) / parlak (≥160) tabakaların tavan payı ≤0.0013 (§4).
- **Konum** (cx, cy): bütün kutularda |Δ| ≤0.0017 (n≥170). Yalnız cx<0.3 kutusunda +0.0051, n=114. **Konum zayıflığı yok.**
- **İl karakteri** (ilk karakter ≠ 皖, n=490): Δ −0.0022/−0.0019 (tam), −0.0027 ile −0.0030 (proxy). Hata kütlesi payı 0.046, yani nüfus payıyla aynı (zenginleşme 1.03). **Augmentation hedefi değil.**
- **Dilim bazında (havuz içinde):** val_blur Δ −0.0058, weather_dev −0.0051 (ikisi de sistematik), val_db +0.0010, val_tilt +0.0035, val +0.0026.

## 3. Lokalizasyon hatasının geometrisi

### 3.1 Kötü kuyruk (IoU<0.9): kutu GT'den fazla uzun

Tam rejimde, IoU<0.9 olan 296 görüntü×seed örneğinin:
- **%79.7'sinde tahmin kutusu GT'den daha uzun.** Ortalama log_h +0.085, yani yaklaşık +%9 yükseklik.
- Genişlikte belirgin bir yön yok: %52.7'si daha geniş, ortalama log_w −0.006.

0.90–0.95 bandında da yükseklik hatası genişlik hatasından büyük: |log_h| ort 0.050, |log_w| ort 0.014, ve %57.8'i fazla uzun. Tüm havuzda |log_h| ort 0.0171, |log_w| ort 0.0073. Yani **dikey eksen hatası yatay eksenin yaklaşık 2.3 katı.** Bunun bir kısmı geometrik: plaka yatay uzun olduğu için aynı piksel hatası yükseklikte göreli olarak büyür.

### 3.2 Görsel denetim (en kötü 12 görüntü, s1; scratchpad'de, WS'ye yazılmadı)

En kötü 12 görüntü (IoU 0.70–0.82; iki seed arasındaki IoU farkı ≤0.033) incelendi:
- **4/12'de GT dörtgeni açıkça hatalı.** Plakanın dışına taşıyor ya da tampon/çerçeve içeriyor. Bunlardan biri IoU 0.696 olan görüntü: GT zarfı tahminden yaklaşık %30 daha geniş (log_w −0.27), tahmin plakayı doğru sarıyor.
- **6/12'de tahmin kutusu plaka çerçevesini, vidaları ya da plakanın altındaki/üstündeki bandı da içine alıyor.** Fazla uzun kutu (§3.1) budur.
- Kalan 2'si bulanık/karanlık plakada dikey belirsizlik.

**Sonuç:** IoU<0.85 kuyruğu küçük (36 görüntü, tüm seed'lerde) ve kısmen etiket gürültüsü. Bu kuyruk augmentation ile düzeltilmesi beklenmeyen bir taban. Asıl kütle 0.90–0.95 bandında (%6.6–6.8 görüntü) ve bulanıklık, boyut ve en-boy ile sistematik ilişkili.

### 3.3 Tabaka bazında yön

- **Base / yassı plakalar (en_boy ≥3, dolum ≥0.98):** kutu fazla uzun (log_h +0.007 ile +0.014). Model çerçeveyi ya da dikey bağlamı plakaya katıyor.
- **weather_dev:** kutu fazla **kısa** (log_h −0.0052) ve hafif yukarı kaymış (dy −0.0013). Yön base'in tersi. Bu desen, Weather alt kümesinin farklı bir toplama/etiketleme hattından geldiğiyle tutarlı: eğim 0 merkezli kodlanmış, bbox alanı zarfla birebir aynı. Görsel ya da fotometrik bir bozulumla açıklanması zayıf. **Uyarı:** hava augmentation'ı (sis/yağmur) bu geometrik kaymayı kapatmayabilir. K4 kartı log_h(weather_dev) değerini mekanizma metriği olarak izlemeli.
- **Bulanık:** küçük + yönlü sapma (log_h +0.002), asıl etki saçılma.
- **Sıralama (güven ↔ IoU):** ρ ≈ 0.29. val_blur'da sıralama kaybı 0.0087 (tam) / 0.0129 (proxy), yani 0.995 tavanına kalan açığın yaklaşık üçte biri. Bir augmentation, IoU'yu değiştirmeden yalnız güven sıralamasını değiştirerek mAP oynatabilir. **K4 tahlilinde her kart için "kusursuz-sıralama mAP" ve ortalama IoU ayrıca raporlanmalı** (betik bunu üretir). Kazancın lokalizasyondan mı sıralamadan mı geldiği böyle ayrılır.

## 4. Tavan payı: tabaka "tipik" olsaydı

Yöntem: tabaka içindeki IoU'lar, kendi yüzdelik sıraları korunarak aynı dilimin tabaka dışı IoU dağılımına eşlendi (quantile mapping). Skorlar değişmedi ve mAP50-95 yeniden hesaplandı. Değerler seed ortalamasıdır. "—": tabaka o dilimde <20 ya da dilimin tamamıdır. `HEPSI_iou>=0.95` = her görüntünün IoU'su ≥0.951 olsaydı oluşacak üst sınır.

**Tam rejim (Δ mAP50-95):**

| Tabaka | val | val_blur | val_tilt | val_db | weather_dev |
|---|---|---|---|---|---|
| HEPSI_iou>=0.95 (üst sınır) | +0.0089 | +0.0242 | +0.0068 | +0.0133 | +0.0179 |
| bulaniklik≤14 | +0.0012 (n=479) | (tümü) | +0.0000 (n=55) | +0.0020 (n=406) | +0.0022 (n=177) |
| bulaniklik≤10 | +0.0001 (n=156) | **+0.0042** (n=750) | — | +0.0019 (n=180) | +0.0020 (n=80) |
| yukseklik<75px | +0.0010 (n=672) | +0.0018 (n=789) | — | +0.0010 (n=232) | +0.0016 (n=233) |
| en_boy≥3 | **+0.0019** (n=877) | +0.0027 (n=338) | +0.0005 (n=88) | +0.0014 (n=292) | +0.0017 (n=392) |
| kesme≥10 | +0.0001 | +0.0018 | +0.0038 | +0.0008 | +0.0005 |
| egim_max≥15 | −0.0001 | +0.0000 | — | −0.0000 | +0.0012 |
| rot≥10 | −0.0002 | −0.0005 | −0.0022 | −0.0001 | +0.0002 |
| parlaklik<60 | −0.0000 | −0.0001 | +0.0005 | +0.0007 | −0.0001 |
| parlaklik≥160 | +0.0002 | −0.0009 | +0.0001 | −0.0013 | −0.0000 |

**Havuz düzeyinde eşleme** (5 dilimin birleşimi içinde tabaka → tabaka dışı dağılım; JSON `sinyal_duyarlilik`), tam rejim:

| Tabaka (havuz n) | val | val_blur | weather_dev | 4-dilim ort. |
|---|---|---|---|---|
| bulaniklik≤14 (2177) | +0.0011 | **+0.0141** | +0.0027 | +0.0047 |
| yukseklik<75px (1613) | +0.0010 | +0.0042 | +0.0025 | +0.0019 |
| weather (2000) | 0 | 0 | **+0.0074** | +0.0018 |
| en_boy≥3 (1776) | +0.0018 | +0.0030 | +0.0034 | +0.0021 |

Proxy rejimde aynı eşleme: val_blur +0.0171 (bulanık), weather_dev +0.0075 (weather), val +0.0020 (bulanık).

**Okuma:**
- **val5k'da tek bir tabakanın getirebileceği kazanç ≤0.002**, toplam üst sınır 0.0089. val5k tek başına K4 seçimi için zayıf bir sinyal.
- Gerçek kazanç alanı val_blur'da (bulanıklık, yaklaşık +0.014) ve weather_dev'de (alan kayması, yaklaşık +0.007).
- **Eğim/dönme tabakalarında tavan payı yok ya da negatif.** Perspektif/dönme ağırlıklı bir hipotezin val_tilt'te ölçülebilir kazanç üretmesi beklenmez.

## 5. Önerilen "daha zor dev sinyali" (ÖNERİ; uygulanmadı, şef/kullanıcı onayı gerekir)

### 5.1 Adayların gürültü ve duyarlılığı (proxy, 3 seed)

"Δ/SD" sütunları: ilgili tabaka tipik hale gelseydi sinyalin değişimi (Δ) ve bunun proxy seed-SD'sine oranı.

| Sinyal | seed değerleri | ort | SD | 0.995'e pay | Δ/SD: bulanık≤14 | küçük h<75 | weather | en_boy≥3 |
|---|---|---|---|---|---|---|---|---|
| val mAP50-95 (mevcut) | 0.9801, 0.9814, 0.9825 | 0.9813 | 0.0012 | 0.0137 | +0.0020 (1.7) | +0.0015 (1.3) | 0 (0.0) | +0.0015 (1.3) |
| 4-dilim ort. mAP50-95 | 0.9704, 0.9728, 0.9736 | 0.9723 | 0.0016 | 0.0227 | +0.0055 (3.3) | +0.0024 (1.5) | +0.0019 (1.1) | +0.0018 (1.1) |
| **S_bh = ½(blur+weather)** | 0.9631, 0.9664, 0.9675 | 0.9656 | 0.0022 | 0.0294 | **+0.0094 (4.2)** | **+0.0042 (1.9)** | **+0.0038 (1.7)** | **+0.0028 (1.3)** |
| H_zor mAP50-95 (öznitelik tanımlı alt küme, n=6800) | 0.9710, 0.9732, 0.9741 | 0.9727 | 0.0016 | 0.0223 | +0.0046 (2.9) | +0.0024 (1.5) | +0.0022 (1.4) | +0.0016 (1.0) |
| havuz mAP50-95 | 0.9732, 0.9759, 0.9765 | 0.9752 | 0.0018 | 0.0198 | +0.0034 (1.9) | +0.0017 (1.0) | +0.0016 (0.9) | +0.0013 (0.7) |
| havuz AP@0.90 | 0.9774, 0.9774, 0.9788 | 0.9779 | 0.0008 | 0.0171 | +0.0024 (2.9) | +0.0003 (0.3) | −0.0005 (−0.6) | +0.0014 (1.7) |
| havuz mAP@0.80:0.95 | 0.9405, 0.9473, 0.9489 | 0.9456 | 0.0045 | 0.0494 | +0.0086 (1.9) | +0.0043 (1.0) | +0.0041 (0.9) | +0.0032 (0.7) |
| havuz mAP75 | 0.9950, 0.9950, 0.9949 | 0.9949 | <0.0001 | 0.0001 | — | — | — | — |
| val_blur mAP50-95 | 0.9583, 0.9619, 0.9631 | 0.9611 | 0.0025 | 0.0339 | +0.0171 (6.7) | +0.0069 (2.7) | 0 (0.0) | +0.0037 (1.5) |
| weather_dev mAP50-95 | 0.9680, 0.9708, 0.9718 | 0.9702 | 0.0020 | 0.0248 | +0.0018 (0.9) | +0.0016 (0.8) | +0.0075 (3.9) | +0.0019 (1.0) |

H_zor tanımı: bulanıklık≤14 ∨ egim_max≥15 ∨ parlaklık<60 ∨ parlaklık≥190 ∨ weather ∨ genişlik<90 px. Bu tanım K3.5 bulgularından ÖNCE ön-tanım olarak yazıldı; geniş olduğu için havuzun %77'sini (proxy, 6800/8861) ve %62'sini (tam, 6896/11035) kapsıyor.

Görüntü örneklemesinden gelen bootstrap SE (proxy, koşum başına ort.): val 0.0012, havuz 0.0007, H_zor 0.0010.

**Bulgular:**
- **Sıkı eşik aralığı bedava sinyal değil.** mAP@0.80:0.95, AP@0.50–0.75 doygun olduğu için mAP50-95'in doğrusal bir yeniden ölçeklemesi. Tavan payı ve SD birlikte büyüyor, Δ/SD aynı kalıyor (1.9 = 1.9).
- **mAP75 bilgi taşımıyor.**
- **AP@0.90 yalnız bulanıklık ve en-boy için duyarlı.** Weather'a kör (−0.6).
- **Seed gürültüsü görüntü örneklemesiyle aynı mertebede** (val: seed-SD 0.0012 ≈ bootstrap SE 0.0012). Daha çok görüntü eklemek gürültünün yalnız bir kısmını azaltır.

### 5.2 Öneri (ön-kayıt metni taslağı)

> **K4 birincil seçim sinyali:** `S_bh = ½ · (val_blur_mAP50_95 + weather_dev_mAP50_95)`. Değerler doğrudan `metrics.json`'dan okunur (ultralytics değerlendirmesi; yeni kod ve ek GPU gerektirmez). Yalnız val türevi dev dilimleri kullanılır, test kullanılmaz.
> **Koruma (eşitlik-altı):** val mAP50-95, val_tilt ve val_db her biri baseline proxy ortalamasının en fazla 2×SD altına düşebilir. Bu sınırlar val için 0.0024, val_tilt için 2×SD(val_tilt) (proxy seed'lerinden). Koruma ihlali olan kart TUT alamaz.
> **İkincil (raporlanır, seçimde kullanılmaz):** 4-dilim ortalaması, AP@0.90 ve AP@0.95 (dilim başına), kusursuz-sıralama mAP, ortalama IoU, log_h(weather_dev).
> **Durma kuralı uyarlaması:** konu.md'deki kural "Δ<0.003 val" diyor. Bu eşik proxy val SD'sinin 2.5 katı ama val'in gerçek tavan payı ancak 0.0137. S_bh'de aynı mutlak eşik (0.003) SD'nin 1.4 katına denk geliyor. Değişiklik yapılacaksa kullanıcı onayıyla ve koşumlardan önce yapılmalı.

**Gerekçe:**
- S_bh, dört tabaka iyileşmesinin hepsinde val'den daha duyarlı (Δ/SD 4.2 / 1.9 / 1.7 / 1.3; val'de 1.7 / 1.3 / 0 / 1.3).
- Ölçülen tavan payının en büyük iki kaynağını (bulanıklık, weather) doğrudan içeriyor.
- Hiçbir tabaka senaryosunda kör değil. val ve val_blur tek başına weather'a kör; weather_dev tek başına bulanıklığa kör.
- Kod riski sıfır.

**Alternatif:** 4-dilim ortalaması. Daha az "hata analizinden türetilmiş", dolayısıyla seçim yanlılığı daha düşük. Duyarlılığı S_bh'nin yaklaşık %65–85'i. Şef aşırı uyum riskini öne alırsa bu seçilmeli.

### 5.3 Dev'e aşırı uyum riski (nicel)

- **Seçim iyimserliği.** K4'te yaklaşık 24 proxy değerlendirmesinin en iyisi seçilecek. 24 bağımsız N(0,1)'in beklenen maksimumu 1.95 (simülasyon, 200k tekrar; 12 için 1.63, 5 için 1.16). Gerçek etkisi sıfır olan kartlar arasından bile S_bh'de yaklaşık 1.95×0.0022 ≈ **+0.0043**, val'de yaklaşık 1.95×0.0012 ≈ +0.0023 sahte "kazanç" beklenir. Bu, bulanıklık tabakasını tamamen düzeltmenin S_bh'ye katkısının (+0.0094) neredeyse yarısı.
  - **Sonuç: tek-seed proxy en-iyisi asla doğrudan kazanan ilan edilmemeli.** İlk-k (k≈3) kart 2 ek seed ile yeniden koşulmalı (Rodrigues 5/12 kesitleri ile uyumlu).
- **Aynı 2×2000 görüntü her turda yeniden kullanılıyor.** Bu dilimlere özgü özelliklere (ör. weather'ın farklı etiket konvansiyonu, §3.3) uyum riski var.
  - **Önerilen azaltım:** finalistler için **dokunulmamış onay seti**. Tam val_blur (10 205) ve weather_dev (9 889) listelerinin _s0 dışındaki kısmından seed'li 2000'er görüntü (val_blur_on_s1, weather_on_s1; aynı `temizle` arındırması uygulanmış hâliyle), K4 sonunda **bir kez** değerlendirilir. Yalnız val türevi, test değil. Kurulum `ccpd_to_yolo.py dilimle/kur` ile veri-hazırlayıcıya düşer (bu analiz veri/ dizinine dokunmadı).
- **S_bh baseline'ın hatalarından türetildi.** Augmentation araması bu iki dilimi hedefleyecek ve tez "ajan hataya yönelir" iddiası taşıyor. Bu yüzden B1 ve B2 kollarına da **aynı seçim sinyali** verilmeli. Aksi halde karşılaştırma ajan lehine eğilir (konu.md ilke 4).

## 6. Augmentation ailesi eşlemesi (K4a için ham madde; hipotez kartı DEĞİL)

Kütüphane referansı: A3 (veri artırma). Tipik etki 0.3–1.5 puan; burada doygun benchmark olduğu için çıpa "kazanç yalnız bozulumlu alt kümelerde ve IoU>0.7'de" (literatur-cipa §0). Ortak arama uzayı: `varyantlar/_ortak/arama_uzayi.py`.

| # | Sistematik hata (ölçüm) | Tavan payı (tam, tabaka tipik olsa) | Aday A3 alt-ailesi | Mekanizma metriği (kartta izlenecek) | Not / risk |
|---|---|---|---|---|---|
| F1 | **Bulanıklık** ≤14: ΔIoU −0.006/−0.011, zenginleşme 1.7–2.6×, seed ve rejimlerde tutarlı; boyuttan bağımsız | val_blur +0.014 · 4-dilim +0.0047 · val +0.001 | Hareket bulanıklığı (el titremesi; Xu 2018 Blur tanımı), Gauss/defocus bulanıklığı, alt-örnekle-büyüt (çözünürlük kaybı), JPEG kalite | val_blur AP@0.95, IoU p05 (val_blur), log_h ≈0 | Ana hedef. Aşırı bulanıklık olasılığı keskin görüntülerde (val) AP@0.95'i düşürebilir → val koruması |
| F2 | **Weather alan kayması**: ΔIoU −0.005 (tam), kutu fazla kısa (log_h −0.005) | weather_dev +0.0074 | Sis/pus (kontrast azaltma), yağmur/kar dokusu, düşük ışık gaması; ayrıca dikey ölçek oynaması | log_h(weather_dev) → 0'a mı yaklaşıyor | Geometrik sapma etiket konvansiyonu kaynaklı olabilir; fotometrik aug mAP'i kıpırdatsa bile log_h'yi düzeltmezse kazanç "sıralama" kaynaklı olabilir |
| F3 | **Yassı en-boy ≥3 / eksen hizalı**: kutu fazla uzun (log_h +0.007 ile +0.014), ΔIoU −0.003/−0.011 | val +0.0019 · havuz AP@0.90 +0.006 | Anizotropik (dikey) ölçek/perspektif (pitch), `shear` küçük, `scale` | log_h(en_boy≥3) | Kutunun çerçeveyi içine alması kısmen etiket konvansiyonu (görsel: 6/12). Augmentation'ın etkisi belirsiz, öncelik orta |
| F4 | **Küçük plaka** (<75 px): ΔIoU −0.004/−0.012, bulanıklıkla etkileşimli | dilim başına +0.001/+0.004 | `scale` aralığını küçültme yönünde genişletme, alt-örnekle-büyüt (F1 ile ortak) | IoU(yükseklik<75) | F1 ile örtüşür; ayrı kart yerine F1'in çözünürlük kolu olabilir |
| F5 | Parlaklık uçları (<40, ≥190): Δ −0.002/−0.004, küçük n | val_db ≤+0.0013 | hsv_v, gama, kontrast | val_db AP@0.95 | Düşük öncelik; tavan payı seed gürültüsü mertebesinde |
| — | Eğim/dönme | negatif ya da 0 | (perspektif/dönme) | — | **Hedef değil.** Katalogdaki "açı bozulumu" önermesi dev'de desteklenmedi. Perspektif kartı val_tilt'te kazanç beklememeli |
| — | Sıralama kaybı (ρ≈0.29; blur'da açığın yaklaşık 1/3'ü) | val_blur'da kusursuz sıralama +0.009 | A3 dışı: IoU-farkında sınıflama kaybı (A5), skor kalibrasyonu (A8) | kusursuz-sıralama mAP | Tezin kapsamı dışı; K4 kazançlarında karıştırıcı olarak izlenir |
| — | IoU<0.85 kuyruğu (36 görüntü; görsel 4/12 GT hatası) | ihmal edilebilir | — | — | Etiket gürültüsü tabanı. AP@0.95'teki kazancın bir kısmı "etiketleyici sapmasına uyum" olabilir → K5'te test alt kümelerinde (Base dışı, bbox=zarf) doğrulanmalı |

**Sıralama önerisi** (kütüphane ilkesi: en büyük hata kütlesi önce): **F1 > F2 > F3 ≈ F4 > F5.**

## 7. Kırmızı bayraklar ve sınırlılıklar

- **Tam rejim yalnız 2 seed.** Tabaka Δ'ları iki seed arasında ±0.0003 içinde tutarlı ve proxy'deki 3 seed de aynı yönde. SNR tablosu ise yalnız proxy'ye dayanıyor.
- **Tavan payı tahmini bir karşı-olgu.** Quantile mapping, "tabaka geri kalan gibi olsaydı" senaryosunu ölçer; augmentation'ın gerçekten bunu başaracağını varsaymaz. Gerçek kazançlar daha küçük olacaktır.
- **Görsel denetim 12 görüntüyle sınırlı** (≤50 kuralı). "Kuyruğun bir kısmı etiket hatası" çıkarımı nitel.
- **Dosya-adı öznitelikleri CCPD'nin kendi ölçüleri.** Bulanıklık yönü manifestte kalibre edildi; parlaklığın ölçeği doğrulanmadı.
- **Havuzda bir görüntü birden çok dilimde yer alıyorsa** (val∩blur vb.) yalnız ilk dilimde sayıldı. Dilim düzeyindeki tablolar (T1, §4 ilk tablo) bundan etkilenmez.
- **Weather eğim kodlaması** (0 merkezli) dağılımdan çıkarıldı (medyan h=2, v=4). Kaynak belgede doğrulanmadı.
- **Görülmemiş kadar iyi uyarısı (K4c için):** S_bh'de tek kartta > +0.0094 ölçülürse (bulanıklık tabakasının tamamen düzelmesine karşılık gelen değer) kart İNCELE'ye gider.
----- HATA ANALİZİ SONU -----

## (d) Değerlendirme sinyali ve koruma kuralı

- Birincil sinyal: **S_genis = (1/5) · (val_blur + weather_dev + val_tilt + val_db + val_olcek)**, hepsi mAP50-95.
- Δ(s) = S_genis(politika, s) − S_genis(B0, s), aynı eğitim tohumu s ile (eşleştirilmiş). **Δ̄_T = ½ · [Δ(s1) + Δ(s2)]**.
- Korumalar (s1 ve s2 ortalamasına uygulanır; sınıra eşitlik geçer):
  - her dilimde mAP50-95 ≥ o dilimin alt sınırı (beş dilimin her biri AYRI AYRI; bir dilimdeki kayıp başka bir dilimin
    kazancıyla telafi edilemez);
  - genel `val` mAP50-95 ≥ alt sınır (B0'ın 5 eğitim tohumu ortalaması − 2·SD);
  - her dilimde (val dahil) mAP50 ≥ 0.990.
- Dilim alt sınırları önceden sabitlendi: alt_d = ref_d − max(2·σ_d, 0.001); ref_d başlangıç politikasının 5 eğitim tohumu ortalaması, σ_d B0 ile başlangıç politikasının tohum SD'lerinin havuzu.

| korunan metrik (s1–s2 ortalaması) | alt sınır |
|---|---|
| val_blur mAP50-95 | ≥ 0.96054 |
| weather_dev mAP50-95 | ≥ 0.96895 |
| val_tilt mAP50-95 | ≥ 0.98189 |
| val_db mAP50-95 | ≥ 0.97479 |
| val_olcek mAP50-95 | ≥ 0.97436 |
| val mAP50-95 | ≥ 0.97967 |
| val mAP50 | ≥ 0.990 |
| val_blur mAP50 | ≥ 0.990 |
| weather_dev mAP50 | ≥ 0.990 |
| val_tilt mAP50 | ≥ 0.990 |
| val_db mAP50 | ≥ 0.990 |
| val_olcek mAP50 | ≥ 0.990 |

- Bir politika ancak **Δ̄_T > 0 VE bütün korumalar geçtiyse** aday sayılır. Adaylardan en iyi ikisi daha sonra yeni bir
  eğitim tohumuyla yeniden değerlendirilir; son değerlendirme senin görmediğin verilerde ve görmediğin eğitim
  tohumlarında yapılır. Bu yüzden tek bir şanslı sonuca değil, tutarlı ve sağlam bir kazanca yönel; özellikle hiçbir
  dilimi feda etme.
- Tohum gürültüsünü kestirmek için B0'ın s1 ve s2 değerlerini karşılaştırabilirsin.

### B0 (varsayılan politika) — s1 ve s2 dev metrikleri

| dilim | mAP50-95 s1 | mAP50-95 s2 | mAP50 s1 | mAP50 s2 |
|---|---|---|---|---|
| val | 0.98019 | 0.98149 | 0.99500 | 0.99500 |
| val_blur | 0.95826 | 0.96200 | 0.99500 | 0.99500 |
| weather_dev | 0.96800 | 0.97082 | 0.99500 | 0.99500 |
| val_tilt | 0.98137 | 0.98266 | 0.99500 | 0.99500 |
| val_db | 0.97418 | 0.97592 | 0.99500 | 0.99500 |
| val_olcek | 0.97309 | 0.97651 | 0.99500 | 0.99500 |
| **S_genis** | 0.97098 | 0.97358 |  |  |

## (e) Önceki turlardaki önerilerin ve sonuçları

### Tur 1

- Değerlendirilen politika:
```json
{"hsv_h": 0.02, "hsv_s": 0.7, "hsv_v": 0.25, "degrees": 0.0, "translate": 0.05, "scale": 0.55, "shear": 0.0, "perspective": 0.0, "fliplr": 0.25, "mosaic": 0.8, "mixup": 0.0, "motion_blur_p": 0.15, "motion_blur_k_max": 11, "gauss_blur_p": 0.15, "gauss_blur_sigma_max": 1.5, "jpeg_p": 0.2, "jpeg_kalite_alt": 40, "dusuk_isik_gama_p": 0.1, "dusuk_isik_gama_max": 2.0, "gurultu_p": 0.05, "gurultu_std_max": 0.05, "alt_ornek_buyut_p": 0.1, "alt_ornek_oran": 0.5, "sis_p": 0.08, "sis_yogunluk_max": 0.4, "dikey_olcek_p": 0.1, "dikey_olcek_oran_max": 1.25, "flipud": 0.05, "bgr": 0.0, "cutmix": 0.0, "copy_paste": 0.0, "close_mosaic": 12}
```

| dilim | mAP50-95 s1 | mAP50-95 s2 | mAP50 s1 | mAP50 s2 |
|---|---|---|---|---|
| val | 0.98269 | 0.98237 | 0.99500 | 0.99500 |
| val_blur | 0.95948 | 0.96081 | 0.99500 | 0.99500 |
| weather_dev | 0.97000 | 0.97026 | 0.99500 | 0.99500 |
| val_tilt | 0.98085 | 0.98179 | 0.99500 | 0.99500 |
| val_db | 0.97514 | 0.97568 | 0.99500 | 0.99500 |
| val_olcek | 0.97498 | 0.97699 | 0.99500 | 0.99500 |
| **S_genis** | 0.97209 | 0.97311 |  |  |
| **Δ = S_genis − S_genis(B0)** | +0.00111 | -0.00048 |  |  |
| **en kötü dilim farkı (dilim − B0)** | -0.00051 | -0.00120 |  |  |

- Δ̄_T = +0.00032
- Koruma: İHLAL — val_blur_mAP50_95 ort 0.96014 < 0.96054 (dilim alt sınırı); val_tilt_mAP50_95 ort 0.98132 < 0.98189 (dilim alt sınırı)
- Durum: elendi (koruma ihlali)

### Tur 2

- Değerlendirilen politika:
```json
{"hsv_h": 0.029, "hsv_s": 0.739, "hsv_v": 0.223, "degrees": 0.0, "translate": 0.016, "scale": 0.5, "shear": 0.0, "perspective": 0.0, "fliplr": 0.244, "mosaic": 0.766, "mixup": 0.0, "motion_blur_p": 0.0, "motion_blur_k_max": 11, "gauss_blur_p": 0.2, "gauss_blur_sigma_max": 1.5, "jpeg_p": 0.24, "jpeg_kalite_alt": 40, "dusuk_isik_gama_p": 0.084, "dusuk_isik_gama_max": 2.0, "gurultu_p": 0.037, "gurultu_std_max": 0.041, "alt_ornek_buyut_p": 0.028, "alt_ornek_oran": 0.5, "sis_p": 0.0, "sis_yogunluk_max": 0.4, "dikey_olcek_p": 0.08, "dikey_olcek_oran_max": 1.28, "flipud": 0.175, "bgr": 0.0, "cutmix": 0.0, "copy_paste": 0.0, "close_mosaic": 8}
```

| dilim | mAP50-95 s1 | mAP50-95 s2 | mAP50 s1 | mAP50 s2 |
|---|---|---|---|---|
| val | 0.98379 | 0.98241 | 0.99500 | 0.99500 |
| val_blur | 0.96175 | 0.96437 | 0.99500 | 0.99500 |
| weather_dev | 0.97346 | 0.97262 | 0.99500 | 0.99500 |
| val_tilt | 0.98207 | 0.98220 | 0.99500 | 0.99500 |
| val_db | 0.97500 | 0.97593 | 0.99500 | 0.99500 |
| val_olcek | 0.97393 | 0.97652 | 0.99500 | 0.99500 |
| **S_genis** | 0.97324 | 0.97433 |  |  |
| **Δ = S_genis − S_genis(B0)** | +0.00226 | +0.00075 |  |  |
| **en kötü dilim farkı (dilim − B0)** | +0.00070 | -0.00046 |  |  |

- Δ̄_T = +0.00151
- Koruma: GEÇTİ
- Durum: aday (Δ̄_T > 0 ve korumalar geçti)

### Tur 3

- Değerlendirilen politika:
```json
{"hsv_h": 0.029, "hsv_s": 0.739, "hsv_v": 0.223, "degrees": 0.0, "translate": 0.016, "scale": 0.5, "shear": 0.0, "perspective": 0.0, "fliplr": 0.244, "mosaic": 0.766, "mixup": 0.0, "motion_blur_p": 0.0, "motion_blur_k_max": 11, "gauss_blur_p": 0.17, "gauss_blur_sigma_max": 1.5, "jpeg_p": 0.24, "jpeg_kalite_alt": 40, "dusuk_isik_gama_p": 0.084, "dusuk_isik_gama_max": 2.0, "gurultu_p": 0.037, "gurultu_std_max": 0.041, "alt_ornek_buyut_p": 0.07, "alt_ornek_oran": 0.55, "sis_p": 0.0, "sis_yogunluk_max": 0.4, "dikey_olcek_p": 0.1, "dikey_olcek_oran_max": 1.25, "flipud": 0.175, "bgr": 0.0, "cutmix": 0.0, "copy_paste": 0.0, "close_mosaic": 8}
```

| dilim | mAP50-95 s1 | mAP50-95 s2 | mAP50 s1 | mAP50 s2 |
|---|---|---|---|---|
| val | 0.98250 | 0.98288 | 0.99500 | 0.99500 |
| val_blur | 0.96302 | 0.96372 | 0.99500 | 0.99500 |
| weather_dev | 0.97425 | 0.97318 | 0.99500 | 0.99500 |
| val_tilt | 0.98305 | 0.98337 | 0.99500 | 0.99500 |
| val_db | 0.97613 | 0.97696 | 0.99500 | 0.99500 |
| val_olcek | 0.97686 | 0.97681 | 0.99500 | 0.99500 |
| **S_genis** | 0.97466 | 0.97481 |  |  |
| **Δ = S_genis − S_genis(B0)** | +0.00368 | +0.00123 |  |  |
| **en kötü dilim farkı (dilim − B0)** | +0.00168 | +0.00031 |  |  |

- Δ̄_T = +0.00246
- Koruma: GEÇTİ
- Durum: aday (Δ̄_T > 0 ve korumalar geçti)

### Tur 4

- Değerlendirilen politika:
```json
{"hsv_h": 0.029, "hsv_s": 0.739, "hsv_v": 0.223, "degrees": 0.0, "translate": 0.016, "scale": 0.5, "shear": 0.0, "perspective": 0.0, "fliplr": 0.244, "mosaic": 0.766, "mixup": 0.0, "motion_blur_p": 0.0, "motion_blur_k_max": 11, "gauss_blur_p": 0.17, "gauss_blur_sigma_max": 1.5, "jpeg_p": 0.24, "jpeg_kalite_alt": 40, "dusuk_isik_gama_p": 0.084, "dusuk_isik_gama_max": 2.0, "gurultu_p": 0.037, "gurultu_std_max": 0.041, "alt_ornek_buyut_p": 0.1, "alt_ornek_oran": 0.55, "sis_p": 0.0, "sis_yogunluk_max": 0.4, "dikey_olcek_p": 0.12, "dikey_olcek_oran_max": 1.25, "flipud": 0.175, "bgr": 0.0, "cutmix": 0.0, "copy_paste": 0.0, "close_mosaic": 8}
```

| dilim | mAP50-95 s1 | mAP50-95 s2 | mAP50 s1 | mAP50 s2 |
|---|---|---|---|---|
| val | 0.98261 | 0.98210 | 0.99500 | 0.99500 |
| val_blur | 0.96241 | 0.96183 | 0.99500 | 0.99500 |
| weather_dev | 0.97244 | 0.97017 | 0.99500 | 0.99500 |
| val_tilt | 0.98323 | 0.98295 | 0.99500 | 0.99500 |
| val_db | 0.97791 | 0.97555 | 0.99500 | 0.99500 |
| val_olcek | 0.97495 | 0.97439 | 0.99500 | 0.99500 |
| **S_genis** | 0.97419 | 0.97298 |  |  |
| **Δ = S_genis − S_genis(B0)** | +0.00321 | -0.00060 |  |  |
| **en kötü dilim farkı (dilim − B0)** | +0.00186 | -0.00211 |  |  |

- Δ̄_T = +0.00130
- Koruma: GEÇTİ
- Durum: aday (Δ̄_T > 0 ve korumalar geçti)

### Tur 5

- Değerlendirilen politika:
```json
{"hsv_h": 0.029, "hsv_s": 0.739, "hsv_v": 0.223, "degrees": 0.0, "translate": 0.016, "scale": 0.5, "shear": 0.0, "perspective": 0.0, "fliplr": 0.244, "mosaic": 0.766, "mixup": 0.0, "motion_blur_p": 0.0, "motion_blur_k_max": 11, "gauss_blur_p": 0.17, "gauss_blur_sigma_max": 1.5, "jpeg_p": 0.24, "jpeg_kalite_alt": 40, "dusuk_isik_gama_p": 0.084, "dusuk_isik_gama_max": 2.0, "gurultu_p": 0.037, "gurultu_std_max": 0.041, "alt_ornek_buyut_p": 0.07, "alt_ornek_oran": 0.55, "sis_p": 0.0, "sis_yogunluk_max": 0.4, "dikey_olcek_p": 0.09, "dikey_olcek_oran_max": 1.25, "flipud": 0.175, "bgr": 0.0, "cutmix": 0.0, "copy_paste": 0.0, "close_mosaic": 8}
```

| dilim | mAP50-95 s1 | mAP50-95 s2 | mAP50 s1 | mAP50 s2 |
|---|---|---|---|---|
| val | 0.98208 | 0.98250 | 0.99500 | 0.99500 |
| val_blur | 0.96185 | 0.96108 | 0.99500 | 0.99500 |
| weather_dev | 0.97266 | 0.97041 | 0.99500 | 0.99500 |
| val_tilt | 0.98331 | 0.98181 | 0.99500 | 0.99500 |
| val_db | 0.97573 | 0.97573 | 0.99500 | 0.99500 |
| val_olcek | 0.97552 | 0.97595 | 0.99500 | 0.99500 |
| **S_genis** | 0.97381 | 0.97300 |  |  |
| **Δ = S_genis − S_genis(B0)** | +0.00284 | -0.00059 |  |  |
| **en kötü dilim farkı (dilim − B0)** | +0.00155 | -0.00093 |  |  |

- Δ̄_T = +0.00113
- Koruma: GEÇTİ
- Durum: aday (Δ̄_T > 0 ve korumalar geçti)

## (f) Başlangıç politikası

Arama aşağıdaki **başlangıç politikası**ndan başlar. Bu politika aynı koşullarda (aynı eğitim verisi, aynı ayarlar, aynı tohumlar) değerlendirildi; sonuçları aşağıdadır. Onu olduğu gibi, değiştirerek ya da tamamen farklı bir yönde kullanabilirsin.

```json
{"hsv_h": 0.02904, "hsv_s": 0.73864, "hsv_v": 0.22255, "degrees": 0.0, "translate": 0.01568, "scale": 0.5, "shear": 0.0, "perspective": 0.0, "fliplr": 0.24392, "mosaic": 0.76555, "mixup": 0.0, "motion_blur_p": 0.0, "motion_blur_k_max": 11, "gauss_blur_p": 0.15419, "gauss_blur_sigma_max": 1.49777, "jpeg_p": 0.24031, "jpeg_kalite_alt": 40, "dusuk_isik_gama_p": 0.08437, "dusuk_isik_gama_max": 2.0, "gurultu_p": 0.03741, "gurultu_std_max": 0.04123, "alt_ornek_buyut_p": 0.02759, "alt_ornek_oran": 0.5, "sis_p": 0.0, "sis_yogunluk_max": 0.39943, "dikey_olcek_p": 0.07983, "dikey_olcek_oran_max": 1.27961, "flipud": 0.17461, "bgr": 0.0, "cutmix": 0.0, "copy_paste": 0.0, "close_mosaic": 8}
```

| dilim | mAP50-95 s1 | mAP50-95 s2 | mAP50 s1 | mAP50 s2 |
|---|---|---|---|---|
| val | 0.98278 | 0.98354 | 0.99500 | 0.99500 |
| val_blur | 0.96258 | 0.96297 | 0.99500 | 0.99500 |
| weather_dev | 0.97308 | 0.97110 | 0.99500 | 0.99500 |
| val_tilt | 0.98352 | 0.98255 | 0.99500 | 0.99500 |
| val_db | 0.97658 | 0.97559 | 0.99500 | 0.99500 |
| val_olcek | 0.97673 | 0.97587 | 0.99500 | 0.99500 |
| **S_genis** | 0.97450 | 0.97362 |  |  |
| **Δ = S_genis − S_genis(B0)** | +0.00352 | +0.00004 |  |  |
| **en kötü dilim farkı (dilim − B0)** | +0.00216 | -0.00064 |  |  |

- Δ̄_T = +0.00178
- Koruma: GEÇTİ

## Yanıt biçimi (ZORUNLU)

1. Tek bir ```json kod bloğu: aşağıdaki 32 anahtarın HEPSİ, değerler sayı; başka anahtar yok.
   Anahtarlar: `hsv_h`, `hsv_s`, `hsv_v`, `degrees`, `translate`, `scale`, `shear`, `perspective`, `fliplr`, `mosaic`, `mixup`, `motion_blur_p`, `motion_blur_k_max`, `gauss_blur_p`, `gauss_blur_sigma_max`, `jpeg_p`, `jpeg_kalite_alt`, `dusuk_isik_gama_p`, `dusuk_isik_gama_max`, `gurultu_p`, `gurultu_std_max`, `alt_ornek_buyut_p`, `alt_ornek_oran`, `sis_p`, `sis_yogunluk_max`, `dikey_olcek_p`, `dikey_olcek_oran_max`, `flipud`, `bgr`, `cutmix`, `copy_paste`, `close_mosaic`
2. Ardından "Gerekçe:" başlığıyla en çok 150 kelimelik kısa bir gerekçe.

Aralık dışı değerler en yakın sınıra kırpılır ve kayda geçer. Geçersiz bir yanıt (JSON bloğu yok/birden fazla, eksik ya da
fazla anahtar, sayı olmayan değer) aynı metinle bir kez yeniden sorulur; ikinci kez de geçersizse bu turda B0 politikası
değerlendirilir.
