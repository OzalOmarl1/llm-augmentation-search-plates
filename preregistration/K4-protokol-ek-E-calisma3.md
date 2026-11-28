# K4 Protokol — Ek E: Çalışma 3 (geri beslemeli LLM ajanı, tam uzay) ÖN-KAYDI

*Şef, 2026-10-11. Bu dosya Çalışma 3'ün HİÇBİR koşumundan önce yazıldı; ilk Ç3 koşumundan sonra değiştirilmez (M1).
Ç1 (v2 + Ek A + Ek B), Ç2 (Ek C + C-1) ve K5 çıkış kararı (b) DEĞİŞMEZ; makalede hepsi ayrı ayrı raporlanır.
Kullanıcı talimatı (2026-10-11): "bu algoritmayla olmadıysa başka algoritmayla devam edebilirsin".*

## 0. Açık beyan (makaleye aynen girer)
- Ç3 yeni bir ajan algoritmasıdır ve Ç1/Ç2 sonuçları görüldükten SONRA tasarlandı. Teşhis: Ç1/Ç2 ajanı (hipotez
  kartları) yapısal olarak "B0 + tek değişken" ile sınırlıydı (`arama_uzayi.py`: "varsayılan + tek değişken"), geri
  besleme yalnız iki kural kartıyla (H08/H09) sınırlıydı; B2 ise 21 boyutu birlikte ve geri beslemeyle aradı.
- Ç3 ajanı (A3): **geri beslemeli LLM ajanı**, B2 ile AYNI tam uzayda (arama_uzayi/2, 21+ boyut, aynı aralıklar), aynı
  sinyal, aynı değerlendirme bütçesi, aynı sıralı geri besleme. Fark yalnız öneri mekanizmasıdır (LLM akıl yürütmesi
  + K3.5 hata analizi önbilgisi vs Tuner._mutate).
