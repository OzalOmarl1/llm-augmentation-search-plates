# Beklenti Kapısı — kuyruk `k4-d2kb-tur6` aşama 2 → **GEÇTİ**
*2026-10-11 23:33* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2kb-tur6.beklenti.json` · 6 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| A3_llm_j06_d2kb | 2 | 0.9725 | 0.9724, 0.9726 | 734.8 |
| B1_rs_k11_d2kb | 2 | 0.8043 | 0.7986, 0.8101 | 817.2 |
| B2_tune_d2kb_m06 | 2 | 0.9428 | 0.9413, 0.9443 | 737.6 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 6 başarılı koşum (en az 6) |
| 🟢 OK | farkli_seedler_farkli | A3_llm_j06_d2kb: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B1_rs_k11_d2kb: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_d2kb_m06: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | A3_llm_j06_d2kb/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k11_d2kb/s1 val_mAP50=0.9945 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m06/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_j06_d2kb/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k11_d2kb/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m06/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_j06_d2kb/s1 egitim_sure_sn=665.2 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k11_d2kb/s1 egitim_sure_sn=746 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m06/s1 egitim_sure_sn=675.7 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | A3_llm_j06_d2kb/s2 egitim_sure_sn=665.8 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k11_d2kb/s2 egitim_sure_sn=747.1 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m06/s2 egitim_sure_sn=665.6 ∈ [150,3600] |
