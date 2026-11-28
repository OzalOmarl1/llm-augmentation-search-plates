# Beklenti Kapısı — kuyruk `k4-tur2a` aşama 2 → **GEÇTİ**
*2026-10-09 13:55* · metrik `val_mAP50_95` (max) · beklenti: `k4-tur2a.beklenti.json` · 4 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| H04_sis | 1 | 0.9813 | 0.9813 | 2460.4 |
| B1_rs_k03 | 1 | 0.8729 | 0.8729 | 3154.0 |
| B2_tune_m02 | 2 | 0.9832 | 0.9832, 0.9833 | 2407.4 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 4 başarılı koşum (en az 4) |
| 🟢 OK | farkli_seedler_farkli | B2_tune_m02: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | H04_sis/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k03/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m02/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m02/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H04_sis/s1 egitim_sure_sn=2390 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B1_rs_k03/s1 egitim_sure_sn=3085 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_m02/s1 egitim_sure_sn=2334 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_m02/s2 egitim_sure_sn=2335 ∈ [900,9500] |
