# Beklenti Kapısı — kuyruk `k4-d2kb-tur4` aşama 2 → **GEÇTİ**
*2026-10-11 20:53* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2kb-tur4.beklenti.json` · 6 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| A3_llm_j04_d2kb | 2 | 0.9721 | 0.9709, 0.9734 | 736.8 |
| B1_rs_k09_d2kb | 2 | 0.7793 | 0.761, 0.7976 | 771.5 |
| B2_tune_d2kb_m04 | 2 | 0.9688 | 0.9703, 0.9673 | 746.4 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 6 başarılı koşum (en az 6) |
| 🟢 OK | farkli_seedler_farkli | A3_llm_j04_d2kb: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B1_rs_k09_d2kb: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_d2kb_m04: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | A3_llm_j04_d2kb/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k09_d2kb/s1 val_mAP50=0.9948 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m04/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_j04_d2kb/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k09_d2kb/s2 val_mAP50=0.9948 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m04/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_j04_d2kb/s1 egitim_sure_sn=667.5 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k09_d2kb/s1 egitim_sure_sn=701.5 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m04/s1 egitim_sure_sn=678.8 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | A3_llm_j04_d2kb/s2 egitim_sure_sn=667.6 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k09_d2kb/s2 egitim_sure_sn=700.4 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m04/s2 egitim_sure_sn=676.1 ∈ [150,3600] |
