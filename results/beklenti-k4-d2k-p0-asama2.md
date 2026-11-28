# Beklenti Kapısı — kuyruk `k4-d2k-p0` aşama 2 → **GEÇTİ**
*2026-10-10 15:39* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2k-p0.beklenti.json` · 5 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| baseline_d2k | 5 | 0.969 | 0.9677, 0.971, 0.9694, 0.9685, 0.9685 | 711.3 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 5 başarılı koşum (en az 5) |
| 🟢 OK | farkli_seedler_farkli | baseline_d2k: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | aralik | baseline_d2k: ort 0.969 ∈ [0.5, 1.0] (Ek C (Ç2) — B0 D2k için literatür/ölçüm çıpası YOK (rejim yeni); alt sınır YALNIZ MEKANİK: val_mAP50_95 ≥ 0.5 (öğrenmiyor/kurulum kırık sınırı; k4_duman_B0 2k×3 bile 0.862), üst 1.0 metrik tanımı. Bilimsel kural yok.) |
| 🟢 OK | ikincil_aralik | baseline_d2k/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | baseline_d2k/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | baseline_d2k/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | baseline_d2k/s4 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | baseline_d2k/s5 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | baseline_d2k/s1 egitim_sure_sn=657.5 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | baseline_d2k/s2 egitim_sure_sn=642.7 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | baseline_d2k/s3 egitim_sure_sn=642.7 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | baseline_d2k/s4 egitim_sure_sn=643.5 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | baseline_d2k/s5 egitim_sure_sn=640 ∈ [150,3600] |
