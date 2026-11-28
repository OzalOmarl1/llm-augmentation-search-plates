# Beklenti Kapısı — kuyruk `k3-baseline-v3` aşama 2 → **İHLAL — BÜYÜK KOŞUMA GEÇİLMEZ**
*2026-10-07 19:15* · metrik `val_mAP50_95` (max) · beklenti: `k3-baseline-v3.beklenti.json` · 3 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| baseline_proxy | 3 | 0.9814 | 0.9802, 0.9815, 0.9825 | 2572.8 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 3 başarılı koşum (en az 2) |
| 🟢 OK | farkli_seedler_farkli | baseline_proxy: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🔴 İHLAL | aralik | baseline_proxy: ort 0.9814 ∉ [0.4, 0.95] (Bilgilendirici çıpa 0.541–0.680 (Xiong 2026 54.1; Satya 2025 68.0), tolerans 0.05; Base val daha kolay → üst sapma (0.70–0.75) SARI beklenir (literatur-cipa.md §2.4 Kapı 2). Mekanik sınırlar: <0.40 kutu geometrisi/ölçek hatası, >0.95 sızıntı/önemsiz GT şüphesi (CCPD bbox'u dosya-adından eksen-hizalı, gevşek kutu; §6.10).) |
| 🟢 OK | ikincil_aralik | baseline_proxy/s1 val_mAP50=0.995 ∈ [0.96,1.0] |
| 🟢 OK | ikincil_aralik | baseline_proxy/s2 val_mAP50=0.995 ∈ [0.96,1.0] |
| 🟢 OK | ikincil_aralik | baseline_proxy/s3 val_mAP50=0.995 ∈ [0.96,1.0] |
| 🟢 OK | ikincil_aralik | baseline_proxy/s1 egitim_sure_sn=2527 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | baseline_proxy/s2 egitim_sure_sn=2533 ∈ [900,9500] |
| 🟢 OK | ikincil_aralik | baseline_proxy/s3 egitim_sure_sn=2393 ∈ [900,9500] |

## Yapılacak
1. Koşum kuyruğu durdu; sıradaki aşama başlatılmadı.
2. Her İHLAL için hata hipotezi kur (beklenti-ihlali.md): kurulum/veri yolu/seed/metrik hesabı.
3. Düzeltme sonra duman aşamasından yeniden; aynı kuyruk adı tekrar koşulmaz (`<ad>-v2`).
4. Beklenti yanlışsa: kaynağıyla düzelt (eşiği sonucu geçirmek için gevşetme yasak).
