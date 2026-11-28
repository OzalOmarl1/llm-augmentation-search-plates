# Beklenti Kapısı — kuyruk `k4-e1` aşama 2 → **GEÇTİ**
*2026-10-10 08:19* · metrik `val_mAP50_95` (max) · beklenti: `k4-e1.beklenti.json` · 2 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| B2_tune_m04 | 2 | 0.9831 | 0.9834, 0.9828 | 2381.0 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 2 başarılı koşum (en az 2) |
| 🟢 OK | farkli_seedler_farkli | B2_tune_m04: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | B2_tune_m04/s4 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m04/s5 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m04/s4 egitim_sure_sn=2313 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_m04/s5 egitim_sure_sn=2313 ∈ [900,9500] |
