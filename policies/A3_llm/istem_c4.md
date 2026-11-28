<!-- ŞABLON BAŞLIĞI — bu yorum bloğu istemde YER ALMAZ (surucu_a3.py "/ŞABLON" işaretine kadar her şeyi çıkarır).
varyantlar/A3_llm/istem_c4.md — Çalışma 4 A3' (ve A3'-soğuk) alt-ajan istemi, SABİT şablon (hipotezler/K4-protokol-ek-F-
calisma4.md §5.4; yapı Ek E §3.2 (a)–(e) + (f)). (makale için sonradan eklendi — deney-gelistirici, 2026-10-12). Hiçbir
Ç4 koşumundan ÖNCE yazıldı; sha256 surucu_a3.py'de SABLON_C4_SHA256_SABIT olarak sabitli (değişirse sürücü DURUR).
Değişenler (Ek F §5.4): (b) arama_uzayi/3'ün 32 boyutlu tablosu (close_mosaic dahil); (d) S_genis, §3 korumaları, P0
eşikleri, B0 s1–s2 dilim metrikleri (5 dilim + val); (f) başlangıç politikası (A3': Ç1 m04 tam JSON + Ç4 s1–s2 dev
metrikleri; A3'-soğuk: B0). İki varyant AYNI şablonu kullanır; yalnız {{BASLANGIC}} ve {{KORUMA_REF}} farklı doldurulur.
Yer tutucular: {{TUR}} {{TUR_TOPLAM}} {{UZAY_TABLOSU}} {{HATA_ANALIZI}} {{ESIKLER}} {{KORUMA_REF}} {{B0_METRIKLER}}
{{GECMIS}} {{BASLANGIC}} {{ANAHTARLAR}}. P0 değerleri (eşikler, B0/başlangıç metrikleri) c4-esikler.json'dan doldurulur;
kuru (D2) istemde "⟨P0 SONRASI DOLDURULUR …⟩" yer tutucusu kalır. Bilgi sızıntısı denetimi: surucu_a3.py YASAKLI_C4_GENEL /
YASAKLI_C4_HATA_ANALIZI (ihlalde istem yazılmaz).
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

{{UZAY_TABLOSU}}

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
{{HATA_ANALIZI}}
----- HATA ANALİZİ SONU -----

## (d) Değerlendirme sinyali ve koruma kuralı

- Birincil sinyal: **S_genis = (1/5) · (val_blur + weather_dev + val_tilt + val_db + val_olcek)**, hepsi mAP50-95.
- Δ(s) = S_genis(politika, s) − S_genis(B0, s), aynı eğitim tohumu s ile (eşleştirilmiş). **Δ̄_T = ½ · [Δ(s1) + Δ(s2)]**.
- Korumalar (s1 ve s2 ortalamasına uygulanır; sınıra eşitlik geçer):
  - her dilimde mAP50-95 ≥ o dilimin alt sınırı (beş dilimin her biri AYRI AYRI; bir dilimdeki kayıp başka bir dilimin
    kazancıyla telafi edilemez);
  - genel `val` mAP50-95 ≥ alt sınır (B0'ın 5 eğitim tohumu ortalaması − 2·SD);
  - her dilimde (val dahil) mAP50 ≥ 0.990.
- {{KORUMA_REF}}

{{ESIKLER}}

- Bir politika ancak **Δ̄_T > 0 VE bütün korumalar geçtiyse** aday sayılır. Adaylardan en iyi ikisi daha sonra yeni bir
  eğitim tohumuyla yeniden değerlendirilir; son değerlendirme senin görmediğin verilerde ve görmediğin eğitim
  tohumlarında yapılır. Bu yüzden tek bir şanslı sonuca değil, tutarlı ve sağlam bir kazanca yönel; özellikle hiçbir
  dilimi feda etme.
- Tohum gürültüsünü kestirmek için B0'ın s1 ve s2 değerlerini karşılaştırabilirsin.

### B0 (varsayılan politika) — s1 ve s2 dev metrikleri

{{B0_METRIKLER}}

## (e) Önceki turlardaki önerilerin ve sonuçları

{{GECMIS}}

## (f) Başlangıç politikası

{{BASLANGIC}}

## Yanıt biçimi (ZORUNLU)

1. Tek bir ```json kod bloğu: aşağıdaki 32 anahtarın HEPSİ, değerler sayı; başka anahtar yok.
   Anahtarlar: {{ANAHTARLAR}}
2. Ardından "Gerekçe:" başlığıyla en çok 150 kelimelik kısa bir gerekçe.

Aralık dışı değerler en yakın sınıra kırpılır ve kayda geçer. Geçersiz bir yanıt (JSON bloğu yok/birden fazla, eksik ya da
fazla anahtar, sayı olmayan değer) aynı metinle bir kez yeniden sorulur; ikinci kez de geçersizse bu turda B0 politikası
değerlendirilir.
