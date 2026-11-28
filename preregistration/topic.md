# Konu Kartı — 2.5 · Hareketli Kamera Görüntülerinde Plaka Tanıma: Ajan Yönlendirmeli Dinamik Veri Çoğaltma (AutoAugment) Optimizasyonu

*Kaynak: konu-katalogu.json (yz5), oluşturulma: 2026-10-07*

| Alan | Değer |
|---|---|
| Kategori | 02 — Bilgisayarla Görü |
| Konu kodu / id | 2.5 / cv-5 |
| İngilizce başlık | Agent-Guided Dynamic Augmentation Search for License Plate Recognition on Moving-Camera Footage |
| Zorluk | 1 · orkestra uyumu: Çok yüksek |
| Süre tahmini | 2–3 hafta |
| Yayın hedefi | Workshop / SCI-E dergi (uygulama odaklı) |

## Veri seti
- **Ad:** UFPR-ALPR (veya CCPD)
- **Detay:** UFPR-ALPR: 4.500 görüntü, 150 araç, hareketli kamera/drone · CCPD: ~300k görüntü · resmi sayfalardan iner
- **URL:** https://web.inf.ufpr.br/vri/databases/ufpr-alpr/

## Rakip (otoriter yöntem / baseline)
- **Ad:** YOLOv8 / YOLO11 standart nesne tespiti
- **Kod / protokol:** ultralytics paketi, varsayılan augmentation ile tek komut eğitim
- **Literatürdeki sonuç (replikasyon çıpası):** Varsayılan mAP kendi koşunuzda sabitlenir; hareket bulanıklığı ve açı bozulumunda belirgin düşüş

## Hedef ve metrik
- **Hedef:** Hareketli/bulanık alt kümede varsayılan augmentation üzeri mAP
- **Ana metrik:** mAP@0.5 / mAP@0.5:0.95 (+ bulanıklık alt kümesi ayrı raporlanır)

## Katalogdaki iyileştirme stratejisi (manipülasyon adayları — ön-kayıt için ham liste)
1. Ajan UFPR-ALPR’yi indirir, varsayılan YOLO eğitimini koşar ve referans mAP’i kaydeder
2. Aydınlatma, motion blur ve açı bozulumu parametrelerini iteratif arayan ajan döngüsü
3. AutoAugment-politika araması (ajan mantığıyla optimal veri seti üretimi)
4. Optimal augmentation ile modeli yeniden eğitme
5. Hata analizi: hangi bozulum tipinde kazanç/kayıp (edge case görselleştirmesi)

## Donanım / sistem
- **GPU:** Tek 12–24GB rahat · bir eğitim birkaç saat · Colab uygun
- **Sistem:** Ubuntu 22.04 LTS · CUDA 12.1 · PyTorch 2.3+ · ultralytics

## Kullanıcı notları / kısıtlar (elle doldur)
- Hesaplama hedefi (yerel / ssh / colab): **A — bu makine GPU** (RTX 4050 Laptop, 6 GB VRAM; Windows 11; kullanıcı seçimi 2026-10-07). Katalog 12–24 GB öneriyor → model YOLOv8n/s, küçük batch; arama turlarında kısaltılmış proxy eğitim.
- Veri seti kararı (2026-10-07): **CCPD2019** (açık indirilir; resmî train/val/test split; Blur/Tilt/Rotate/Weather/Challenge/DB/FN alt kümeleri bozulum-tipi analizine birebir uyar). UFPR-ALPR imzalı lisans formu ister → kapsam dışı (ileride genelleme testi olabilir). Kullanıcı "en doğru ve uğraştırmayanı seç" dedi; şef CCPD'yi seçti.
- **Başlık uyarısı:** CCPD el tipi cihazla (park görevlisi POS cihazı) çekilmiştir; "hareketli kamera" yerine K6'da "el tipi / bozulumlu kamera görüntüleri" çerçevesi dürüstçe kullanılacak.
- Görev tanımı: plaka **tespiti** (tek sınıf, YOLO bbox) — katalog metriği mAP. Karakter tanıma (OCR) kapsam dışı (isteğe bağlı ek, bütçe kalırsa).
- Zaman bütçesi (saat) ve tur sayısı üst sınırı: K1'de yazılacak (aşağıda "Bütçe").
- Kapsam dışı bırakılanlar: UFPR-ALPR, OCR/karakter tanıma, çoklu-GPU, YOLO dışı dedektörler.

