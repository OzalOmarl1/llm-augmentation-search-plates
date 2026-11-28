# K4 Protokol — Ek F: Çalışma 4 (genişletilmiş sinyal, harici test, son çalışma) ÖN-KAYDI — MÜHÜRLÜ (2026-10-12T17:09)

*MÜHÜRLÜ: 2026-10-12T17:09 (şef). Taslak: hipotez-tasarımcısı 2026-10-12; şef denetimi §16.3. sha256 yanındaki .sha256 dosyasında.
Mühürden önce §0.3'teki ön-şartlar tamamlanır. Mühürden sonra ve ilk Ç4 koşumundan sonra bu dosyadaki sinyal, dilim,
eşik, seed, N, bütçe sırası ve karar kuralları değiştirilmez (M1). Ç1 (v2 + Ek A + Ek B), Ç2 (Ek C + C-1), Ç3 (Ek E),
K5 (Ek D) kararları ve sonuçları DEĞİŞMEZ; dördü de makalede ayrı raporlanır.*

Girdiler (her sayı bu dosyalardan; satır/anahtar yanında):
- `konu.md`, `hipotezler/K4-protokol.md` (v2), Ek A, Ek B, Ek C, Ek C-1, Ek D, Ek E
- `sonuclar/hata-analizi.md` (K3.5), `sonuclar/k4-d2kb-istatistik.json`, `sonuclar/k4-d2kb-dondurma.json`
- `sonuclar/test/k5_istatistik.json` (`aile_birincil`, `alt_kumeler_betimsel`)
- `runs/*/metrics.json` (`toplam_sn`, dilim metrikleri), `sonuclar/k4-maliyet.json`
- `orkestrasyon_durumu.md` (Ç1–Ç3 kayıtları, "Ç4 BAŞLADI" 2026-10-12 15:25)
- `varyantlar/_ortak/arama_uzayi.py`, `varyantlar/B2_tune/politika_m04.json`, `varyantlar/k4_politikalar.json`
- ultralytics 8.4.174 kurulu kaynak: `engine/trainer.py` 486–508, `data/dataset.py` 384–394, `engine/tuner.py` 114 ve 354–458
- `data/data_manifest.md`

---

## 0. Amaç, beyanlar ve mühür ön-şartları

### 0.1 Amaç
Ç4'ün sorusu: **Aynı genişletilmiş seçim sinyali, aynı uzay, aynı sıcak başlangıç ve eşit değerlendirme bütçesiyle,
geri beslemeli LLM ajanı (A3') klasik genetik ayarlayıcıyı (B2') ve varsayılanı (B0) dokunulmamış bir harici test
kümesinde geçebilir mi?** Birincil hipotezler H4_A (A3' vs B2') ve H4_B (A3' vs B0) olup kartları sırasıyla
`hipotezler/H10.md` ve `hipotezler/H11.md`'dir.

### 0.2 Açık beyanlar (makaleye aynen girer)
1. **Tasarım K5 test alt-küme analizinden ESİNLENMİŞTİR.** Ç3'te A3 j06 onayda B0'ı (+0.00303, Holm 0.048) ve B2 m04'ü
   (+0.00255, Holm 0.0045) geçti (`k4-d2kb-istatistik.json` `birincil_5_1`). Kilitli CCPD2019 testinde ise B2'nin
   gerisinde kaldı (−0.01164, Holm 0.031; `k5_istatistik.json` `C3:A3_vs_B2:ccpd2019_test`). Alt kümelerde A3 − B2
   (mAP50-95, düzeltilmemiş): fn −0.0316, challenge −0.0133, blur −0.0106, db −0.0093, tilt −0.0057, rotate +0.0036
   (`alt_kumeler_betimsel`). A3 − B0 fn −0.0272. A3 j06 politikası `scale=0.25 mosaic=0.1` idi
   (`k4_politikalar.json` `A3_llm_j06_d2kb`). Bu desenden üç teşhis çıkarıldı: (i) S_bh yalnız blur ve weather'ı
   ölçüyordu; (ii) korumalarda ölçek uçları için dilim yoktu; (iii) 2k proxy rejimi düşük mosaic'i ödüllendirmiş
   olabilir. Ç1'in 10k rejiminde bulunan B2 m04 teste aktarılmıştı (+0.00821, Holm 0.036). Bu teşhisler test
   görüldükten SONRA yapıldı. Bu yüzden:
   - **CCPD2019 ve CCPD2020 test sonuçları Ç4 için YALNIZ betimseldir.** Hiçbir Ç4 hipotezinin kanıtı değildir.
   - **Birincil test YALNIZ harici, dokunulmamış settir ("HARİCİ", §11).**
2. **Ortak sıcak başlangıç politikasının (Ç1 `B2_tune_m04`) seçimi test bilgisiyle yapılmıştır.** m04, CCPD2019
   testinde B0'ı anlamlı geçen tek politikadır. Bu seçim iki arama koluna simetrik uygulanır. Harici test bu seçimden
   bağımsızdır. Beyan edilir.
3. **Ç4, projenin 4. ve SON ön-kayıtlı çalışmasıdır. Ç5 yoktur** (§13 durma kuralı).
4. **Ç3'ten Ç4'e birden çok şey değişir** (§10). Ç4, Ç3'ün ablasyonu değildir. Ç3 ile Ç4 arasındaki fark tek bir
   değişikliğe atfedilemez. **Ç4 İÇİNDE** kollar yalnız arama algoritmasıyla ayrılır.
5. Arama kollarına (A3', B2') hiçbir test bilgisi verilmez: K5 alt-küme sonuçları, fn bulgusu, CCPD2020, onay, HARİCİ
   (§9).

### 0.3 Mühür ön-şartları (hepsi tamamlanmadan bu dosya mühürlenmez, Ç4 koşumu başlamaz)
| # | Ön-şart | Sorumlu |
|---|---|---|
| Ö1 | HARİCİ set(ler) kesinleşir: ad, kaynak URL, lisans, sürüm, görüntü sayısı, liste sha256, etiket dönüşümü, CCPD2019/2020 ile sha1/dHash kesişimi. Bilgiler §11.1 tablosuna yazılır | veri-hazırlayıcı → şef |
| Ö2 | `arama_uzayi/3` tanımı (§5.2) kodda, testleri geçmiş durumda. Varsayılan politika B0 ile bit-bit aynı | deney-geliştirici |
| Ö3 | A3' istem şablonu (`varyantlar/A3_llm/istem_c4.md`) yazılmış. Şef §9 denetimini yapmış. sha256'sı §5.4'e eklenmiş | deney-geliştirici → şef |
| Ö4 | Toplam proje GPU tavanı güncellenmiş: Ek E §6 tavanı 125 GPU-sa. Harcanan ≈ 81.5 (75.0 koşum + 6.5 test; orkestrasyon 2026-10-12 08:40). Ç4 tavanı 70 ile ≈ 151.5 olur. **KULLANICI ONAYI GEREKİR** | şef → kullanıcı |
| Ö5 | §16'daki "ŞEF KARARI GEREKLİ" maddeleri kapatılmış | şef |

**Mühür anı durumu (şef, 2026-10-12):** Ö1 tamam (§11.1, CRPD test). Ö2 tamam (uzay/3, test_uzay3 12/12; varsayılan = B0 bit-bit). Ö3 tamam (istem_c4.md sha256 §5.4; D2 kuru istemleri yasaklı-dizgi denetiminden 0 eşleşmeyle geçti). Ö4 tamam (kullanıcı onayı §16.3-K8). Ö5 tamam (§16.3). Şef denetiminde test_c4 26/26, test_harici_kilit HEPSİ GEÇTİ, test_kilit HEPSİ GEÇTİ, rakip_kos sha256 8674afa2….

---

## 1. Seçim sinyali S_genis

### 1.1 Tanım
`S_genis(v,k) = (1/5) · [val_blur + weather_dev + val_tilt + val_db + val_olcek]_mAP50_95`, yön **max**.
- Seed başına `metrics.json`'dan okunur.
- Beş dilimin hepsi val türevidir. weather_dev ise resmî test.txt'de olmayan ccpd_weather'dan gelir. Test görüntüsü 0'dır
  (data_manifest "Val-test arındırma"; yeni dilim §2).
- Δ(v,k) = S_genis(v,k) − S_genis(B0,k) (eşleştirilmiş, aynı seed). Tarama istatistiği Δ̄_T = ½[Δ(v,1) + Δ(v,2)]
  (Mod B sabit; Ç2/Ç3 ile aynı).

### 1.2 Birincil: ORTALAMA. İkincil: en kötü dilim (göreli)
**Seçim: birincil sinyal = 5 dilimin ortalaması (S_genis).** Gerekçe:
1. **Mutlak en kötü dilim, blur-tek sinyaline dejenere olur.** B0 10k proxy 5-seed ortalamaları: blur 0.96107,
   weather 0.97071, db 0.97536, tilt 0.98280 (§1.3 tablosu). Blur her seed'de en düşük dilimdir. `min` sinyali
   pratikte val_blur'u ölçer ve Ç3'ün dar sinyal hatasını (teşhis i) yeniden üretir.
2. **Dilim çöküşüne karşı koruma zaten dilim başına non-inferiority kuralıyla sağlanır** (§3). Ortalama, bir dilimdeki
   kaybı başka bir dilimin kazancıyla gizleyebilir. §3 korumaları bu takası her dilimde ayrı ayrı yasaklar. "En kötü
   dilim" sinyalinin sağlayacağı güvence bu şekilde ortalamanın yanına eklenmiş olur.
3. **Gürültü.** Beş dilimin ortalaması seed gürültüsünü azaltır. `min` ise yanlı ve yüksek varyanslı bir sıra
   istatistiğidir; GA uygunluğunu da süreksiz yapar. Ç1'de σ̂_Δ(S_bh) = 0.00315 idi (`k4-mod-karari.json`;
   orkestrasyon 2026-10-09 13:55). Bu, 2 dilimlik ortalamanın bile seed gürültüsüne yakın olduğunu gösterir.
