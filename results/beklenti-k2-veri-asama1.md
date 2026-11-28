# Beklenti Kapısı — kuyruk `k2-veri` aşama 1 → **GEÇTİ**
*2026-10-07 15:28* · metrik `veri_hata_sayisi` (min) · beklenti: `k2-veri.beklenti.json` · 2 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| veri_dogrula_duman | 1 | 0 | 0 | 67.9 |
| veri_sizinti_duman | 1 | 0 | 0 | 2.4 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 2 başarılı koşum (en az 2) |
| 🟢 OK | aralik | veri_dogrula_duman: ort 0 ∈ [0, 0] (dogrula 2026-10-07 14:2x (ccpd_dogrulama.json): toplam eksik 0, ayrıştırılamayan 0; duman sizinti hash_okunamayan 0 — okunamayan/eksik dosya beklenmez) |
| 🟢 OK | aralik | veri_sizinti_duman: ort 0 ∈ [0, 0] (dogrula 2026-10-07 14:2x (ccpd_dogrulama.json): toplam eksik 0, ayrıştırılamayan 0; duman sizinti hash_okunamayan 0 — okunamayan/eksik dosya beklenmez) |
| 🟢 OK | ikincil_aralik | veri_dogrula_duman/s0 toplam_eksik=0 ∈ [0,0] |
| 🟢 OK | ikincil_aralik | veri_dogrula_duman/s0 train_liste=1e+05 ∈ [100000,100000] |
| 🟢 OK | ikincil_aralik | veri_dogrula_duman/s0 val_liste=1e+05 ∈ [99996,99996] |
| 🟢 OK | ikincil_aralik | veri_dogrula_duman/s0 train_boyut_okunan=500 ∈ [500,500] |
| 🟢 OK | ikincil_aralik | veri_sizinti_duman/s0 n_train=3000 ∈ [3000,3000] |
| 🟢 OK | ikincil_aralik | veri_sizinti_duman/s0 n_test=3000 ∈ [3000,3000] |
| 🟢 OK | ikincil_aralik | veri_sizinti_duman/s0 n_weather_dev=3000 ∈ [3000,3000] |