- Bilgi sızıntısı önlemi: öneriyi şef DEĞİL, ayrı bir alt-ajan (LLM) üretir. Alt-ajana YALNIZ §3.2'deki girdi verilir;
  Ç1/Ç2 sonuçları, rakip kolların politikaları, onay ve test HİÇ verilmez. Alt-ajan dosya/araç kullanmaz; her turun
  istemi, yanıtı ve araç-çağrısı kaydı (boş olmalı) `varyantlar/A3_llm/turlar/` altında sha256 ile saklanır (denetlenebilir).
  Şef alt-ajanın önerisini değiştirmez; yalnız şema/aralık doğrulaması yapar (aralık dışı → en yakın sınıra kırpılır
  ve kaydedilir; geçersiz JSON → aynı istemle bir kez yeniden sorulur, sonra B0'a düşülür ve kaydedilir).
- Yeni veri: Ç2'den farklı alt küme (`--alt-kume-seed 1`), yeni B0 kalibrasyonu, B2 için yeni tohum (1). Sonuç,
  önceki çalışmaların alt kümesine uyarlanmış olamaz.
- Nihai doğrulama K5 test kilidinde: Ç3 modelleri Ek D test açılışına EKLENİR (Ek D §1'e T-Ç3 grubu; test açılışı Ç3
  bitene kadar ERTELENİR). Test hiçbir kolda seçimde kullanılmaz.

## 1. Rejim D2k-b (tek fark: alt küme tohumu)
- Komut Ç2 D2k ile birebir aynı + `--alt-kume-seed 1` (proxy_train_s0'dan 2 000 görüntü). Val, dev dilimleri, S_bh,
  korunan metrikler, Δ tanımı Ç1/Ç2 ile aynı.

## 2. P0 — B0 kalibrasyonu (seçimsiz, önce)
- B0 D2k-b s1–s5. Korumalar = ort − 2·SD (Ç2 formülü), mAP50 alt = ort(mAP50) − 0.010. İNCELE ölçeği Ek C-1 formülü.
- Futility: B0 S_bh ort > 0.955 → Ç3 DURUR (Ç2 ile aynı kural).
- Mod B sabit: tarama s1+s2; doğrulama s3; E1 s4,s5.

## 3. Kollar (eşit bütçe: kol başına 6 politika × {s1,s2}; sıralı geri besleme; kollar dönüşümlü)
### 3.1 B2 (rakip): `surucu.py` yeni durum `varyantlar/B2_tune_d2kb/`, Tuner._mutate(n=9, sigma=0.2), **tohum 1**;
  geçmiş 1. satırı B0 D2k-b s1; uygunluk Ç2 ile aynı. 6 mutasyon.
### 3.2 A3 (yeni ajan): tur j = 1..6, her tur bir politika. İstem içeriği (sabit şablon `varyantlar/A3_llm/istem.md`):
  (a) görev ve plaka alanı tanımı; (b) uzay tanımı (boyutlar, aralıklar, varsayılanlar — arama_uzayi/2 README'si);
  (c) K3.5 hata analizi özeti (`sonuclar/hata-analizi.md`, Ç1'den ÖNCE yazıldı); (d) sinyal ve koruma kuralı, Ç3 P0
  eşikleri, B0 D2k-b s1–s2 dev metrikleri (dilim bazında); (e) A3'ün kendi önceki önerileri ve onların s1/s2 dev
  metrikleri + Δ̄_T + koruma sonucu. Çıktı: tam politika JSON + kısa gerekçe. Model: claude-opus-5-5 (alt-ajan).
### 3.3 B1 (rakip): rastgele politika k06–k11 (`rastgele_arama.py`, Ç1 tohumuyla devam eden yeni indeksler; şef seçmez).
- Tarama kararı, ilk-2 → doğrulama s3, finalist, E1: Ç1 §4.1/§4.2 + Ek A2 + Ç2 kuralları, Ç3 korumalarıyla.

## 4. Onay (tek sefer, ayrı kilit `KILIT_d2kb`, mühür `sonuclar/onay/d2kb/`)
- Dondurulan: B0 s1–s5 + doğrulamaya girmiş tüm adayların bütün seed'leri + finalistler. Onay dilimleri hiçbir
  seçimde kullanılmadı; Ç1/Ç2'de yalnız son değerlendirme için kullanıldığı beyan edilir.

## 5. İstatistik
### 5.1 Birincil (Holm, aile α = 0.05, iki yönlü; S_onay, eşleştirilmiş, n = 5, df 4)
- **H3_A:** A3 finalisti vs B0. **H3_B:** A3 finalisti vs B2 finalisti. **H3_C:** A3 finalisti vs B1 finalisti.
- Finalist B0 ise karşılaştırma B0 ile; iki taraf aynıysa atlanır. **Anlamlı:** Holm p < 0.05 VE |etki| ≥ m3,
  m3 = max(SD(B0 S_onay, 5 seed), 0.0021).
### 5.2 İkincil — güvenilirlik (Holm, ayrı aile, tek yönlü): H3_R1/R2 Δ̄_T ortalaması A3 > B2 / A3 > B1 (tam
  permütasyon 6 vs 6); H3_R3/R4 koruma-geçme oranı (Fisher). Betimsel: anytime eğrisi, en kötü Δ̄_T.
### 5.3 Çalışmalar arası dürüstlük
- Üç çalışma da raporlanır. Makalede "ajan" iddiası Ç3 için A3'e, Ç1/Ç2 için kart ajanına aittir; karıştırılmaz.
- K5 test ailesine Ç3 testleri eklenir: A3 finalisti vs B0 ve vs B2 (CCPD2019 test hepsi, CCPD2020 test) — 4 test
  daha; Ek D'nin 4 testiyle birlikte Holm (8 test).

## 6. Bütçe
- Ç3 tavanı **14 GPU-sa** (P0 5 + tarama 36 + doğrulama ≤ 6 + E1 ≤ 6 ≈ 53 koşum × ≈ 0.2 sa ≈ 11 sa + onay).
  Toplam tavan 110 → **125 GPU-sa** (kullanıcı talimatı 2026-10-11). Aşılırsa düşme sırası: E1 → B1 doğrulaması.

## 7. Değişmezler
- Test kilidi Ç3 bitene kadar kapalı. Seed seçimi yok; arıza yeniden-koşumu bir kez. Bu dosyayla çelişen uygulama
  hatası düzeltilir, karar kuralı değiştirilmez.
