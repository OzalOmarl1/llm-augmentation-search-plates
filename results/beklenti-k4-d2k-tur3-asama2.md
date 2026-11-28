# Beklenti Kapısı — kuyruk `k4-d2k-tur3` aşama 2 → **GEÇTİ**
*2026-10-10 21:15* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2k-tur3.beklenti.json` · 6 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| H08_doz_H01_d2k | 2 | 0.9705 | 0.9712, 0.9699 | 701.0 |
| B1_rs_k04_d2k | 2 | 0.8244 | 0.8236, 0.8253 | 811.4 |
| B2_tune_d2k_m03 | 2 | 0.8923 | 0.8777, 0.9069 | 715.7 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 6 başarılı koşum (en az 6) |
| 🟢 OK | farkli_seedler_farkli | H08_doz_H01_d2k: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B1_rs_k04_d2k: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_d2k_m03: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | H08_doz_H01_d2k/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k04_d2k/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m03/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H08_doz_H01_d2k/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k04_d2k/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m03/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H08_doz_H01_d2k/s1 egitim_sure_sn=646.6 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k04_d2k/s1 egitim_sure_sn=779.3 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m03/s1 egitim_sure_sn=656.6 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | H08_doz_H01_d2k/s2 egitim_sure_sn=624.5 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k04_d2k/s2 egitim_sure_sn=712.1 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m03/s2 egitim_sure_sn=643.8 ∈ [150,3600] |
