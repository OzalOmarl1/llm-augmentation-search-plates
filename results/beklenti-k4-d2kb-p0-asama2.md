# Beklenti Kapısı — kuyruk `k4-d2kb-p0` aşama 2 → **GEÇTİ**
*2026-10-11 06:44* · metrik `val_mAP50_95` (max) · beklenti: `k4-d2kb-p0.beklenti.json` · 5 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| baseline_d2kb | 5 | 0.97 | 0.9704, 0.9701, 0.9691, 0.9693, 0.9708 | 738.3 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 5 başarılı koşum (en az 5) |
| 🟢 OK | farkli_seedler_farkli | baseline_d2kb: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | aralik | baseline_d2kb: ort 0.97 ∈ [0.5, 1.0] (Ek E (Ç3) — B0 D2k-b (alt küme tohumu 1) için çıpa YOK; alt sınır YALNIZ MEKANİK: val_mAP50_95 ≥ 0.5 (öğrenmiyor/kurulum kırık sınırı), üst 1.0 metrik tanımı. Bilimsel kural yok.) |
| 🟢 OK | ikincil_aralik | baseline_d2kb/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | baseline_d2kb/s2 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | baseline_d2kb/s3 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | baseline_d2kb/s4 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | baseline_d2kb/s5 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | baseline_d2kb/s1 egitim_sure_sn=640.1 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | baseline_d2kb/s2 egitim_sure_sn=638.6 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | baseline_d2kb/s3 egitim_sure_sn=633.3 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | baseline_d2kb/s4 egitim_sure_sn=654.8 ∈ [150,3600] |
| 🟢 OK | ikincil_aralik | baseline_d2kb/s5 egitim_sure_sn=775 ∈ [150,3600] |
