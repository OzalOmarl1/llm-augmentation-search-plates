<!-- ŞABLON BAŞLIĞI — bu yorum bloğu istemde YER ALMAZ (surucu_a3.py "/ŞABLON" işaretine kadar her şeyi çıkarır).
varyantlar/A3_llm/istem.md — Çalışma 3 A3 alt-ajan istemi, SABİT şablon (hipotezler/K4-protokol-ek-E-calisma3.md §3.2).
(makale için sonradan eklendi — deney-gelistirici, 2026-10-11). Hiçbir Ç3 koşumundan ÖNCE yazıldı; sonra DEĞİŞTİRİLMEZ
(sha256 surucu_a3.py'de sabitli; değişirse sürücü DURUR).
İçerik sırası Ek E §3.2: (a) görev ve plaka alanı · (b) uzay tanımı (arama_uzayi/2, boyut/aralık/varsayılan; tablo
arama_uzayi.py'den üretilir = varyantlar/_ortak/README.md tablolarının kaynağı) · (c) K3.5 hata analizi (sonuclar/
hata-analizi.md, AYNEN) · (d) sinyal ve koruma kuralı + P0 eşikleri + B0 s1–s2 dilim metrikleri · (e) A3'ün önceki
politikaları + s1/s2 dilim metrikleri + Δ̄_T + koruma sonucu. Çıktı: tek ```json bloğu (27 anahtar) + kısa gerekçe.
Yer tutucular: {{TUR}} {{TUR_TOPLAM}} {{UZAY_TABLOSU}} {{HATA_ANALIZI}} {{ESIKLER}} {{B0_METRIKLER}} {{GECMIS}}
{{ANAHTARLAR}}. Bilgi sızıntısı denetimi: surucu_a3.py YASAKLI_GENEL / YASAKLI_HATA_ANALIZI (ihlalde istem yazılmaz).
/ŞABLON -->
# Plaka tespiti için eğitim veri artırma politikası önerisi — tur {{TUR}} / {{TUR_TOPLAM}}

Bir nesne tespit modelinin eğitimi için veri artırma (augmentation) politikası tasarlıyorsun. Süreç sıralıdır: her
turda TEK bir tam politika önerirsin; politika gerçek bir eğitimle iki farklı eğitim tohumunda (s1, s2) değerlendirilir
ve sonuçları bir sonraki turda sana gösterilir. Toplam {{TUR_TOPLAM}} tur vardır; bu tur {{TUR}}. Dosya, araç ya da
internet kullanma; yalnız bu metindeki bilgiyle yanıt ver.

## (a) Görev ve alan

- Veri: CCPD (Çin şehir otoparkı plaka veri kümesi). Görüntüler 720×1160 piksel; tek sınıf: plaka. Etiket = plakanın
  dört köşesinin eksen hizalı zarf kutusu.
- Model: YOLOv8n (ultralytics 8.4.174), COCO ön-eğitimli `yolov8n.pt` ağırlıklarından ince ayar. Eğitim ayarları sabit:
  imgsz 640, batch 16, 30 epoch, aynı optimizasyon ayarları. Değişen TEK şey veri artırma politikasıdır.
- Eğitim verisi: CCPD-Base eğitim bölümünden sabit, rastgele seçilmiş 2 000 görüntü (az veri rejimi; bütün turlarda
  aynı 2 000 görüntü).
- Politika YALNIZ eğitim görüntülerine uygulanır; değerlendirme görüntüleri değişmez.
- Değerlendirme dilimleri (her biri 2 000 görüntü, eğitimde görülmez):
  - `val`: genel (CCPD-Base)
  - `val_blur`: bulanık plakalar (CCPD Blur)
  - `val_tilt`: eğik / döndürülmüş plakalar (CCPD Tilt, Rotate)
  - `val_db`: karanlık, düzensiz ya da aşırı parlak aydınlatma (CCPD DB)
  - `weather_dev`: yağmur, kar, sis (CCPD Weather)
- Metrikler: mAP50-95 (IoU 0.50–0.95 eşiklerinin ortalaması; 0.995 pratik tavan) ve mAP50.

## (b) Arama uzayı (27 boyut; politikanın HER boyutu dolu olmalı)

{{UZAY_TABLOSU}}

Notlar:
- "ultralytics" hedefli 11 boyut ultralytics'in kendi artırmalarıdır (HSV, döndürme, öteleme, ölçek, kesme, perspektif,
  yatay çevirme, mosaic, mixup).
- "ek bozulum" hedefli 16 boyut 8 ek işlemdir (her biri bir olasılık `*_p` ve bir yoğunluk parametresi). Her işlem kendi
  olasılığıyla bağımsız uygulanır; uygulandığında yoğunluk [maks/2, maks] aralığından örneklenir (hareket bulanıklığı
  çekirdeği U{3..k_max}; JPEG kalitesi U{kalite_alt..95}; alt-örnekle-büyüt ölçeği U[oran, (1+oran)/2]).
- Zincir sırası: dikey_olcek → sis → düşük ışık gaması → hareket bulanıklığı → Gauss bulanıklığı → alt-örnekle-büyüt →
  gürültü → JPEG. `dikey_olcek` geometriktir (kutular birlikte dönüştürülür); diğerleri kutuyu değiştirmez.
- Bir işlemin `*_p` değeri 0 ise işlem kapalıdır ve yoğunluk parametresi etkisizdir.
- Ayrık boyutlar: `motion_blur_k_max` ∈ {5, 7, …, 25}; `jpeg_kalite_alt` ∈ {15, 20, …, 75}. İzinli olmayan bir değer en
  yakın izinli değere yuvarlanır.
- "varsayılan" sütunu = ultralytics varsayılanı + bütün ek işlemler kapalı. Bu politika karşılaştırma tabanıdır ve
  aşağıda **B0** diye anılır.

## (c) Ön bilgi: hata analizi

Aşağıdaki metin, B0 politikasıyla (daha çok veriyle) eğitilmiş modellerin hatalarının analizidir. Bu öneri sürecinden
ÖNCE yazıldı ve AYNEN aktarılıyor. Metindeki dosya yolları, betik adları ve süreç adları senin için önemsizdir (onlara
erişimin yok); içerikteki ölçümlere odaklan.

----- HATA ANALİZİ BAŞI -----
{{HATA_ANALIZI}}
----- HATA ANALİZİ SONU -----

## (d) Değerlendirme sinyali ve koruma kuralı

- Birincil sinyal: **S_bh = ½ · (val_blur mAP50-95 + weather_dev mAP50-95)**.
- Δ(s) = S_bh(politika, s) − S_bh(B0, s), aynı eğitim tohumu s ile (eşleştirilmiş). **Δ̄_T = ½ · [Δ(s1) + Δ(s2)]**.
- Korumalar (s1 ve s2 ortalamasına uygulanır; sınıra eşitlik geçer). Alt sınırlar B0'ın 5 eğitim tohumundan hesaplandı
  (korunan mAP50-95 metrikleri: ortalama − 2·SD; her dilimde mAP50: ortalama − 0.010):

{{ESIKLER}}

- Bir politika ancak **Δ̄_T > 0 VE bütün korumalar geçtiyse** aday sayılır. Adaylardan en iyi ikisi daha sonra yeni bir
  eğitim tohumuyla yeniden değerlendirilir; son değerlendirme senin görmediğin verilerde yapılır. Bu yüzden tek bir
  şanslı sonuca değil, tutarlı ve sağlam bir kazanca yönel.
- Tohum gürültüsünü kestirmek için B0'ın s1 ve s2 değerlerini karşılaştırabilirsin.

### B0 (varsayılan politika) — s1 ve s2 dev metrikleri

{{B0_METRIKLER}}

## (e) Önceki turlardaki önerilerin ve sonuçları

{{GECMIS}}

## Yanıt biçimi (ZORUNLU)

1. Tek bir ```json kod bloğu: aşağıdaki 27 anahtarın HEPSİ, değerler sayı; başka anahtar yok.
   Anahtarlar: {{ANAHTARLAR}}
2. Ardından "Gerekçe:" başlığıyla en çok 150 kelimelik kısa bir gerekçe.

Aralık dışı değerler en yakın sınıra kırpılır ve kayda geçer. Geçersiz bir yanıt (JSON bloğu yok/birden fazla, eksik ya da
fazla anahtar, sayı olmayan değer) aynı metinle bir kez yeniden sorulur; ikinci kez de geçersizse bu turda B0 politikası
değerlendirilir.
