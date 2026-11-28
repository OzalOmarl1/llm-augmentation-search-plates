# Beklenti Kapısı — kuyruk `k4-d2kb-tur1` aşama 2 → **GEÇTİ**
*2026-10-11 16:47* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2kb-tur1.beklenti.json` · 6 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| A3_llm_j01_d2kb | 2 | 0.9693 | 0.9678, 0.9707 | 828.7 |
| B1_rs_k06_d2kb | 2 | 0.8213 | 0.8214, 0.8211 | 824.7 |
| B2_tune_d2kb_m01 | 2 | 0.9119 | 0.9182, 0.9056 | 835.4 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 6 başarılı koşum (en az 6) |
| 🟢 OK | farkli_seedler_farkli | A3_llm_j01_d2kb: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B1_rs_k06_d2kb: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_d2kb_m01: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | A3_llm_j01_d2kb/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k06_d2kb/s1 val_mAP50=0.9949 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m01/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_j01_d2kb/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k06_d2kb/s2 val_mAP50=0.9949 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m01/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_j01_d2kb/s1 egitim_sure_sn=711.4 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k06_d2kb/s1 egitim_sure_sn=733.7 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m01/s1 egitim_sure_sn=787 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | A3_llm_j01_d2kb/s2 egitim_sure_sn=789.9 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k06_d2kb/s2 egitim_sure_sn=760.7 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m01/s2 egitim_sure_sn=723.6 ∈ [150,3600] |