4. **Süreklilik:** S_bh = ½(blur + weather) da bir ortalamaydı. Çalışmalar arası okunabilirlik korunur.

**İkincil (raporlanır, seçime girmez):** göreli en kötü dilim
`W(v,k) = min_d [S_d(v,k) − S_d(B0,k)]`, d ∈ beş dilim. Her finalist ve her tarama politikası için raporlanır.

### 1.3 B0 ve ortak başlangıç (m04) referans değerleri: 10k proxy, Ç1 koşumları (bilgi)
Kaynak: `runs/<id>/metrics.json`. B0: `20261007-170711_baseline_proxy_s1`, `20261007-175049_..._s2`,
`20261007-183444_..._s3`, `20261009-020216_..._s4`, `20261009-024454_..._s5`.
m04: `20261009-195425_B2_tune_m04_s1`, `20261009-220925_..._s2`, `20261010-061922_..._s3`, `20261010-070018_..._s4`,
`20261010-074001_..._s5`. SD = örneklem SD (n−1 = 4).

| Dilim (`*_mAP50_95`) | B0 s1..s5 | B0 ort / SD | m04 s1..s5 | m04 ort / SD |
|---|---|---|---|---|
| val | .98019 .98149 .98250 .98278 .98297 | 0.98199 / 0.00116 | .98278 .98354 .98332 .98342 .98278 | 0.98317 / 0.00036 |
| val_blur | .95826 .96200 .96240 .96161 .96106 | 0.96107 / 0.00165 | .96258 .96297 .96272 .96458 .96283 | 0.96314 / 0.00082 |
| weather_dev | .96800 .97082 .97160 .96977 .97337 | 0.97071 / 0.00201 | .97308 .97110 .97151 .97195 .97228 | 0.97198 / 0.00076 |
| val_tilt | .98137 .98266 .98355 .98276 .98367 | 0.98280 / 0.00092 | .98352 .98255 .98416 .98488 .98335 | 0.98369 / 0.00088 |
| val_db | .97418 .97592 .97601 .97502 .97567 | 0.97536 / 0.00077 | .97658 .97559 .97620 .97681 .97552 | 0.97614 / 0.00058 |
| val_olcek | — (P0'da ölçülür, §4.1) | — | — | — |

Bu tablodaki değerler bilgi amaçlıdır. Resmî eşikleri P0 betiği (§4.1) aynı run'lardan hesaplar ve
`sonuclar/c4-esikler.json`'a yazar. Ön-uçuş R (§7.2) başarısız olursa eşikler yeniden koşulan Ç4 modellerinden
hesaplanır.

---

## 2. Ölçek-uçları dilimi (`val_olcek_s0`) ve onay karşılığı (`onay_olcek_s1`)

**Amaç:** CCPD FN ("uzak ya da yakın" plaka; Xu 2018, `notlar/literatur-cipa.md` satır 216) zayıflığının val
içindeki karşılığını, test görüntüsü kullanmadan ölçmek. FN hem uzak hem yakın plakadır. Bu yüzden dilim plaka alanı
dağılımının **iki ucundan** oluşur. Kural val_db'deki "iki uç, toplam %10" kuralıyla aynı yapıdadır
(data_manifest satır 70).

| Adım | Kural (sonuçtan önce sabit) |
|---|---|
| Havuz V | Arındırılmış resmî val: 99 996 − testle sha1 bayt-özdeş 1 177 = **98 819** görüntü (data_manifest satır 47, 78) |
| Öznitelik | `alan` = 4 köşe zarfının (etiket tanımı, data_manifest "Etiket tanımı") orijinal piksel cinsinden genişlik × yükseklik değeri. Dosya adındaki köşelerden hesaplanır; model ya da görüntü okuma gerekmez |
| Eşikler | `q_alt = Q_V(0.05)`, `q_ust = Q_V(0.95)`. `numpy.quantile(..., method="linear")`, V'nin tamamı üzerinde. **Alt uç** = alan ≤ q_alt (uzak/küçük). **Üst uç** = alan ≥ q_ust (yakın/büyük). İki uç toplam ≈ %10 |
| `val_olcek_s0` (dev) | Her uçtan `sha256("0:"+yol)` sırasıyla **ilk 1000** → 2000 görüntü (diğer dev dilimleriyle aynı boyut). Hariç tutulanlar: `onay_val_blur_s1 ∪ onay_weather_s1 ∪ onay_val_s1` (onay kirlenmesin). Diğer dev dilimleriyle ve val_sec ile örtüşmeye izin verilir (data_manifest satır 73 kuralı) |
| `onay_olcek_s1` (onay) | Aynı uçlardan, her uçtan `sha256("1:"+yol)` sırasıyla **ilk 2000** → 4000 görüntü. Hariç tutulanlar: `val_olcek_s0 ∪ val_blur_s0 ∪ val_tilt_s0 ∪ val_db_s0 ∪ val_sec_s0 (⊃ val5k ⊃ proxy_val) ∪ onay_val_blur_s1 ∪ onay_weather_s1 ∪ onay_val_s1` |
| Denetimler (betik `assert`) | Her uçta aday ≥ 3000 (yoksa DUR, şefe; boyut sessizce küçültülmez). Train ile kesişim 0. Testle bayt-özdeş 0 (taze sha1). İki liste kesişimi 0. Liste sha256'ları data_manifest'e ilk Ç4 koşumundan ÖNCE yazılır |
| Betimsel rapor | q_alt, q_ust (px²). Her uçta zarf yüksekliği medyanı, `bulaniklik` medyanı, `parlaklik` medyanı. Dilimin val_blur_s0 / val_db_s0 / val_tilt_s0 ile kesişim sayıları |

- **Ö2 sonrası ölçülen (bilgi; eşik kuralı değişmedi):** q_alt = 10 985.0 px², q_ust = 52 554.6 px² (V = 98 819). Uç havuzları 4 942 / 4 941; onay dışlaması sonrası alt uç 3 003 (≥ 3000 assert geçti; pay dar). Liste sha256: val_olcek_s0 `1bba7bcb…f397`, onay_olcek_s1 `50648fa5…e860` (data_manifest "Ç4 dilimleri"). val_olcek_s0 ile val_blur_s0 arasında 398/2000 ortak görüntü (küçük plakalar daha bulanık; sinyaller kısmen örtüşür; betimsel).
- **Bilinen sınırlılık:** CCPD-Base val'in alan uçları, FN alt kümesinin uçları kadar aşırı olmayabilir. Eşikler test
  dağılımına bakılarak AYARLANMAZ.
- FN test dosya adlarından alan dağılımıyla betimsel bir karşılaştırma (model yok) yapılıp yapılmayacağı
  **ŞEF KARARI GEREKLİ** (§16-K6). Yapılırsa bu karşılaştırma eşikler mühürlendikten sonra yapılır ve hiçbir şeyi
  değiştirmez.
- Metrik anahtarı `val_olcek_mAP50_95`. Dilim, `--eval-listeler`'e `val_olcek=…/dev_val_olcek_s0.yaml` olarak eklenir.
  Eğitim değişmez; yalnız değerlendirme eklenir.

---

## 3. Korumalar: dilim başına, B2 (m04) referanslı non-inferiority + B0'a karşı genel val

### 3.1 Formül
Her dilim d ∈ {val_blur, weather_dev, val_tilt, val_db, val_olcek} için:

`alt_d = ref_d − max(k · σ_d, 0.0010)`, **k = 2**
- `ref_d` = m04'ün 5-seed ortalaması (Ç1 run'ları s1–s5 ya da §7.2 R başarısızsa Ç4 yeniden koşumları). m04, Ç4'e
  giren B2 ailesinin bilinen en iyi politikasıdır ve iki kolun ortak başlangıcıdır.
- `σ_d = √[(SD_B0,d² + SD_m04,d²)/2]`: B0 ve m04'ün 5'er seed'lik örneklem SD'lerinin havuzu (df 8). Tek bir 5-seed
  SD'den daha kararlıdır.
- Taban 0.0010: Ç1 §3 tam rejim kuralı `max(2·SD, 0.0010)` ile aynıdır.

