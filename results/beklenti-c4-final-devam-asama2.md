# Beklenti Kapısı — kuyruk `c4-final-devam` aşama 2 → **GEÇTİ**
*2026-10-18 08:17* · metrik `val_mAP50_95` (max) · beklenti: `c4-final-devam.beklenti.json` · 7 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| B2_tune_m04_c4 | 2 | 0.983 | 0.9828, 0.9832 | 2657.8 |
| baseline_c4 | 2 | 0.9825 | 0.9829, 0.9822 | 2615.2 |
| A3_llm_c4_j06 | 3 | 0.9829 | 0.9828, 0.9824, 0.9834 | 2719.5 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 7 başarılı koşum (en az 7) |
| 🟢 OK | aralik | baseline_c4: ort 0.9825 ∈ [0.9, 1.0] (K4-protokol §1: B0 proxy val_mAP50_95 0.98019/0.98149/0.98250; alt 0.90 = k3-baseline-v4 kaynak alanı (proxy min 0.980 − 0.08 → kurulum hatası sınırı), üst 1.0 metrik tanımı) |
| 🟢 OK | farkli_seedler_farkli | B2_tune_m04_c4: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | baseline_c4: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | A3_llm_c4_j06: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | B2_tune_m04_c4/s12 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | baseline_c4/s12 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j06/s11 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m04_c4/s13 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | baseline_c4/s13 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j06/s12 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j06/s13 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m04_c4/s12 egitim_sure_sn=2511 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | baseline_c4/s12 egitim_sure_sn=2459 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j06/s11 egitim_sure_sn=2494 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_m04_c4/s13 egitim_sure_sn=2536 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | baseline_c4/s13 egitim_sure_sn=2513 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j06/s12 egitim_sure_sn=2661 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j06/s13 egitim_sure_sn=2605 ∈ [900,9500] |
