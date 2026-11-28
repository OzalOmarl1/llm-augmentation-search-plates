# Beklenti İhlali Teşhisi — k3-baseline-v3 aşama 2 (2026-10-07 19:3x, şef)

**İhlal:** baseline_proxy val mAP50-95 ort 0.9814 (0.9802 / 0.9815 / 0.9825) ∉ [0.40, 0.95]. Üst sınır gerekçesi: ">0.95 sızıntı / önemsiz GT şüphesi".
**Betik:** `scripts/testler/tani_k3_ihlal.py` → `sonuclar/teshis/k3-asama2-ihlal-teshis.json`

| Hipotez | Sınama | Sonuç | Karar |
|---|---|---|---|
| H1 plaka-kimliği sızıntısı | proxy_val'de plakası proxy_train'de de olan 95 görüntü çıkarıldı (n=1905) | 0.9824 / 0.9837 / 0.9845 (tümüyle Δ ≤ +0.002) | RED |
| H2 metrik hesabı | bağımsız COCO 101-nokta AP (zarf GT) | 0.9823 / 0.9836 / 0.9846 (ultralytics'ten +0.002, enterpolasyon farkı) | RED |
| H3 etiket tanımı | aynı tahminler dosya-adı **bbox alanı** GT'sine karşı | **0.6325 / 0.6366 / 0.6384**; mAP50 = 1.0 | KABUL (yalnız CCPD-Base val için) |

Ek: bbox alanı ile 4-köşe zarfı arasında IoU ort 0.829, medyan 0.837, %5'lik 0.703; 291/2000 görüntüde < 0.75. Gevşek/kaymış bbox alanı mAP50-95'i ~0.64'e tavanlıyor; zarf etiketi bu gürültüyü taşımıyor. Duman (2k×3) 0.884 → proxy 0.981 yükselişi de normal öğrenmeyle tutarlı. Önceki denetim: train↔val bayt-özdeş 0, dHash ≤4 = 2.

**DÜZELTME (19:5x, eş oturum uyarısı, data_manifest.md §30 ile doğrulandı):** bbox alanı ile köşe zarfı yalnız CCPD-Base'de (train/val) farklı; resmî test alt kümelerinin hepsinde ve Weather'da BİREBİR aynı (>3 px fark 0; weather IoU 1.000). Xiong 2026'nın 0.541'i Weather+Blur+DB görüntülerinden → orada iki tanım çakışır. Dolayısıyla 0.63'ün literatür aralığına düşmesi **rastlantısal olabilir**; "literatürdeki düşük mAP50-95 gevşek etiketten gelir" çıkarımı DESTEKLENMEZ. Geçerli çıkarım: Base-val'de etiket tanımı tek başına mAP50-95'i 0.98↔0.63 oynatır; val sonuçları kutu tanımını belirtmeli; literatürle belirleyici kıyas kilitli test alt kümelerinde (K5).

**Sonuç:** Kurulum/veri hatası yok. Beklentideki üst sınır, Base-val'e uygulanamayan bir çıpadan (farklı alt küme/protokol; Base'de etiket tanımı farklı) türetildiği için yanlıştı. Kaynağıyla düzeltildi (eşik sonucu geçirmek için değil; zarf ölçeğinde yeni üst sınır metrik tanımı 1.0, alt sınır 0.90).
**Eylem:** v3 beklenti dosyası değiştirilmedi (M1). `kuyruk/k3-baseline-v4.{jsonl,beklenti.json}`: yalnız tam aşama (3 seed), workers 4. Proxy yeniden koşulmadı (deterministik; kod değişikliği yok).
**Makaleye etkisi:** val sonuçları kutu tanımını belirterek raporlanır (zarf = ana; Base-val'de bbox alanı ile duyarlılık). Literatür kıyası testte (iki tanım orada aynı). Etki CCPD-Base türevli val verisiyle sınırlı.

---
## EK — Yorum düzeltmesi (2026-11-01, makale sonrası denetim)
Soru: "0.98 → 0.63 düşüşü doğru mu?" Hesap doğru (H3 değerleri yeniden üretildi). Düzeltilen YORUMDUR.
- **Kâhin kontrolü** (`scripts/testler/tani_hbox_tavan.py` → `sonuclar/teshis/hbox-tavan-kontrol.json`): köşe zarfının kendisi, modelin güven skorlarıyla tahmin olarak puanlanınca bbox alanına karşı **0.639 / 0.641 / 0.643** alır; model 0.632–0.638. Yani düşüş model hatası değil, iki işaretleme arasındaki uyum tavanıdır (model tavana 0.006 yakın). İdeal sıralamayla zarf tavanı 0.708; proxy_train (10k) üzerinde uydurulan kenar başına doğrusal düzeltme (kayma+ölçek) sonrası tavan 0.758, düzeltilmiş model 0.698–0.705 → sapmanın çoğu köşelerden öğrenilebilir sistematik pay değildir.
- **Geometri** (`scripts/testler/tani_hbox_geometri.py` → `sonuclar/teshis/hbox-geometri.json`, resmî train 100k / val 99,996): bbox alanı "gevşek" DEĞİL; görüntülerin %83'ünde zarftan KÜÇÜK (medyan genişlik −6 px, yükseklik −9 px; medyan zarf yüksekliği 100 px; alan oranı medyanı 0.89), %97'sinde en az bir köşe kutunun dışında, kenar başına ortalama mutlak sapma 6.0–7.6 px. Yukarıdaki "Gevşek/kaymış bbox alanı mAP50-95'i tavanlıyor" ifadesindeki "gevşek" yanlıştır; doğrusu "kaymış ve çoğunlukla dar, plaka kenarını kesen".
- Makale (EN+TR) buna göre düzeltildi: Özet, Katkı 2, §Label definition, §Diagnosis (+Tablo diag'a kâhin ve doğrusal düzeltme satırları), Tartışma "data audit", Sonuç.
- **Plaka kesme ölçümü** (`scripts/testler/tani_hbox_kesme.py` → `sonuclar/teshis/hbox-kesme.json`, train 100k): Hbox plaka dörtgeninin medyan %94.8'ini kapsar; %24'ünde <%90, %3.8'inde <%80, en kötü %1'de ≤%74.7. Köşe zarfı her görüntüde %100 kapsar (bedeli: eğik plakada medyan %16 arka plan; Hbox'ta %13). Görsel denetim (4 örnek: medyan, %10, iki en kötü) Hbox'un plakayı içeriden kestiğini doğruladı. Makaleye (EN+TR §Label definition) eklendi.
