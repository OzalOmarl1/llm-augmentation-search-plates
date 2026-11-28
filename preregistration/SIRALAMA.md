# SIRALAMA (v2)

Sıralama ve gerekçe `hipotezler/oncelik.md` dosyasında. Bağlayıcı kurallar `hipotezler/K4-protokol.md` (v2).
v1 taslak `hipotezler/_v1/` altında.

| Mod | Sıra |
|---|---|
| A (8 slot) | H01, H02, H03 (tur 1; H01/H02 s2 ölçümü) · H04, H05, H06 (tur 2) · H08 (tur 3) · H09 (tur 4) · yedek H07 |
| B (6 slot) | H01–H04 · H08 · H09 · yedek H05 → H06 → H07 |

Öldürülen kart: yok (2026-10-08, K4 başlamadı). v1'in H05/H06/H07 kartları (hsv_v, gama, gürültü) koşulmadan
çıkarıldı (oncelik.md §3).

---

## Ç4 (Ek F, TASLAK — 2026-10-12; şef mührü bekliyor)

Kapanmış kartlar ve öğrenilenler (orkestrasyon_durumu.md, Ç1 ve Ç2):
- **Ç1:**
  - H02 öldü: koruma ihlali (val_db 0.97251 < 0.97331).
  - H01 doğrulamada öldü: Δ(s3) −0.00054.
  - H04 doğrulamada öldü: Δ(s3) −0.00293.
  - H03 elendi: sıra 3.
  - H08 elendi: doz kazancı yok, +0.00047 < +0.00165.
  - H09 öldü: koruma, val_db 0.97302 < 0.97331.
  - Ortak neden: tek-değişkenli etkiler (≤ 0.002) seed gürültüsünün (σ̂_Δ 0.0031) altında kaldı.
- **Ç2:**
  - H01 doğrulamada öldü: Δ(s3) −0.00127.
  - H02 öldü: 3 koruma ihlali.
  - H03 öldü: Δ̄_T ≤ 0.
  - H04 öldü: Δ̄_T ≤ 0.
  - H08 öldü: Δ̄_T ≤ 0.
  - H05 öldü: val_tilt koruması.
- **Ç3:** Kart yoktu (A3 j01–j06).
  - A3 onayda kazandı.
  - Testte B2'nin gerisinde kaldı (−0.0116, Holm 0.031; fn −0.032).
  - Ç4 bu bulgudan esinlenmiştir (Ek F §0.2).

| Kart | Tek satır | Beklenen kazanç × olasılık / maliyet | Sıra gerekçesi |
|---|---|---|---|
| **H10** (H4_A) | A3' vs B2', aynı uzay/sinyal/sıcak başlangıç/bütçe, HARİCİ test, n = 10 | Beklenen D̄ ≈ 0 (−0.012 … +0.006). Pozitif-anlamlı olasılığı düşük (Rodrigues 2026). Maliyet 38.8 GPU-sa | Tezin çekirdek sorusu (algoritma karşılaştırması). Olumsuz sonuç da B-çıkışı olarak yayınlanabilir |
| **H11** (H4_B) | A3' finalisti vs B0, HARİCİ test, n = 10 | Beklenen D̄ −0.005 … +0.010. Olasılık H10'dan yüksek (m04 Ç1'de teste aktarıldı +0.0082). Ek maliyet yalnız 6.5 GPU-sa (B0 s6–s13) | H10 ile aynı koşumları paylaşır. Kazanç/maliyet oranı en yüksek kart |

- İki kart aynı kuyrukla üretilir. Yürütme sırası seçimi yoktur.
- Holm ailesi {H10, H11}.
- Ablasyon (A3'-soğuk) için kart açılmaz. Ablasyon Ek F §8.4'te ön-kayıtlıdır ve düşme sırasında ilk düşen kalemdir (D1).
- **İki kart da KULLANICI ONAYI GEREKİR:** yeni HARİCİ veri seti, yeni dilim/sinyal, toplam bütçe tavanı.
