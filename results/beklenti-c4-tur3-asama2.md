# Beklenti Kapısı — kuyruk `c4-tur3` aşama 2 → **GEÇTİ**
*2026-10-13 06:59* · metrik `val_mAP50_95` (max) · beklenti: `c4-tur3.beklenti.json` · 4 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| A3_llm_c4_j03 | 2 | 0.9827 | 0.9825, 0.9829 | 2774.8 |
| B2_tune_c4_m03 | 2 | 0.9775 | 0.9773, 0.9777 | 2795.1 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 4 başarılı koşum (en az 4) |
| 🟢 OK | farkli_seedler_farkli | A3_llm_c4_j03: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_c4_m03: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j03/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m03/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j03/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m03/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j03/s1 egitim_sure_sn=2645 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m03/s1 egitim_sure_sn=2675 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j03/s2 egitim_sure_sn=2659 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m03/s2 egitim_sure_sn=2668 ∈ [900,9500] |
