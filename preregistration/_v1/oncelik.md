# K4 Hipotez Önceliği — sıralama ve gerekçe (ajan kolu)

*2026-10-08, K4a, ilk K4 koşumundan önce. Kartlar: `hipotezler/H01.md`–`H09.md`. Bağlayıcı kurallar:
`hipotezler/K4-protokol.md`. Bu dosya skill'in `SIRALAMA.md` işlevini görür.*

## 1. Parametre değeri ilkesi (sonuçtan bağımsız, bütün kartlarda aynı)
Hiçbir değer ayarlanmadı. Her kart tek bir "orta nokta kuralı" uygular:
- Ek bozulum olasılığı p = uzay/1 üst sınırının yarısı: 0.5 / 2 = **0.25** (`arama_uzayi.py`, p ∈ [0, 0.5]).
  Şiddet parametresi (k_max 11, σ_max 1.5, kalite_alt 40, gama_max 2.0, std_max 0.08) uzay varsayılanında kalır.
  Bu, M2'nin `fark(..., etkin=True)` uzunluk-1 şartının gereğidir.
- ultralytics-yerel boyut = (varsayılan + Tuner.space üst sınırı) / 2:
  scale (0.5 + 0.95)/2 = **0.725**, hsv_v (0.4 + 0.9)/2 = **0.65**.
- Doz kartı H08 ilgili boyutu uzay üst sınırına çıkarır. Bu, orta nokta ile varsayılan arasında üçüncü bir
  doz noktası verir.

## 2. Sıralama

Sıralama ilkesi `manipulasyon-kutuphanesi.md`'den gelir: beklenen kazanç × başarı olasılığı / maliyet. En büyük
hata kütlesi önce gelir. **Maliyet bütün kartlarda eşittir:** 1 proxy tarama = 0.714 sa ölçülen
(3 baseline_proxy `toplam_sn` ortalaması). Bu yüzden sıra, kazanç × olasılıkla belirlenir. Başarı olasılığı için
kaynaklı bir sayı yok, bu nedenle **sıralı sınıf** (yüksek / orta / düşük) ve gerekçesi verilir. Sayısal olasılık
uydurulmadı.

