# Beklenti Kapısı — kuyruk `k3-baseline` aşama 1 → **GEÇTİ**
*2026-10-07 15:50* · metrik `val_mAP50_95` (max) · beklenti: `k3-baseline.beklenti.json` · 1 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| baseline_duman | 1 | 0.8844 | 0.8844 | 335.1 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 1 başarılı koşum (en az 1) |
| 🟢 OK | aralik | baseline_duman: ort 0.8844 ∈ [0.05, 1.0] (Mühendislik alt sınırı. Duman = 2000 görüntü × 3 epoch = 375 iterasyon; ultralytics 8.4.174 warmup = min(warmup_epochs=3, E−1=2) epoch = 250 iterasyon → yalnız son epoch warmup dışı; optimizer=auto → AdamW lr0=0.002, warmup_bias_lr=0 (iterasyon=ceil(2000/64)·3=96 ≤ 10000), accumulate=4 → ≈94 optimizer adımı. Yakınsamış çıpa 0.541–0.680 (Xiong 2026; Satya 2025) burada beklenmez. CCPD bbox'u yanlış ayrıştırılırsa ≈0 olur. Taslaktaki 0.10 → 0.05 gevşetildi (gerekçe: ≈94 adım, 2/3'ü warmup; yanlış-İHLAL riski).) |
| 🟢 OK | ikincil_aralik | baseline_duman/s1 val_mAP50=0.995 ∈ [0.2,1.0] |
| 🟢 OK | ikincil_aralik | baseline_duman/s1 egitim_sure_sn=171.8 ∈ [30,1200] |
