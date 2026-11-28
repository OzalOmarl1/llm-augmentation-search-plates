# Beklenti Kapısı — kuyruk `k2-veri` aşama 3 → **GEÇTİ**
*2026-10-07 15:33* · metrik `veri_hata_sayisi` (min) · beklenti: `k2-veri.beklenti.json` · 2 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| veri_dogrula | 1 | 0 | 0 | 124.8 |
| veri_sizinti | 1 | 0 | 0 | 132.3 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 2 başarılı koşum (en az 2) |
| 🟢 OK | aralik | veri_dogrula: ort 0 ∈ [0, 0] (aynı (aşama 1); tam başlık okumada 720x1160 dışı boyut da hata sayılır — 1/100 ve 1/200 örneklemlerinde 0) |
| 🟢 OK | aralik | veri_sizinti: ort 0 ∈ [0, 0] (aynı (aşama 1); tam başlık okumada 720x1160 dışı boyut da hata sayılır — 1/100 ve 1/200 örneklemlerinde 0) |
| 🟢 OK | ikincil_aralik | veri_dogrula/s0 toplam_boyut_okunan=3.42e+05 ∈ [341978,341978] |
| 🟢 OK | ikincil_aralik | veri_dogrula/s0 train_liste=1e+05 ∈ [100000,100000] |
| 🟢 OK | ikincil_aralik | veri_dogrula/s0 val_liste=1e+05 ∈ [99996,99996] |
| 🟢 OK | ikincil_aralik | veri_sizinti/s0 n_train=1e+05 ∈ [100000,100000] |
| 🟢 OK | ikincil_aralik | veri_sizinti/s0 n_val=1e+05 ∈ [99996,99996] |
| 🟢 OK | ikincil_aralik | veri_sizinti/s0 n_test=1.42e+05 ∈ [141982,141982] |
| 🟢 OK | ikincil_aralik | veri_sizinti/s0 n_weather_dev=9999 ∈ [9999,9999] |
| 🟢 OK | ikincil_aralik | veri_sizinti/s0 ad_cakisma_train_x_test=0 ∈ [0,0] |
| 🟢 OK | ikincil_aralik | veri_sizinti/s0 ad_cakisma_train_x_val=0 ∈ [0,0] |
| 🟢 OK | ikincil_aralik | veri_sizinti/s0 ayni_plaka_train_x_test_test_goruntu_plakasi_train_te_var=2.575e+04 ∈ [25748,25748] |
| 🟢 OK | ikincil_aralik | veri_sizinti/s0 dhash_train_to_test_plakasi_trainde=2.575e+04 ∈ [25748,25748] |
