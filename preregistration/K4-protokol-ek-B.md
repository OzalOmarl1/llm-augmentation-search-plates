# K4 Protokol v2 — Ek B: genelleme deneyleri (şef, 2026-10-08, ilk K4 koşumundan ÖNCE)

Bu ek hiçbir K4 sonucu görülmeden yazıldı. Gerekçe: hedef Q1. Tek veri seti ve tek model en sık rastlanan hakem
itirazları. Ek A ve v2 protokolüyle birlikte okunur. İlk K4 koşumundan sonra değiştirilmez (M1).

| # | Deney | Tanım | Rol |
|---|---|---|---|
| B1g | **Veri setleri arası genelleme: CCPD2020 (yeşil plaka)** | Dört kol finalisti (ajan, B1, B2, B0) için proxy modellerin hepsi (n=5, Ek A2) ve tam rejim modelleri, CCPD2020'nin resmî **val** bölümünde **ince ayarsız** değerlendirilir. Etiket 4-köşe zarfıdır; dönüşüm CCPD2019 ile aynıdır. CCPD2020 test bölümü K5'te bir kez açılır. CCPD2020 hiçbir seçimde kullanılmaz; ajan, B1 ve B2 onu görmez (§10). | İkincil hipotez ailesi (Holm, ayrı aile). Metrikler mAP50-95 ve mAP50. |
| B2g | **Model genellemesi: YOLOv8s** | B0 ve ajan finalisti politikası, YOLOv8s (aynı pin, COCO ön-eğitimli) ile proxy rejimde (§6.1, `--model yolov8s.pt`) s1–s3'te koşulur. Eşleştirilmiş Δ S_bh hesaplanır. Ardından onay dilimleri ve CCPD2020 val üzerinde bir kez değerlendirilir. Politika değişmez, yeniden arama yapılmaz. | İkincil aile. Ajan finalisti B0 ise koşulmaz. |
| B3g | **Verimlilik (anytime)** | Her kolun en iyi Δ̄_T değeri, değerlendirme sayısının fonksiyonu olarak çizilir. "B1/B2'nin son değerine ajanın kaçıncı değerlendirmede ulaştığı" raporlanır. Ek GPU gerektirmez. | Betimsel, ikinci ana sonuç. |

**Bütçe (plan):**
- B1g: ≈ 26 model × ≈90 s ≈ 0.7 sa; K5 test ≈ 0.5 sa.
- B2g: 6 proxy × ≈1.1 sa ≈ 6.6 sa.
- Toplam ≈ 7.8 sa. Ek A'nın 97.1 sa planının üstüne eklenince ≈ 104.9 sa. **Tavan 110 GPU-sa** (Ek A1'in 100'ü bu ek ile 110'a çıkar).
- Bütçe sıkışırsa düşme sırası Ek A5'e eklenir: A3 B2 tam → A3 B1 tam → B2g. B1g korunur.

**Veri ön-şartı:** CCPD2020 programatik indirilir, hash'lenir ve data_manifest'e eklenir (veri-hazirlayici). Lisansı
CCPD2019 ile aynıdır (araştırma amaçlı). CCPD2019 ile bayt-özdeş ya da aynı plaka dizisi denetimi yapılır ve raporlanır.
