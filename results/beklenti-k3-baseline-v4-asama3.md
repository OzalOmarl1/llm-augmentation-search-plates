# Beklenti Kapısı — kuyruk `k3-baseline-v4` aşama 3 → **GEÇTİ**
*2026-10-08 13:14* · metrik `val_mAP50_95` (max) · beklenti: `k3-baseline-v4.beklenti.json` · 3 koşum

| varyant | n | ort | seed değerleri | ort süre (s) |
|---|---|---|---|---|
| baseline | 3 | 0.9861 | 0.9863, 0.9861, 0.986 | 21492.2 |

## Kurallar
| seviye | kural | bulgu |
|---|---|---|
| 🟢 OK | sonlu | tüm değerler sonlu |
| 🟢 OK | min_kosum | 3 başarılı koşum (en az 3) |
| 🟢 OK | farkli_seedler_farkli | baseline: seed'ler farklı |
| 🟢 OK | kollar_farkli | kollar birbirinden farklı |
| 🟢 OK | aralik | baseline: ort 0.9861 ∈ [0.9, 1.0] (DÜZELTME 2026-10-07 19:3x (şef, aşama-2 ihlali teşhisi sonrası; sonuclar/beklenti-ihlali-k3.md, sonuclar/teshis/k3-asama2-ihlal-teshis.json). Eski üst sınır 0.95 literatür çıpasından (0.541–0.680) türetilmişti; o değerler CCPD dosya-adı bbox ALANI etiketiyle hesaplanır. Bizim etiketimiz 4-köşe zarfı. Aynı proxy tahminleri bbox-alanı GT'sine karşı 0.632–0.638 (çıpa içinde); zarf GT'sine karşı 0.980–0.983 (bağımsız hesap 0.982–0.985). Plaka-kimliği sızıntısı dışlandı (95 ortak-plaka görüntü çıkarılınca Δ<0.001). Yeni aralık: alt 0.90 (proxy 3 seed min 0.980 − 0.08; 10× veride düşüş = kurulum hatası), üst 1.0 (metrik tanımı). Sızıntı kontrolü ayrı kuralla değil, teşhis betiği tam rejimde tekrar koşularak yapılır.) |
| 🟢 OK | ikincil_aralik | baseline/s1 val_mAP50=0.995 ∈ [0.97,1.0] |
| 🟢 OK | ikincil_aralik | baseline/s2 val_mAP50=0.995 ∈ [0.97,1.0] |
| 🟢 OK | ikincil_aralik | baseline/s3 val_mAP50=0.995 ∈ [0.97,1.0] |
| 🟢 OK | ikincil_aralik | baseline/s1 egitim_sure_sn=2.22e+04 ∈ [7200,80000] |
| 🟢 OK | ikincil_aralik | baseline/s2 egitim_sure_sn=2.129e+04 ∈ [7200,80000] |
| 🟢 OK | ikincil_aralik | baseline/s3 egitim_sure_sn=2.072e+04 ∈ [7200,80000] |
