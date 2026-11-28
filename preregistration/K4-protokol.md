# K4 Ön-Kayıt Protokolü v2 — eşleştirilmiş tasarım, arama_uzayi/2, güç, bütçe, bilgi akışı

*Ön-kayıt: 2026-10-08, K4a v2 (hipotez-tasarımcısı). Şefin R1–R4 revizyonu uygulandı (orkestrasyon_durumu.md
"K4a taslak → şef denetimi"). v1 dosyası `hipotezler/_v1/K4-protokol.md` altında; hiçbir v1 kartı koşulmadı.
Hiçbir K4 koşumu başlamadan yazıldı (mtime esas). İlk K4 koşumundan sonra bu dosyadaki eşik, sinyal, liste, seed,
N ve karar kuralları değiştirilmez (M1). Değişiklik ancak ilk koşumdan önce ve yeni sürüm dosyasıyla yapılabilir.*

Girdiler:
- `sonuclar/hata-analizi.md` (K3.5)
- üç `baseline_proxy` koşumunun ve `baseline_s1`/`baseline_s2` koşumlarının `metrics.json` dosyaları
- `data/data_manifest.md`, `konu.md`
- `varyantlar/_ortak/` (arama_uzayi/2, ek_aug_bozulum, rastgele_arama, README)
- `notlar/eksik-kod-teklifi-uzay2.md`
- `scripts/rakip_kos.py`, `scripts/ccpd_to_yolo.py`
- ultralytics 8.4.174 `engine/tuner.py`
- `imagecorruptions` şiddet sabitleri (bethgelab, Michaelis 2019'un COCO-C paketi): kaynak koddan doğrulandı,
  https://raw.githubusercontent.com/bethgelab/imagecorruptions/master/imagecorruptions/corruptions.py (erişim 2026-10-08)

---

## 0. Şef kararları (otonom mod) ve bu sürümdeki değişiklikler

| # | Karar | Durum | Bu dosyada |
|---|---|---|---|
| P1 | Birincil sinyal S_bh + korumalar | KABUL (şef) | §2–§3 |
| P2 | konu.md durma kuralı yerine sabit N | KABUL (şef) | §6 (N bu sürümde 9/7, §6.2) |
| P3 | Proxy'de 4 kol (B0, B1, B2, ajan). Her kolun en iyisi 3 proxy seed + onay dilimi. Tam rejime ajan finalisti gider | KABUL (şef); kısıt beyan edilir | §4.3, §6.4 |
| P4 | Onay dilimleri (val_sec_s0 \ val5k_s0 + yeni blur/weather) | KABUL (şef); kurulumu şef yapar | §5 |
| P5 | B2 uygunluğu = S_bh | KABUL (şef) | §7.2 |
| R1 | Bütün kollar **arama_uzayi/2** (27 boyut) | yeni | §7, kartlar |
| R2 | **Eşleştirilmiş** tasarım: Δ = S_bh(varyant, k) − S_bh(B0, k); eşleştirilmiş SD ölçümü; güç; 1→2 seed kuralı | yeni | §4, §8, §6.2 |
| R3 | Doz literatür gerekçeli (ImageNet-C/COCO-C şiddet 3, Michaelis %50); H08 doz tırmanması korunur | yeni | §1b, kartlar |
| R4 | Bilgi akışı açıkça yazılır; onay kurulum komutu önerilir (koşulmaz) | yeni | §10, §5 |

**Tek değişken tanımı (M2), uzay/2 için netleştirme:**
- Bir kart, B0'a göre tek bir bozulum grubunu (`<grup>_p` + o grubun şiddet boyutu) ya da tek bir
  ultralytics-yerel anahtarı değiştirir.
- Denetim: `fark(varsayilan_politika('arama_uzayi/2'), kart, etkin=True)` sonucundaki bütün boyutlar aynı gruba
  aittir. Uzunluk 1 ya da 2 olur.
- Gerekçe: R3 dozun (olasılık + şiddet) literatürden seçilmesini istiyor. Bir bozulumu belirli bir şiddette açmak
  tek bir karardır. v1'deki "uzunluk 1" kuralı şiddeti varsayılana kilitliyordu. Bu netleştirme beyan edilir.
- Birleşim kartı H09 bu kuralın açık istisnasıdır (iki grup).

---

## 1. Sabit referans değerleri (B0 = ultralytics 8.4.174 varsayılanı, proxy 10k×30, MuSGD, workers 4)

Kaynak: `metrics.json`. Run id'ler: s1 `20261007-170711_baseline_proxy_s1`, s2 `20261007-175049_baseline_proxy_s2`,
s3 `20261007-183444_baseline_proxy_s3`. SD = örneklem SD (n−1 = 2). S_bh = ½(val_blur + weather_dev), seed başına.

| Metrik (anahtar) | s1 | s2 | s3 | ort | SD |
|---|---|---|---|---|---|
| `val_mAP50_95` | 0.98019 | 0.98149 | 0.98250 | 0.98139 | 0.00116 |
| `val_blur_mAP50_95` | 0.95826 | 0.96200 | 0.96240 | 0.96089 | 0.00228 |
| `weather_dev_mAP50_95` | 0.96800 | 0.97082 | 0.97160 | 0.97014 | 0.00190 |
| **S_bh** | **0.96313** | **0.96641** | **0.96700** | **0.96551** | **σ = 0.00209** |
| `val_tilt_mAP50_95` | 0.98137 | 0.98266 | 0.98355 | 0.98253 | 0.00110 |
| `val_db_mAP50_95` | 0.97418 | 0.97592 | 0.97601 | 0.97537 | 0.00103 |
| `*_mAP50` (her dilim) | 0.995 | 0.995 | 0.995 | 0.995 | 0 |

- **Bağımsız fark SD'si:** σ_ind = √2 · σ = **0.00296**. Bu, eşleştirme yokken iki ayrı koşum arasındaki S_bh
  farkının SD'sidir. Güç hesabındaki "k × bağımsız SD" bu büyüklüğe göredir (§8.2).
- **Tam rejim B0** (bilgi; s3 sonucu `sonuclar/k4-tam-esikler.json`'a yazılacak):
  - s1 `20261007-191756_baseline_s1`: S_bh 0.97381
  - s2 `20261008-012926_baseline_s2`: S_bh 0.97409
  - İki seed arası SD 0.00020.

## 1b. Doz ilkesi (R3; bütün kartlarda aynı, sonuçtan bağımsız)

**Olasılık p = 0.5.**
- Michaelis 2019 Tablo 2'deki "combined" eğitim, verinin %50'sini bozulmuş/stilize, %50'sini temiz kullanır.
  Bu oran, %100 bozulmuş eğitime göre hem temiz hem bozulmuş başarımda daha iyidir:
  - VOC: P 80.4 / 68.0, mPC 56.2 / 50.0
  - COCO: P 34.6 / 21.5, mPC 20.4 / 14.1
  - Temiz başarım bedeli VOC'ta −0.1, COCO'da −1.7.
- Uzay/2'de p'nin üst sınırı 0.5'tir. Geometrik dönüşümler için de aynı p kullanılır: ultralytics'in geometrik
  augmentation'ları (RandomPerspective: scale/translate) her görüntüye uygulanır (`jocher_2023_yolov8`;
  literatur-cipa §3 boru hattı). Uzayın izin verdiği en yakın değer p = 0.5'tir.

**Şiddet = ImageNet-C/COCO-C şiddet 3 eşdeğeri, üst uç olarak.**
- Benchmark 1–5 arası şiddetin ortalamasını raporlar (`hendrycks_2019_imagenetc`). 3 orta noktadır.
- ek_aug yoğunluğu [max/2, max] (motion için U{3..k_max}) aralığından örneklediği için uygulanan şiddet yaklaşık
  1–3 bandına düşer. Bu, Gontijo-Lopes'in yakınlık (affinity) uyarısıyla uyumludur.
- `imagecorruptions` piksel sabitleri görüntü boyutuyla ölçeklenmez (kaynak kod; COCO-C ≈640 px görüntülere
  uygulanır). Bu yüzden sabitler doğrudan @640 eğitim görüntüsüne aktarılır.
- Şiddet 3 sabitleri (kaynak kod, doğrulandı):

| Bozulum | Şiddet 3 sabiti |
|---|---|
| pixelate | ölçek 0.4 |
| fog | c = (2.5, 1.7) → pus oranı 2.5 / 3.5 = 0.714 |
| motion_blur | (yarıçap 15, σ 8) |
| gaussian_blur | σ 3 |
| jpeg | kalite 15 |

**Doz tırmanması (H08):** şiddet 5'e ya da uzay sınırına çıkılır. p zaten 0.5'te olduğu için tırmanma
şiddet üzerinden yapılır.

---

## 2. Seçim sinyali (değişmedi)

`S_bh = ½ · (metrics["val_blur_mAP50_95"] + metrics["weather_dev_mAP50_95"])`, yön **max**.
- Dilimler `dev_val_blur_s0.yaml` ve `dev_weather_dev_s0.yaml`; ikisi de val türevi, test görüntüsü 0
  (data_manifest).
- Gerekçe K3.5 §5.1–5.2. Bütün kollar aynı sinyali, aynı dilimleri ve aynı korumaları kullanır.

## 3. Koruma kuralları (değişmedi)

| Korunan metrik | B0 ort | δ = 2·SD | Alt sınır (altı = İHLAL) |
|---|---|---|---|
| `val_mAP50_95` | 0.98139 | 0.00232 | **0.97907** |
| `val_tilt_mAP50_95` | 0.98253 | 0.00220 | **0.98033** |
| `val_db_mAP50_95` | 0.97537 | 0.00206 | **0.97331** |
| her dilimde `*_mAP50` | 0.995 | — | **0.990** (altı = boru hattı şüphesi → İNCELE) |

- Tarama aşamasında, taramada kullanılan seed'lerin ortalamasına uygulanır. Doğrulamada 3-seed ortalamasına uygulanır.
- Tam rejimde δ_tam = max(2 × SD_tam(B0, 3 seed), 0.0010). Yalnız B0'dan hesaplanır ve s3 bitince
  `sonuclar/k4-tam-esikler.json`'a yazılır.

## 4. Karar kuralları — EŞLEŞTİRİLMİŞ (R2)

**Tanım:** Δ(v,k) = S_bh(v, seed k) − S_bh(B0, seed k).
- B0 değerleri: k=1 → 0.96313, k=2 → 0.96641, k=3 → 0.96700.
- Bütün kollar aynı seed'leri, aynı proxy_train_s0'ı ve aynı dilimleri kullanır.
- `deterministic=True` ve ek_aug'un yalıtılmış RNG'si (README "RNG yalıtımı") sayesinde aynı seed, aynı başlangıç
  ağırlıklarını, aynı veri sırasını ve aynı mosaic/HSV/flip örneklerini verir. Bu ortak rastgele sayılardır.
- Tarama istatistiği: Δ̄_T = taramada kullanılan seed'lerdeki Δ'ların ortalaması.
  - Mod A: Δ̄_T = Δ(v,1)
  - Mod B: Δ̄_T = ½[Δ(v,1) + Δ(v,2)]
  - Mod kuralı §6.2'de.

### 4.1 Tarama
**ÖLDÜR**, aşağıdakilerden biri olursa:
- (a) Δ̄_T ≤ 0.
- (b) §3 koruma ihlali.
- (c) rc≠0 ya da NaN. Teknik arıza bir kez aynı komutla yeniden koşulur ve sayaca girmez (her kolda aynı).
  İkinci arıza ÖLDÜR'dür.

**İNCELE:** Δ̄_T kartta yazılı "görülmemiş kadar iyi" eşiğini aşarsa. Kart eşiği yoksa varsayılan eşik
+0.0094'tür; bu, bulanık tabakanın tamamen düzelmesine karşılık gelir (K3.5 §7).

**ADAY:** diğer hâller.
- Her kolda ADAY'lar Δ̄_T'ye göre sıralanır. Eşitlikte önce koşulan öne geçer.
- **İlk 2** doğrulamaya gider. Kalanlar "ELENDİ (sıra)" olarak kapanır.

### 4.2 Doğrulama (aynı proxy rejimi; seçimden bağımsız seed'ler)
| Mod | Taze seed'ler | TUT şartı |
|---|---|---|
| A | s2 (zaten varsa yeniden koşulmaz) ve s3 | ½[Δ(v,2) + Δ(v,3)] > 0 ve 3-seed koruma ortalaması geçer |
| B | s3 | Δ(v,3) > 0 ve 3-seed koruma ortalaması geçer |

- Aksi hâlde ÖLDÜR.
- **Kol finalisti:** TUT kartları arasında taze-seed ortalaması en büyük olan. TUT yoksa finalist B0'dır.
  Ajan kolu için bu bir B-çıkışı sinyalidir.

### 4.3 Onay ve tam rejim (P3 şef kararı)
1. Dört kolun (B0 dahil) finalistleri ve doğrulamaya girmiş bütün adayların 3 proxy modeli dondurulur.
2. Bunlar onay dilimlerinde (§5) **bir kez** değerlendirilir:
   - `S_onay = ½(onay_val_blur_s1 + onay_weather_s1)`
   - genel koruma için `onay_val_s1`.
3. Tam rejime yalnız **ajan finalisti** gider (3 seed; B0 tam s1–s3 ile eşleştirilir). Ajan finalisti B0 ise
   tam koşum yapılmaz ve bütçe rezerve kalır.
4. Rakip finalistleri yalnız proxy düzeyinde karşılaştırılır. Bu kısıt makalede beyan edilir.
5. İNCELE: tam rejimde ΔS_bh > +0.0084 olursa. Bu eşik, bulanık tabakanın tam rejim karşılığıdır:
   ½(+0.0141 + 0.0027), K3.5 §4.

## 5. Onay dilimleri — tanım ve ÖNERİLEN kurulum komutu (koşulmadı; kurulumu şef yapar)

**val_sec_s0 kullanımı:**
- `val_sec_s0 \ val5k_s0` (5 000 görüntü) hiçbir koşumda kullanılmadı.
  - `full_s0.yaml`'ın val'i val5k'dır.
  - `kuyruk/*.jsonl` içinde `val_sec` geçmez.
  - K3.5 val5k ve _s0 dilimlerini kullandı.
- Bu küme CCPD-Base'in genel bir örneğidir. Yalnız **genel koruma onayı** için kullanılır.

| Liste | Kaynak (arındırılmış, `ccpd_temiz_seed0.json`) | Hariç | Seçim |
|---|---|---|---|
| `onay_val_blur_s1` | `val_blur` tam (10 205) | val_blur_s0 ∪ val_tilt_s0 ∪ val_db_s0 ∪ val_sec_s0 (⊃ val5k ⊃ proxy_val) | `sha256("1:"+yol)` sırası, ilk 4000 |
| `onay_weather_s1` | `weather_dev` tam (9 889) | weather_dev_s0 | aynı, ilk 4000 |
| `onay_val_s1` | val_sec_s0 \ val5k_s0 | val_blur_s0 ∪ val_tilt_s0 ∪ val_db_s0 | tümü |

**Önerilen komut** (WS kökünden; `cmd_kur` `ccpd_valalt_*_seed0.json` dosyalarındaki bölümleri kendiliğinden
yükler, `ccpd_to_yolo.py` satır 527–528, yani yeni alt komut gerekmez):

```bash
# 1) liste dosyası (salt hesap; görüntüye dokunmaz)
env/.venv/Scripts/python.exe -I -c "
import sys, json; sys.path.insert(0, 'scripts'); import ccpd_to_yolo as C
T = json.load(open('data/splits/ccpd_temiz_seed0.json', encoding='utf-8'))['bolumler']
gerek = ['val_blur','weather_dev','val_sec_s0','val5k_s0','proxy_val_s0','val_blur_s0','val_tilt_s0','val_db_s0','weather_dev_s0']
eksik = [k for k in gerek if k not in T]; assert not eksik, eksik
S = {k: set(T[k]) for k in gerek}
dev = S['val_blur_s0'] | S['val_tilt_s0'] | S['val_db_s0']
B = {'onay_val_blur_s1': sorted(C.sirala_seedli(sorted(S['val_blur'] - dev - S['val_sec_s0']), 1)[:4000]),
     'onay_weather_s1':  sorted(C.sirala_seedli(sorted(S['weather_dev'] - S['weather_dev_s0']), 1)[:4000]),
     'onay_val_s1':      sorted((S['val_sec_s0'] - S['val5k_s0']) - dev)}
mevcut = gerek[2:]   # val_sec_s0, val5k_s0, proxy_val_s0 ve dört _s0 dev dilimi
for k, L in B.items():   # onay_val_s1 tanım gereği val_sec_s0'ın alt kümesi → o kontrol yalnız ona uygulanmaz
    for m in mevcut:
        if k == 'onay_val_s1' and m == 'val_sec_s0': continue
        assert not (set(L) & S[m]), (k, m)
ad = list(B)
for i in range(3):
    for j in range(i+1, 3): assert not (set(B[ad[i]]) & set(B[ad[j]])), (ad[i], ad[j])
json.dump({'olusturma': C.simdi(), 'kural': 'hipotezler/K4-protokol.md §5', 'bolumler': B,
           'sayilar': {k: len(v) for k, v in B.items()}},
          open('data/splits/ccpd_valalt_onay_seed0.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print({k: len(v) for k, v in B.items()})"
# 2) YOLO kurulumu (etiket = köşe zarfı, varsayılan)
env/.venv/Scripts/python.exe -I scripts/ccpd_to_yolo.py kur --bolumler onay_val_blur_s1,onay_weather_s1,onay_val_s1
```

**Komutla ilgili notlar:**
- `ccpd_to_yolo` içe aktarılırken yan etki olup olmadığını şef denetlemeli.
- `kur`, `proxy_s0.yaml`, `dev_*_s0.yaml` ve `full_s0.yaml` dosyalarını yeniden yazar. Yollar değişmez, yalnız
  zaman damgası yorumu değişir; bu yüzden sha256 değişir (data_manifest'teki önceki not).
- `train` ile kesişimin 0 olması yapı gereğidir (kaynaklar val/weather).
- Tam listeler `temizle` ile arındırılmış olduğu için testle bayt-özdeş sayısı da yapı gereği 0'dır. Şef bunu
  data_manifest'teki "Bağımsız doğrulama" yöntemiyle (taze sha1) yeniden denetler.
- Liste sha256'ları ilk K4 koşumundan önce data_manifest'e yazılır.

**Değerlendirme:**
- K4b'de yazılacak `scripts/onay_degerlendir.py`, `rakip_kos.py` dilim çağrısıyla aynı ayarları kullanır
  (rect=True, FP16, batch 32, workers 4).
- Ön-uçuş: B0 s1 val_blur_s0 yeniden hesabı 0.95826'ya |fark| ≤ 1e-6 olmalı.
- Değerlendirme yalnız §4.3 dondurmasından sonra **bir kez** yapılır. Sonuç `sonuclar/onay/` altına yazılır.

**Sınırlılık:** weather'da 9 999 görüntüde 9 292 benzersiz plaka var. Aynı plakanın farklı çekimleri olabilir;
bu bayt sızıntısı değildir ve beyan edilir.

## 6. Tur yapısı ve bütçe

### 6.1 Ortak komut
`rakip_kos.py --data data/yolo/yaml/proxy_s0.yaml --seed <k> --epochs 30 --imgsz 640 --batch 16 --optimizer MuSGD
--lr0 0.01 --warmup-bias-lr 0.0 --eval-listeler val_blur=…dev_val_blur_s0.yaml,val_tilt=…,val_db=…,weather_dev=…
--preds hepsi --workers 4 --aug-json <politika.json> [--ek-aug varyantlar/_ortak/ek_aug_bozulum.py]`
- Bu komut `kuyruk/k3-baseline-v3.jsonl` satır 1–3 ile aynıdır; yalnız `--aug-json`/`--ek-aug` eklenir.
- Politika dosyaları `politika_dosyasi(..., surum='arama_uzayi/2')` ile üretilir. Dosya `_surum` ve `_ek_aug._surum`
  taşır.

### 6.2 Eşleştirilmiş SD ölçümü ve ÖN-KAYITLI seed modu kuralı (R2)

**Ölçüm (tur 1, bütün kollar eşit):** her kolun ilk iki B0-dışı değerlendirmesi s1'e ek olarak s2 ile de koşulur.
Bunlar ajanda H01 ve H02, B1'de k00 ve k01, B2'de mutasyon 1 ve 2'dir. Toplam 6 politika × 2 seed.

**Kestirim:**
- σ̂_Δ² = (1/m) Σᵢ [Δ(i,1) − Δ(i,2)]² / 2
- Toplam, her iki seed'de korumayı geçen m politika üzerindendir. m < 3 ise 6 politikanın tümü kullanılır.
- Serbestlik derecesi m'dir.
- Eşleştirme verimi ρ̂ = 1 − σ̂_Δ² / σ_ind² olarak raporlanır.

**Kural (sonuçtan önce sabit):**
| Koşul | Mod | Tarama seed'leri | Kol başına N (B0 dahil) |
|---|---|---|---|
| σ̂_Δ ≤ 0.00207 (= 0.7 · σ_ind) | **Mod A** | s1 | **N_A = 9** |
| σ̂_Δ > 0.00207 | **Mod B** | s1 + s2 | **N_B = 7** |

- **Eşiğin gerekçesi (§8.2 güç tablosu):** eşik, F1'in üst-bant etkisinin (δ = 0.0022) taramada hayatta kalma
  olasılığını ≥ 0.85 tutan en ucuz seed sayısını seçer.
  - k = 0.7'de tek seed: 0.856.
  - k = 1.0'da tek seed 0.772, iki seed 0.854.
- **Kol başına koşum sayısı iki modda eşittir** (§6.5): Mod A 8 + 2 ölçüm + ≤4 doğrulama = 14. Mod B 6 × 2 + 2 = 14.
- **Ajan slotları:**

| Mod | Slot sayısı | Sıra |
|---|---|---|
| A | 8 | H01, H02, H03, H04, H05, H06, H08, H09 |
| B | 6 | H01, H02, H03, H04, H08, H09 |

  - Koşullu kart (H08/H09) koşulamazsa slot sıradaki yedek karta geçer: Mod A'da H07; Mod B'de H05 → H06 → H07.
  - Yedek de kalmazsa slot, ajanın yalnız kendi bilgisiyle koşumdan önce yazacağı yeni bir ön-kayıtlı karta
    (H10, …; uzay/2 içinde; §0 M2 kuralı) verilir ya da boş kalır.
- **B1:** `rastgele_arama.py --n 8` ile üretilen politikalar sırayla kullanılır. Mod A'da k00–k07, Mod B'de k00–k05.
  Önek kuralı olduğu için seçim yoktur.
- **B2:** Mod A'da 8, Mod B'de 6 mutasyon yapılır.
  - GA uygunluğu, modun tarama istatistiğidir (S_bh(B0,k) + Δ̄_T) × 1[korumalar].
  - Mod kararı verilene kadar uygunluk s1'e dayanır.
- **Maliyet aşımı kuralı:** tur 1'de ölçülen ortalama proxy koşum süresi 0.80 sa'yı aşarsa (ek_aug CPU yükü),
  bütün kollarda N bir azaltılır. Ajan slotlarından son tek-değişkenli kart (Mod A'da H06, Mod B'de H04) düşer.
  Bu kural sonuçtan değil, maliyetten tetiklenir.

### 6.3 Tur takvimi (ajan kolu; üst sınır 8 tur)

| Tur | Mod A | Mod B |
|---|---|---|
| 1 | H01, H02, H03 @s1. H01, H02 @s2 (ölçüm). Mod kararı | aynı |
| 2 | H04, H05, H06 @s1 | H03 @s2. H04 @s1+s2 |
| 3 | H08 (kural: H01–H06) | H08 (kural: H01–H04) @s1+s2 |
| 4 | H09 (kural: ADAY'lar + H08) | H09 @s1+s2 |
| 5 | Doğrulama: ilk-2 × {s2, s3} | Doğrulama: ilk-2 × s3 |
| 6 | Dondurma → onay değerlendirmesi (bütün doğrulanan adaylar + 4 kol finalisti + B0) | aynı |
| 7 | Ajan finalisti tam rejim × 3 seed | aynı |
| 8 | Rezerv / İNCELE | aynı |

Kuyrukta kollar dönüşümlü sıralanır (ajan, B1, B2, …). B2 geri beslemeli olduğu için sıralı koşar.

### 6.4 Tam rejim
- Ajan finalisti × seed 1, 2, 3. Komut `kuyruk/k3-baseline-v4.jsonl` ile aynıdır, `--aug-json`/`--ek-aug` eklenir.
- B0 tam s1–s3 eşleştirilmiş referanstır.

### 6.5 Bütçe (GPU-saat; üst sınır 80)

**Birim maliyetler:**
- proxy = 3 baseline_proxy `toplam_sn` ortalaması = **0.714 sa**
- tam = 6.06 sa
- duman = 335 s
- test ≈ 0.23 sa/model (141 982 görüntü / ≈170 img/s, konu.md)
- onay değerlendirmesi ≈ 75 s/model (≈12.7k görüntü / 170 img/s)

"Plan" sütunu ek_aug CPU yükü için +%12 pay içerir: 0.80 sa/proxy, 6.8 sa/tam. Bu pay **ölçülmedi**. Teklif
notunda sis 12 ms, motion 16 ms/görüntü olarak ölçülmüş; etkisi duman koşumunda ölçülecek.

| Kalem | Adet | Ölçülen birimle | Plan |
|---|---|---|---|
| Harcanan (K1–K3; s3 tahmini 6.06 dahil; iptal/_smoke ölçülmedi) | — | 20.4 | 20.4 |
| Duman (uzay/2'nin 8 ek grubu tek koşumda + B2 sürücüsü) | 2 | 0.2 | 0.4 |
| Proxy K4 (3 kol × 14; Mod A ve B eşit) | 42 | 30.0 | 33.6 |
| Onay değerlendirmesi (≤27 model) | ≤27 | 0.6 | 0.7 |
| Tam rejim ajan finalisti | 3 | 18.2 | 20.4 |
| K5 test (B0 3 + finalist 3) | 6 | 1.4 | 1.6 |
| **Toplam** | | **70.8** | **77.1** |
| **Rezerv** | | **9.2** | **2.9** |

**Tercihe bağlı uzatma E1 (yalnız bütçeye bağlı, sonuca bağlı değil):**
- Tur 5 sonunda (80 − gerçek harcanan − kalan zorunlu kalemlerin planı) ≥ 8.4 sa ise, üç rakip-kol finalisti ve
  B0 proxy için s4 ve s5 eklenir. Bu 8 koşum × 0.80 + 2.0 sa rezerv eder.
- Bu durumda §8'deki proxy testleri n=5 ile yapılır. Koşul sağlanmazsa n=3 kalır.

## 7. Rakip kolları — aynı uzay (arama_uzayi/2), aynı sinyal, aynı bütçe, aynı seed'ler (R1)

### 7.1 B1 rastgele arama
- Komut: `varyantlar/_ortak/rastgele_arama.py --uzay arama_uzayi/2 --n 8 --seed 0 --egitim-seed 1
  --cikti varyantlar/B1_rastgele --proxy-yaml <mutlak proxy_s0.yaml> --proxy-args "<§6.1, --seed/--data/--aug-json
  hariç>" --ebeveyn 20261007-170711_baseline_proxy_s1`
- 27 boyut bağımsız-uniform örneklenir. Değerlendirme 1 = B0 s1.
- Diğer seed'ler için aynı politika dosyası `--seed 2/3` ile koşulur.
- Politika dosyaları ve sha256'ları ilk K4 koşumundan önce kaydedilir.

### 7.2 B2 genetik arama (ultralytics Tuner operatörü)
- Sürücü (K4b) `Tuner._mutate(n=9, sigma=0.2)` operatörünü kullanır.
- Uzay: `arama_uzayi.tune_uzayi('arama_uzayi/2', ek_aug_dahil=True)`. Toplam 32 anahtar: Tuner.space'in 16
  augmentation anahtarı (kaynakla birebir) + uzay/2'nin 16 ek boyutu (B1 ile aynı aralıklar).
- Politika dosyası `tune_politika_dosyasi(hyp, surum='arama_uzayi/2')` ile üretilir.
- Değerlendirme 1 = B0 s1 (geçmişin ilk satırı = `tune_varsayilan`).
- Uygunluk = S_bh × 1[korumalar] (P5), §6.2'deki mod istatistiğiyle.
- `np.random.default_rng` sürücüde tohum 0 ile sarılır. ultralytics kaynağı değişmez.
- **Beyan:** B2'de flipud, bgr, cutmix, copy_paste ve close_mosaic de vardır. Bunlar B1'de ve ajanda varsayılanda
  sabittir.

### 7.3 Eşitlik denetimi
Kol başına koşum sayısı, GPU-saati, seed kümesi, dilimler ve korumalar raporlanır. Anytime eğrisi (en iyi Δ̄_T
– değerlendirme sayısı) ve 5. değerlendirme ile son değerlendirme kesitleri verilir.

## 8. İstatistik

### 8.1 Birincil hipotez ailesi (Holm–Bonferroni, aile α = 0.05, iki yönlü)
- **H_A:** ajan finalisti vs B0, **tam rejim**, Δ S_onay (n=3).
  - Test: eşleştirilmiş t, df=2, t_c = 4.303.
  - Bu rejimde havuzlanacak başka eşleştirilmiş çift olmadığı için df düşüktür.
  - İkincil olarak onay dilimlerinde görüntü düzeyi eşleştirilmiş bootstrap (2000 örnek) raporlanır.
- **H_B / H_C:** ajan finalisti vs B1 / B2 finalisti, **proxy**, D_k = S_onay(ajan,k) − S_onay(rakip,k), n=3
  (E1 ile n=5).
  - Test: havuzlanmış-varyans t. σ̂_D = √2 · σ̂_Δ,onay. σ̂_Δ,onay, onayda değerlendirilen bütün doğrulanmış
    adayların B0'a göre Δ_onay'larının politika-içi seed SD'sinin havuzudur (df = Σ(nᵢ − 1), ≤12).
  - df < 6 ise karşılaştırma başına df = n − 1 t testine düşülür.
  - √2 çarpanı, iki finalistin Δ'larını B0'a göre bağımsız varsayar. Pozitif korelasyon varsa bu çarpan
    muhafazakârdır.
- **"Anlamlı":** Holm-düzeltilmiş p < 0.05 VE etki ≥ m.
  - m_proxy = 0.0021 (σ).
  - m_tam = max(SD_tam(B0 S_bh), 0.0010).
- **Korumalar (tam):** Δ̄'nin alt tek yönlü %95 sınırı ≥ −δ_tam olmalı (df = 2, t = 2.920).
- **Çoklu karşılaştırma notu:** tarama ve doğrulama bir seçimdir, p-değeri raporlanmaz. İkincil metrikler
  betimseldir ve "düzeltilmemiş" olarak işaretlenir. K5 test alt kümeleri ayrı bir ailedir.

### 8.2 Güç tablosu (önceden hesaplandı; varsayımlar açık)

**Varsayımlar:**
- σ_Δ = k · σ_ind, k ∈ {0.5, 0.7, 1.0} → σ_Δ ∈ {0.00148, 0.00207, 0.00296}.
- Alternatif okuma notu: "k × tek-koşum SD'si (0.00209)" kastedildiyse buradaki k değerleri √2 ile bölünmüş
  karşılıklara denk gelir. Örneğin buradaki k=0.7, o okumada ≈0.99'dur.
- Etkiler kart bantlarından alındı (oncelik.md): 0.0005, 0.0011 (F1 alt), 0.0022 (F1 üst), 0.0032 (H01 üst).

**(a) Taramada hayatta kalma olasılığı** P(Δ̄_T > 0 | δ) = Φ(δ√n / σ_Δ). Sıfır etkili kart için her hücrede 0.50.

| σ_Δ (k) | n | δ=0.0005 | δ=0.0011 | δ=0.0022 | δ=0.0032 |
|---|---|---|---|---|---|
| 0.00148 (0.5) | 1 | 0.63 | 0.77 | 0.93 | 0.98 |
| 0.00148 (0.5) | 2 | 0.68 | 0.85 | 0.98 | 1.00 |
| 0.00207 (0.7) | 1 | 0.60 | 0.70 | **0.86** | 0.94 |
| 0.00207 (0.7) | 2 | 0.63 | 0.77 | 0.93 | 0.99 |
| 0.00296 (1.0) | 1 | 0.57 | 0.65 | **0.77** | 0.86 |
| 0.00296 (1.0) | 2 | 0.59 | 0.70 | **0.85** | 0.94 |

**(b) Final testinin gücü** (proxy, n=3, iki yönlü α=0.05).
- Havuzlanmış df=12 için: normal yaklaşımı Φ((λ − 2.179)/1.095), λ = δ√3/σ_Δ.
- df=2 için: kesin hesap E_V[Φ(λ − 4.303√V)], V ~ Üstel(1). Sayısal integral; ±0.01.

| σ_Δ (k) | δ=0.0011 (df12 / df2) | δ=0.0022 (df12 / df2) | δ=0.0032 (df12 / df2) |
|---|---|---|---|
| 0.00148 (0.5) | 0.21 / 0.13 | 0.64 / 0.32 | 0.92 / 0.53 |
| 0.00207 (0.7) | 0.13 / 0.09 | 0.38 / 0.19 | 0.68 / 0.34 |
| 0.00296 (1.0) | 0.08 / 0.07 | 0.21 / 0.13 | 0.39 / 0.20 |

**Okuma:**
1. Tarama, F1 boyutundaki etkiler için yeterlidir. Gerekirse Mod B ile güvence altına alınır.
2. Proxy'de n=3 ile yapılan final testinin gücü, ancak δ ≥ 0.003 ve güçlü eşleştirme (k ≤ 0.5) olduğunda
   ≥ 0.9'a ulaşır. df=2 testi her senaryoda zayıftır; bu yüzden havuzlanmış varyans birincil seçilmiştir.
   E1 (n=5) gücü artırır.
3. Tam rejimde B0'nun iki seed arası S_bh SD'si 0.00020 (§1). Eşleştirilmiş SD bu mertebedeyse,
   δ_tam = 0.001'de λ ≈ 0.001·√3/0.0003 ≈ 5.8 olur ve df=2 ile bile güç yüksek kalır. Bu bir varsayımdır;
   ölçülen değer raporlanır.
4. Bütün bu sayılar ön-kayıttır. Mod kuralı ve test seçimi sonuç görülmeden sabitlenmiştir.

### 8.3 Mekanizma ayrıştırması
Her finalist için K3.5 betiği şunları raporlar:
- lokalizasyon ve sıralama ayrımı: ortalama IoU, IoU p05, kusursuz-sıralama mAP
- log_h(weather_dev) ve log_h(en_boy≥3)
- küçük plaka IoU'su

## 9. Seçim iyimserliği
1. **Yapısal:** seçim s1 (Mod B'de s1+s2) ve _s0 dilimleriyle yapılır. Raporlanan etki taze seed'lerden, onay
   dilimlerinden, tam rejimden ve K5'ten gelir. Makaledeki birincil sayı S_onay'dır.
2. **Nicel:** taramada sıfır-etki altındaki en iyi değer için beklenen şişme ≤ 1.63 · σ̂_Δ/√n. Burada 1.63, K3.5
   §5.3'teki N=12 değeridir; N ≤ 9 için üst sınır olarak kullanılır. Anytime eğrileriyle birlikte çizilir.
   N kollar arasında eşit olduğu için kol karşılaştırmasını eğmez.
3. **Ölçülen küçülme:** her finalist için Δ̄_T − ΔS_onay raporlanır.
4. Ajanın K3.5'i görmesi yöntemin kendisidir. B1/B2'ye aynı sinyal verilerek dengelenir ve beyan edilir.

## 10. Bilgi akışı (R4) — her turda kimin neyi gördüğü

**Ajan her turda YALNIZ şunları görür:**
1. Val türevi dev metrikleri: kendi kolunun koşumlarının `metrics.json` dosyalarındaki val, val_blur, val_tilt,
   val_db ve weather_dev değerleri ile `preds_*.json.gz`.
2. Hata analizi: K3.5 raporu ve kendi koşumları için K3.5 betiğinin çıktısı.
3. Önceki kartların sonuçları: kendi H kartlarının "Sonuç" bölümleri ve ortak B0 koşumları.
4. Mod kararının kendisi (Mod A/B). σ̂_Δ'yı oluşturan rakip-kol Δ'larını görmez.

**Ajan ASLA görmez:**
- Onay dilimlerini: liste içeriği ve sonuçları. Tam rejim kararından sonra bile ajan yeni kart yazamaz; K4 biter.
- Test kümesini: resmî test ve alt kümeler.
- B1 ve B2 sonuçlarını: K4 bitene kadar.

| Bilgi | Ajan | B1 | B2 sürücüsü | Şef |
|---|---|---|---|---|
| Ortak B0 sonuçları, K3.5 | görür | — (uyarlamasız) | yalnız B0 s1 uygunluk satırı | görür |
| Kendi kolunun val-türevi dev metrikleri ve önceki kart sonuçları | görür | — | yalnız skaler uygunluk | görür |
| Diğer kolların sonuçları | görmez | — | görmez | görür, aktarmaz |
| Mod kararı (A/B) | yalnız kararı | önek kuralı | N | görür |
| Onay dilimleri | **asla** | **asla** | **asla** | betiği bir kez koşturur; sonuç mühürlü |
| Test | **asla** | **asla** | **asla** | K5'te bir kez |
| Eşikler, sinyal, N, seed'ler, mod kuralı | değiştiremez | — | — | değiştiremez |

**Denetim (şef):**
- Kart mtime < ilgili koşum başlangıcı olmalı.
- Hiçbir `metrics.json`'da `test_` ya da `onay_` önekli anahtar olmamalı (Grep).
- Hiçbir K4 tarama/doğrulama komutunun `--eval-listeler` argümanında `onay_` geçmemeli.

## 11. K4b uygulama işleri (bu dosya yapmaz)
1. Onay dilimi kurulumu (§5 komutu; şef koşar).
2. `scripts/onay_degerlendir.py`.
3. `scripts/k4_karar.py`. Şunları içerir:
   - eşleştirilmiş Δ, mod kuralı (§6.2), §4 kararları, H08/H09 kuralları
   - anytime tablosu, σ̂_Δ ve ρ̂
   - B0 değerlerini run id'lerden okuyup §1 ile eşitliğini doğrulama
4. B1 üretimi (`--uzay arama_uzayi/2 --n 8`) ve B2 sürücüsü (`tune_uzayi(V2, ek_aug_dahil=True)`).
5. Kart politika dosyaları (`surum='arama_uzayi/2'`) ve §0 M2 denetimi.
6. `kuyruk/k4-*.beklenti.json`. Mekanik kapılar: rc, NaN, val_mAP50 ≥ 0.5; `ek_aug.json` var mı ve "etkin" listesi
   kartla aynı mı.
