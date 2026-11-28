# K4 Hipotez Önceliği v2 — sıralama ve gerekçe (ajan kolu)

*2026-10-08, K4a v2, ilk K4 koşumundan önce. Kartlar `hipotezler/H01.md`–`H09.md`. Bağlayıcı kurallar
`hipotezler/K4-protokol.md` (v2). Bu dosya skill'in `SIRALAMA.md` işlevini görür. v1: `hipotezler/_v1/`.*

## 1. Doz ilkesi (R3; protokol §1b)
- **Olasılık:** p = 0.5, Michaelis 2019 "combined" oranı.
- **Şiddet:** ImageNet-C/COCO-C şiddet 3 eşdeğeri, üst uç olarak. `imagecorruptions` kaynak kodundan doğrulandı.

| Bozulum | Şiddet 3 sabiti | Kartta kullanılan değer |
|---|---|---|
| pixelate | 0.4 | 0.4 |
| fog | 2.5/3.5 = 0.714 | 0.714 |
| motion | (15, 8) | k ≈ 23 (SD eşlemesi) |
| gauss | σ 3 | 3 |
| jpeg | kalite 15 | 15 |

- **Dikey ölçek:** oran_max 1.25. K3.5 en-boy bandının %78.6'sını kapsar.
- **scale:** 0.9, YOLOX büyük-model aralığı [0.1, 2.0].
- **H08:** şiddet 5'e ya da uzay sınırına çıkar.

## 2. Sıralama

Maliyet bütün kartlarda eşittir (aynı proxy rejimi; ek_aug CPU yükü ölçülecek). Bu yüzden sıra, beklenen ΔS_bh ×
başarı olasılığına göre belirlenir. Olasılık için kaynaklı bir sayı olmadığından sıralı sınıf verildi. Bantlar,
K3.5 tavan payı × Michaelis açık kapanma payı [0.122, 0.238] ile hesaplandı (kartlarda ayrıntı).

