# Beklenti Kapısı — kuyruk `c4-p0` aşama 2 → **GEÇTİ**
*2026-10-12 18:12* · metrik `val_mAP50_95` (max) · beklenti: `c4-p0.beklenti.json` · 2 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| baseline_c4 | 1 | 0.9802 | 0.9802 | 2941.3 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 1 başarılı koşum (en az 1) |
| 🟢 OK | aralik | baseline_c4: ort 0.9802 ∈ [0.97737, 0.98661] (Ek F §7.2 beklenti E (DURDURUCU): B0 s1 Ç4 koşullarında val_mAP50_95 ∈ [0.97737, 0.98661] = Ç1 B0 5-seed ort 0.98199 ± 4·SD (0.00116); dışındaysa kuyruk DURUR, boru hattı teşhisi) |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | ikincil_aralik | baseline_c4/s1 val_mAP50=0.995 ∈ [0.5,1.0] |
| 🟢 OK | ikincil_aralik | baseline_c4/s1 egitim_sure_sn=2786 ∈ [900,9500] |