## Bütçe (K1 — kullanıcı onayı 2026-10-07, "Standart"; koşumlardan ÖNCE yazıldı)
- **Tur üst sınırı:** 8 (K4 manipülasyon turu; İNCELE turları dahil)
- **Toplam hesaplama:** ≤ 80 GPU-saat (RTX 4050 Laptop 6 GB), takvim ~2–3 hafta
- **Arama rejimi (proxy):** CCPD2019 train'den sabit seed'li alt küme, kısaltılmış epoch, 1 seed; seçim YALNIZ validation (ve val'den türetilen bozulum alt kümeleri) üzerinde
- **Final rejimi:** baseline + finalist(ler) tam eğitim, **3 seed** (ortalama ± std + eşleştirilmiş test)
- **Durma kuralı:** ardışık 2 turda en iyi varyantın kazancı Δ < 0.3 mAP@0.5:0.95 puanı (proxy val) → K5; ya da bütçe biter → K5
- **Test kilidi:** CCPD resmî test + alt küme test listeleri yalnız K5'te bir kez açılır
- **Ana metrik / yön:** mAP@0.5:0.95 (max), ikincil mAP@0.5; bozulum alt kümeleri (Blur, Tilt, Rotate, Challenge, DB, FN, Weather) ayrı raporlanır

## Deney tasarımı kararı — adil karşılaştırma (şef, 2026-10-07, koşumlardan ÖNCE)
Makalenin yöntemi "ajan yönlendirmeli augmentation araması"dır; bu yüzden ilke 4 (rakibe aynı arama bütçesi) burada çekirdektir:
1. **B0 — Varsayılan:** ultralytics 8.4.174 varsayılan augmentation (otoriter baseline; replikasyon kapısı bunun üzerinde).
2. **B1 — Rastgele arama (eşit bütçe):** ajanın kullandığı aynı arama uzayından, aynı sayıda proxy değerlendirmesiyle seed'li uniform örnekleme (RandAugment/random-search kontrol kolu).
3. **B2 — ultralytics `model.tune()` (genetik, eşit bütçe):** aynı proxy rejimi ve aynı değerlendirme sayısı; arama uzayı ultralytics'in kendi uzayı (motion blur/perspektif yok — bu fark makalede beyan edilir).
4. **Önerilen — ajan yönlendirmeli arama:** K4 döngüsündeki hipotez kartları (hata analizinden türetilen, tek değişkenli, ön-kayıtlı) = ajan politikası; her kart bir proxy değerlendirmesi sayılır. Ajanın yaptığı her öneri (öldürülenler dahil) sayaca girer.
- Karşılaştırma ölçütü: aynı proxy-değerlendirme bütçesinde en iyi bulunan politikanın tam rejimde 3 seed val performansı; test K5'te bir kez.
- Arama uzayı (ortak): hsv_v (aydınlatma), degrees, shear, perspective, scale, translate, motion-blur olasılığı/çekirdek boyu, Gauss/defocus blur, JPEG kalitesi, düşük ışık gama, mosaic/mixup — `varyantlar/` ek-aug eklentisi ile.
- **Düzeltme (şef, 2026-10-07, koşumdan önce):** Madde 3'teki "arama uzayı ultralytics'in kendi uzayı (motion blur/perspektif yok)" ifadesi kurulu 8.4.174 için kısmen yanlış: `Tuner.space` `perspective (0, 0.001)` ve `shear (0, 10)` içerir (tuner.py:106, şef doğruladı). B2 ile ortak uzay arasındaki tek fark 5 ek bozulumun (motion blur, gauss/defocus, JPEG, düşük ışık gama, gürültü) B2'de olmamasıdır. Ortak uzay = `varyantlar/_ortak/arama_uzayi.py` (sürüm `arama_uzayi/1`, 21 boyut; testler 30/30).

## Rejim kararı (şef, 2026-10-07, K3 koşumlarından ÖNCE; otonom mod)
- Ölçüm (rakip/KURULUM.md): RTX 4050 YOLOv8n imgsz 640 batch 16 ≈130 img/s (sentetik), val ≈170 img/s. Varsayılan 100k×100 epoch ≈24 sa/koşum → 6 tam koşum 145 sa, bütçeyi (80) aşar.
- **Seçim A: tam rejim = resmî train'in tamamı (100k) × 30 epoch** (close_mosaic=10 → 20 mosaic + 10 mosaic-kapalı), batch 16, eğitim-içi val 5k seed'li alt örnek. Gerekçe: rakibe en çok tekil veriyi verir (daha güçlü baseline), proxy (10k×30) ile aynı epoch çizelgesi → arama sonucunun finale aktarımı temiz. Makalede "bütçe-kısıtlı epoch" protokol farkı olarak beyan edilir.
- **Yakınsama denetimi (ön-kayıt):** tam baseline'da son 5 epoch'ta val mAP50-95 artışı < 0.002 olmalı; değilse baseline "eksik eğitilmiş" sayılır ve K5'te bu sınırlılık açıkça yazılır (gerekirse kalan bütçeyle epoch uzatma kolu).
- Proxy rejim: 10k seed'li rastgele train alt kümesi × 30 epoch, eğitim-içi val 2k (tüm kollarda aynı alt küme ve seed'ler).
- Beklenti kapısı metriği val_mAP50_95 (mAP50 CCPD-Base'de 0.995'te doyar → seed farkı kuralı yanlış ihlal verir); mAP50 çıpası ikincil aralık. Varyant adları baseline_duman / baseline_proxy / baseline ayrı.
- Bütçe planı: K3 ≈24.6 sa · K4 arama 24 proxy ≈21 sa · K5 finalist 3 seed ≈22 sa · test ≈1.6 sa → ≈69 sa (rezerv ≈11).

