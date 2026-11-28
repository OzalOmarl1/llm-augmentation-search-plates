# Beklenti Kapısı — kuyruk `k4-d2k-tur2` aşama 2 → **GEÇTİ**
*2026-10-10 19:58* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2k-tur2.beklenti.json` · 10 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| H03_dikey_d2k | 2 | 0.9718 | 0.9721, 0.9714 | 711.0 |
| B1_rs_k02_d2k | 2 | 0.8572 | 0.8644, 0.85 | 779.6 |
| B2_tune_d2k_m02 | 2 | 0.9723 | 0.9739, 0.9707 | 712.0 |
| H04_sis_d2k | 2 | 0.9691 | 0.9694, 0.9688 | 720.2 |
| B1_rs_k03_d2k | 2 | 0.7817 | 0.7762, 0.7872 | 848.2 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 10 başarılı koşum (en az 10) |
| 🟢 OK | farkli_seedler_farkli | H03_dikey_d2k: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B1_rs_k02_d2k: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_d2k_m02: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | H04_sis_d2k: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B1_rs_k03_d2k: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | H03_dikey_d2k/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k02_d2k/s1 val_mAP50=0.9947 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m02/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H04_sis_d2k/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k03_d2k/s1 val_mAP50=0.9949 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m02/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H03_dikey_d2k/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k02_d2k/s2 val_mAP50=0.9949 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H04_sis_d2k/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k03_d2k/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H03_dikey_d2k/s1 egitim_sure_sn=645.1 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k02_d2k/s1 egitim_sure_sn=707.4 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m02/s1 egitim_sure_sn=644.5 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | H04_sis_d2k/s1 egitim_sure_sn=652.6 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k03_d2k/s1 egitim_sure_sn=783.7 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m02/s2 egitim_sure_sn=647.7 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | H03_dikey_d2k/s2 egitim_sure_sn=645.1 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k02_d2k/s2 egitim_sure_sn=719.6 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | H04_sis_d2k/s2 egitim_sure_sn=655.7 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k03_d2k/s2 egitim_sure_sn=779.3 ∈ [150,3600] |
