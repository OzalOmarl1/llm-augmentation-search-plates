# Beklenti Kapısı — kuyruk `k4-duman` aşama 1 → **GEÇTİ**
*2026-10-08 16:50* · metrik `val_mAP50_95` (max) · beklenti: `k4-duman.beklenti.json` · 4 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| k4_duman_B0 | 1 | 0.8623 | 0.8623 | 191.0 |
| k4_duman_hepsi8 | 1 | 0.8296 | 0.8296 | 190.6 |
| k4_duman_B1_k00 | 1 | 0.7003 | 0.7003 | 174.6 |
| k4_duman_B2_m01 | 1 | 0.883 | 0.883 | 181.1 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 4 başarılı koşum (en az 4) |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | aralik | k4_duman_B0: ort 0.8623 ∈ [0.05, 1.0] (k3-baseline.beklenti.json aşama 1 (≈94 optimizer adımı, 2/3'ü warmup); B0 duman ölçümü 0.884 (orkestrasyon_durumu 15:52)) |
| 🟢 OK | aralik | k4_duman_hepsi8: ort 0.8296 ∈ [0.05, 1.0] (k3-baseline.beklenti.json aşama 1 (≈94 optimizer adımı, 2/3'ü warmup); B0 duman ölçümü 0.884 (orkestrasyon_durumu 15:52)) |
| 🟢 OK | aralik | k4_duman_B1_k00: ort 0.7003 ∈ [0.05, 1.0] (k3-baseline.beklenti.json aşama 1 (≈94 optimizer adımı, 2/3'ü warmup); B0 duman ölçümü 0.884 (orkestrasyon_durumu 15:52)) |
| 🟢 OK | aralik | k4_duman_B2_m01: ort 0.883 ∈ [0.05, 1.0] (k3-baseline.beklenti.json aşama 1 (≈94 optimizer adımı, 2/3'ü warmup); B0 duman ölçümü 0.884 (orkestrasyon_durumu 15:52)) |
| 🟢 OK | ikincil_aralik | k4_duman_B0/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | k4_duman_hepsi8/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | k4_duman_B1_k00/s1 val_mAP50=0.992 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | k4_duman_B2_m01/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | k4_duman_B0/s1 egitim_sure_sn=114.8 ∈ [30,1800] |
| 🟢 OK | ikincil_aralik | k4_duman_hepsi8/s1 egitim_sure_sn=123.5 ∈ [30,1800] |
| 🟢 OK | ikincil_aralik | k4_duman_B1_k00/s1 egitim_sure_sn=98 ∈ [30,1800] |
| 🟢 OK | ikincil_aralik | k4_duman_B2_m01/s1 egitim_sure_sn=105.7 ∈ [30,1800] |
| 🟢 OK | sure_orani | k4_duman_hepsi8/k4_duman_B0 süre oranı 1.00 ≤ 4.0 |
| 🟢 OK | sure_orani | k4_duman_B1_k00/k4_duman_B0 süre oranı 0.91 ≤ 4.0 |
| 🟢 OK | sure_orani | k4_duman_B2_m01/k4_duman_B0 süre oranı 0.95 ≤ 4.0 |
