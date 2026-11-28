# Beklenti Kapısı — kuyruk `k4-d2k-dogrulama2` aşama 2 → **GEÇTİ**
*2026-10-10 23:29* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2k-dogrulama2.beklenti.json` · 2 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| B2_tune_d2k_m06 | 2 | 0.9674 | 0.9673, 0.9674 | 706.2 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 2 başarılı koşum (en az 2) |
| 🟢 OK | farkli_seedler_farkli | B2_tune_d2k_m06: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m06/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m06/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m06/s1 egitim_sure_sn=640.9 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | B2_tune_d2k_m06/s2 egitim_sure_sn=641 ∈ [150,3600] |
