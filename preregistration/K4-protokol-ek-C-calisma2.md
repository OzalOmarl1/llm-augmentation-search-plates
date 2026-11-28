# K4 Protokol — Ek C: Çalışma 2 (düşük-veri rejimi D2k) ÖN-KAYDI

*Şef, 2026-10-10 09:16. Bu dosya Çalışma 2'nin HİÇBİR koşumundan önce yazıldı; ilk Ç2 koşumundan sonra değiştirilmez
(M1). Çalışma 1'in (K4-protokol v2 + Ek A + Ek B) bütün sonuçları ve kararları DEĞİŞMEZ ve makalede ayrı raporlanır.*

## 0. Açık beyan (makaleye aynen girer)
- Ç2, Ç1 sonuçları görüldükten SONRA tasarlandı. Gerekçe Ç1'in ön-kayıtlı teşhisidir: CCPD-Base proxy rejiminde B0
  bozulum dilimlerinde bile S_bh ≈ 0.966 (tavan 0.995) ve artırım etkileri (≤0.003) seed gürültüsü (σ̂_Δ 0.0031)
  düzeyinde kaldı; Ç1'de hiçbir kol B0'ı anlamlı geçemedi (H_C p = 0.51).
- Ç2'nin sorusu: **tavan payı büyüdüğünde (az eğitim verisi) üç arama kolu B0'ı ve birbirini geçebiliyor mu?**
  Düşük-veri rejiminde artırımın etkisinin büyüdüğü literatürde yerleşik bir gözlemdir (kaynak Faz 3'te doğrulanır).
- Ç2'de Ç1'den bilgi taşınan TEK yer ajanın kart kütüphanesidir (H01–H04 politikaları, Ç1'den ÖNCE K3.5 hata
  analiziyle yazılmıştı). Ç1'in tarama/doğrulama sonuçları Ç2'de hiçbir kolun seçimine girmez. B1 aynı politika
  dosyalarını (k00–k05), B2 SIFIRDAN yeni bir sürücü durumunu (tohum 0) kullanır.
- Ç1'in keşifsel bulgusu (ajan politikalarının ortalama Δ̄_T'si ve koruma-geçme oranı rakiplerden yüksek) Ç2'de
  ÖN-KAYITLI ikincil hipotez olarak sınanır (§6.2).

