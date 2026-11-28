# Beklenti Kapısı — kuyruk `k4-d2kb-e1` aşama 2 → **GEÇTİ**
*2026-10-12 01:11* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2kb-e1.beklenti.json` · 4 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| A3_llm_j06_d2kb | 2 | 0.9728 | 0.973, 0.9726 | 718.5 |
| B2_tune_d2kb_m04 | 2 | 0.9692 | 0.9687, 0.9697 | 733.5 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 4 başarılı koşum (en az 4) |
| 🟢 OK | farkli_seedler_farkli | A3_llm_j06_d2kb: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_d2kb_m04: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | A3_llm_j06_d2kb/s4 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m04/s4 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_j06_d2kb/s5 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m04/s5 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_j06_d2kb/s4 egitim_sure_sn=651.6 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m04/s4 egitim_sure_sn=661.1 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | A3_llm_j06_d2kb/s5 egitim_sure_sn=651.5 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m04/s5 egitim_sure_sn=671.4 ∈ [150,3600] |
