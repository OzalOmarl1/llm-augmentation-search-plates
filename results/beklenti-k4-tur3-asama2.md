# Beklenti Kapısı — kuyruk `k4-tur3` aşama 2 → **GEÇTİ**
*2026-10-09 22:48* · metrik `val_mAP50_95` (max) · beklenti: `k4-tur3.beklenti.json` · 6 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| H08_doz_H04 | 2 | 0.9817 | 0.9819, 0.9814 | 2516.2 |
| B1_rs_k04 | 2 | 0.9009 | 0.9102, 0.8915 | 3095.0 |
| B2_tune_m04 | 2 | 0.9832 | 0.9828, 0.9835 | 2433.5 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 6 başarılı koşum (en az 6) |
| 🟢 OK | farkli_seedler_farkli | H08_doz_H04: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B1_rs_k04: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_m04: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | H08_doz_H04/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k04/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m04/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H08_doz_H04/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k04/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m04/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H08_doz_H04/s1 egitim_sure_sn=2437 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B1_rs_k04/s1 egitim_sure_sn=3081 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_m04/s1 egitim_sure_sn=2459 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | H08_doz_H04/s2 egitim_sure_sn=2456 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B1_rs_k04/s2 egitim_sure_sn=2972 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_m04/s2 egitim_sure_sn=2268 ∈ [900,9500] |
