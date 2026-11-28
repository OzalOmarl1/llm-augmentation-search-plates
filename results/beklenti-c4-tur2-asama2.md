# Beklenti Kapısı — kuyruk `c4-tur2` aşama 2 → **GEÇTİ**
*2026-10-13 03:48* · metrik `val_mAP50_95` (max) · beklenti: `c4-tur2.beklenti.json` · 4 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| A3_llm_c4_j02 | 2 | 0.9831 | 0.9838, 0.9824 | 2751.6 |
| B2_tune_c4_m02 | 2 | 0.9828 | 0.9829, 0.9827 | 2753.1 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 4 başarılı koşum (en az 4) |
| 🟢 OK | farkli_seedler_farkli | A3_llm_c4_j02: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_c4_m02: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j02/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m02/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j02/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m02/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j02/s1 egitim_sure_sn=2620 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m02/s1 egitim_sure_sn=2648 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j02/s2 egitim_sure_sn=2638 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m02/s2 egitim_sure_sn=2614 ∈ [900,9500] |
