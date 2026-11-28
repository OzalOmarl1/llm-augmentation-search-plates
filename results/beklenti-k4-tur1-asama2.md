# Beklenti Kapısı — kuyruk `k4-tur1` aşama 2 → **GEÇTİ**
*2026-10-09 03:25* · metrik `val_mAP50_95` (max) · beklenti: `k4-tur1.beklenti.json` · 14 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| H01_altornek | 2 | 0.9809 | 0.9806, 0.9811 | 2400.7 |
| B1_rs_k00 | 2 | 0.9213 | 0.9222, 0.9204 | 3638.1 |
| B2_tune_m01 | 2 | 0.982 | 0.9825, 0.9814 | 2429.1 |
| H02_motion | 2 | 0.9805 | 0.9805, 0.9805 | 2463.2 |
| B1_rs_k01 | 2 | 0.8282 | 0.8308, 0.8256 | 3121.6 |
| H03_dikey | 1 | 0.9805 | 0.9805 | 2324.7 |
| B1_rs_k02 | 1 | 0.9145 | 0.9145 | 2640.5 |
| baseline_proxy | 2 | 0.9829 | 0.9828, 0.983 | 2501.2 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 14 başarılı koşum (en az 14) |
| 🟢 OK | farkli_seedler_farkli | H01_altornek: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B1_rs_k00: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B2_tune_m01: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | H02_motion: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | B1_rs_k01: seed'ler farklı |
| 🟢 OK | farkli_seedler_farkli | baseline_proxy: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | aralik | baseline_proxy: ort 0.9829 ∈ [0.9, 1.0] (K4-protokol §1: B0 proxy val_mAP50_95 0.98019/0.98149/0.98250; alt 0.90 = k3-baseline-v4 kaynak alanı (proxy min 0.980 − 0.08 → kurulum hatası sınırı), üst 1.0 metrik tanımı) |
| 🟢 OK | ikincil_aralik | H01_altornek/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k00/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m01/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H02_motion/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k01/s1 val_mAP50=0.9946 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H03_dikey/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k02/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H01_altornek/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k00/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B2_tune_m01/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H02_motion/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | B1_rs_k01/s2 val_mAP50=0.9949 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | baseline_proxy/s4 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | baseline_proxy/s5 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | H01_altornek/s1 egitim_sure_sn=2441 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B1_rs_k00/s1 egitim_sure_sn=3903 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_m01/s1 egitim_sure_sn=2382 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | H02_motion/s1 egitim_sure_sn=2568 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B1_rs_k01/s1 egitim_sure_sn=3379 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | H03_dikey/s1 egitim_sure_sn=2260 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B1_rs_k02/s1 egitim_sure_sn=2576 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | H01_altornek/s2 egitim_sure_sn=2222 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B1_rs_k00/s2 egitim_sure_sn=3228 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B2_tune_m01/s2 egitim_sure_sn=2346 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | H02_motion/s2 egitim_sure_sn=2226 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | B1_rs_k01/s2 egitim_sure_sn=2731 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | baseline_proxy/s4 egitim_sure_sn=2478 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | baseline_proxy/s5 egitim_sure_sn=2377 ∈ [900,9500] |
