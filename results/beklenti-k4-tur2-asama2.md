# Beklenti Kapısı — kuyruk `k4-tur2` aşama 2 → **GEÇTİ**
*2026-10-09 18:18* · metrik `val_mAP50_95` (max) · beklenti: `k4-tur2.beklenti.json` · 6 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| H03_dikey | 1 | 0.9831 | 0.9831 | 2393.2 |
| B1_rs_k02 | 1 | 0.9056 | 0.9056 | 2840.8 |
| B2_tune_m03 | 2 | 0.9355 | 0.9374, 0.9336 | 2485.1 |
| H04_sis | 1 | 0.9804 | 0.9804 | 2438.8 |
| B1_rs_k03 | 1 | 0.8833 | 0.8833 | 3144.9 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 6 başarılı koşum (en az 6) |
| 🟢 OK | farkli_seedler_farkli | B2_tune_m03: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | H03_dikey/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k02/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m03/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H04_sis/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k03/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m03/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H03_dikey/s2 egitim_sure_sn=2325 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B1_rs_k02/s2 egitim_sure_sn=2772 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_m03/s1 egitim_sure_sn=2340 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | H04_sis/s2 egitim_sure_sn=2373 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B1_rs_k03/s2 egitim_sure_sn=3072 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_m03/s2 egitim_sure_sn=2491 ∈ [900,9500] |
