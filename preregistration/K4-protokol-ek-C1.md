# Ek C-1 — Ç2 İNCELE eşiklerinin tavan payına ölçeklenmesi (şef, 2026-10-10 09:45)

*HİÇBİR Ç2 koşumundan önce yazıldı (runs/ altında d2k koşumu 0). Ek C (sha256 d0baa2ec…) ile birlikte okunur; çelişirse
bu ek geçerlidir. İlk Ç2 koşumundan sonra değiştirilmez (M1).*

**Sorun (uygulama denetiminde bulundu, sonuçtan bağımsız):** Ç1 §4.1 İNCELE eşikleri ("görülmemiş kadar iyi"; kart
eşikleri, varsayılan +0.0094) Ç1 proxy rejiminin tavan payına göre yazıldı (B0 S_bh 0.96551, tavan 0.995). D2k'da
tavan payı tasarım gereği daha büyüktür; aynı mutlak eşikler meşru büyük kazanımları otomatik doğrulamadan alıkoyar.

**Kural:** Ç2'de her İNCELE eşiği (kartın bütün anahtarları ve varsayılan 0.0094) şu oranla çarpılır:

  k = (0.995 − S̄_bh(B0 d2k, s1–s5)) / (0.995 − 0.96551),  alt sınır k ≥ 1.

- k yalnız P0 (B0) değerlerinden hesaplanır ve `sonuclar/d2k-esikler.json`'a yazılır.
- İNCELE'nin anlamı değişmez: şef sızıntı/boru hattı denetimi yapar; temizse ADAY olarak sıralamaya girer (Ç1 ile aynı).
- Başka hiçbir kural değişmez.
