# Beklenti Kapısı — kuyruk `c4-tur4` aşama 2 → **GEÇTİ**
*2026-10-13 10:08* · metrik `val_mAP50_95` (max) · beklenti: `c4-tur4.beklenti.json` · 4 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| A3_llm_c4_j04 | 2 | 0.9824 | 0.9826, 0.9821 | 2801.8 |
| B2_tune_c4_m04 | 2 | 0.9597 | 0.9596, 0.9598 | 2759.8 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 4 başarılı koşum (en az 4) |
| 🟢 OK | farkli_seedler_farkli | A3_llm_c4_j04: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_c4_m04: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j04/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m04/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j04/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m04/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j04/s1 egitim_sure_sn=2632 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m04/s1 egitim_sure_sn=2637 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j04/s2 egitim_sure_sn=2725 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m04/s2 egitim_sure_sn=2636 ∈ [900,9500] |