## 1. Rejim D2k (tek değişen: eğitim verisi miktarı)
- Komut Ç1 proxy ile birebir aynı (§6.1; MuSGD lr0 0.01, warmup_bias_lr 0, imgsz 640, batch 16, 30 epoch, workers 4,
  `--eval-listeler` aynı dev dilimleri, `--preds hepsi`) + **`--fraction 2000 --alt-kume-seed 0`** (proxy_train_s0'dan
  seed'li 2 000 görüntü; bütün kollarda AYNI alt küme). Val = proxy_val_s0 (2k). Test listeleri KİLİTLİ kalır.
- Dev sinyali, korunan metrikler ve Δ tanımı Ç1 ile aynı: S_bh = ½(val_blur + weather_dev) mAP50-95;
  Δ(v,k) = S_bh(v,k) − S_bh(B0,k) (eşleştirilmiş, aynı seed).

## 2. P0 — B0 kalibrasyonu (seçimsiz, önce koşulur)
- B0 D2k s1–s5 (5 koşum). Buradan YALNIZ B0'dan:
  - Korumalar: her korunan metrik için alt sınır = B0 5-seed ort − 2·SD (Ç1 §3 formülü); her dilimde mAP50 ≥ 0.990
    yerine **≥ B0 ort(mAP50) − 0.010** (düşük veride mAP50 doygun olmayabilir).
  - m2 (anlamlı etki eşiği) = max(SD(B0 S_onay, 5 seed), 0.0021).
- **Boşa-çalışma kuralı (futility):** B0 D2k S_bh 5-seed ortalaması > 0.955 ise (Ç1 proxy 0.9655 − 0.010, yani tavan
  payı anlamlı büyümedi) Ç2 P0'dan sonra DURUR ve yalnız P0 raporlanır.
- Mod B SABİT (sonuçtan bağımsız; Ç1'de ölçülen σ̂_Δ'ya dayanır): tarama seed'leri s1+s2, kol başına N = 7 (B0 dahil).

## 3. Kollar (eşit bütçe, aynı uzay arama_uzayi/2, aynı sinyal, aynı seed'ler)
- **Ajan:** H01, H02, H03, H04 @ s1+s2 (Ç1 kart politikaları, sha256 değişmez) → H08 ve H09 Ç1 ile AYNI kural
  betikleriyle (k4_kartlar.h08_secim / h09_secim) Ç2 tarama sonuçlarından üretilir @ s1+s2. 6 politika.
- **B1:** k00–k05 (Ç1 dosyaları, sha256 değişmez) @ s1+s2.
- **B2:** yeni sürücü durumu (`varyantlar/B2_tune_d2k/`), Tuner._mutate(n=9, sigma=0.2), tohum 0; geçmişin 1. satırı
  B0 D2k s1; uygunluk = (S_bh(B0,1) + Δ̄_T) × 1[korumalar]. 6 mutasyon @ s1+s2 (geri besleme zorunlu).
- Tarama kararı, ilk-2 → doğrulama s3, kol finalisti, E1 (finalist × s4,s5): Ç1 §4.1/§4.2 + Ek A2 ile aynı kurallar,
  Ç2 korumaları ve Ç2 B0 değerleriyle.

## 4. Onay (tek sefer, ayrı kilit)
- Dondurulan modeller: B0 s1–s5 + doğrulamaya girmiş tüm adayların bütün seed'leri + finalistler.
- `onay_degerlendir degerlendir --etap d2k` (yeni kilit `KILIT_d2k`, mühür `sonuclar/onay/d2k/`). Onay dilimleri
  Ç1'de hiçbir seçimde kullanılmadı; Ç2 modelleri her biri bir kez değerlendirilir.

## 5. Bütçe
- Ç2 tavanı **20 GPU-sa** (toplam tavan 110 korunur). Tahmin: ≈ 51 koşum × ≈ 0.25 sa ≈ 13 sa.
- Aşılırsa düşme sırası (sonuçtan bağımsız): E1 → B1 doğrulaması.

## 6. İstatistik
### 6.1 Birincil aile (Holm–Bonferroni, aile α = 0.05, iki yönlü), onay S_onay, eşleştirilmiş (seed başına)
- **H2_A:** ajan finalisti vs B0 — Δ_onay(k) = S_onay(ajan,k) − S_onay(B0,k), n = 5 (E1 ile), eşleştirilmiş t, df 4.
- **H2_B:** ajan finalisti vs B2 finalisti — D_k = S_onay(ajan,k) − S_onay(B2,k), n = 5, eşleştirilmiş t, df 4.
- **H2_C:** ajan finalisti vs B1 finalisti — aynı.
- Finalist B0 ise ilgili karşılaştırma B0 ile yapılır; iki taraf aynıysa test atlanır (Ç1 ile aynı).
- **Anlamlı:** Holm p < 0.05 VE |etki| ≥ m2.

### 6.2 İkincil aile — güvenilirlik (Ç1 keşifsel bulgusunun ön-kayıtlı sınaması; Holm, ayrı aile)
- **H2_R1:** ajanın 6 politikasının tarama Δ̄_T ortalaması > B2'nin (tek yönlü tam permütasyon testi, 6 vs 6).
- **H2_R2:** aynı, ajan > B1.
- **H2_R3/R4:** koruma-geçme oranı ajan > B2 / ajan > B1 (tek yönlü Fisher kesin testi).
- Betimsel: her kolun en kötü Δ̄_T'si, anytime eğrisi (Ç1 B3g ile aynı).

## 7. Değişmezler
- Test kilidi açılmaz (K5'te ayrı aile). Seed seçimi yok; arıza yeniden-koşumu Ç1 §4.1(c) ile aynı (bir kez).
- Bu dosya ile çelişen her uygulama hatası şef tarafından düzeltilir, karar kuralı değiştirilmez.
