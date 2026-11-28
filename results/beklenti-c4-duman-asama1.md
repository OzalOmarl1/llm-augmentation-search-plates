# Beklenti Kapısı — kuyruk `c4-duman` aşama 1 → **GEÇTİ**
*2026-10-12 17:17* · metrik `val_mAP50_95` (max) · beklenti: `c4-duman.beklenti.json` · 1 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| c4_duman_D1 | 1 | 0.8559 | 0.8559 | 385.6 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 1 başarılı koşum (en az 1) |
| 🟢 OK | aralik | c4_duman_D1: ort 0.8559 ∈ [0.05, 1.0] (k4-duman.beklenti.json aşama 1 (2k×3 ≈94 optimizer adımı); Ç1 B0 duman 0.884) |
| 🟢 OK | ikincil_aralik | c4_duman_D1/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | c4_duman_D1/s1 egitim_sure_sn=232.8 ∈ [30,2200] |
