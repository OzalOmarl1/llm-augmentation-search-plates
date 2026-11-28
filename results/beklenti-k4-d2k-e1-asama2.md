# Beklenti Kapısı — kuyruk `k4-d2k-e1` aşama 2 → **GEÇTİ**
*2026-10-11 00:20* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2k-e1.beklenti.json` · 2 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| B2_tune_d2k_m02 | 2 | 0.9703 | 0.9721, 0.9685 | 706.0 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 2 başarılı koşum (en az 2) |
| 🟢 OK | farkli_seedler_farkli | B2_tune_d2k_m02: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m02/s4 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m02/s5 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m02/s4 egitim_sure_sn=640.9 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m02/s5 egitim_sure_sn=640.1 ∈ [150,3600] |
