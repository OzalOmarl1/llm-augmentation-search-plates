# Beklenti Kapısı — kuyruk `c4-dogrulama` aşama 2 → **GEÇTİ**
*2026-10-14 02:28* · metrik `val_mAP50_95` (max) · beklenti: `c4-dogrulama.beklenti.json` · 3 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| A3_llm_c4_j03 | 1 | 0.9821 | 0.9821 | 2750.2 |
| B2_tune_c4_m02 | 1 | 0.9817 | 0.9817 | 2794.0 |
| A3_llm_c4_j06 | 1 | 0.9828 | 0.9828 | 2829.3 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 3 başarılı koşum (en az 3) |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j03/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m02/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j06/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j03/s3 egitim_sure_sn=2627 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m02/s3 egitim_sure_sn=2671 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j06/s3 egitim_sure_sn=2702 ∈ [900,9500] |
