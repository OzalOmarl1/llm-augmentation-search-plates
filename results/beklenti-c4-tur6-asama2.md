# Beklenti Kapısı — kuyruk `c4-tur6` aşama 2 → **GEÇTİ**
*2026-10-14 00:08* · metrik `val_mAP50_95` (max) · beklenti: `c4-tur6.beklenti.json` · 4 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| A3_llm_c4_j06 | 2 | 0.9825 | 0.9827, 0.9823 | 2793.3 |
| B2_tune_c4_m06 | 2 | 0.9813 | 0.9811, 0.9815 | 2839.2 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 4 başarılı koşum (en az 4) |
| 🟢 OK | farkli_seedler_farkli | A3_llm_c4_j06: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_c4_m06: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j06/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m06/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j06/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m06/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j06/s1 egitim_sure_sn=2693 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m06/s1 egitim_sure_sn=2689 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j06/s2 egitim_sure_sn=2638 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m06/s2 egitim_sure_sn=2742 ∈ [900,9500] |
