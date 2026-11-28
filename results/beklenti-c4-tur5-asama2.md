# Beklenti Kapısı — kuyruk `c4-tur5` aşama 2 → **GEÇTİ**
*2026-10-13 14:47* · metrik `val_mAP50_95` (max) · beklenti: `c4-tur5.beklenti.json` · 4 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| A3_llm_c4_j05 | 2 | 0.9823 | 0.9821, 0.9825 | 2645.2 |
| B2_tune_c4_m05 | 2 | 0.9679 | 0.965, 0.9708 | 2681.0 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 4 başarılı koşum (en az 4) |
| 🟢 OK | farkli_seedler_farkli | A3_llm_c4_j05: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_c4_m05: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j05/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m05/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j05/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m05/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j05/s1 egitim_sure_sn=2512 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m05/s1 egitim_sure_sn=2512 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | A3_llm_c4_j05/s2 egitim_sure_sn=2534 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_c4_m05/s2 egitim_sure_sn=2609 ∈ [900,9500] |
