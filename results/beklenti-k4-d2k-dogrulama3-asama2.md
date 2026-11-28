# Beklenti Kapısı — kuyruk `k4-d2k-dogrulama3` aşama 2 → **GEÇTİ**
*2026-10-10 23:55* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2k-dogrulama3.beklenti.json` · 2 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| B2_tune_d2k_m02 | 1 | 0.969 | 0.969 | 705.1 |
| B2_tune_d2k_m04 | 1 | 0.9718 | 0.9718 | 704.5 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 2 başarılı koşum (en az 2) |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m02/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m04/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m02/s3 egitim_sure_sn=639.7 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m04/s3 egitim_sure_sn=639 ∈ [150,3600] |
