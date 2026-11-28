# Beklenti Kapısı — kuyruk `k4-tur4` aşama 2 → **GEÇTİ**
*2026-10-10 02:56* · metrik `val_mAP50_95` (max) · beklenti: `k4-tur4.beklenti.json` · 6 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| H09_birlesim_H04_H01 | 2 | 0.9817 | 0.9809, 0.9825 | 2420.3 |
| B1_rs_k05 | 2 | 0.9541 | 0.9495, 0.9587 | 2615.8 |
| B2_tune_m05 | 2 | 0.9635 | 0.9637, 0.9633 | 2380.8 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 6 başarılı koşum (en az 6) |
| 🟢 OK | farkli_seedler_farkli | H09_birlesim_H04_H01: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B1_rs_k05: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_m05: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | H09_birlesim_H04_H01/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k05/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m05/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H09_birlesim_H04_H01/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k05/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m05/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H09_birlesim_H04_H01/s1 egitim_sure_sn=2301 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B1_rs_k05/s1 egitim_sure_sn=2476 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_m05/s1 egitim_sure_sn=2309 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | H09_birlesim_H04_H01/s2 egitim_sure_sn=2399 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B1_rs_k05/s2 egitim_sure_sn=2620 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_m05/s2 egitim_sure_sn=2316 ∈ [900,9500] |
