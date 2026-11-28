# Beklenti Kapısı — kuyruk `k4-d2kb-tur2` aşama 2 → **GEÇTİ**
*2026-10-11 18:12* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2kb-tur2.beklenti.json` · 6 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| A3_llm_j02_d2kb | 2 | 0.9698 | 0.9691, 0.9705 | 801.5 |
| B1_rs_k07_d2kb | 2 | 0.8363 | 0.827, 0.8457 | 877.1 |
| B2_tune_d2kb_m02 | 2 | 0.9609 | 0.9634, 0.9584 | 741.0 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 6 başarılı koşum (en az 6) |
| 🟢 OK | farkli_seedler_farkli | A3_llm_j02_d2kb: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B1_rs_k07_d2kb: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_d2kb_m02: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | A3_llm_j02_d2kb/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k07_d2kb/s1 val_mAP50=0.9949 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m02/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_j02_d2kb/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k07_d2kb/s2 val_mAP50=0.9949 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m02/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_j02_d2kb/s1 egitim_sure_sn=784.6 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k07_d2kb/s1 egitim_sure_sn=877.5 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m02/s1 egitim_sure_sn=696.7 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | A3_llm_j02_d2kb/s2 egitim_sure_sn=671.7 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k07_d2kb/s2 egitim_sure_sn=738.2 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2kb_m02/s2 egitim_sure_sn=643.1 ∈ [150,3600] |
