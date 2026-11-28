# Beklenti Kapısı — kuyruk `k4-d2k-dogrulama` aşama 2 → **GEÇTİ**
*2026-10-10 23:04* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2k-dogrulama.beklenti.json` · 3 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| H01_altornek_d2k | 1 | 0.9705 | 0.9705 | 706.8 |
| B2_tune_d2k_m05 | 2 | 0.919 | 0.9126, 0.9255 | 703.0 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 3 başarılı koşum (en az 3) |
| 🟢 OK | farkli_seedler_farkli | B2_tune_d2k_m05: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | H01_altornek_d2k/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m05/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m05/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H01_altornek_d2k/s3 egitim_sure_sn=641.5 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m05/s1 egitim_sure_sn=638 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m05/s2 egitim_sure_sn=638.5 ∈ [150,3600] |
