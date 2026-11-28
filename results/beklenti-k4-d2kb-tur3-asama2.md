# Beklenti Kapısı — kuyruk `k4-d2kb-tur3` aşama 2 → **GEÇTİ**
*2026-10-11 19:34* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2kb-tur3.beklenti.json` · 6 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| A3_llm_j03_d2kb | 2 | 0.9714 | 0.9714, 0.9713 | 738.8 |
| B1_rs_k08_d2kb | 2 | 0.7371 | 0.7358, 0.7385 | 856.5 |
| B2_tune_d2kb_m03 | 2 | 0.9703 | 0.97, 0.9705 | 744.4 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 6 başarılı koşum (en az 6) |
| 🟢 OK | farkli_seedler_farkli | A3_llm_j03_d2kb: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B1_rs_k08_d2kb: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_d2kb_m03: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | A3_llm_j03_d2kb/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k08_d2kb/s1 val_mAP50=0.9945 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m03/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_j03_d2kb/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k08_d2kb/s2 val_mAP50=0.9939 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m03/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_j03_d2kb/s1 egitim_sure_sn=668.7 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k08_d2kb/s1 egitim_sure_sn=786.6 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m03/s1 egitim_sure_sn=675.1 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | A3_llm_j03_d2kb/s2 egitim_sure_sn=668.1 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k08_d2kb/s2 egitim_sure_sn=783.2 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m03/s2 egitim_sure_sn=673.8 ∈ [150,3600] |