| Sıra | Kart | Değişiklik | Hedef (K3.5) | S_bh tavanı | **Beklenen ΔS_bh** | Olasılık ve gerekçe |
|---|---|---|---|---|---|---|
| 1 | H01 | alt_ornek p 0.5, oran 0.4 | F1 bulanık + F4 küçük | +0.0094 / +0.0042 | **+0.0011…+0.0032** | **Yüksek.** İki en büyük kütle tek mekanizmada. En kötü hücre bulanık×küçük (−0.0123). K3.5'in açık önerisi |
| 2 | H02 | motion p 0.5, k 23 | F1 bulanık | +0.0094 | **+0.0011…+0.0022** | **Yüksek.** Xu 2018 Blur tanımıyla (titreme) eşleşir; boyuttan bağımsız etki (−0.0095) |
| 3 | H03 | dikey_olcek p 0.5 | F3 dikey hata (2.3×), yassı ≥3 | +0.0028 | **+0.0003…+0.0007** (çıpasız iyimser senaryo ≤ +0.0039) | **Orta.** Ölçülmüş yönlü sapmaya (log_h +0.0065…+0.0136; kuyruğun %79.7'si fazla uzun) doğrudan geometrik karşılık. Sayısal literatür çıpası yok |
| 4 | H04 | sis p 0.5, y 0.714 | F2 weather | +0.0038 | **0…+0.0009** | **Düşük-orta.** S_bh'nin weather yarısını hedefleyen tek kart. K3.5 §3.3 kaymanın geometrik olabileceğini söylüyor |
| 5 | H05 | gauss p 0.5, σ 3 | F1 bulanık | +0.0094 | +0.0011…+0.0022 (tek başına) | **Orta, artımsal düşük.** H01/H02 ile aynı tabaka |
| 6 | H06 | jpeg p 0.5, q 15 | F1 (JPEG) | +0.0094 | 0…+0.0011 | **Düşük.** K3.5'te JPEG'e özgü kanıt yok |
| 7 | H07 (yedek) | scale 0.9 | F4 küçük | +0.0042 | ≤0…+0.0010 | **Düşük.** YOLOX: nano modelde güçlü ölçek −1.3 AP (MixUp ile birlikte) |
| 8 | H08 | kural: en iyi uygun ADAY → şiddet 5/sınır | ebeveyn | — | B0'a göre ebeveyn bandı; ebeveyne göre yön belirsiz | **Koşullu.** Michaelis doz kanıtı iki yönlü |
| 9 | H09 | kural: farklı gruplardan en iyi iki ADAY | iki tabaka | — | R1'e göre 0…+Δ̄_T(R2) | **Koşullu.** S_bh'nin iki yarısını birleştirme fırsatı |

**Sıra gerekçesi:**
- **Saf beklenti sırasından sapma (bilerek, beyan edilir).** Bant ortasına göre sıra şöyle olurdu: H01 > H02 = H05
  > H07 > H06 > H03 > H04. Ancak sıra, ajanın en iyi bulunan değerine **artımsal** katkıya göre kuruldu:
  - H05 (gauss), H01 ve H02 ile aynı bulanık tabakayı hedefler. Biri çalışırsa diğerinin en iyi değere ek katkısı
    küçüktür.
  - H03 ve H04, F1 kartlarının dokunmadığı hata kaynaklarını hedefler: dikey sapma ve S_bh'nin weather yarısı.
    Bunlar H09'un iki tabakayı birleştirebilmesi için de gereklidir.
  - Şef de bu üç yeni boyutu K3.5'in en güçlü sinyalleri olarak işaret etti (R1).
- **Tur 1** (H01, H02, H03): üç farklı grup. Eşleştirilmiş SD ölçümü en olası etkili iki kart (H01, H02) üzerinde
  yapılır.
- **Mod B'de** (6 slot) H05–H07 yalnız yedektir: H01–H04, H08, H09 koşulur.

## 3. v1 → v2 eşlemesi ve çıkarılan kartlar (v1 koşulmadı; `_v1/BENIOKU.md`)

| v1 | v2 | Not |
|---|---|---|
| H01 motion p 0.25, k 11 | **H02** p 0.5, k 23 | k 11 = şiddet 1 eşdeğeriydi; şiddet 3'e çıkarıldı |
| H02 gauss p 0.25, σ 1.5 | **H05** p 0.5, σ 3 | portföy nedeniyle geriye alındı |
| H03 scale 0.725 | **H07 (yedek)** scale 0.9 | YOLOX nano ters kanıtı |
| H04 jpeg p 0.25, q ≥40 | **H06** p 0.5, q ≥15 | — |
| H05 hsv_v 0.65 | **çıkarıldı** | Weather için sis (H04) daha doğrudan. Varsayılan zaten 0.4. B1/B2 hsv_v'yi arar |
| H06 gama p 0.25 | **çıkarıldı** | Karanlık uç proxy'de sistematik değil (−0.0007…−0.0015). Tavan ≤ +0.0013. B1/B2 arar |
| H07 gürültü p 0.25 | **çıkarıldı** | K3.5'te kanıt yok; val_blur'a yönü belirsiz. B1/B2 arar |
| — | **H01** alt_ornek (yeni) | uzay/2 |
| — | **H03** dikey_olcek (yeni) | uzay/2 |
| — | **H04** sis (yeni) | uzay/2 |
| H08 doz | **H08** | p yerine şiddet tırmanması |
| H09 birleşim | **H09** | grup listesi uzay/2'ye göre |

Öldürülen kart: yok (K4 başlamadı). Bundan sonra kapanan id'ler yeniden kullanılmaz.

## 4. Yazılmayan adaylar
- **Perspektif, shear, degrees:** K3.5'e göre eğim bir zayıflık değil; tavan 0 ya da negatif. Eksen-hizalı kutuyu
  gevşetir (literatur-cipa §6.10). Bu boyutlar B1/B2'de aranır; post-hoc betimsel analiz yapılır.
- **IoU-farkında kayıp / kalibrasyon (A5/A8):** sıralama kaybı val_blur açığının ~1/3'ü (K3.5 §3.3). Ancak A3
  dışındadır; kullanılırsa K5 sonrası bütün kollara eşit uygulanmalıdır.
- **Ensemble / TTA:** tablo kapatıcıdır, katkı değildir. Bütçe yok.

## 5. Güç ve bütçe özeti (protokol §6.5, §8.2)
- **Bütçe:** kol başına 14 proxy koşumu, iki modda da. 3 kol = 42 koşum.
  - Ölçülen birimle 30.0 sa, toplam 70.8 sa, rezerv 9.2.
  - Planla (+%12) 33.6 sa, toplam 77.1 sa, rezerv 2.9.
- **Tarama gücü:** F1 üst bandı (0.0022) için hayatta kalma olasılığı:

| Eşleştirme | Tek seed | İki seed |
|---|---|---|
| k = 0.5 | 0.93 | 0.98 |
| k = 0.7 | 0.86 | 0.93 |
| k = 1.0 | 0.77 | 0.85 |

  Mod kuralı (σ̂_Δ > 0.00207 ise 2 seed) bunu ≥0.85'te tutar.
- **Final proxy testinin gücü (n=3, havuzlanmış df=12):** δ = 0.0022'de 0.21–0.64, δ = 0.0032'de 0.39–0.92.

## 6. Açık riskler
1. **Proxy final gücü düşük.** Gerçek bir +0.002 etki, n=3 ile çoğu senaryoda "anlamlı" çıkmaz. E1 (n=5) yalnız
   bütçe kalırsa yapılır. Makale bu durumda etki büyüklüğü ve CI ile raporlar.
2. **Weather yarısı.** Sis K3.5 §3.3'teki geometrik kaymayı kapatmayabilir. O zaman S_bh'nin etkin duyarlılığı
   bulanıklık yarısına iner.
3. **Dikey ölçek çıpasız.** Sayısal literatür kaynağı yok. Beklenti dar (çıpalı) bantla tutuldu; iyimser senaryo
   sıralamada kullanılmadı.
4. **Eşleştirme varsayımı.** CUDA belirlenimsizliği ya da augmentation farkı eğitimin erken saptırırsa k ≈ 1 olur.
   Mod B devreye girer ve N 7'ye düşer.
5. **B1 zayıf rakip eleştirisi.** 27 boyutta uniform örnekleme yıkıcı politikalar üretebilir. Esas rakip B2'dir
   (varsayılandan mutasyon).
6. **Plan rezervi ince (2.9 sa).** ek_aug yükü %12'yi aşarsa maliyet aşımı kuralı (N − 1) devreye girer.
7. **Sentetik → gerçek bulanıklık aktarımı** kanıtlanmış değil (`gong_2024_lpblur`). Onay dilimleri ve K5'teki
   ccpd_blur testi bunu ölçer.