## Başlangıç noktası eşitliği (şef, 2026-10-07, K4 koşumlarından ÖNCE)
Faz 3 literatüründe `rodrigues_2026_llmhpoworth` (hakemsiz ön baskı): bütçe eşleştirildiğinde LLM-HPO avantajı kayboluyor; görünen üstünlük varsayılan başlangıç noktasından geliyor. Bu tehdidi tasarımda kapatmak için:
- **Tüm kollar B0 varsayılan politikasından başlar ve B0 değerlendirmesi her kolun 1. değerlendirmesi sayılır** (ortak, paylaşılan proxy koşumları baseline_proxy 3 seed).
- B1 rastgele arama: değerlendirme 1 = varsayılan, 2..N = uniform örnek. B2 GA: ultralytics tune varsayılandan mutasyonla başlar (doğal). Ajan: kart ebeveyni = varsayılan.
- Raporlama: her kol için "en iyi bulunan vs değerlendirme sayısı" eğrisi (anytime performans), aynı N'de karşılaştırma; ayrıca 5 ve 12 değerlendirme kesitleri (Rodrigues'in kırılma noktaları).
- Ajan kazanç göstermezse bu bir "B — anlaşıldı" çıkışıdır; meşru ve yayınlanabilir (konu.md ilke 8).

## K2 kararları (şef, 2026-10-07 15:30, K3 koşumlarından ÖNCE)
- **Etiket tanımı = 4 köşe zarfı (kose_zarfi)** tüm bölümlerde. Gerekçe: ccpd_base'de dosya-adı bbox alanı köşe zarfıyla örtüşmüyor (IoU medyan 0.838, %14.5'i <0.75), test alt kümelerinde ikisi birebir aynı → train/val/test tek tanım; test etiketleri değişmez. Bedel: literatür mAP50-95 çıpası doğrudan karşılaştırılamaz (mAP50 etkilenmez) → makalede protokol farkı. Geri dönüş: `kur --etiket bbox`.
- **Sızıntı (ön-kayıt):** ana sonuç resmî test üzerinde. K5'te ek **duyarlılık analizi**: train ile bayt-özdeş 1 271 test girişi (%0.90; liste `data/splits/ccpd_sizinti_train_test_bayt_ozdes.json`) çıkarılmış testte aynı karşılaştırma. Train'e dokunulmaz (baseline tanımı sabit).
- **Test tekrarı:** resmî test 141 982 girişte 100 579 benzersiz görüntü; "test toplamı" metriği tekrarlı sayar → K5'te alt küme bazında raporlanır, toplam satırı bu notla.
- **K5 öncesi zorunlu düzeltme:** `rakip_kos.py` test kilidi yalnız `/ccpd_<alt>/` desenini arıyor; test bölüm adları (`test_blur/images/ccpd_blur__…`) ve `stem.startswith("test")` de kilitlenmeli.

## Optimizer sabitleme ve val-test arındırma (şef, 2026-10-07 15:35, K3'ten ÖNCE)
- **Bulgu (eş oturum, şef trainer.py:1180'de doğruladı):** `optimizer=auto` → iterations=ceil(N/max(batch,64))·epochs > 10000 ise MuSGD(lr0 0.01), değilse AdamW(lr_fit). Proxy 10k×30 ≈ 4 710 → AdamW; tam 100k×30 ≈ 46 890 → MuSGD. Proxy'de bulunan politika tama farklı optimizer'la aktarılırdı.
- **Karar:** TÜM rejimlerde (duman, proxy, tam; tüm kollar) açıkça `optimizer=MuSGD, lr0=0.01, warmup_bias_lr=0.0` — tam rejimde varsayılan auto'nun seçtiğiyle eşdeğer (rakip-kurucu eşdeğerliği kanıtlayacak). Makalede "optimizer, varsayılanın tam rejimde seçtiği değere sabitlendi" diye beyan edilir.
- **Val-test bayt-özdeşleri:** val∩test 1 177, weather_dev∩test 110 bayt-özdeş görüntü. Seçim validation'da yapıldığı için **tüm val-türevi listelerden (proxy_val_s0, val5k_s0, val_sec_s0, dev_val_tilt/blur/db_s0, dev_weather_dev_s0) testle bayt-özdeş görüntüler çıkarılır**, boyut aynı seed'li prosedürle tamamlanır. Train'e dokunulmaz (bkz. K2 kararları; K5 duyarlılık analizi).
