# K4 Protokol — Ek D: K5 test açılışı ve CCPD2020 val (B1g) ÖN-KAYDI

*Şef, 2026-10-11 01:00. Bu dosya CCPD2019 ve CCPD2020 test kümelerine ve CCPD2020 val'e HİÇBİR model
uygulanmadan önce yazıldı; ilk test/B1g değerlendirmesinden sonra değiştirilmez (M1). Ç1 (v2 + Ek A + Ek B) ve
Ç2 (Ek C + C-1) kararları değişmez.*

## 0. Bağlam
- K5 çıkışı **(b) GEÇEMEDİ, nedeni anlaşıldı** — kullanıcı kararı, 2026-10-11 (Ç1 H_C p = 0.51; Ç2 H2_B |etki| < m2;
  Ç2 H2_R2 ajan > B1 anlamlı). Test açılışı bu kararı DEĞİŞTİRMEZ; mutlak doğruluk ve genelleme düzeyini raporlar.
- Ajan finalisti iki çalışmada da B0 olduğundan §4.3(3)/§6.4'teki "ajan finalisti tam × 3" yoktur; §8.1 tam-rejim
  testi atlanır (iki taraf aynı).

## 1. Değerlendirilecek modeller (liste sabit; sonuçtan bağımsız; seed seçimi yok)
| Grup | Modeller | Rol |
|---|---|---|
| T-tam | B0 tam s1–s3 (Ç1 K3 baseline_s1..s3) + B2 m04 tam s1 (Ek A3) | §6.5 K5 kalemi + A3 betimsel |
| T-Ç1 | Ç1 proxy dondurma kaydındaki B0 s1–s5 ve B2_tune_m04 s1–s5 (`sonuclar/k4-dondurma-proxy.json`) | betimsel, eşleştirilmiş |
| T-Ç2 | Ç2 dondurma kaydındaki B0 d2k s1–s5 ve B2_tune_d2k_m02 s1–s5 (`sonuclar/k4-d2k-dondurma.json`) | betimsel, eşleştirilmiş |
- Her modelin best.pt sha256'sı dondurma kaydıyla (T-tam için run dizinindeki best.pt ile) eşleşmelidir.

## 2. Kümeler (her model her kümede BİR kez)
- **CCPD2019 resmî test**: resmî bölmenin test listesi (`data/splits/ccpd_official`) ve alt kümeleri (base-test,
  blur, challenge, db, fn, rotate, tilt, weather), K2'de temizlenmiş haliyle. Kurulum `ccpd_to_yolo.py ... --test`.
- **CCPD2020 resmî test** (`KILITLI_ccpd2020_test.yaml`).
- **CCPD2020 resmî val** (B1g, Ek B): ince ayarsız; T-tam + T-Ç1 modelleri (+ T-Ç2 betimsel).
- Ayarlar `onay_degerlendir.py` ile birebir aynı (imgsz 640, batch 32, rect, fp16 eşleniği, save_json).
- Tek sefer: `sonuclar/test/KILIT_K5.json` (O_EXCL); mühür `sonuclar/test/MUHUR.json` (çıktı sha256 + zaman).

## 3. Analiz (önceden sabit)
- **Birincil metrik:** mAP50-95 (her alt küme ayrı; ağırlıksız ortalama ayrıca). İkincil: mAP50.
- **B1g ikincil aile (Ek B; Holm, iki yönlü):** CCPD2020 val, eşleştirilmiş t (df 4): (i) Ç1 m04 vs B0 proxy (n=5);
  (ii) Ç2 m02 vs B0 d2k (n=5). Anlamlı = Holm p < 0.05. T-tam betimsel (B0 n=3 ort ± SD; m04 n=1).
- **K5 test ailesi (ayrı aile; Holm, iki yönlü):** her test kümesi grubunda (CCPD2019 test hepsi, CCPD2020 test)
  ve her çalışmada finalist-rakip vs B0, eşleştirilmiş t, n=5: Ç1 m04 vs B0 (2 küme) + Ç2 m02 vs B0 (2 küme) = 4 test.
  Alt küme sonuçları betimsel (düzeltilmemiş). Ajan-vs-B0 testleri iki çalışmada da atlanır (finalist B0).
- Hiçbir test/B1g sonucu herhangi bir seçimi, kartı veya K5 çıkışını değiştirmez.

## 4. Bütçe
- Test ≈ 0.23 sa/model × 24 ≈ 5.5 GPU-sa; CCPD2020 val ≈ 90 s × 24 ≈ 0.6 sa. Toplam tavan 110 korunur.

## 5. Ek (2026-10-11, HİÇBİR test/B1g değerlendirmesinden önce; Ek E ile)
- Test açılışı Çalışma 3 (Ek E) bitene kadar ERTELENİR. §1'e **T-Ç3** grubu eklenir: Ç3 dondurma kaydındaki B0 D2k-b
  s1–s5 + A3 finalisti s1–s5 + B2 finalisti s1–s5 (finalist B0 ise yinelenmez). §3 K5 ailesine Ek E §5.3'teki 4 test
  eklenir (toplam 8, tek Holm ailesi). B1g ailesine Ç3 A3 finalisti vs B0 ve vs B2 (CCPD2020 val) eklenir.
