# Beklenti Kapısı — kuyruk `c4-tur1` aşama 2 → **GEÇTİ**
*2026-10-13 00:40* · metrik `val_mAP50_95` (max) · beklenti: `c4-tur1.beklenti.json` · 4 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| A3_llm_c4_j01 | 2 | 0.9825 | 0.9827, 0.9824 | 2989.1 |
| B2_tune_c4_m01 | 2 | 0.9817 | 0.9809, 0.9826 | 2842.0 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 4 başarılı koşum (en az 4) |
| 🟢 OK | farkli_seedler_farkli | A3_llm_c4_j01: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_c4_m01: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j01/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m01/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j01/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m01/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j01/s1 egitim_sure_sn=2944 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m01/s1 egitim_sure_sn=2754 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j01/s2 egitim_sure_sn=2770 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m01/s2 egitim_sure_sn=2672 ∈ [900,9500] |
