# K4 Protokol v2 — Ek A (şef, 2026-10-08, ilk K4 koşumundan ÖNCE)

Bu ek `K4-protokol.md` (v2) ile birlikte okunur. Çelişki olursa bu ek geçerlidir. M1 kuralı korunur: ilk K4
koşumundan sonra bu ek de değiştirilmez. Hiçbir K4 sonucu görülmeden yazıldı; gerekçe yalnız güç ve bütçedir.

| # | Değişiklik | Gerekçe |
|---|---|---|
| A1 | Toplam GPU bütçesi tavanı **80 → 100 GPU-sa**. | Kullanıcı hedefi Q1 (2026-10-08). §8.2(b)'ye göre proxy final testinin gücü n=3'te 0.21–0.64. Ek bütçenin maliyeti yalnız zaman. |
| A2 | **E1 zorunlu.** §6.5'teki koşul kaldırıldı: üç kol finalisti (ajan, B1, B2) ve B0 proxy için s4 ve s5 koşulur (4 model × 2 = 8 koşum). §8.1'deki H_B/H_C testleri **n=5** ile yapılır. | Güç. n=5'te λ √(5/3) ≈ 1.29 kat büyür. |
| A3 | **Rakip finalistleri tam rejimde 1 seed (s1)** ile koşulur: B1 finalisti ve B2 finalisti (finalist B0 ise koşulmaz). Bu sonuçlar **betimseldir** ve birincil hipotez ailesine girmez. Ajan finalisti tam rejimde 3 seed ile koşulur (§6.4, değişmedi). | P3 kısıtını hafifletir: rakiplerin proxy dışında da görülmesi. 3 seed bütçeye sığmaz; bu beyan edilir. |
| A4 | Bütçe tablosuna eklenenler: E1 için 8 proxy (4 model × s4,s5) ≈ 6.4 sa plan; A3 için 2 tam ≈ 13.6 sa plan. Yeni plan toplamı ≈ 77.1 + 6.4 + 13.6 = **97.1 sa** (tavan 100). | Ölçülen birimle ≈ 88 sa. |
| A5 | Bütçe sıkışırsa düşme sırası (sonuçtan bağımsız): önce A3'ün B2 tam koşumu, sonra A3'ün B1 tam koşumu. E1 ve ajan tam rejimi korunur. | Birincil test gücü önceliklidir. |

Not: E1 ile birlikte B0 proxy s4 ve s5 koşumları eşleştirilmiş referans olur. Aynı komut kullanılır (§6.1), yalnız
`--seed 4/5` değişir.
