# Beklenti Kapısı — kuyruk `k4-d2k-tur4` aşama 2 → **GEÇTİ**
*2026-10-10 22:28* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2k-tur4.beklenti.json` · 6 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| H05_gauss_d2k | 2 | 0.9671 | 0.9669, 0.9674 | 710.1 |
| B1_rs_k05_d2k | 2 | 0.8802 | 0.8897, 0.8707 | 724.7 |
| B2_tune_d2k_m04 | 2 | 0.9722 | 0.9722, 0.9722 | 707.1 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 6 başarılı koşum (en az 6) |
| 🟢 OK | farkli_seedler_farkli | H05_gauss_d2k: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B1_rs_k05_d2k: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_d2k_m04: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | H05_gauss_d2k/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k05_d2k/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m04/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H05_gauss_d2k/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k05_d2k/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m04/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H05_gauss_d2k/s1 egitim_sure_sn=645.3 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k05_d2k/s1 egitim_sure_sn=654.3 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m04/s1 egitim_sure_sn=644 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | H05_gauss_d2k/s2 egitim_sure_sn=644 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B1_rs_k05_d2k/s2 egitim_sure_sn=665.8 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m04/s2 egitim_sure_sn=638.6 ∈ [150,3600] |