**Genel val koruması (B0'a karşı):** `val_mAP50_95 ≥ B0 ort − 2·SD_B0` (Ç1 §3 formülü, 5 seed).
**mAP50 koruması:** her dilimde `*_mAP50 ≥ 0.990` (Ç1 §3; altı = boru hattı şüphesi → İNCELE).

Kuralın uygulanacağı ortalama:
- Tarama: s1+s2 ortalaması
- Doğrulama: s1–s3 ortalaması
- Final: s4–s13 ortalaması

**İhlal = ÖLDÜR (tarama/doğrulama) ya da TUT verilmez (final).**

### 3.2 Bilgi amaçlı eşikler (4 dilim; §1.3 değerlerinden; resmî değerleri P0 betiği yazar)
| Dilim | ref (m04 ort) | σ_d (havuz) | marj = max(2σ, 0.001) | alt sınır |
|---|---|---|---|---|
| val_blur | 0.96314 | 0.00130 | 0.00260 | 0.96054 |
| weather_dev | 0.97198 | 0.00152 | 0.00303 | 0.96895 |
| val_tilt | 0.98369 | 0.00090 | 0.00180 | 0.98189 |
| val_db | 0.97614 | 0.00068 | 0.00136 | 0.97478 |
| val_olcek | P0 | P0 | P0 | P0 |
| genel val (B0 ref) | 0.98199 (B0) | 0.00116 (B0) | 0.00231 | 0.97968 |

Not: B0'ın s1+s2 blur ortalaması (0.96013), m04 referanslı blur sınırının (0.96054) altındadır. Bu beklenen bir
durumdur: B0, blur'da m04'ten kötüdür. Kural yalnız aday politikalara uygulanır. B0 ve m04 ortak değerlendirmedir (§6.1).

### 3.3 k = 2 gerekçesi (sonuçtan önce)
- Tarama adayı 2 seed ortalamasıyla, referans 5 seed ortalamasıyla ölçülür. Eşit σ altında farkın SD'si
  σ·√(1/2 + 1/5) = 0.837σ olur.
- **Yanlış öldürme** (gerçekte referansla eşit bir politika), dilim başına Φ(−k/0.837):
  - k = 1.5 → 0.037; k = 2 → **0.0084**; k = 2.5 → 0.0014.
  - Beş dilimde (bağımsızlık varsayımıyla, üst sınır): 0.17 / **0.041** / 0.007.
- **Yakalama** (gerçek açık 3σ ise), Φ((3 − k)/0.837): k = 1.5 → 0.96; k = 2 → **0.88**; k = 2.5 → 0.73.
  4σ'lık açıkta k = 2 ile 0.99.
- σ_d ≈ 0.0007–0.0015 olduğundan 3σ ≈ 0.002–0.0045 mAP50-95 eder. Test düzeyinde A3 − B2 fn açığı −0.032 idi;
  val'deki karşılığı bilinmiyor.
- k = 2, Ç1–Ç3'ün "ort − 2·SD" kuralıyla süreklidir. k = 1.5 aileyi %17 yanlış öldürmeye taşır. k = 2.5 ise 3σ'lık
  açığın dörtte birini kaçırır.

---

## 4. P0 — kalibrasyon (seçimsiz; mühürden SONRA, taramadan ÖNCE)

### 4.1 İçerik
1. `val_olcek_s0` ve `onay_olcek_s1` kurulur (§2). Liste sha256'ları data_manifest'e yazılır.
2. Ç1'in B0 s1–s5 ve m04 s1–s5 `best.pt` dosyaları **yalnız `val_olcek_s0`'da** değerlendirilir. Ayarlar
   `rakip_kos.py` dilim çağrısıyla aynıdır (rect, FP16, batch 32, workers 4). Bu 10 modelde eğitim yoktur.
3. `sonuclar/c4-esikler.json` yazılır:
   - 5 dilim için ref_d, σ_d, alt_d
   - genel val alt sınırı
   - B0 ve m04'ün S_genis değerleri (s1–s5)
   - İNCELE ölçeği (§6.2)
   - betimsel: Ç1 Mod B koşumlarından 4-dilim kısmının σ̂_Δ'sı
4. Ön-uçuş R (§7.2) bu aşamada koşar.

### 4.2 Futility (boşa-çalışma)
- Ç2/Ç3'teki tavan-payı futility kuralı burada uygulanmaz. Rejim 10k'dır (Ç1); tavan payı zaten Ç1'de ölçülmüştü.
- Yerine şu kural konur: **P0'da `val_olcek` için B0 5-seed ortalaması ≥ 0.990 ise** (dilim doygun; ölçek uçları
  val'de zayıflık göstermiyor) → **ŞEF KARARI GEREKLİ, Ç4 duraklar.** Bu durumda dilim sinyal taşımaz ve teşhis (ii)
  val'de sınanamaz. Şef iki seçenekten birini seçer:
  - (a) S_genis 4 dilimle sürer; bu bir sapma olarak beyan edilir.
  - (b) Ç4 P0'da biter.
- 0.990 değerinin gerekçesi: mAP50-95'in ultralytics tavanı 0.995'tir (K3.5 §0). En kolay dilim val_tilt'te B0 0.983'tür.

---

## 5. Kollar ve uzay

### 5.1 Kollar
| Kol | Tanım | Ç1–Ç3'teki karşılığı |
|---|---|---|
| **B0** | ultralytics 8.4.174 varsayılanı (otoriter baseline). Yalnız referans; arama yapmaz | aynı |
| **B2'** | `Tuner._mutate(n=9, sigma=0.2)` gerçek fonksiyon (`varyantlar/B2_tune/surucu.py`). Yeni durum `varyantlar/B2_tune_c4/`, **tohum 2** (Ç1 0, Ç3 1). Geçmişin ilk iki satırı ortak değerlendirmelerdir: B0 ve m04 (Ç4'te S_genis ile, s1+s2). Uygunluk = (S_genis(B0,k) + Δ̄_T) × 1[§3 korumaları] (Ç1 §6.2 biçimi, S_genis ile) | B2 |
| **A3'** | Geri beslemeli LLM alt-ajanı (Ek E §0, §3.2 kuralları aynen: ayrı alt-ajan, araç yok, istem/yanıt sha'lı kayıt, aralık dışı → kırpma, geçersiz JSON → bir kez yeniden, sonra B0). Model `claude-opus-5-5`; her turda taze alt-ajan. İstem `istem_c4.md` (§5.4). Ortak başlangıç: m04 politikası ve m04'ün Ç4 dev metrikleri (s1+s2) istemde "başlangıç politikası" olarak verilir | A3 (Ç3) |
| ~~B1~~ | **Çıkarıldı** (§5.3) | rastgele arama |

İki arama kolu, B0 ile m04'ün ortak değerlendirmeleri dışında **6 yeni politika × {s1, s2}** değerlendirir. Kol başına
N = 8 olur (B0 ve m04 dahil). Kollar kuyrukta dönüşümlü sıralanır. Geri besleme sıralıdır: tur j'nin önerisi, tur
j−1'in iki seed sonucu okunduktan sonra üretilir.

### 5.2 Ortak uzay `arama_uzayi/3` (iki arama kolunda BİREBİR aynı)
- **32 boyut = uzay/2'nin 27 boyutu** (aynı aralık, aynı varsayılan; `arama_uzayi.py` satır 88–204) **+ B2'ye özgü 5
  yerel anahtar**: flipud [0,1] (vars. 0), bgr [0,1] (0), cutmix [0,1] (0), copy_paste [0,1] (0), close_mosaic
  (`arama_uzayi.py` satır 476–484).
- **Ç3'teki eşitsizlik:** A3 27 boyutu görüyordu (`surucu_a3.py` satır 180), B2 ise 32 anahtarı (Ek v2 §7.2 beyanı).
  Ç4'te iki kol aynı 32 boyutu arar.
- **Dinamik mosaic çizelgesi = iki boyut (basamak çizelgesi):**
  - `mosaic` ∈ [0,1]: mosaic'in açık olduğu epoch'lardaki olasılık. Uzayda zaten var.
  - `close_mosaic` ∈ {0, 1, …, **25**} tamsayı, vars. 10: son N epoch'ta mosaic, mixup, cutmix ve copy_paste kapanır.
  - Aralık Tuner'ın (0, 10) aralığından **[0, 25]'e genişletilir**. 30 epoch'luk rejimde 25, ilk 5 epoch'ta mosaic'i
    korur. Böylece arama "erken çok-ölçekli bağlam, geç temiz lokalizasyon" bölgesine ulaşabilir. Ç3'teki A3 aynı
    yöne mosaic olasılığını düşürerek gitmişti (j06 mosaic 0.1). Basamak çizelgesi bunu ölçek çeşitliliğini
    tamamen kaybetmeden ifade edebilir.
  - Üst sınır 25 [TASARIM] kararıdır. Çıpalar:
    - YOLOX, mosaic ve MixUp'ı son 15/300 epoch'ta kapatır (Ge et al. 2021, §2.1; https://ar5iv.labs.arxiv.org/html/2107.08430).
    - ultralytics varsayılanı 10/30'dur.
    - `notlar/literatur-cipa.md` satır 211 close_mosaic tuzağını not eder.
  - Aralık **ŞEF KARARI GEREKLİ** (§16-K3).
- **ultralytics desteği (kaynaktan doğrulandı):**
  - `close_mosaic` yerel olarak desteklenir. `engine/trainer.py` satır 505–508'de `epoch >= epochs − close_mosaic`
    olduğunda `_close_dataloader_mosaic()` + `train_loader.reset()` çağrılır.
  - `data/dataset.py` satır 384–394 mosaic, copy_paste, mixup ve cutmix'i 0.0'a çekip dönüşümleri yeniden kurar.
  - `rakip_kos.py` `AUG_ANAHTARLARI` içinde close_mosaic vardır (satır 52–55).
  - ek_aug zinciri close_mosaic sonrasında da kalır (`varyantlar/_ortak/test_ortak.py` satır 450,
    `test_close_mosaic_sonrasi_kalir`).
  - **Yeni kod gerekmez**; yalnız `arama_uzayi.py`'ye SURUM_3 tanımı eklenir (Ö2).
- **Doğrusal azalma YEREL DEĞİLDİR:**
  - ultralytics, mosaic olasılığını yalnız dönüşüm kurulurken okur. Epoch içi değişim kancası yalnız close
    adımındadır (trainer.py 505).
  - Doğrusal azalma için şunlar gerekir: `on_train_epoch_start` geri çağrısı, Mosaic dönüşümünün `p`'sinin
    güncellenmesi ve her epoch'ta `train_loader.reset()` (kalıcı işçi süreçleri ana süreçteki değişikliği görmez).
    Bunun RNG yalıtımı ve determinizm etkisi doğrulanmamıştır.
  - **Öneri: kullanılmasın** (basamak çizelgesi yerel ve risksiz).
  - Şef doğrusal azalmayı isterse: `varyantlar/_ortak/mosaic_cizelge.py` override → **deney-yürütücü/geliştirici
    işi** (§16-K3). Bu durumda uzaya `mosaic_azalma ∈ {basamak, dogrusal}` boyutu iki kola birden eklenir.
- **Uzay dışı (sabit):** `multi_scale`, `copy_paste_mode`, optimizer/lr/epoch (Ç1 §6.1 komutu).
- **copy_paste notu:** CCPD etiketleri bbox'tır, segment yoktur. copy_paste bu durumda etkisiz kalabilir. Eşitlik için
  uzayda tutulur ve beyan edilir.
- **Varsayılan politika (uzay/3) = B0** (close_mosaic 10, B2'ye özgü anahtarlar 0). Ö2 testi bunu bit-bit doğrular.

### 5.3 B1'in çıkarılması: Ç1–Ç3 kanıtı
- **Koruma geçme oranı:** Ç1 0/6 (orkestrasyon 2026-10-10 02:17; `k4-anytime.json` "geçerli politika oranı B1 0/6"),
  Ç2 0/6 (H2_R4: 4/6 vs 0/6), Ç3 0/6 (`k4-d2kb-istatistik.json` H3_R4 tablosu [[6,0],[0,6]]). **Toplam 0/18.**
  Üç çalışmada da B1 finalisti B0'dı.
- **Tarama Δ̄_T:** Ç3'te ortalama −0.165, en kötü −0.237 (aynı JSON). Ç1'de val 0.873–0.959 (orkestrasyon 2026-10-09).
- **Bilgisi zaten alındı:** ajan > B1 güvenilirlik testleri Ç2'de (H2_R2 Holm 0.0043) ve Ç3'te (H3_R2 0.0043, H3_R4
  0.0043) anlamlıydı.
- uzay/3 uzay/2'nin üst kümesidir. Uniform örnekleme aynı agresif politikaları üretir.
- B1'in finalisti B0 olacağından H4_B (A3' vs B0) karşılaştırması B1 finalistini de kapsar.
- 12 tarama koşumu (≈9.7 GPU-sa) tasarruf edilir. **Beyan edilir.**

### 5.4 A3' istemi (`istem_c4.md`; sha256: ac2acc64e0be18f69b907dbcc7b4bde29f53e56f7046fa015b424cb243afb573)
Ek E §3.2'deki (a)–(e) yapısı korunur. Değişenler:
- (b) uzay/3'ün 32 boyutlu tablosu (close_mosaic açıklaması dahil).
- (d) S_genis tanımı, §3 korumaları ve P0 eşikleri. B0 ve m04'ün s1–s2 dilim metrikleri (5 dilim + val).
- (f) "başlangıç politikası: m04" (tam JSON).

Yasaklı içerik (şef denetimi, `surucu_a3` yasaklı-dizgi DUR denetimi genişletilir): test, fn, challenge, CCPD2020,
HARİCİ, onay, K5, B2' sonuçları, Ç1–Ç3 sonuçları (m04'ün Ç4 dev metrikleri dışında).

