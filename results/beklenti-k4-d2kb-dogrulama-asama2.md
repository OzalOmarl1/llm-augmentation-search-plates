# Beklenti Kapısı — kuyruk `k4-d2kb-dogrulama` aşama 2 → **GEÇTİ**
*2026-10-12 00:22* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2kb-dogrulama.beklenti.json` · 4 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| A3_llm_j05_d2kb | 1 | 0.9723 | 0.9723 | 704.5 |
| B2_tune_d2kb_m03 | 1 | 0.9699 | 0.9699 | 738.9 |
| A3_llm_j06_d2kb | 1 | 0.9745 | 0.9745 | 728.7 |
| B2_tune_d2kb_m04 | 1 | 0.9693 | 0.9693 | 727.9 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 4 başarılı koşum (en az 4) |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | A3_llm_j05_d2kb/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m03/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_j06_d2kb/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m04/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_j05_d2kb/s3 egitim_sure_sn=634.4 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m03/s3 egitim_sure_sn=670.2 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | A3_llm_j06_d2kb/s3 egitim_sure_sn=661.7 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m04/s3 egitim_sure_sn=660.9 ∈ [150,3600] |
