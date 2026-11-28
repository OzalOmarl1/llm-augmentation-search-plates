# Beklenti Kapısı — kuyruk `k4-tur5` aşama 2 → **GEÇTİ**
*2026-10-10 05:38* · metrik `val_mAP50_95` (max) · beklenti: `k4-tur5.beklenti.json` · 4 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| H01_altornek | 1 | 0.9818 | 0.9818 | 2372.9 |
| B2_tune_m06 | 2 | 0.9812 | 0.9814, 0.981 | 2401.4 |
| H04_sis | 1 | 0.9809 | 0.9809 | 2455.4 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 4 başarılı koşum (en az 4) |
| 🟢 OK | farkli_seedler_farkli | B2_tune_m06: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | H01_altornek/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m06/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H04_sis/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m06/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H01_altornek/s3 egitim_sure_sn=2305 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_m06/s1 egitim_sure_sn=2337 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | H04_sis/s3 egitim_sure_sn=2387 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_m06/s2 egitim_sure_sn=2330 ∈ [900,9500] |