| Sıra | Kart | Tur | Değişiklik | K3.5 ailesi / hedef tabaka | Tabakanın S_bh tavan payı (K3.5 §5.1, proxy) | Beklenen S_bh (B0 ort. 0.96551'e göre) | Olasılık sınıfı ve gerekçe |
|---|---|---|---|---|---|---|---|
| 1 | H01 | 1 | motion_blur_p 0→0.25 | F1 bulanıklık ≤14 | +0.0094 (Δ/SD 4.2) | +0.0011…+0.0022 | **Yüksek.** En büyük ve seed-tutarlı kütle (zenginleşme 2.61). Bozulum, alt kümenin tanımıyla eşleşir (Xu 2018 "hand jitter") |
| 2 | H02 | 1 | gauss_blur_p 0→0.25 | F1 (+ bulanık×küçük hücre −0.0123) | +0.0094 | +0.0011…+0.0022 | **Orta-yüksek.** Aynı kütle. Yüksek frekans kaybı alanın ölçtüğü şeydir (ρ=+0.867). Titreme ile eşleşmesi H01'den zayıf |
| 3 | H03 | 1 | scale 0.5→0.725 | F4 küçük plaka <75 px | +0.0042 (Δ/SD 1.9) | +0.0005…+0.0010 | **Orta.** Sistematik (zenginleşme 2.80), F1 ile etkileşimli. Ölçek oynatma tespitte kanıtlı bir kaldıraç (Chen 2021). Risk: çok küçük örnekler (≈15 px @640) |
| 4 | H04 | 2 | jpeg_p 0→0.25 | F1 (JPEG kolu) | +0.0094 | 0…+0.0011 | **Orta-düşük.** Hedef kütle büyük ama JPEG'e özgü K3.5 kanıtı yok. Üst uç bilinçli olarak F1 alt ucunda tutuldu |
| 5 | H05 | 2 | hsv_v 0.4→0.65 | F2 weather + F5 parlaklık uçları | +0.0038 (Δ/SD 1.7) | 0…+0.0009 | **Düşük-orta.** Weather'ın parlaklık çeşitliliği gerçek. Ancak K3.5 §3.3 kaymanın geometrik/etiket kaynaklı olabileceğini söylüyor (log_h −0.0052). Varsayılan zaten 0.4 |
| 6 | H06 | 2 | dusuk_isik_gama_p 0→0.25 | F2 + F5 karanlık uç | +0.0038 | 0…+0.0009 | **Düşük.** Karanlık uç proxy'de sistematik değil (−0.0007…−0.0015). K3.5 §3.3 uyarısı geçerli |
| 7 | H07 | 3 | gurultu_p 0→0.25 | F2 + F5 | +0.0038 | 0…+0.0009 | **Düşük.** Doğrudan K3.5 kanıtı yok. val_blur'a etkisinin yönü belirsiz |
| 8 | H08 | 3 | kural: H01–H06'nın en iyi ADAY'ı → uzay üst sınırı | ebeveynin ailesi | ebeveynin | B0'a göre ebeveynin bandı; ebeveyne göre yön belirsiz | **Koşullu.** Doz sorusu. Michaelis'te %100 doz, %50'den kötü çıktı |
| 9 | H09 | 4 | kural: farklı gruptan en iyi iki ADAY'ın birleşimi | iki tabaka | — | R1'e göre 0…+ΔR2 | **Koşullu.** Toplanabilirlik varsayımı. M2 birleşim istisnası |

**Bu sıranın gerekçesi:**
- **F1 önce (H01, H02, ardından H04):** K3.5 §0 ve §6 "en büyük sistematik hata kütlesi bulanıklıkta" diyor.
  Bulanıklık, S_bh'ye tek başına en büyük katkıyı yapan tabaka (+0.0094; ikinci sıradaki küçük plaka +0.0042).
  Beklenen bandı seed SD'sinin (0.00209) yarısını aşan tek aile F1'dir.
- **H03 (F4), F2 kartlarının önünde:** K3.5'in sıralaması "F1 > F2 > F3≈F4 > F5". Burada küçük bir sapma var:
  F4'ün S_bh tavanı (+0.0042) F2'ninkinden (+0.0038) büyük. F2'nin uzay/1'deki karşılıkları (parlaklık, gama,
  gürültü) weather'ın sis/kar dokusuyla zayıf eşleşiyor. K3.5 §3.3 de weather kaymasının fotometrik olmayabileceği
  uyarısını yapıyor. Bu iki nedenle F2'nin başarı olasılığı F4'ten düşük kabul edildi. F4 ayrıca F1 ile etkileşir
  (bulanık×küçük hücre). Sapma bilerek yapılmıştır ve beyan edilir.
- **Tur 1 aile çeşitliliği:** H01, H02 ve H03'ün aynı turda koşulmasıyla, tur 3–4'teki kurala bağlı kartlar
  (H08 doz, H09 birleşim) için en az iki farklı gruptan aday elde etme olasılığı artar.
- **F5/F2 sonda:** tavan payı seed gürültüsü mertebesinde (val_db ≤ +0.0013; K3.5 §6 "düşük öncelik").

## 3. Öldürülen / kapanan kartlar
Yok (K4 başlamadı). Kapanan kart id'leri yeniden kullanılmaz. Düzeltmeler H<NN>b olarak açılır.

## 4. Yazılmayan adaylar ve nedenleri

| Aday | Neden kart yok | Nereden bilgi gelir |
|---|---|---|
| Perspektif / shear / degrees ("açı bozulumu", katalog stratejisi 2) | K3.5 §2.4 ve §4: eğim zayıflık değil (egim 15–25° ΔIoU +0.002…+0.003). Eğim/dönme tabakalarının tavan payı 0 ya da negatif (rot≥10 val_tilt −0.0022). literatur-cipa §6.10: perspektif/shear eksen-hizalı kutuyu gevşetir, bu da AP@0.95'te etiket gürültüsü demektir | B1'in rastgele örnekleri ve B2'nin mutasyonları bu boyutları zaten kapsıyor. Post-hoc betimsel analiz yapılır, seçimde kullanılmaz. Makalede "katalog önerisi dev'de desteklenmedi" bulgusu |
| Alt-örnekle-büyüt, sis/kontrast, anizotropik (dikey) ölçek (K3.5 F1/F2/F3 önerileri) | arama_uzayi/1'de **yok** (21 boyut; `ek_aug_bozulum.py` yalnız gama/motion/gauss/gürültü/JPEG). Eklemek uzayı değiştirir. B1 aynı uzayı örneklemeli, uzay sürümü artmalı (arama_uzayi/2) ve testler yeniden koşulmalı | **KULLANICI ONAYI GEREKİR**, ancak ilk K4 koşumundan önce. Onaylanırsa: uzay/2 + B1 politikalarının yeniden üretimi + yeni kartlar (H10+). Bunlar N=10 sabit kalacak şekilde H06/H07 yerine geçer. Önerim: F2'nin en zayıf halka olduğu düşünülürse "sis/kontrast" eklemesi weather hedefine eşleşmeyi en çok güçlendirecek ekleme olur. Ancak kod ve test maliyeti ile ek gecikme vardır. Karar şefin |
| mosaic / mixup / translate / fliplr / hsv_h / hsv_s | K3.5'te bu boyutlarla ilişkili sistematik bir tabaka yok (konum: bütün kutularda \|Δ\| ≤ 0.0017; §2.5) | B1/B2 kapsar |
| IoU-farkında sınıflama kaybı (A5) / skor kalibrasyonu (A8) | Sıralama kaybı gerçek: val_blur'da 0.0129 proxy, açığın ~1/3'ü (K3.5 §3.3). Ancak bu A3 dışında bir aile ve tezin (augmentation araması) kapsamı dışında. Rakiplere de uygulanması gerekir (M3) | K4'te karıştırıcı olarak izlenir (kusursuz-sıralama mAP). Bütçe kalırsa K5 sonrası ayrı bir "son itme" kartı, bütün kollara eşit uygulanarak |
| Seed ensemble / TTA (A9/A8) | Katkı değil, tablo kapatıcı. Bütçe yok (rezerv 5.3–11.1 sa) | — |

## 5. Bütçe özeti (protokol §6.5)
- Ajan kolu: 9 tarama + 4 doğrulama = 13 proxy ≈ 9.3 sa (ölçülen birimle). B1 ve B2 için de aynı.
- Bütün K4 + K5: ölçülen birimle 48.5 sa, planla 54.3 sa. Harcanan ≈20.4 sa ile toplam 68.9 / 74.7 sa (≤80).

## 6. Açık riskler (karar vericiye)
1. **Tespit gücü düşük.** En iyi beklenen bant (F1: +0.0011…+0.0022) B0 proxy S_bh SD'sinin (0.00209) 0.5–1.1
   katı. Tek seed'li taramada gerçek bir F1 etkisi gürültüden zor ayrılır, en iyi-2 seçimi şansa açıktır. Bunu
   azaltmak için kartlar ek seed ile değil, doğrulama aşamasıyla korunur (protokol §4.2).
2. **Weather yarısı.** S_bh'nin weather yarısı fotometrik kartlarla belki hiç kıpırdamayacak (K3.5 §3.3). O zaman
   sinyalin etkin duyarlılığı bulanıklık yarısına iner. Bu da bulanıklık kartlarının etkisini S_bh'de yarıya böler.
3. **B1 tasarım eleştirisi.** 21 boyutta bağımsız-uniform örnekleme (degrees ≤45, mosaic ∈ [0,1] gibi) büyük olasılıkla
   yıkıcı politikalar üretir. Hakem bunu "zayıf rakip" olarak görebilir. B2 (varsayılandan küçük mutasyon) güçlü
   rakip olarak kalır. Ajanın B2'yi geçmesi esas iddiadır; B1 yalnız alt sınırdır.
4. **Tavan etkisinin tam rejime aktarımı.** Tam rejimde B0 dilimleri proxy'den +0.006…+0.012 daha iyi
   (orkestrasyon_durumu, baseline_s1). Bulanıklık tavanı +0.0171'den +0.0141'e iniyor (K3.5 §4). Proxy'deki kazancın
   bir kısmı tam rejimde kaybolabilir.
5. **Sentetik → gerçek bulanıklık aktarımı** kanıtlanmış değil (`gong_2024_lpblur`). val_blur gerçek bulanıklık
   içerdiği için bu, kartın kendisinde sınanıyor.
