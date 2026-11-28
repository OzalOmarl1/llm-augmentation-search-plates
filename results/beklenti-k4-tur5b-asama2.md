# Beklenti Kapısı — kuyruk `k4-tur5b` aşama 2 → **GEÇTİ**
*2026-10-10 06:59* · metrik `val_mAP50_95` (max) · beklenti: `k4-tur5b.beklenti.json` · 2 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| B2_tune_m02 | 1 | 0.9818 | 0.9818 | 2394.5 |
| B2_tune_m04 | 1 | 0.9833 | 0.9833 | 2396.3 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 2 başarılı koşum (en az 2) |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | B2_tune_m02/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m04/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m02/s3 egitim_sure_sn=2327 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_m04/s3 egitim_sure_sn=2328 ∈ [900,9500] |
