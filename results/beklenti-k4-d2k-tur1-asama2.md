# Beklenti Kapısı — kuyruk `k4-d2k-tur1` aşama 2 → **GEÇTİ**
*2026-10-10 17:51* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2k-tur1.beklenti.json` · 10 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| H01_altornek_d2k | 2 | 0.97 | 0.9684, 0.9715 | 715.3 |
| B1_rs_k00_d2k | 2 | 0.8402 | 0.8404, 0.8399 | 926.5 |
| B2_tune_d2k_m01 | 2 | 0.9716 | 0.9716, 0.9717 | 711.0 |
| H02_motion_d2k | 2 | 0.9631 | 0.9629, 0.9633 | 714.2 |
| B1_rs_k01_d2k | 2 | 0.8046 | 0.8024, 0.8068 | 870.0 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 10 başarılı koşum (en az 10) |
| 🟢 OK | farkli_seedler_farkli | H01_altornek_d2k: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B1_rs_k00_d2k: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_d2k_m01: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | H02_motion_d2k: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B1_rs_k01_d2k: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | H01_altornek_d2k/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k00_d2k/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m01/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H02_motion_d2k/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k01_d2k/s1 val_mAP50=0.9909 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m01/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H01_altornek_d2k/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k00_d2k/s2 val_mAP50=0.9949 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H02_motion_d2k/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k01_d2k/s2 val_mAP50=0.9945 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H01_altornek_d2k/s1 egitim_sure_sn=647.7 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k00_d2k/s1 egitim_sure_sn=863.3 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m01/s1 egitim_sure_sn=645 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | H02_motion_d2k/s1 egitim_sure_sn=647.8 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k01_d2k/s1 egitim_sure_sn=814.2 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m01/s2 egitim_sure_sn=645.1 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | H01_altornek_d2k/s2 egitim_sure_sn=648.1 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k00_d2k/s2 egitim_sure_sn=857.2 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | H02_motion_d2k/s2 egitim_sure_sn=649.3 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k01_d2k/s2 egitim_sure_sn=791.7 ∈ [150,3600] |
