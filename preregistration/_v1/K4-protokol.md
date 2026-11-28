# K4 Ön-Kayıt Protokolü — seçim sinyali, korumalar, tur yapısı, rakip kolları, istatistik

*Ön-kayıt: 2026-10-08, K4a (hipotez-tasarımcısı). Hiçbir K4 koşumu başlamadan yazıldı (mtime esas).
Bu dosyanın §1–§9'u K4 boyunca DEĞİŞMEZ. Düzeltme yalnız ilk K4 koşumundan önce ve yeni sürüm dosyasıyla
(`K4-protokol-v2.md`) yapılır; ilk koşumdan sonra hiçbir eşik, sinyal veya liste değiştirilmez (M1).*

Girdi dosyaları: `sonuclar/hata-analizi.md` (K3.5), `runs/2026100?-*_baseline_proxy_s{1,2,3}/metrics.json`,
`runs/20261007-191756_baseline_s1/metrics.json`, `runs/20261008-012926_baseline_s2/metrics.json`,
`data/data_manifest.md`, `konu.md`, `varyantlar/_ortak/*`, `scripts/rakip_kos.py`,
`env/.venv/Lib/site-packages/ultralytics/engine/tuner.py` (8.4.174).

---

## 0. KULLANICI ONAYI GEREKİR (protokol/veri değişiklikleri; otomatik koşmaz)

Aşağıdaki maddeler `konu.md`'deki kararlardan sapar ya da yeni veri listesi ekler. Otonom mod kararıyla
(orkestrasyon_durumu.md, 2026-10-07) şef onaylayabilir. Ancak onay ve gerekçe **ilk K4 koşumundan önce**
`orkestrasyon_durumu.md` Kararlar tablosuna yazılmalıdır.

| # | Değişiklik | konu.md'deki hâli | Neden |
|---|---|---|---|
| P1 | Birincil seçim sinyali: proxy val mAP50-95 yerine **S_bh** (§2) | "seçim YALNIZ validation (ve val'den türetilen bozulum alt kümeleri)". Durma kuralı "proxy val" üzerinde | K3.5 §4: val5k'da tek tabakanın kazanç payı ≤0.002. S_bh duyarlılığı val'in 1.3–2.5 katı (K3.5 §5.1). Sinyal hâlâ yalnız val türevi |
| P2 | konu.md durma kuralının yerine **sabit bütçe** konur: N=10 değerlendirme/kol (§6) | "ardışık 2 turda Δ<0.003 proxy val → K5" | Üç kollu eşit bütçe karşılaştırmasında kollar aynı N'de durmalıdır. Val üzerindeki 0.003 eşiği val'in tavan payının (0.0137) %22'si; 2 turda tetiklenmesi beklenir (K3.5 §5.2) |
| P3 | Rakip kolları (B1, B2) **proxy rejimde** 3 seed ile karşılaştırılır. Tam rejime yalnız **bir** finalist gider (§6.4) | "en iyi politikanın tam rejimde 3 seed val performansı" (her kol) | Bütçe: 3 kol × 3 seed × 6.06 sa = 54.6 sa > kalan ≈59.6 sa'nın arama ve testle birlikte karşılayabileceği tutar (§6.5) |
| P4 | Yeni val-türevi **onay dilimleri** (§5): `onay_val_blur_s1`, `onay_weather_s1`, `onay_val_s1` | yok | K3.5 §5.3: aynı 2×2000 görüntü her turda yeniden kullanılıyor. Seçim iyimserliği ≈ +0.0043 |
| P5 | B2 = ultralytics `Tuner._mutate` genetik operatörü + **S_bh uygunluğu**. Uzay = Tuner.space'in yalnız augmentation alt kümesi (§7.2) | "ultralytics model.tune() (genetik, eşit bütçe), kendi uzayı" | model.tune() uygunluğu proxy_val'dir. K3.5 §5.3 kolların aynı sinyali kullanmasını şart koşar. Optimizer şef kararıyla sabit (MuSGD lr0 0.01), bu yüzden lr0/momentum/box gibi anahtarlar aranamaz |