---

## 6. Rejim, tarama, doğrulama, final, onay akışı

### 6.1 Rejim: 10k proxy (Ç1)
- **Komut:** Ç1 §6.1 ile birebir aynıdır (proxy_s0.yaml 10k × 30 epoch, imgsz 640, batch 16, MuSGD lr0 0.01,
  warmup_bias_lr 0, workers 4, `--preds hepsi`). Değişenler:
  - `--eval-listeler`'e `val_olcek` eklenir.
  - `--aug-json` ile politika (uzay/3) verilir.
- **Ortak değerlendirmeler** (iki arama kolunda sayaca 1. ve 2. değerlendirme olarak girer; bütçeye kol başına
  sayılmaz): B0 ve m04 için s1, s2, s3 (doğrulama gerekirse) ve s4, s5 (final) → Ç1 run'ları (R koşuluyla, §7.2).

**2k ile 10k karşılaştırması ve seçim: 10k.**

| Ölçüt | 2k (Ç2/Ç3, D2k/D2k-b) | 10k (Ç1) | Kaynak |
|---|---|---|---|
| Koşum süresi (ölçülen ort.) | ≈ 705–735 s (B0 d2kb s1–s4 704.5/702.5/704.5/721.5) | 2 542.9 s (B0 proxy s1–s5) | `runs/*/metrics.json` `toplam_sn` |
| Plan birimi (+%15 CPU payı) | ≈ 0.23 sa | **0.81 sa** | §12 |
| Aynı 70 GPU-sa'de final seed sayısı (kabaca) | ≈ 3.5× daha çok | n = 10 | — |
| Teste aktarım (Ç1–Ç3 kanıtı) | Ç2 B2 vs B0 CCPD2019 +0.0053 (Holm 0.55); Ç3 A3 vs B0 −0.0067, A3 vs B2 −0.0116 (B2 lehine anlamlı) | Ç1 B2 m04 vs B0 CCPD2019 **+0.0082 (Holm 0.036)** | `k5_istatistik.json` `aile_birincil` |
| Test düzeyinde eşleştirilmiş seed SD'si (CCPD2019 test) | 0.0063 (Ç2), 0.0061 / 0.0043 (Ç3) | **0.0033** (Ç1) | aynı |
| Test düzeyinde eşleştirilmiş SD (CCPD2020 test) | 0.0128 (Ç2), 0.0200 / 0.0286 (Ç3) | 0.0129 (Ç1) | aynı |
| Teşhis (iii) "düşük mosaic'i ödüllendirme" | şüpheli rejim | Ç3 j06 deseni bu rejimde gözlenmedi | §0.2 |

**Gerekçe:**
- 2k'nın ucuzluğu √n üzerinden güce dönüşür. Ancak test düzeyindeki SD 2k'da 10k'nın yaklaşık 1.3–1.9 katıdır
  (CCPD2019). Bu yüzden eşit bütçede güç kazancı küçüktür.
- Asıl belirleyici olan **geçerliliktir**. Teste aktarılan tek sonuç 10k'dan gelmiştir. Ç4'ün sınadığı teşhis (iii)
  2k rejiminin kendisini şüpheli kılar.
- 10k seçimi Ç1 B0 ve m04 run'larının yeniden kullanılmasına da izin verir (§7.2).

### 6.2 Tarama (Mod B sabit; Ç1 §4.1 + Ç2/Ç3)
- **Seed'ler s1, s2.** Δ̄_T = ½[Δ(v,1) + Δ(v,2)].
- **ÖLDÜR:**
  - (a) Δ̄_T ≤ 0
  - (b) §3 koruma ihlali (s1+s2 ortalaması)
  - (c) rc≠0 ya da NaN (bir kez yeniden koşulur; ikinci arıza ÖLDÜR'dür). Termal bekçinin öldürdüğü koşum teknik
    arızadır.
- **İNCELE:** Δ̄_T > 0.0094 × c, c = max(1, (0.995 − S̄_genis(B0)) / (0.995 − 0.96551)) (Ç1 varsayılanı + Ek C-1
  ölçeklemesi). §1.3'teki 4 dilimin B0 ortalaması 0.97249'dur; buna göre c = 0.763 çıkar ve alt sınır 1 uygulanır.
  val_olcek eklenince değer P0'da kesinleşir.
- **ADAY:** diğer durumlar. Kol havuzu = {m04} ∪ {6 yeni politika}. B0 Δ = 0 olduğundan (a) ile dışarıda kalır.
  İlk 2 doğrulamaya gider; eşitlikte önce koşulan öne geçer.

### 6.3 Doğrulama (s3)
- İlk 2 × s3. m04'ün s3 koşumu Ç1'de vardır (R koşuluyla).
- **TUT:** Δ(v,3) > 0 ve s1–s3 ortalamasıyla §3 korumaları geçer. Aksi hâlde ÖLDÜR.
- **Kol finalisti:** TUT'lar arasında **s1–s3 ortalaması Δ'sı en büyük** olan. Bu, Ç1 §4.2'den bir sapmadır (orada
  yalnız taze seed s3 kullanılıyordu). Gerekçe: tek seed'le seçim gürültülüdür, iki aday da aynı seçimden geçmiştir.
  Beyan edilir.
- **TUT yoksa:** kol finalisti = ortak başlangıç m04 (taramada korumaları geçtiyse), aksi hâlde B0. Ç1–Ç3'te geri
  dönüş B0'dı. Ç4'te iki kol aynı yerden başladığı için geri dönüş noktası ortak başlangıçtır. Bu bir sapmadır ve
  beyan edilir.

### 6.4 Final (Ç1–Ç3'teki E1'in yerine): taze seed s4–s13, n = 10, eşleştirilmiş
- A3' finalisti, B2' finalisti ve B0 × **s4, s5, …, s13**. Bu seed'lerin hiçbiri seçimde kullanılmadı.
- B0 s4, s5 ve m04 s4, s5 Ç1'den gelir (R koşuluyla). Yeni koşumlar: B0 s6–s13 (8), A3' finalisti 10, B2' finalisti
  10. Finalist m04 ise yeni koşum 8'dir.
- İki finalist aynı politikaysa (sha256 eşit) tek kol koşulur ve H4_A atlanır.
- Her final modeli için `best.pt` sha256'sı dondurma kaydına (`sonuclar/c4-dondurma.json`) yazılır.
- **Ç1–Ç3'ten sapma:** E1 (s4, s5) ve onay-birincil yapı burada "n = 10 taze seed + harici birincil" ile
  değiştirilmiştir. Final seed'leri seçim seed'lerinden ayrıktır. Ç1–Ç3'te ise s1–s3 seçimde kullanılıp onay
  testine dahil ediliyordu.

### 6.5 Onay (ikincil; tek sefer, kilit `KILIT_c4`, mühür `sonuclar/onay/c4/`)
- Dondurulan bütün final modelleri (30) + doğrulamaya girmiş adayların s1–s3 modelleri değerlendirilir. Kümeler:
  `onay_val_blur_s1`, `onay_weather_s1`, `onay_val_s1` (Ç1 §5) + `onay_olcek_s1` (§2).
- **S_onay3** = ⅓(onay_val_blur_s1 + onay_weather_s1 + onay_olcek_s1). Genel koruma `onay_val_s1`'dir.
- **Beyan:** onay kümeleri Ç1–Ç3'te seçimde hiç kullanılmadı. Ancak her çalışmanın son değerlendirmesinde kullanıldılar
  ve sonuçları görüldü. Ç4'te bu yüzden ikinciller. `onay_olcek_s1` ise yenidir.

---

## 7. Kademeli koşum (M8): duman → ön-uçuş → tam

### 7.1 Duman (aşama 1)
| # | Koşum | Kapı (beklenti.json, mekanik) |
|---|---|---|
| D1 | uzay/3 uç politikası: mosaic 1.0, close_mosaic 2, flipud 0.5, bgr 0.1, cutmix 0.2, copy_paste 0.1, ek_aug'un 8 grubunun hepsi p 0.5; 3 epoch, küçük fraction (Ç1 duman biçimi) | rc=0; NaN yok; eğitim günlüğünde close_mosaic olayı epoch 1'de (= 3 − 2); `ek_aug.json` "etkin" = 8 grup; `args.yaml`'da close_mosaic/flipud/bgr/cutmix/copy_paste politikayla aynı; `metrics.json`'da `val_olcek_mAP50_95` var; `test_`, `onay_`, `harici_` önekli anahtar YOK |
| D2 | A3' istem üretimi (GPU'suz): tur-1 istemi + yasaklı-dizgi denetimi | yasaklı dizgi 0; sha kaydı |
| D3 | HARİCİ kuru denetimi (GPU'suz, **model çıkarımı YOK**) | dosya sayısı = §11.1 n; etiket ayrıştırma hatası 0; liste sha256 = §11.1; `rakip_kos` harici kilidi (`--val`/`--eval-listeler` içinde harici yolu → SystemExit) sınanmış |

### 7.2 Ön-uçuş (aşama 2): R kuralı + süre ölçümü
- **R:** B0 s1, Ç4 koşullarında yeniden koşulur. Bu koşullar şunlardır: sürücü 617.42 (orkestrasyon 2026-10-11 15:20),
  turbo kapalı (2026-10-12 15:25), Ç1 ile aynı komut.
- **Beklenti E (durdurucu):** val_mAP50_95 ∈ [0.97737, 0.98661] (B0 5-seed ort ± 4·SD). Dışındaysa → kuyruk DURUR;
  boru hattı teşhisi yapılır.
- **Yeniden kullanım kuralı (durdurucu değildir, karar verir):**
  - |val_mAP50_95 − 0.98019| ≤ 0.0005 VE |S_bh − 0.96313| ≤ 0.0010 ise Ç1 B0 s1–s5 ve m04 s1–s5 run'ları yeniden
    kullanılır.
  - Aksi hâlde gereken bütün seed'ler Ç4'te yeniden koşulur: B0 s2–s5 ve m04 s1–s5, en fazla 9 koşum. Bu koşumlar
    §12 düşme sırasının D1'iyle karşılanır.
  - Toleransların gerekçesi: 0.0005 ≈ 0.43 × SD_B0(val); 0.0010 ≈ 0.48 × σ(S_bh) = 0.00209 (Ç1 §1).
- **Süre:** `toplam_sn` kaydedilir. Ölçülen u_ölç > 0.95 sa ise §12 maliyet kuralı çalışır.

### 7.3 Tam (aşama 3)
- Kuyruklar `c4-tur1..6` (her tur = A3' j + B2' m × s1+s2), `c4-dogrulama`, `c4-final`.
- Her turun sonunda mekanik kapı:
  - rc, NaN, val_mAP50 ≥ 0.5
  - 5 dilim anahtarı var
  - test/onay/harici anahtarı yok
  - `ek_aug.json` "etkin" = politika
  - `args.yaml` close_mosaic = politika
  - komutta `onay_` ve harici yolu yok
  - alt küme sha'sı = proxy_train_s0 (`7016b7c1…5bb5`)
- **Politika etkisiyle düşük kalan val_mAP50_95 durdurucu değildir.** Bu karar kuralıdır (§6.2), boru hattı ihlali
  değildir.
- Beklenti dosyaları (`kuyruk/c4-*.beklenti.json`) ilgili kuyruk yazılırken ve koşumdan ÖNCE yazılır. Sonradan
  yazılan beklenti geçersizdir.

---

## 8. İstatistik

### 8.1 Birincil aile (Holm–Bonferroni, aile α = 0.05, iki yönlü), metrik HARİCİ mAP50-95
- **H4_A** (`H10.md`): D_k = HARİCİ(A3' finalisti, k) − HARİCİ(B2' finalisti, k), k = 4..13. Eşleştirilmiş t, n = 10,
  df 9.
- **H4_B** (`H11.md`): D_k = HARİCİ(A3' finalisti, k) − HARİCİ(B0, k), aynı test.
- **Anlamlı:** Holm p < 0.05 VE |D̄| ≥ m4, m4 = max(SD_B0,HARİCİ (10 seed), 0.0021) (Ç2/Ç3 m tanımının HARİCİ
  karşılığı; yalnız B0'dan hesaplanır).
- **Atlama:**
  - İki taraf aynı politikaya çözülürse (sha256) test atlanır. Holm m, yapılan test sayısıdır (Ç2 ve K5 uygulamasıyla
    aynı).
  - A3' finalisti B0 ise H4_B atlanır.
- **HARİCİ birden çok setten oluşursa:** birincil metrik setlerin ağırlıksız ortalama mAP50-95'idir; set başına
  sonuçlar betimseldir (**ŞEF KARARI GEREKLİ**, §16-K1).
- **Destekleyici (betimsel):** görüntü düzeyinde eşleştirilmiş bootstrap %95 GA (2000 örnek, model çifti başına),
  Wilcoxon işaretli sıra.

### 8.2 İkincil aileler (her biri ayrı Holm)
- **İ1 (val-onay):** H4_A', H4_B': aynı çiftler, S_onay3 üzerinde, n = 10, eşleştirilmiş t.
- **İ2 (güvenilirlik, tek yönlü, Ek E §5.2 biçimi):**
  - R1: tarama Δ̄_T ortalaması A3' > B2' (tam permütasyon, 6 vs 6; ortak m04/B0 hariç)
  - R2: koruma-geçme oranı A3' > B2' (Fisher)
- **Betimsel (düzeltilmemiş, kanıt değil):**
  - CCPD2019 test hepsi + 6 alt küme ve CCPD2020 test (§0.2-1)
  - dilim başına Δ, W(v,k) (§1.2)
  - anytime eğrisi (kesit 5 ve son)
  - seçilen mosaic/close_mosaic değerleri
  - ablasyon (§8.4)
  - mekanizma ayrıştırması (Ç1 §8.3 betiği: ortalama IoU, kusursuz-sıralama mAP, küçük plaka IoU'su)

### 8.3 Çoklu karşılaştırma ve seçim iyimserliği
- Tarama ve doğrulama seçimdir; p-değeri raporlanmaz.
- Final seed'leri (s4–s13) ve HARİCİ seçimden bağımsız olduğu için birincil testte seçim iyimserliği yapısal olarak
  kapanır.
- Her finalist için ölçülen küçülme raporlanır: Δ̄_T(s1,s2) − Δ̄_final(s4–s13) (val, S_genis).

### 8.4 İkincil ablasyon: sıcak başlangıçsız A3' ("A3'-soğuk"); düşme sırasında İLK düşen
- A3' ile aynı prosedür ve aynı istem uygulanır. Tek fark: istemde m04 yoktur; başlangıç politikası B0'dır.
- 6 politika × {s1, s2}, yalnız tarama. Doğrulama, final ve test yoktur.
- Rapor: anytime eğrisi ve Δ̄_T dağılımının A3' ile karşılaştırması (permütasyon, betimsel).
- Soru: A3'nin aramadaki konumu sıcak başlangıçtan mı geliyor?
- Kart açılmaz. Bu bölüm ön-kayıttır. Koşulursa sonuç §13 çıkışını değiştirmez.

---

## 9. Bilgi akışı (Ç1 §10'un Ç4 uyarlaması)

| Bilgi | A3' | A3'-soğuk | B2' sürücüsü | Şef |
|---|---|---|---|---|
| K3.5 hata analizi (`hata-analizi.md`, sha bc1ca53d…) | görür | görür | — | görür |
| uzay/3 tablosu, S_genis, §3 korumaları, P0 eşikleri | görür | görür | uygunluk skaleri | görür |
| B0 s1–s2 dilim metrikleri | görür | görür | geçmişin 1. satırı | görür |
| m04 politikası + Ç4 s1–s2 dilim metrikleri | görür | **görmez** | geçmişin 2. satırı | görür |
| Kendi kolunun önceki politikaları + s1–s2 metrikleri | görür | görür | skaler uygunluk | görür |
| Diğer kolun sonuçları | görmez | görmez | görmez | görür, aktarmaz |
| Ç1–Ç3 sonuçları (m04 dışında), K5 test, alt-küme bulguları, CCPD2020 | **asla** | **asla** | **asla** | gördü (beyan §0.2) |
| Onay dilimleri, HARİCİ | **asla** | **asla** | **asla** | onayı bir kez, HARİCİ'yi bir kez (§11) |

**Denetim (şef):**
- Kart ve Ek F mtime < ilk Ç4 koşumu.
- Her `metrics.json`'da `test_`, `onay_`, `harici_` öneki yok (Grep).
- İstemlerde yasaklı dizgi yok; istem/yanıt sha kayıtları `varyantlar/A3_llm/turlar_c4/` altında.

---

## 10. Tek değişken ilkesi: Ç3 → Ç4 farkları (açık beyan)

| # | Bileşen | Ç3 | Ç4 |
|---|---|---|---|
| 1 | Seçim sinyali | S_bh = ½(blur + weather) | S_genis = 5 dilim ortalaması (+ yeni val_olcek) |
| 2 | Korumalar | val, tilt, db; B0 − 2·SD | 5 dilim, m04 referanslı non-inferiority + B0 referanslı genel val |
| 3 | Rejim | D2k-b (2k × 30, alt küme tohumu 1) | 10k × 30 (Ç1 proxy) |
| 4 | Başlangıç | iki kol B0'dan | iki kol ortak m04 sıcak başlangıçtan |
| 5 | Uzay | A3 27 boyut, B2 32 anahtar (close_mosaic 0–10) | iki kol 32 boyut, close_mosaic 0–25 |
| 6 | Kollar | A3, B1, B2, B0 | A3', B2', B0 |
| 7 | Birincil değerlendirme | onay S_onay, n = 5, seçim seed'leri dahil | HARİCİ test, n = 10, taze seed |
| 8 | B2 tohumu | 1 | 2 |
| 9 | Donanım | sürücü 617.42, turbo açık | sürücü 617.42, turbo kapalı (CPU ≈ %20 yavaş; orkestrasyon 2026-10-12) |

- **Sonuç:** Ç3 ile Ç4 arasındaki herhangi bir fark (ör. "A3 testte kaybetti, A3' kazandı") tek bir bileşene
  atfedilemez. Makalede böyle yazılmaz.
- **Ç4 İÇİNDE** A3' ile B2' arasındaki tek fark öneri mekanizmasıdır (LLM akıl yürütmesi + K3.5 önbilgisi vs
  Tuner._mutate). Sinyal, uzay, korumalar, başlangıç, değerlendirme sayısı, seed'ler, rejim ve donanım aynıdır.
- K3.5 önbilgisi yöntemin parçasıdır (Ç1 §9.4).
- Sıcak başlangıcın etkisi yalnız §8.4 ablasyonuyla, betimsel olarak, A3' içinde ölçülür.

---

## 11. HARİCİ test: kilit ve açılış prosedürü

### 11.1 Set tanımı (Ö1; mühürden ÖNCE doldurulur)
| Alan | Değer |
|---|---|
| Ad / sürüm | **CRPD test** (Chinese Road Plate Dataset; Gong ve ark., JVCIR 86:103541, 2022; arXiv 2205.03582). Birincil küme `crpd_test` = single ∪ double ∪ multi |
| Kaynak URL, erişim tarihi | github.com/yxgong0/CRPD, pin `0999f83dc9c13bac55bb573f710ff5fbdd45d6f7`; resmî Google Drive bağlantıları; erişim 2026-10-12 (`scripts/veri_indir_crpd.py`, yalnız test üyeleri, CRC32) |
| Lisans (araştırma kullanımı) | Depoda lisans dosyası yok. README yalnız atıf istiyor; form ya da onay gerekmiyor. Kullanım: yalnız araştırma amaçlı değerlendirme; görüntüler yeniden dağıtılmaz; makalede CRPD görüntüsü basılmaz. Risk olarak beyan edilir (kullanıcı Ç4 için şefe tam yetki verdi; bildirildi) |
| Görüntü sayısı n, plaka sayısı | `crpd_test` **2 502 görüntü / 4 356 plaka** (single 1 067/1 067, double 1 101/2 202, multi 334/1 087). Çözünürlük 1920×1080 (1 870) ve 1600×1200 (632) |
| Liste sha256 (`data/splits/harici_crpd.json`) | crpd_test `b10ef36f…dc82`; yaml `KILITLI_crpd_test.yaml` `31eb9051…c526` (alt küme sha'ları JSON'da) |
| Etiket dönüşümü | Tek sınıf; 4 köşenin eksen-hizalı zarfı (CCPD ile AYNI kural; `ccpd_to_yolo.py`'den import). `test_crpd_to_yolo.py` 48/48; bağımsız yeniden hesapla 8 712 satırda uyumsuzluk 0 |
| CCPD2019/2020 ile kesişim | Bayt-özdeş 0. Aynı plaka dizisi 0. 720×1160 biçimi 0. dHash ≤ 4 kuralıyla 5 görüntü çıkarıldı (büyük olasılıkla yanlış pozitif; kilit nedeniyle görsel teyit yok; muhafazakâr yön) |

### 11.1b Değerlendirme çözünürlüğü ve küme kararları (ŞEF, mühürden ÖNCE; yalnız etiket istatistiğine dayanır, model çıktısı YOK)
Kaynak: `data/splits/crpd_istatistik.json` (yalnız etiket ve başlık boyutu).
- **Ölçek kayması:** 640 girişte plaka yüksekliği medyanı CRPD'de 13.2 px, CCPD2019 train'de 55.2 px (p10 38.6). CRPD
  plakalarının %94.3'ü COCO-küçük sınıfında; %100'ü CCPD train alanının p5 değerinin altında.
- **Birincil imgsz = 1920** (CRPD'nin yerel uzun kenarı; 1920×1080 görüntüler yeniden ölçeklenmez). Bu çözünürlükte medyan
  plaka yüksekliği ≈ 13.2 × 3 = 39.6 px olur ve CCPD train dağılımının içine (p10 = 38.6 px) düşer. Gerekçe: test,
  eğitim dağılımının kapsamadığı bir ölçek boşluğunu değil, harici sahne ve kamera genellemesini ölçmelidir. Karar
  modelden bağımsızdır ve bütün kollara aynı uygulanır. rect, FP16; bellek yetmezse batch düşürülür (sonucu değiştirmez).
- **İkincil (betimsel) imgsz = 640:** eğitim çözünürlüğü; mutlak değerleri ve kol farklarını raporlanır, kanıt değildir.
- **Birincil küme:** `crpd_test` (2 502). Alt kümeler (single, double, multi) betimseldir.
- **Bootstrap GA:** görüntü değil, dosya adı önek grubu (7 grup) düzeyinde yeniden örnekleme (kümelenme; 35 yakın çift).
  Bu yalnız betimsel GA'ya uygulanır; birincil test seed düzeyindeki eşleştirilmiş t'dir (§8.1).
- **Bilgilendiricilik ölçütü (yorum kuralı, karar değiştirmez):** B0'ın 10 seed ortalaması HARİCİ mAP50 (imgsz 1920)
  < 0.50 ise HARİCİ "alan dışı, düşük bilgilendiricilik" olarak etiketlenir. Birincil sonuç yine raporlanır, ancak
  bir anlamsızlık "saptanmadı" diye yazılır, "etki yok" diye yazılmaz (§14 okuma 2).
- **Büyük-plaka ucu** HARİCİ'de sınanamaz (CRPD'de büyük plaka yok). Beyan edilir.
- **Ön-uçuş (bellek):** imgsz 1920 bellek ve süre sınaması HARİCİ ile değil, bir CCPD val görüntüsüyle yapılır.
- Ad eşlemesi: §11.2'deki `KILITLI_harici.yaml` yer tutucusu = `KILITLI_crpd_test.yaml` (takma ad oluşturulmaz).

**Kurallar:**
- HARİCİ'ye mühürden önce ve açılıştan önce **hiçbir model uygulanmaz**. Duman D3 yalnız kuru denetimdir.
- Etiket konvansiyonu farkı mutlak mAP50-95'i düşürebilir. Bu fark bütün kollara eşit uygulanır (eşleştirilmiş tasarım).

### 11.2 Kilit
- `rakip_kos.py` test kilidi HARİCİ yollarını da kapsar. Gerekli düzeltme deney-geliştirici işidir (Ö2 ile birlikte).
- Mevcut rakip_kos CRPD'yi değiştirilmeden de reddediyor: 12/12 RED. Ancak `--test-kilidi-ac` bayrağı CRPD'yi de
  açıyor. Karar: CRPD için **ayrı bir harici kilit** konur. rakip_kos bu seti hiçbir bayrakla değerlendirmez; set
  yalnız `harici_degerlendir.py --ac` ile, `KILIT_c4` alındıktan sonra açılır
  (`notlar/c4-harici-test-kilit-onerisi.md` diff'i).
- Kurulum yaml'ı `KILITLI_harici.yaml` adını taşır (Ek D CCPD2020 düzeniyle aynı).

### 11.3 Açılış (tek sefer)
1. Ön-koşul: `sonuclar/c4-dondurma.json` yazılmış olmalıdır (30 final modeli + best.pt sha256). Şef dondurma
   listesini Ek F §6.4 ile karşılaştırır.
2. `harici_degerlendir.py --ac` çalıştırılır:
   - `sonuclar/harici/KILIT_c4.json` O_EXCL ile alınır.
   - Ön-uçuş: B0 s1 val_blur_s0 yeniden hesabı 0.95826'ya |fark| ≤ 1e-6 olmalıdır (Ç1 §5).
   - Her model bir kez değerlendirilir. Ayarlar §11.1b'ye göredir: birincil imgsz 1920, ikincil (betimsel) imgsz 640; rect, FP16; batch bellek yetmezse yarıya düşer (sonucu değiştirmez).
   - `sonuclar/harici/MUHUR.json` yazılır (çıktı sha256 + zaman).
3. Kesintide yalnız eksik modeller değerlendirilir. Tamamlanmış model yeniden değerlendirilmez. Kesinti günlüğe
   yazılır.
4. İstatistik betiği §8.1'i mekanik olarak uygular (`sonuclar/harici/c4_istatistik.json`).
5. Ardından CCPD2019/2020 test betimsel değerlendirmesi ayrı kilitle yapılır (`sonuclar/test/KILIT_c4.json`;
   bütçe D2).
6. **Hiçbir HARİCİ sonucu seçimi, finalisti, kartı ya da §13 çıkışını değiştirmez.** Açılıştan sonra yeni arama
   yapılmaz (D1).

### 11.4 Görülmemiş kadar iyi (HARİCİ)
- |D̄| > **0.030** → İNCELE: sızıntı, etiket ve boru hattı denetimi. Sonuç değiştirilmez, denetim raporu eklenir.
- Gerekçe: literatürdeki en büyük LLM-güdümlü YOLO kazancı +2.0 mAP puanıdır (Yu & Zutty, GECCO '25, KITTI;
  `literatur-cipa.md` satır 175). 1.5 × 0.020 = 0.030.

---

## 12. Bütçe ve düşme sırası

### 12.1 Birim maliyetler (ölçülen + %15 pay; CPU 2026-10-12'den beri ≈ %20 yavaş)
| Birim | Ölçülen | Kaynak | Plan (×1.15) |
|---|---|---|---|
| 10k proxy koşumu (B0) | 2 542.9 s = 0.706 sa (s1–s5: 2614.1, 2631.8, 2468.6, 2555.0, 2445.2) | `runs/*baseline_proxy_s*/metrics.json` | **0.81 sa** |
| (bilgi) Ç1 B2 koşumları, 16 adet | 2 413.3 s = 0.670 sa | `runs/*B2_tune_m0*_s*` (10k) | — |
| (bilgi) Ç1 kart koşumları, 14 adet | 2 430.9 s = 0.675 sa | `runs/H0*_s*` (10k) | — |
| (bilgi) Ç1 B1 koşumları, 12 adet (yoğun ek_aug) | 3 059.1 s = 0.850 sa; en uzun 3 975.7 s | `runs/B1_rs_k0*_s*` | — |
| Duman | 333.2 s (`baseline_duman_s1`) | runs | 0.11 sa |
| CCPD2019 + CCPD2020 test / model | 23 574 s / 39 model = 604 s | orkestrasyon 2026-10-12 08:30 | 0.193 sa |
| Onay / model | 1 485 s / 19 = 78 s (+ onay_olcek ≈ 24 s) | orkestrasyon 2026-10-10 08:45 | 0.033 sa |
| HARİCİ / model | CRPD 2 502 görüntü: imgsz 1920 (≈9× piksel; ≈170/9 ≈ 19 img/s varsayımı → ≈132 s) + imgsz 640 betimsel (≈15 s) | Ö1 + §11.1b; ön-uçuşta CCPD val görüntüsüyle ölçülür | 0.045 sa |

- Plan birimi B0 ortalamasıdır. Bu ortalama Ç1'in B2 ve kart koşumlarından büyüktür, dolayısıyla temkinlidir.
- **Risk:** arama kolları B1 benzeri yoğun ek_aug politikaları önerirse koşum başına 1.0–1.27 sa'e çıkılabilir.
- **Risk:** CPU tamamen darboğazsa yavaşlama +%25 (1/0.8) olur ve %15 payı aşar. İkisi de §12.3 maliyet kuralıyla
  yönetilir.

### 12.2 Plan
| Kalem | Adet | Birim | GPU-sa |
|---|---|---|---|
| Duman D1 (+ yedek) | 2 | 0.11 | 0.2 |
| Ön-uçuş R: B0 s1 yeniden koşum | 1 | 0.81 | 0.8 |
| P0: val_olcek değerlendirmesi (B0 + m04 × 5) | 10 | ≈0.01 | 0.1 |
| Tarama A3' (6 × 2) | 12 | 0.81 | 9.7 |
| Tarama B2' (6 × 2) | 12 | 0.81 | 9.7 |
| Doğrulama (kol başına ≤ 2 × s3) | ≤ 4 | 0.81 | 3.2 |
| Final A3' finalisti s4–s13 | 10 | 0.81 | 8.1 |
| Final B2' finalisti s4–s13 | 10 | 0.81 | 8.1 |
| Final B0 s6–s13 | 8 | 0.81 | 6.5 |
| HARİCİ değerlendirmesi (30 model × 1920 + 640) | 30 | 0.045 | 1.4 |
| Onay, ikincil (≈ 30 model) | 30 | 0.033 | 1.0 |
| **Zorunlu ara toplam** | | | **48.8** |
| Teknik arıza rezervi (2 koşum) | 2 | 0.81 | 1.6 |
| CCPD2019/2020 test betimsel (yeni ≤ 26 model; B0/m04 s4–s5 K5'te var) | 26 | 0.193 | 5.0 |
| Ablasyon A3'-soğuk (6 × 2) | 12 | 0.81 | 9.7 |
| **Toplam plan** | | | **65.1** |
| Rezerv (tavan 70) | | | 4.9 |
| Koşullu: R başarısız → B0 s2–s5 + m04 s1–s5 yeniden | ≤ 9 | 0.81 | ≤ 7.3 (D1 düşer → toplam ≈ 62.0) |

### 12.3 Düşme sırası (yalnız bütçeye bağlı, sonuçtan bağımsız; önce D1 düşer)
| Sıra | Düşen kalem | Kazanç (sa) | Etkisi |
|---|---|---|---|
| **D1** | İkincil ablasyon A3'-soğuk (§8.4) | 9.7 | sıcak başlangıç etkisi ölçülmez |
| D2 | CCPD2019/2020 test betimsel değerlendirmesi | 5.0 | yalnız betimsel kayıp |
| D3 | Onay, ikincil aile İ1 | 1.0 | val-onay teyidi yok |
| D4 | Doğrulama s3 (finalist = tarama birincisi; ADAY yoksa §6.3 geri dönüşü) | 3.2 | finalist seçimi tek aşamalı |
| D5 | Final n 10 → 8 (s4–s11), üç kolda eşit | 4.9 | MDE × ≈ 1.17 (§14) |

- **Hiçbir koşulda düşmeyenler:** tarama eşitliği (6 × 2 / kol), HARİCİ, birincil aile.
- **Tetikleyici 1 (maliyet kuralı):** tur 1'in 4 koşumunun ölçülen ortalaması u_ölç ile §12.2 yeniden hesaplanır.
  Projeksiyon 70'i aşarsa D1'den başlayarak, projeksiyon ≤ 70 olana dek kalemler düşer.
  u_ölç > 0.95 sa ise D1 kendiliğinden düşer.
- **Tetikleyici 2:** her aşama sonunda 70 − harcanan − kalan zorunlu plan < 0 ise sıradaki kalem düşer.
- Düşen kalem `orkestrasyon_durumu.md`'ye ve makaleye yazılır.

---

## 13. Durma kuralı (bağlayıcı)
- **Ç4 son çalışmadır. Ç5 yoktur.**
- Ç4'ün sonucu ne olursa olsun K5 çıkışı Ç4 sonucuna göre yazılır. Olası sonuçlar:
  - H4_A ve/veya H4_B destekli
  - desteksiz
  - atlandı
  - bütçe nedeniyle kısaltıldı
- Ç4'ten sonra şunlar yapılmaz: yeni arama, yeni sinyal, yeni dilim, yeni rejim, ek seed ile "kurtarma", HARİCİ'ye
  göre yeniden seçim.
- Kullanıcı ileride yeni bir çalışma isterse bu, bu projenin ön-kayıtlı zinciri dışında yeni bir proje olarak beyan
  edilir.
- Bütçe tavanına (70 GPU-sa) ulaşılırsa o ana dek uygulanmış düşme sırasıyla K5'e geçilir.
- Bütün çalışmalar (Ç1–Ç4) raporlanır. Makalede "ajan" iddiası her çalışmada o çalışmanın ajanına aittir (Ek E §5.3).

## 14. Güç analizi

**Yöntem:** eşleştirilmiş t (iki yönlü), güç 0.80. Saptanabilir en küçük etki MDE = d_z · SD_D.

d_z yaklaşığı = (t_{1−α/2, n−1} + t_{0.80, n−1}) / √n (normal-yaklaşık merkezsiz t; G*Power değerleriyle ±%3):

| n | α = 0.05 | α = 0.025 (Holm ilk adım, m = 2) |
|---|---|---|
| 10 | 0.995 | 1.128 |
| 8 (D5) | 1.153 | 1.321 |
| 5 (Ç1–Ç3) | 1.662 | — |

SD_D kaynakları: test düzeyinde eşleştirilmiş seed SD'leri (`k5_istatistik.json` `aile_birincil`, alan `sd`).
HARİCİ'nin SD'si bilinmiyor. Senaryo olarak iki K5 kümesi kullanılır: CCPD2019 test (alan içi) ve CCPD2020 test (alan
dışı, n = 5 006).

| Senaryo (kaynak) | SD_D | MDE n=10, α .05 / .025 | MDE n=8, α .05 / .025 |
|---|---|---|---|
| Ç1 10k, B2 vs B0, CCPD2019 test | 0.00331 | 0.0033 / 0.0037 | 0.0038 / 0.0044 |
| Ç3, A3 vs B2, CCPD2019 test | 0.00432 | 0.0043 / 0.0049 | 0.0050 / 0.0057 |
| Ç3, A3 vs B0, CCPD2019 test | 0.00611 | 0.0061 / 0.0069 | 0.0070 / 0.0081 |
| Ç1 10k, B2 vs B0, CCPD2020 test | 0.01289 | 0.0128 / 0.0145 | 0.0149 / 0.0170 |
| Ç3, A3 vs B2, CCPD2020 test | 0.02855 | 0.0284 / 0.0322 | 0.0329 / 0.0377 |

**Okuma:**
1. HARİCİ, CCPD2019 testi gibi davranırsa n = 10 ile ≈ 0.004–0.007'lik etkiler saptanabilir. Ç1'in m04 − B0 etkisi
   (+0.0082) bu aralığın üstündedir.
2. HARİCİ, CCPD2020 gibi alan dışıysa MDE ≈ 0.013–0.032 olur. Bu, Ç1–Ç3'te görülen her test etkisinden büyüktür. **Bu
   durumda birincil testin gücü yetersizdir ve sonuç "saptanmadı" olarak raporlanır; "etki yok" olarak raporlanmaz.**
3. n = 10, n = 5'e göre MDE'yi ≈ 1.67 kat küçültür.
4. Bu sayılar önceden hesaplanmıştır. Gerçekleşen SD_D ve post-hoc MDE ayrıca raporlanır, ancak karar kuralı
   değişmez.

## 15. Öldürme kuralları (çalışma düzeyi)
| Tetik | Sonuç |
|---|---|
| §0.3 ön-şartlarından biri eksik | Ç4 başlamaz |
| Ön-uçuş E ihlali (B0 s1 val ∉ [0.97737, 0.98661]) | kuyruk DURUR → teşhis → duman'dan `c4-v2` |
| P0 val_olcek doygun (B0 ort ≥ 0.990) | Ç4 duraklar, ŞEF KARARI (§4.2) |
| Bir koşumda ikinci teknik arıza | o politika ÖLDÜR (her kolda aynı kural) |
| A3' alt-ajanı iki kez geçersiz JSON üretir | o tur B0'a düşer ve sayaca girer (Ek E §0) |
| Tarama/doğrulama/final §3 kuralları | §6.2–§6.4 |
| Bütçe tavanı | §12.3, sonra §13 |
| HARİCİ |D̄| > 0.030 | İNCELE (denetim). Sonuç değişmez |

## 16. Sapma beyanları ve açık noktalar

### 16.1 Sapma beyanları (makaleye girer)
1. Tasarım, test görüldükten sonra K5 alt-küme analizinden esinlenmiştir (§0.2-1). CCPD testleri Ç4 için betimseldir.
2. Ortak sıcak başlangıç m04, test bilgisiyle seçilmiştir (§0.2-2).
3. Ç1–Ç3'teki E1 ve onay-birincil yapısı → n = 10 taze seed + HARİCİ birincil (§6.4). Onay ikincildir.
4. Finalist seçimi s1–s3 ortalamasıyla yapılır; TUT yoksa geri dönüş m04'tür (§6.3).
5. B1 çıkarıldı (§5.3).
6. Ç1 run'ları farklı sürücü/CPU koşullarında koşulmuştu. Yeniden kullanım R kuralına bağlıdır (§7.2).
7. konu.md K1 "final rejimi: tam eğitim 3 seed" Ç4'te uygulanmaz. Ç4'ün final modelleri 10k proxy modelleridir ve
   tam rejim koşulmaz (bütçe).
8. Toplam proje bütçesi Ek E'nin 125 GPU-sa tavanını aşar (Ö4, kullanıcı onayı).
9. Termal bekçinin askıya alması yalnız duvar saatini etkiler. Ç4 süreleri Ç1–Ç3 süreleriyle birebir kıyaslanmaz
   (orkestrasyon 2026-10-12).
10. Ç3'te A3 ile B2'nin uzayları 27'ye 32 boyuttu. Ç4'te 32'ye 32 ve close_mosaic aralığı genişletildi (§5.2).

### 16.2 ŞEF KARARI GEREKLİ
| # | Konu | Taslaktaki öneri |
|---|---|---|
| K1 | HARİCİ birden çok setse birincil metrik | setlerin ağırlıksız ortalaması; set başına betimsel |
| K2 | Sıcak başlangıç olarak hangi m04: Ç1 `B2_tune_m04` (10k; teste aktarılan) mı, Ç3 `B2_tune_d2kb_m04` (2k; A3'ün testte kaybettiği) mı? | **Ç1 m04** (rejim uyumu, 5 seed 10k run'ı mevcut, teste aktarılan tek politika) |
| K3 | close_mosaic aralığı [0, 25] ve doğrusal azalmanın uzay dışında tutulması | [0, 25], yalnız basamak. Doğrusal azalma istenirse override → deney-yürütücü/geliştirici işi |
| K4 | Ön-uçuş R toleransları (0.0005 / 0.0010) ve başarısızlıkta Ç1 run'larının tamamen yenilenmesi | önerildiği gibi |
| K5 | P0 futility eşiği (val_olcek B0 ort ≥ 0.990) ve sonrasındaki (a)/(b) seçimi | önerildiği gibi; (a)/(b) o an şefte |
| K6 | FN test dosya adlarından alan dağılımının betimsel karşılaştırması (model yok, eşik mühründen sonra) | yapılmaması önerilir (test-temaslı tasarım izlenimini artırır); yapılırsa yalnız betimsel |
| K7 | Kuantiller 5/95 (toplam %10; val_db ile aynı) mı, 10/90 mı | 5/95 |
| K8 | Toplam GPU tavanının ≥ 152'ye çıkarılması | kullanıcıya sorulmalı (Ö4) |

### 16.3 ŞEF KARARLARI (2026-10-12, şef denetimi; mühürden ÖNCE)
- **K1:** Kabul. HARİCİ birden çok setse birincil = setlerin ağırlıksız ortalama mAP50-95; set başına sonuçlar betimsel.
- **K2:** Kabul. Ortak sıcak başlangıç = **Ç1 `B2_tune_m04`** (10k).
- **K3:** Kabul. close_mosaic ∈ [0, 25] tamsayı, yalnız basamak çizelgesi. Doğrusal azalma uzay dışında tutulur
  (determinizm etkisi doğrulanmamış; yerleşik olmayan kod riski). Makalede "dinamik" = epoch'a bağlı basamak çizelgesi
  olarak tanımlanır.
- **K4:** Kabul (0.0005 / 0.0010; başarısızlıkta Ç1 run'ları yenilenir).
- **K5:** Kabul. Doygunlukta karar o an şefte; gerekçesiyle günlüğe yazılır.
- **K6:** **YAPILMAZ.** Test-temaslı tasarım izlenimini artırır.
- **K7:** Kabul. Kuantiller 5/95.
- **K8:** **KULLANICI ONAYLADI** (2026-10-12, sohbet: "bana bildirimi verirsin ama ne gerekiyorsa hepsini kendin
  ayarlarsın sorun yok"). Bu onay, 70 GPU-sa'lik Ç4 tavanının ve bildirilen ≈2.5–3 günlük laptop süresinin ardından
  verildi. Ç4 tavanı 70 GPU-sa; toplam proje tavanı 125'ten 195'e çıkar (harcanan ≈ 81.5 + 70 + pay). Ö4 kapandı.
- **Ek kural Ş1 (H4_B yorum sınırı; şef denetiminde eklendi):** A3' finalisti ortak başlangıç m04'e çözülürse (sha256
  eşit; §6.3 geri dönüşü), H4_B **koşulur ve raporlanır, ama ajan kanıtı SAYILMAZ.** Bu durumda sonuç "ortak başlangıç
  (B2'nin Ç1'de bulduğu m04) vs B0" diye etiketlenir. A3' finalisti m04'ten farklı olsa da H4_B'nin olumlu sonucu tek
  başına "ajan ayarlayıcıdan iyidir" iddiasını desteklemez. Ajanın klasik ayarlayıcıya göre katkısı iddiası
  **yalnız H4_A** ile sınanır. Makalede bu ayrım açıkça yazılır.
- **Ek kural Ş2 (termal):** Termal bekçinin askıya alması koşumu geçersiz kılmaz. Bekçinin öldürdüğü koşum teknik arızadır
  (§6.2-c): aynı seed ve politikayla bir kez yeniden koşulur. Bu kural her kola eşit uygulanır.

## 17. Uygulama işleri (bu dosya yapmaz; mühürden ÖNCE: Ö2, Ö3; SONRA: diğerleri)
1. `arama_uzayi.py`: SURUM_3 (32 boyut; close_mosaic [0, 25] tamsayı; varsayılan = B0). `tune_uzayi('arama_uzayi/3')`
   iki kola aynı sözlüğü verir. Testler (Ö2).
2. `ccpd_to_yolo.py`: `val_olcek_s0` ve `onay_olcek_s1` (§2 kuralı ve assert'leri). Kurulum veri-hazırlayıcı işidir.
3. `rakip_kos.py` HARİCİ kilidi. `harici_degerlendir.py` (kilit, mühür, ön-uçuş, kesinti devamı).
4. `k4_karar.py --calisma c4`:
   - S_genis, m04 referanslı korumalar, İNCELE ölçeği
   - s1–s3 finalist kuralı ve m04 geri dönüşü
   - istatistik §8
   - anytime, W(v,k)
5. `surucu.py`: `c4` durumu, tohum 2, geçmiş 2 satır (B0, m04). `surucu_a3.py`: `istem_c4.md`, yasaklı dizgi listesi
   genişler (Ö3). A3'-soğuk varyantı.
6. Kuyruk üretici `c4-*` ve `kuyruk/c4-*.beklenti.json` (§7).
7. (Yalnız K3 doğrusal seçilirse) `varyantlar/_ortak/mosaic_cizelge.py`: deney-yürütücü/geliştirici.