Onay verilmezse: P1/P2 olmadan K4 val sinyaliyle koşar ve kartların beklenen etkisi (val'de ≤ +0.0005)
seed gürültüsünün (0.0012) altında kalır. Bu durumda kart seti yeniden değerlendirilmeli. P3 olmadan bütçe aşılır.

---

## 1. Sabit referans değerleri (B0 = ultralytics 8.4.174 varsayılanı, proxy 10k×30, MuSGD, workers 4)

Kaynak: üç `baseline_proxy` koşumunun `metrics.json` dosyası (ultralytics değerlendirmesi; K3.5'in kendi AP
yeniden hesabı değil). Run id'ler: s1 `20261007-170711_baseline_proxy_s1`, s2 `20261007-175049_baseline_proxy_s2`,
s3 `20261007-183444_baseline_proxy_s3`. SD = örneklem SD (n−1=2). S_bh = ½(val_blur + weather_dev), seed başına.

| Metrik (anahtar) | s1 | s2 | s3 | ort | SD |
|---|---|---|---|---|---|
| `val_mAP50_95` (proxy_val_s0, 2000) | 0.98019 | 0.98149 | 0.98250 | 0.98139 | 0.00116 |
| `val_blur_mAP50_95` | 0.95826 | 0.96200 | 0.96240 | 0.96089 | 0.00228 |
| `weather_dev_mAP50_95` | 0.96800 | 0.97082 | 0.97160 | 0.97014 | 0.00190 |
| **S_bh** | **0.96313** | **0.96641** | **0.96700** | **0.96551** | **0.00209** |
| `val_tilt_mAP50_95` | 0.98137 | 0.98266 | 0.98355 | 0.98253 | 0.00110 |
| `val_db_mAP50_95` | 0.97418 | 0.97592 | 0.97601 | 0.97537 | 0.00103 |
| `*_mAP50` (her dilim) | 0.995 | 0.995 | 0.995 | 0.995 | 0 |

Not: K3.5 §5.1, aynı tahminlerden kendi AP yeniden hesabıyla S_bh SD = 0.0022 ve val_blur SD = 0.0025 buldu
(fark ≤0.0007, K3.5 §0 doğrulama notu). Karar betiği `metrics.json`'u okuduğu için bu dosyadaki değerler bağlayıcıdır.

Tam rejim B0 (bilgi; s3 koşuyor): s1 `20261007-191756_baseline_s1` val 0.98626, val_blur 0.97034,
weather_dev 0.97729, S_bh 0.97381. s2 `20261008-012926_baseline_s2` val 0.98611, val_blur 0.97122,
weather_dev 0.97695, S_bh 0.97409.

---

## 2. Seçim sinyali

`S_bh = ½ · (metrics["val_blur_mAP50_95"] + metrics["weather_dev_mAP50_95"])`, seçim yönü **max**.
- Dilimler: `data/yolo/yaml/dev_val_blur_s0.yaml` ve `dev_weather_dev_s0.yaml` (2000'er; testle bayt-özdeş 0,
  data_manifest "Val-test arındırma"). Değerler `rakip_kos.py` dilim değerlendirmesinden gelir
  (best.pt, rect=True, FP16 AMP, batch 32). Yeni kod ve ek GPU gerektirmez.
- Gerekçe (K3.5 §5.1–5.2): dört tabaka senaryosunun hiçbirinde kör değil. Δ/SD: bulanıklık 4.2, küçük plaka 1.9,
  weather 1.7, en-boy 1.3. Aynı senaryolarda val'in Δ/SD'si 1.7 / 1.3 / 0.0 / 1.3.
- Bütün kollar (ajan, B1, B2) **aynı** sinyali, aynı dilimleri ve aynı koruma kurallarını kullanır.

## 3. Koruma kuralları (eşitlik-altı / non-inferiority)

Marj δ = 2 × SD(B0 proxy, 3 seed). Sayılar §1 tablosundan:

| Korunan metrik | B0 ort | δ | Alt sınır (bu değerin altı = İHLAL) |
|---|---|---|---|
| `val_mAP50_95` | 0.98139 | 0.00232 | **0.97907** |
| `val_tilt_mAP50_95` | 0.98253 | 0.00220 | **0.98033** |
| `val_db_mAP50_95` | 0.97537 | 0.00206 | **0.97331** |
| her dilimin `*_mAP50` değeri | 0.995 | — | **0.990** (B0'da her dilimde 0.995. Altına düşmek boru hattı hatası işaretidir → İNCELE) |

- Tarama aşamasında (1 seed) koruma tek değere uygulanır. Doğrulama aşamasında (3 seed) 3-seed ortalamasına
  uygulanır. İhlal eden değerlendirme TUT/ADAY alamaz. Kolun sayacında değerlendirme olarak kalır.
- Tam rejimde: δ_tam = max(2 × SD_tam(B0, 3 seed), 0.0010), metrik başına. **Yalnız B0 tam s1–s3'ten
  hesaplanır** (s3 bitince, herhangi bir K4 tam koşumundan önce bu dosyaya ek olarak değil,
  `sonuclar/k4-tam-esikler.json`'a yazılır). Alt sınır 0.0010, şefin ölçtüğü tam rejim seed gürültüsüdür
  (≈0.001; s1/s2 farkı ≤0.001, orkestrasyon_durumu "baseline_s2"). 2 seed'li SD güvenilir değildir (K3.5 §7).

## 4. Karar kuralları (betikle kontrol edilir; girdi yalnız metrics.json)

Kısaltmalar: S(x,s) = x varyantının s seed'indeki S_bh. B0 değerleri §1.

### 4.1 Tarama (1 seed = s1; her değerlendirme 1 proxy koşumu)
- **ÖLDÜR** aşağıdakilerden biri olursa:
  (a) `S(kart,s1) ≤ 0.96551` (B0 3-seed ortalaması). Gerekçe: B0'nun s1'i üç seed'in en düşüğü (0.96313).
  Yalnız eşleştirilmiş Δ_s1>0 şartı, seed etkisi paylaşılmıyorsa ortalama +0.0024 iyimser olurdu.
  (b) §3'teki koruma ihlali.
  (c) rc≠0 olması ya da NaN. Teknik arıza tek sefer aynı komutla yeniden koşulur ve sayaca girmez
  (her kolda aynı kural). İkinci arıza ÖLDÜR'dür.
- **İNCELE** (TUT verilmez, sızıntı/hata soruşturması): `S(kart,s1) − 0.96551 > +0.0094`. Bu değer, bulanıklık
  tabakasının tamamen tipik hâle gelmesinin S_bh karşılığıdır (K3.5 §5.1, §7). Kartın aile-özel eşiği de
  ayrıca uygulanır.
- Diğer hâl: **ADAY**. Her kolda ADAY'lar `S(·,s1)`'e göre sıralanır. **İlk 2** doğrulamaya gider.
  Diğer ADAY'lar "ELENDİ (sıra)" olarak kapanır.

### 4.2 Doğrulama (ilk-2 ADAY; +2 seed: s2, s3; aynı proxy rejimi)
- Taze eşleştirilmiş farklar: Δ_s2 = S(kart,s2) − 0.96641, Δ_s3 = S(kart,s3) − 0.96700.
  s1 seçimde kullanıldığı için iyimserdir. Karar, seçimden bağımsız s2 ve s3'e dayanır.
- **ÖLDÜR**: ½(Δ_s2+Δ_s3) ≤ 0 olursa, ya da 3-seed ortalamasında §3 koruması ihlal edilirse.
- **TUT (proxy)**: diğer hâller.
- **Kol finalisti**: TUT kartları arasında ½(Δ_s2+Δ_s3) en büyük olan. TUT kart yoksa kolun finalisti **B0**'dır
  (kol bir şey bulamadı; ajan kolu için B-çıkışı sinyali).

### 4.3 Onay ve tam rejim (§5, §6.4)
- Üç kol finalistinin 3 proxy modeli ve B0 proxy s1–s3, onay dilimlerinde **bir kez** değerlendirilir:
  `S_onay = ½(onay_val_blur_s1 + onay_weather_s1)`.
- **Tam rejim finalisti** = proxy S_onay 3-seed ortalaması en yüksek kol finalisti. Ajan finalistiyle farkı
  |Δ| < 0.0021 (1 SD, §1) ise ajan finalisti seçilir. Bu kural açıkça beyan edilir. Gerekçe: incelenen yöntem
  odur ve fark seed gürültüsü içindedir.
- Tam rejim: finalist 3 seed (1,2,3) × 100k×30. B0 tam s1–s3 ile eşleştirilir.
  İNCELE eşiği: tam rejimde S_bh Δ > +0.0084. Bu, K3.5 §4 havuz tablosunda bulanıklık tabakasının tam rejimdeki
  karşılığıdır: ½(+0.0141 + +0.0027).

## 5. Onay dilimleri (yalnız val türevi; hiçbir mevcut dev listesiyle ÇAKIŞMAZ) — P4

**val_sec_s0 kullanılabilir mi?** Kısmen. Bulgular şunlar:
- `val_sec_s0` (10 000) ⊃ `val5k_s0` ⊃ `proxy_val_s0` (data_manifest "Split").
- `val5k_s0`, tam rejimin eğitim-içi val'idir (`full_s0.yaml`). K3.5 analizi de onu kullandı. Bu yüzden kirlidir.
- `val_sec_s0 \ val5k_s0` (5 000 görüntü) hiçbir koşumda kullanılmadı. Bunu `kuyruk/*.jsonl` ve
  `scripts/**/*.py` içinde `val_sec` araması gösteriyor: yalnız `ccpd_to_yolo.py` üretim kodunda ve
  `sef_train_val_bayt.py` bayt denetiminde geçiyor.
- Bu küme CCPD-Base'in genel bir örneği. Bulanık oranı ~%10 (val_blur tanımı "val'in alt %10'u"), yani
  bulanıklık/weather onayı için uygun değil. **Genel koruma onayı** için kullanılır.

| Onay listesi | Kaynak (arındırılmış tam liste) | Hariç tutulan | Seçim | Boyut |
|---|---|---|---|---|
| `onay_val_blur_s1` | val_blur tam, 10 205 (data_manifest dilim tablosu) | val_blur_s0 ∪ val_tilt_s0 ∪ val_db_s0 ∪ **val_sec_s0** (⊃ val5k ⊃ proxy_val) | `sha256(f"1:{yol}")` artan sıra, ilk 4000 (yetmezse kalanın tümü) | ≤4000 |
| `onay_weather_s1` | weather_dev tam, 9 889 | weather_dev_s0 | aynı, seed 1, ilk 4000 | 4000 (kalan 7 889) |
| `onay_val_s1` | val_sec_s0 \ val5k_s0 (5 000) | val_blur_s0 ∪ val_tilt_s0 ∪ val_db_s0 | tümü | ≈5000 eksi kesişim |

Kurulum ve denetim (veri-hazırlayıcıya düşer, K4b; bu kart onu yapmaz):
1. `ccpd_to_yolo.py`'ye yeni bir `onay` alt komutu eklenir: yukarıdaki kaynak/hariç/sıra kuralı, `--seed 1 --m 4000`.
   Çıktı `data/splits/ccpd_onay_seed1.json` olur. Ardından `kur --bolumler onay_val_blur_s1,onay_weather_s1,onay_val_s1`
   çalıştırılır. Etiket köşe zarfıdır. Test yaml'ı üretilmez.
   Mevcut `dilimle --seed 1` KULLANILMAZ: _s0 ile çakışır ve `temizle` arındırmasını uygulamaz.
2. Denetimler (sayı manifestte yazılır). Üç onay listesinin her biri ile 7 mevcut val-türevi liste ve train
   arasında kesişim **0** olmalı. Onay listelerinin kendi aralarındaki kesişim de **0** olmalı. Taze sha1 ile
   testle bayt-özdeş sayısı **0** olmalı. Liste adı "test" ya da "kilitli" ile başlamamalı (`rakip_kos.test_nedeni`).
3. Liste sha256'ları **ilk K4 koşumundan önce** `data_manifest.md`'ye yazılır ve dondurulur.
4. Onay listeleri hiçbir tarama/doğrulama koşumunun `--eval-listeler`'ine girmez. Yalnız ayrı bir değerlendirme
   betiğiyle (K4b: `scripts/onay_degerlendir.py`) değerlendirilir. Bu betik `rakip_kos.py` dilim çağrısıyla
   birebir aynı ayarları kullanır: `bm.val(..., imgsz=640, batch=32, rect=True, quantize=16, workers=4)`.
   Değerlendirme yalnız §4.3'teki finalistler dondurulduktan sonra, **bir kez** yapılır.
   Ön-uçuş denetimi: betik B0 proxy s1 için val_blur_s0 değerini yeniden hesaplar. metrics.json'daki 0.95826'dan
   |fark| ≤ 1e-6 olmalı. Değilse betik hatalıdır ve onay değerlendirmesi yapılmaz.
5. Sonuç `sonuclar/onay/onay_sonuclari.json`'a yazılır. Tam rejim finalisti seçilene kadar yalnız şef görür (§9).

Not (sınırlılık): weather'da 9 999 görüntüde 9 292 benzersiz plaka var (data_manifest "Dağılım"). Bu yüzden
onay_weather ile weather_dev_s0 arasında aynı plakanın farklı çekimleri bulunabilir. Bu bir bayt sızıntısı değildir
ve beyan edilir.

## 6. Tur yapısı ve bütçe

### 6.1 Ortak rejim (bütün kollar, bütün değerlendirmeler)
`rakip_kos.py --data data/yolo/yaml/proxy_s0.yaml --seed <s> --epochs 30 --imgsz 640 --batch 16 --optimizer MuSGD
--lr0 0.01 --warmup-bias-lr 0.0 --eval-listeler val_blur=…dev_val_blur_s0.yaml,val_tilt=…,val_db=…,weather_dev=…
--preds hepsi --workers 4 [--aug-json <politika.json>] [--ek-aug varyantlar/_ortak/ek_aug_bozulum.py]`
Bu, `kuyruk/k3-baseline-v3.jsonl` satır 1–3 ile birebir aynıdır; yalnız `--aug-json`/`--ek-aug` eklenir.
`--fraction` verilmez (data_manifest kullanım notu). Kuyruk kuralı (`--kural`) baseline_proxy ile aynıdır.

### 6.2 Değerlendirme sayısı (sabit bütçe, P2)
- Kol başına **N = 10** tarama değerlendirmesi. 1. değerlendirme ortak B0 s1 koşumudur
  (`20261007-170711_baseline_proxy_s1`; konu.md "Başlangıç noktası eşitliği"). Kol başına 9 yeni proxy koşumu yapılır.
- Doğrulama: kol başına ilk-2 × 2 seed = 4 proxy koşumu.
- Kol başına toplam 13 proxy koşumu. Kollar arasında eşittir.
- Ajanın 9 slotu: H01–H07 (tek değişkenli, B0 ebeveynli) ve koşullu H08 (doz) ile H09 (birleşim).
  Koşulu sağlanmayan slot, ajanın yalnız kendi kol bilgisiyle koşumdan önce yazacağı yeni bir ön-kayıtlı kartla
  (H10, …) doldurulabilir. Kart arama_uzayi/1 içinde ve tek değişkenli olmalı, ebeveyni o anki en iyi ADAY
  ya da B0 olmalı. Doldurulmazsa boş kalır. Ajanın "en iyi bulunan" değeri olduğu gibi taşınır.

### 6.3 Tur takvimi (ajan kolu; konu.md üst sınırı 8 tur)
| Tur | İçerik | Proxy koşumu |
|---|---|---|
| 1 | H01, H02, H03 tarama | 3 |
| 2 | H04, H05, H06 tarama | 3 |
| 3 | H07 tarama + H08 (kural: H01–H06 sonuçları) | 2 |
| 4 | H09 (kural: H01–H08 sonuçları) | 1 |
| 5 | Doğrulama: ilk-2 × {s2, s3} | 4 |
| 6 | Kol finalistlerini dondurma → onay değerlendirmesi (3 kol + B0) → tam rejim finalisti seçimi | 0 (yalnız değerlendirme) |
| 7 | Tam rejim finalisti × 3 seed | 3 tam |
| 8 | Rezerv: İNCELE / teknik arıza | — |

B1 ve B2 aynı N ve aynı doğrulama kuralıyla koşar. Sıralama önerisi: GPU kuyruğunda kollar dönüşümlü sıralanır
(ajan, B1, B2, ajan, …). Böylece sürücü/ısıl kayma kollara eşit dağılır. B2 sıralı (geri beslemeli), B1 sırasızdır.

### 6.4 Tam rejim
- Tek finalist (§4.3). Gerekçe P3. B0 tam s1–s3 eşleştirilmiş referanstır. s3 şu an koşuyor.
- Tam rejim koşumları B0 tam ile aynı komuttur (`kuyruk/k3-baseline-v4.jsonl`). Yalnız `--aug-json`/`--ek-aug` eklenir.

### 6.5 Bütçe hesabı (GPU-saat)
Birim maliyetler ölçülmüştür:
- proxy = 3 baseline_proxy `toplam_sn` ortalaması (2614.1, 2631.8, 2468.6 s) = **0.714 sa**
- tam = baseline_s1/s2 `toplam_sn` (22 286.2, 21 375.1 s) ortalaması = **6.06 sa**
- duman = 335 s (orkestrasyon_durumu)
- test değerlendirmesi: 141 982 görüntü / ≈170 img/s (konu.md rejim kararı) ≈ 0.23 sa/model

"Plan" sütunu, ek_aug'un CPU yükü için +%12 tasarım payı içerir (**ölçülmedi**; ilk duman/tarama koşumu ölçer).

| Kalem | Adet | Ölçülen birimle | Plan |
|---|---|---|---|
| Harcanan (K1–K3; s3 tahmini 6.06 dahil; iptal/_smoke kalemleri ölçülmedi) | — | 20.4 | 20.4 |
| Duman (5 ek_aug grubu + B2 sürücüsü, 2k×3) | 6 | 0.6 | 0.6 |
| Tarama (3 kol × 9) | 27 | 19.3 | 21.6 |
| Doğrulama (3 kol × 4) | 12 | 8.6 | 9.6 |
| Onay değerlendirmesi (≈18 model × ≈13k görüntü) | — | 0.4 | 0.5 |
| Tam rejim finalisti (3 seed) | 3 | 18.2 | 20.4 |
| K5 test (B0 3 + finalist 3 model) | 6 | 1.4 | 1.6 |
| **Toplam** | | **68.9** | **74.7** |
| Rezerv (≤80) | | 11.1 | 5.3 |

Ajan kolunun payı: 13 proxy ≈ 9.3 sa (ölçülen birimle). B1 ve B2 için de aynı.

## 7. Rakip kolları — aynı sinyal, aynı bütçe

### 7.1 B1 rastgele arama
- `varyantlar/_ortak/rastgele_arama.py --n 9 --seed 0 --egitim-seed 1 --cikti varyantlar/B1_rastgele
  --proxy-yaml <mutlak proxy_s0.yaml> --proxy-args "<§6.1 argümanları, --seed/--data/--aug-json hariç>"
  --ebeveyn 20261007-170711_baseline_proxy_s1`
- 9 politika `arama_uzayi/1`'in 21 boyutundan bağımsız-uniform örneklenir. Değerlendirme 1 = B0 s1 → N=10.
- Politika dosyaları ve `rastgele_arama.json` (uzay sha256 dahil) **ilk K4 koşumundan önce** üretilir ve
  sha256'ları `orkestrasyon_durumu.md`'ye yazılır. B1 hiçbir sonuç görmez.
- Tarama, doğrulama (ilk-2 × s2, s3) ve onay kuralları §4 ile birebir aynıdır.

### 7.2 B2 genetik arama (ultralytics Tuner operatörü) — P5
- Sürücü (K4b: `varyantlar/B2_tune/surucu.py`) ultralytics kaynağına dokunmaz. `Tuner._mutate(n=9, sigma=0.2)`
  (8.4.174 varsayılanı, tuner.py satır 354–458) yeniden kullanılır. Geçmiş, Tuner'ın yerel NDJSON biçiminde
  sürücü tarafından yazılır.
- Uzay: `Tuner.space`'in (tuner.py satır 87–115) augmentation alt kümesi, aralıklar birebir:
  hsv_h, hsv_s, hsv_v, degrees, translate, scale, shear, perspective, flipud, fliplr, bgr, mosaic, mixup, cutmix,
  copy_paste, close_mosaic. Toplam 16 anahtar; hepsi `rakip_kos.AUG_ANAHTARLARI` içinde.
  lr0/lrf/momentum/weight_decay/warmup/box/cls/cls_pw/dfl hariçtir, çünkü optimizer ve eğitim hiperparametreleri
  tüm kollarda şef kararıyla sabittir (konu.md "Optimizer sabitleme").
  Beyan: B2'de 10 ek bozulum boyutu yok. Buna karşılık flipud/bgr/cutmix/copy_paste/close_mosaic var
  (`varyantlar/_ortak/README.md` "B2 farkı").
- Değerlendirme 1 = B0 s1. Geçmişe tek satır olarak yazılır (Tuner'ın geçmişsiz ilk iterasyonu da varsayılanı
  döndürür, tuner.py satır 455–456). Ardından 9 mutasyon gelir.
- **Uygunluk** = S_bh × 1[§3 korumaları geçer]. Koruma ihlali 0 alır; ultralytics'in başarısız iterasyonlara
  0 vermesiyle aynı mantık (tuner.py satır 517). Her mutasyon §6.1 komutuyla, seed 1, `--aug-json` ile koşulur.
- Tuner `np.random.default_rng()`'yi tohumsuz çağırır (satır 405). Sürücü bu çağrıyı tohum 0'lı bir üreticiyle
  sarar (kaynak değişmez) ve her mutasyonu kaydeder.
- Tarama, doğrulama ve onay kuralları §4 ile aynıdır.

### 7.3 Eşitlik denetimi (K5'te raporlanır)
Kol başına koşum sayısı, toplam GPU-saati, aynı seed kümesi, aynı dilimler ve aynı korumalar raporlanır.
Anytime eğrisi (en iyi bulunan S(·,s1) – değerlendirme sayısı 1..10) ve 5. ile 10. değerlendirme kesitleri verilir
(konu.md Rodrigues kesitleri). 12. kesit bu bütçede yoktur; beyan edilir.

## 8. İstatistik

- **Eşleştirme:** aynı seed (1, 2, 3), aynı proxy_train_s0 ve aynı dilimler. Δ_i = metrik(varyant, s_i) − metrik(ref, s_i).
- **Seed bazlı güven aralığı:** Δ̄ ± t₀.₉₇₅,₂ · s_Δ/√3, t₀.₉₇₅,₂ = 4.303 (n=3, df=2). n<3 olan karşılaştırma
  "YETERSİZ SEED" sayılır (M5).
- **Görüntü düzeyi belirsizlik (ikincil):** her seed çifti için onay dilimlerinde eşleştirilmiş görüntü bootstrap'i
  (aynı görüntü indeksleri iki modele, 2000 yeniden örnek, mAP50-95 farkı). Seed başına %95 CI ve 3 seed
  ortalamasının CI'ı raporlanır. Bu, seed CI'ının yerine geçmez.
- **Birincil hipotez ailesi** (Holm–Bonferroni, aile α = 0.05, iki yönlü, eşleştirilmiş t):
  - H_A: tam rejim finalisti vs B0 tam, Δ S_onay
  - H_B: ajan finalisti vs B1 finalisti, proxy, Δ S_onay
  - H_C: ajan finalisti vs B2 finalisti, proxy, Δ S_onay
- **"Anlamlı"** sözcüğü yalnız Holm-düzeltilmiş p<0.05 VE Δ̄ ≥ pratik marj m olduğunda kullanılır.
  m_proxy = 0.0021 (B0 proxy S_bh SD, §1). m_tam = max(SD_tam(B0 S_bh, 3 seed), 0.0010); yalnız B0'dan hesaplanır.
- **Eşitlik-altı (korumalar) için** tam rejimde Δ̄'nin alt %95 sınırı (tek yönlü, df=2, t=2.920) ≥ −δ_tam olmalıdır.
- **Çoklu karşılaştırma notu:** tarama aşamasındaki 27 değerlendirme çıkarım değil, seçimdir. Onlar için p-değeri
  raporlanmaz. İkincil metrikler (val, tilt, db, 4-dilim ortalaması, AP@0.90/0.95, kusursuz-sıralama mAP,
  ortalama IoU, log_h) betimseldir ve "düzeltilmemiş" notuyla verilir. K5 test alt kümeleri ayrı bir ailedir;
  K5 kararında ön-kayda alınır.
- Mekanizma ayrıştırması (her finalist için): K3.5 betiği (`scripts/testler/k35_hata_analizi.py`, KOSUMLAR'a run id
  eklenir) ile kazancın lokalizasyondan mı (ortalama IoU, IoU p05) yoksa sıralamadan mı (kusursuz-sıralama mAP)
  geldiği ayrıştırılır (K3.5 §3.3). Ayrıca log_h(weather_dev) izlenir.

## 9. Seçim iyimserliği düzeltmesi

1. **Yapısal düzeltme (birincil):** kazanan yalnız s1 + _s0 dilimleriyle seçilir. Raporlanan etki ise seçimde
   kullanılmamış verilerden gelir: taze seed'ler (s2, s3), dokunulmamış onay dilimleri, yeni tam rejim eğitimleri
   ve K5 testi. Makaledeki birincil sayı S_onay'dır, S_bh(_s0) değildir.
2. **Nicel uyarı:** tarama en iyisinde sıfır-etki altında beklenen şişme E[max_N]·SD'dir. N=10 için K3.5 §5.3'ün
   N=12 değeri (1.63) üst sınır olarak alınır: ≤ 1.63 × 0.00209 = **+0.0034** S_bh. Anytime eğrileri bu çizgiyle
   birlikte çizilir. Bütün kollarda N eşit olduğu için şişme kollar arasında eşittir ve kol karşılaştırmasını
   eğmez.
3. **Ölçülen küçülme:** her kol finalisti için S_bh(_s0, s1) − S_onay farkı raporlanır (gözlenen iyimserlik).
4. Dev dilimlerinin K3.5'te B0 hatalarından türetilmesinin yarattığı "ajan hataya yöneldi" yanlılığı B1/B2'ye
   aynı sinyalin verilmesiyle dengelenir (K3.5 §5.3). Ajanın K3.5'i görmesi yöntemin kendisidir ve beyan edilir.
   K3.5'in kullandığı B0 koşumları bütün kolların ortak referansıdır; ajanın sayacına yazılmaz.

## 10. Bilgi görünürlüğü (sızıntı önleme)

| Bilgi | Ajan (kart yazarken, her tur) | B1 | B2 sürücüsü | Şef |
|---|---|---|---|---|
| B0 proxy/tam metrics.json, K3.5 raporu ve preds | GÖRÜR | — (uyarlamasız) | yalnız B0 s1 uygunluk satırı | GÖRÜR |
| Kendi kolunun metrics.json'ı (val + 4 dev dilimi + ikincil), preds_*.json.gz, K3.5 betik çıktısı | GÖRÜR | — | yalnız skaler uygunluk (§7.2) | GÖRÜR |
| Diğer kolların sonuçları | GÖRMEZ. Üç kolun doğrulaması bitip finalistler dondurulana kadar | — | GÖRMEZ | görür, aktarmaz |
| Onay dilimleri: liste içeriği ve sonuçları | GÖRMEZ. Tam rejim finalisti seçilene kadar | GÖRMEZ | GÖRMEZ | betiği bir kez koşturur, sonuç mühürlü |
| Test (resmî ve alt kümeler) | ASLA | ASLA | ASLA | K5'te bir kez (test kilidi) |
| §1–§9 eşikleri, sinyal, N, seed'ler | değiştiremez | — | — | değiştiremez (yalnız kullanıcı, K4'ten önce) |

Uygulama: ajan alt-ajanına her turda yalnız kendi kolunun run id listesi ve `sonuclar/k4-ajan/` klasörü verilir.
Şef, ajan kartlarının mtime değerinin ilgili koşum başlangıcından önce olduğunu denetler (M1). Ayrıca hiçbir
metrics.json'da `test_` ya da `onay_` önekli anahtar bulunmadığını Grep ile denetler.

## 11. K4b uygulama işleri (bu dosya yapmaz; kod yazılmadı)
1. Onay listeleri: `ccpd_to_yolo.py onay` + `kur` + denetimler (§5), veri-hazırlayıcı.
2. `scripts/onay_degerlendir.py` (§5 madde 4; ön-uçuş eşitlik denetimi dahil).
3. `scripts/k4_karar.py`: metrics.json → S_bh, korumalar, §4 kararları, anytime tablosu. B0 değerleri §1'den
   sabit kodlanmaz, run id'lerden okunur ve §1 ile eşitliği doğrulanır.
4. `varyantlar/B1_rastgele/` üretimi (§7.1) ve `varyantlar/B2_tune/surucu.py` (§7.2), birim testleriyle.
5. Kart politika dosyaları `varyantlar/H<NN>_*/politika.json` (kart uygulama notlarındaki tek satırlık komut) ve
   `fark(...)` denetimi.
6. `kuyruk/k4-tarama.beklenti.json` (M8): mekanik kapılar (rc, NaN, val_mAP50 ≥ 0.5, `ek_aug.json` var ve
   etkin listesi kartla aynı).
