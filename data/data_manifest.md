# Veri Manifesti — CCPD2019 (konu 2.5 / cv-5)

*veri-hazirlayici · 2026-10-07 · K2 aşama 2 ve 3 (veri diskte; val-test arındırma uygulandı). Her sayı aşağıdaki komutların çıktısıdır. Komutlar WS kökünden koşulur; `PY=env/.venv/Scripts/python.exe`, `PYTHONIOENCODING=utf-8`; her Python çağrısı `-I` ile yapılır (indirilen veri güvenilmez kabul edilir). Makine-okur karşılığı: `data/data_manifest.json`.*

| Alan | Değer |
|---|---|
| İndirme komutu | `gdown` resmî Google Drive id `1rdEsCUcIUaYOVRkx5IMTRNA7PcGMmSgc` (şef, 12:20–13:45; `data/raw/indir.log`) → `$PY -I scripts/veri_indir.py --ac` (sha256 doğrulama + güvenli açma, 13:45–14:19; `data/raw/ac.log`, damga `data/raw/.indirme_tamam`) |
| Resmî kaynak / pin | github.com/detectRecog/CCPD, HEAD **`02aaea15137c4d2fe662e57d257c6822356e9304`** (`git ls-remote`, 2026-10-07). README: "CCPD2019 … tar xf CCPD2019.tar.xz", Google Drive veya BaiduYun (kod hm0u) |
| Yedek aynalar (kullanılmadı) | HF `htkien95/ccpd2019` @298e2743…, HF `JorgeLlorente/CCPD-Dataset` @df6ea44c… (`scripts/veri_indir.py` KAYNAKLAR) |
| Hedef makine / ortam | yerel, RTX 4050 Laptop 6 GB, Windows 11; `env/.venv` (CPython 3.11.17, ultralytics 8.4.174, opencv 5.0.0.93, Pillow); `env/KURULUM.md` |
| Dönüştürücü | `scripts/ccpd_to_yolo.py` sha256 **`fc49a90b…6e32`**; test `scripts/test_ccpd_to_yolo.py` sha256 `a3013382…17a7` → **43/43**. `scripts/veri_indir.py` `0b02b65f…afda` |
| Doğrulama kuyruğu | `k2-veri` (4 koşum, 4/4 rc=0, 328 sn, kademeli; aşama 1 ve aşama 3 beklenti kapıları **GEÇTİ**: `sonuclar/beklenti-k2-veri-asama{1,3}.md`; ön-kayıt `kuyruk/k2-veri.beklenti.json`) |

## Bütünlük

| Kalem | Resmî / beklenen | Ölçülen | Komut |
|---|---|---|---|
| Arşiv boyutu | 13 164 924 944 B (GD Content-Range) | 13 164 924 944 B | `.indirme_tamam.boyut` |
| Arşiv sha256 | Resmî kaynak hash **yayınlamaz**. Beklenen = iki bağımsız HF aynasının ortak LFS oid'i `e4fd23c9f289c9e5404d9b25da6b2453714150c71b8804c7e96b9d94debcb44e` | aynı (`sha256_eslesme: true`) | `veri_indir.py` (ac.log 13:45:43) |
| Açılan dosya | — | 355 024 yazılan, 0 atlanan, 0 reddedilen; 25 261 706 927 B | `.indirme_tamam.acma` |
| JPEG toplamı | 355 013 (literatur-cipa §1.3) | **355 013** (= 199 996+20 611+50 003+10 132+20 967+3 036+10 053+30 216+9 999) | `.indirme_tamam.alt_kumeler` |
| Resmî split listeleri | `CCPD2019/splits/*.txt` (9) | `data/splits/ccpd_official/*.txt` ile sha256 **birebir** (9/9) | `sha256sum` |
| Eksik dosya | 0 | **0** | `ccpd_to_yolo.py dogrula --boyut-adim 1` (koşum `runs/20261007-152841_veri_dogrula_s0`, 124.8 sn) → `data/splits/ccpd_dogrulama.json` (`626dd8b9…c364`) |
| Görüntü boyutu | 720×1160 | **341 978 / 341 978** başlık 720×1160; farklı boyut 0 | aynı |
| Ayrıştırılamayan ad | ccpd_np (plakasız) | train/val/test 0; ccpd_np 3 036 (hepsi; kapsam dışı, etiketsiz) | aynı |

Alt küme sayıları (disk): ccpd_base 199 996 (14.70 GB) · blur 20 611 · challenge 50 003 · db 10 132 · fn 20 967 · np 3 036 · rotate 10 053 · tilt 30 216 · weather 9 999.

## Etiket tanımı (KARAR, gerekçeli)
Ad içindeki `bbox` alanı (3. alan) **resmî test alt kümelerinin tamamında ve ccpd_weather'da** 4 köşenin eksen-hizalı zarfıyla birebir aynıdır: 6 test alt kümesinde ">3 px fark" sayısı 0, weather'da IoU = 1.000 (9 999/9 999). **ccpd_base'de (train/val) ise ayrıdır:**

| Bölüm | bbox↔köşe-zarfı IoU medyan | p10 | p1 | min | IoU<0.75 | IoU<0.9 | >3 px fark |
|---|---|---|---|---|---|---|---|
| train (100 000) | 0.838 | 0.730 | 0.650 | 0.527 | 14 485 | 83 196 | 98 071 |
| val (99 996) | 0.838 | 0.729 | 0.651 | 0.545 | 14 780 | 83 242 | 98 022 |

En büyük sapmalı 6 base görüntüsünde görsel denetim yapıldı: köşe zarfı plakayı izliyordu; bbox alanı ise kaymıştı ve bazı örneklerde plakanın bir kenarını kesiyordu. (2026-11-01 düzeltme: bbox alanı gevşek değil, çoğunlukla zarftan küçüktür — %83 küçük, %97 en az bir köşe dışarıda; bkz. sonuclar/teshis/hbox-geometri.json.)
**Karar:** etiket = **4 köşe zarfı** (`kur --etiket kose_zarfi`, varsayılan). Gerekçe: (i) train/val/test/weather için tek tanım; test etiketleri iki tanımda aynı olduğu için test değişmez. (ii) bbox alanıyla eğitip zarfla test etmek, yüksek IoU eşiklerinde sistematik ceza doğururdu (mAP@0.5:0.95 ana metrik). (iii) Tüm kollar aynı etiketi kullanır.
**Bedel:** Literatürdeki YOLO-CCPD dönüştürücüleri çoğunlukla bbox alanını kullanır. Bu yüzden mAP@0.5:0.95 çıpası (0.541–0.680) doğrudan karşılaştırılamaz ve bu protokol farkı beyan edilir. Geri dönüş: `kur --etiket bbox`.
Tam denetim: kurulan tüm listelerdeki etiketlerin hepsi köşe zarfından üretilen satırla birebir (aşama 2: 135 000/135 000; aşama 3 yeniden kurulumundan sonra 7 dev listesi + proxy_train 35 000/35 000; uyumsuz 0).

## Split

| Bölüm | Örnek | Kaynak | Liste sha256 (geçerli) |
|---|---|---|---|
| train (resmî) | **100 000** | resmî `train.txt` (ccpd_base yarısı). **Dokunulmadı** | kaynak `518fa66f…a7a7`; YOLO listesi `94cee581…a466` (arındırma öncesi = sonrası) |
| val (resmî) | **99 996** | resmî `val.txt` | `e29e5413…b0ef` |
| test (resmî) | **141 982 giriş / 100 579 benzersiz görüntü** | resmî `test.txt` = blur+challenge+db+fn+rotate+tilt | `f525d35f…4226`. **KURULMADI (test kilidi)** |
| proxy_train_s0 | 10 000 | train'den seed=0, oran 0.10. Dokunulmadı | `7016b7c1…5bb5` |
| proxy_val_s0 | 2 000 | arındırılmış val'den seed=0; ⊂ val5k_s0 | `41c1ebcd…be2b` |
| val5k_s0 | 5 000 | arındırılmış val'den seed=0; ⊂ val_sec_s0 | `02bad113…4273` |
| val_sec_s0 | 10 000 | arındırılmış val'den seed=0 | `307dc073…e7cb` |

Örnekleme yöntemi (hepsi): `sha256(f"{seed}:{yol}")` sırasına göre ilk-k (Python sürümünden bağımsız, deterministik). Split dosyaları bir kez yazılır, koşumlar okur:
- `data/splits/ccpd_proxy_seed0.json` (`23eb2f3f…84cb`; orijinal proxy_train/proxy_val/val_sec)
- `data/splits/ccpd_valalt_val5k_seed0.json` (`37f61eac…2a32`; orijinal val5k)
- `data/splits/ccpd_dilimler_seed0.json` (`daf14280…f02b`; orijinal dilimler)
- **`data/splits/ccpd_temiz_seed0.json` (`de2dfc54…9a43`)**: arındırılmış val türevleri ve dilimler. `kur` bu dosyayı öncelikli okur, bölüm adları aynı kalır.

Kesişim denetimi: train ile hiçbir val türevi / dev listesi arasında kesişim yok (**0**); proxy_train ⊂ train; proxy_val ⊂ val5k ⊂ val_sec (doğrulandı).
GLUE tarzı "dev raporlanır" geleneği burada geçerli değil. CCPD'nin resmî test'i var; seçim yalnız val ve türevleri üzerinde yapılır, test K5'te bir kez açılır (konu.md Bütçe).

### Geliştirme (dev) dilimleri — yalnız val ve ccpd_weather türevi; test görüntüsü YOK (ad ve bayt düzeyinde)
Kural kaynağı: `ccpd_to_yolo.py dilimle` (oran 0.10, M=2000, kalibre-n 1000, seed 0). Ardından `temizle` uygulandı (aşağıda).

| Dilim | Tam (arındırma öncesi → sonrası) | _s0 | Tanım | _s0 liste sha256 (geçerli) |
|---|---|---|---|---|
| val_tilt | 11 108 → 10 766 | 2 000 | val'de max(\|eğim_h−90\|, \|eğim_v−90\|) ≥ 16 (üst %10; eşikte bağ var) | `0017dc83…72ea` |
| val_blur | 10 701 → 10 205 | 2 000 | val'de bulaniklik ≤ 14 (bulanık uç %10). **Yön kalibrasyonu:** Spearman(bulaniklik, log1p Laplace varyansı, plaka kırpığı 192×64) **ρ = +0.8672**, n=1000 seed'li val örneği. Alan bir keskinlik ölçüsü gibi davranıyor; düşük değer = bulanık | `6f8c62a6…f063` |
| val_db | 10 274 → 9 845 | 2 000 | val'de parlaklik ≤ 50 veya ≥ 173 (iki uç, toplam %10) | `67cc5a1d…8eec` |
| weather_dev | 9 999 → 9 889 | 2 000 | ccpd_weather (resmî `test.txt`'de yok; geliştirme dilimi, test DEĞİL) | `9e50437a…6b98` |

Dilimler ana val ile kısmen örtüşür (aşama 2 ölçümü, arındırma öncesi): tilt∩proxy_val 234, blur∩proxy_val 203, db∩proxy_val 194. Hepsi val içi olduğundan sızıntı değildir; yalnız dilim sonuçları ana val'den bağımsız sayılmamalı.

## Val-test arındırma (K2 aşama 3; şef kararı, konu.md "Optimizer sabitleme ve val-test arındırma", 15:35)
**Kural:** Havuz = resmî val ∪ ccpd_weather. Resmî test görüntülerinden (test.txt ∪ 6 alt küme; 141 982 dosya, 100 579 tekil sha1) herhangi biriyle **sha1 bayt-özdeş** olan havuz görüntüsü çıkarılır. Boyut, aynı `sha256(f"{seed}:{yol}")` sırasında gelen sonraki temiz adaylarla tamamlanır: val türevleri temiz val'in ilk-k'sı, dilimler temiz dilimin ilk-2000'i. İlk-k yapısı sayesinde iç içe ilişki korunur. **Train ve proxy_train'e dokunulmadı.**
Komut: `$PY -I scripts/ccpd_to_yolo.py temizle --isci 8` (43 sn; sha1 önbelleği `data/hash/ccpd_sha1.tsv`, 251 977 satır, sha256 `df54bc1e…ef45`). Ardından `kur --bolumler proxy_val_s0,val5k_s0,val_sec_s0,val_tilt_s0,val_blur_s0,val_db_s0,weather_dev_s0` (22 sn). Bu adımda artık hardlink/etiketler silindi ve `labels.cache` dosyaları silindi; ultralytics yeniden tarar. `kurulum_raporu.json` → `495e4953…91e7`.
Kirli havuz: **val 1 177**, **weather 110** görüntü. Bu sayılar `ccpd_sizinti.json` val∩test ve test∩weather değerleriyle birebir aynı.

| Liste | n (sabit) | çıkarılan = eklenen | önce sha256 | sonra sha256 | sonra testle bayt-özdeş (taze sha1) |
|---|---|---|---|---|---|
| proxy_val_s0 | 2 000 | **29** | `c9dee4ff…e7a7` | `41c1ebcd…be2b` | **0** |
| val5k_s0 | 5 000 | **60** | `5a212397…0f9e` | `02bad113…4273` | **0** |
| val_sec_s0 | 10 000 | **119** | `157cedb6…b96d` | `307dc073…e7cb` | **0** |
| val_tilt_s0 | 2 000 | **61** | `f4d3fcf1…2c96` | `0017dc83…72ea` | **0** |
| val_blur_s0 | 2 000 | **106** | `2f1f0f8e…c373` | `6f8c62a6…f063` | **0** |
| val_db_s0 | 2 000 | **82** | `b736e230…85c3` | `67cc5a1d…8eec` | **0** |
| weather_dev_s0 | 2 000 | **23** | `4883201c…3b3c` | `9e50437a…6b98` | **0** |
| (tam) val_tilt / val_blur / val_db / weather_dev | — | 342 / 496 / 429 / 110 çıkarıldı (doldurma yok) | — | — | 0 |

Bağımsız doğrulama (önbellek kullanılmadan, 141 982 test dosyası ve tüm liste görüntüleri yeniden sha1'lendi):
- 7 listenin hepsinde testle bayt-özdeş sayısı **0**.
- Liste satırı = images dizini = labels dizini (2000/5000/10000).
- Etiket uyumsuz 0.
- proxy_val ⊂ val5k ⊂ val_sec ✓.
- train.txt sha256 değişmedi (`94cee581…a466`).
- yaml'ların `path/train/val` alanları değişmedi. Yalnız üretim zamanı yorum satırı yenilendi, bu yüzden yaml dosya sha256'ları değişti.
- Ultralytics proxy_val'i 2000 görüntü / 2000 kutu olarak okuyor.

Bilgi: proxy_train_s0'da testle bayt-özdeş **134** görüntü kalır. Karar gereği train dokunulmadı (K5 duyarlılık analizi).
Çapraz kontrol: eş oturumun salt-okur ölçümü (`data/splits/_denetim/dev_test_kesisim.py` `fb43997a…19af` → `.json` `eb34d062…4a0a`; plaka-koşullu aday daraltma + sha1) aynı çıkarılacak sayıları vermişti (29/60/119/61/106/82/23; tam 342/496/429/110). Kirli val görüntülerinin test tarafındaki karşılığı 1 210 giriştir: fn 389, blur 377, db 202, tilt 124, rotate 118, challenge 0. Weather için 110 görüntünün test tarafı blur 60, fn 43, rotate 5, tilt 4, db 1. Kirlenme bozulum dilimlerinde (blur/db/tilt %3–5) val ortalamasının (%1.2) 3–4 katıydı, yani seçim sinyaline yönlü bir sızıntı vardı. Arındırma bunu bayt düzeyinde kapattı.
**Temizlik öncesi listelerle yapılan koşum:** `runs/_smoke/20261007-151648_smoke-ccpd_s1` (K3 kod-yolu duman denemesi, 200×1, leaderboard dışı). Eski proxy_val_s0 (`c9dee4ff…`, 29 kirli) ve eski dev dilimleriyle koştu; sayıları seçim ya da çıpa için kullanılmamalı.
**Kapsam dışı (karar gereği):** dev↔test **dHash yakın-kopyaları** (aynı plaka, Hamming ≤4) çıkarılmadı ve sayılmadı. train→test'te Hamming 0 = 1 533, bayt-özdeş = 1 238; dev listelerinde de bayt-özdeşin ≈%20–25'i kadar ek yakın-kopya kalmış olabilir. Bu, belirsizlik olarak yazıldı.

## YOLO kurulumu ve data.yaml yolları (rakip_kos.py'ye verilecek)
- Düzen: `data/yolo/<bölüm>/images/<alt>__<ad>.jpg` (raw'a **hardlink**, 0 ek bayt; st_nlink ≥ 2) ve `data/yolo/<bölüm>/labels/*.txt` (`0 cx cy w h`). Listeler `data/yolo/lists/<bölüm>.txt`, ASCII 8.3 kısa yollu (en uzun 196 krk < 250). Görüntü okumada `cv2.imdecode(np.fromfile)` kullanılır; Türkçe yolda `cv2.imread` kullanılmaz.
- yaml `path:` alanı mutlak 8.3 kısa yol: `C:\Users\SLCONV~1\Desktop\YZMAKA~1\DENEY_~1\2-5-AG~1\data\yolo`. Mutlak WS = `C:\Users\SİLİCON VALLEY BOY\Desktop\yzmakaleuretimskill\deney_workspace\2-5-agent-guided-dynamic-augmentation-search-for-lic\`.
- rakip_kos test-kilidi denetimi (`test_mi`) hiçbir listede tetiklenmedi; listeler yalnız `ccpd_base__*` / `ccpd_weather__*` içeriyor.

| Kullanım | data.yaml (WS'ye göre) | train / val |
|---|---|---|
| **Proxy** (K3 aşama 2, K4) | `data/yolo/yaml/proxy_s0.yaml` | proxy_train_s0 (10k) / proxy_val_s0 (2k, arındırılmış) |
| **Tam** (K3 aşama 3, K5) | `data/yolo/yaml/full_s0.yaml` | train (100k) / val5k_s0 (5k, arındırılmış) |
| Dev dilimleri | `data/yolo/yaml/dev_val_tilt_s0.yaml`, `dev_val_blur_s0.yaml`, `dev_val_db_s0.yaml`, `dev_weather_dev_s0.yaml` | (proxy_train) / ilgili _s0 listesi |
| Liste (alternatif) | `data/yolo/lists/{proxy_val_s0,val5k_s0,val_sec_s0,val_tilt_s0,val_blur_s0,val_db_s0,weather_dev_s0}.txt` | `--val-liste` / `--eval-listeler` |

**Kullanım notu:** Proxy koşumları `--data data/yolo/yaml/proxy_s0.yaml` ile **`--fraction` VERİLMEDEN** koşulur. `--fraction 10000 --alt-kume-seed 0` başka bir örnek üretir (`random.Random(0).sample`), proxy_train_s0 ile aynı olmaz. Tam rejim `full_s0.yaml` kullanır; `--val-liste` gerekmez.

## Dağılım
- Görev tek sınıflı (`plate`). Görüntü başına 1 plaka (README); kurulan her bölümde kutu sayısı görüntü sayısına eşit. ccpd_np (3 036, plakasız) kurulmadı.
- Benzersiz plaka dizisi: train 82 785 · val 82 410 · test 87 367 · weather 9 292.
- Eğim alanı base'de 90 merkezli (dilim eşiği 16); parlaklık uçları ≤50 / ≥173; keskinlik (bulaniklik) alt %10 eşiği ≤14.

## Sızıntı denetimi
Komut: `$PY -I scripts/ccpd_to_yolo.py sizinti --dhash --isci 8 --metrics-out {RUN_DIR}/metrics.json`. Damgalı koşum `runs/20261007-153046_veri_sizinti_s0` (131.8 sn) → `data/splits/ccpd_sizinti.json` (`4694d6ce…e548`). İlk damgasız koşum (15:14) ile sayılar birebir aynı. Tablo resmî (arındırma öncesi) val'i kapsar; arındırılmış dev listeleri için yukarıdaki bölüme bakın.

| Denetim | train∩val | train∩test | train∩weather | val∩test | val∩weather | test∩weather |
|---|---|---|---|---|---|---|
| Yol çakışması | 0 | 0 | 0 | 0 | 0 | 0 |
| Taban ad çakışması | 0 | 0 | 0 | 0 | 0 | 92 |
| bbox+köşe+plaka anahtarı | 0 | 0 | 0 | 0 | 0 | 110 |
| **Bayt-özdeş görüntü (sha1)** | **0** | **1 238** | 0 | **1 177** | 0 | **110** |
| Aynı plaka dizisi (sağ grubun görüntü sayısı) | 30 029 / 99 996 (%30.03) | **25 748 / 141 982 (%18.13)** | 2 463 / 9 999 (%24.63) | 25 597 (%18.03) | 2 530 (%25.30) | 2 344 (%23.44) |

- **train→test bayt-özdeş (train dokunulmadı):** 1 238 benzersiz JPEG hem train'de hem bir test alt kümesinde, farklı adla ve yeniden yapılmış farklı etiketlerle bulunuyor. Test listesinde 1 271 giriş (%0.90): fn 397, blur 371, db 247, tilt 134, rotate 122, challenge 0. Aynı görüntünün iki etiketi arasında köşe-zarfı IoU medyan 0.966, en düşük 0.495; köşeler hiçbir çiftte birebir aynı değil. 134'ü proxy_train_s0'da. Çiftler `data/splits/ccpd_sizinti_train_test_bayt_ozdes.json`'da (`3c9a1cde…aa8`).
- **dHash yakın-kopya** (64-bit, 1/8 gri, aynı plaka koşullu, train'e en küçük Hamming): train→test Hamming 0 **1 533**, ≤8 1 536, 9–12 32, >12 24 180 (25 748 aday içinde). train→val ≤4 2, ≤8 30. train→weather ≤4 0, ≤8 1.
- **Test içi tekrar (sızıntı değil):** 141 982 giriş = 100 579 benzersiz görüntü. 41 403 giriş, başka bir alt kümedeki görüntünün bayt-özdeş kopyası; aynı görüntü birden çok alt kümede yer alıyor (ad düzeyinde çakışma ör. blur∩challenge 12 694, challenge∩fn 7 919, fn∩tilt 4 808). Alt küme metrikleri bundan etkilenmez; "tüm test" toplamı bazı görüntüleri birden çok kez sayar.
- Bölme türü: resmî, alt-küme bazlı (base → train/val; zor alt kümeler → test). Araç, kişi ya da plaka bazlı değil. Zaman sırası tanımsız.
- **Laroca 2023 ile tanım farkı:** Laroca et al. (IJCNN 2023) test görüntülerinin %19.1'inin (29 943) eğitimde yakın-kopyası olduğunu bildirir. Payda ≈157k'dır; görsel benzerlik ve aynı araç ölçütü kullanılmıştır. Bizim ölçütlerimiz farklıdır: aynı plaka dizisi (train→test %18.13; train∪val→test 39 607 giriş = %27.90, benzersiz görüntü 28 410/100 579 = %28.25), bayt-özdeş (1 238) ve aynı plaka + dHash 0 (1 533). Birebir karşılaştırılamaz.

## Test kilidi
Test bölümleri ve `KILITLI_*.yaml` **kurulmadı**; `kur` `--test` olmadan test bölümlerini reddeder. Test görüntülerine yalnız istatistik için dokunuldu: sha1/dHash, başlık boyutu, ad ayrıştırma. Görselleştirme, etiket incelemesi ya da model değerlendirmesi yapılmadı. K5 kurulum komutu: `ccpd_to_yolo.py kur --test --bolumler test,test_blur,test_challenge,test_db,test_fn,test_rotate,test_tilt`.
Risk notu (rakip-kurucuya): rakip_kos `test_mi` satır içinde `/ccpd_blur/` gibi bir desen arar. Kurulacak test listelerinin satırları ise `.../test_blur/images/ccpd_blur__…` biçiminde olacak; ad kontrolü de yalnız dilim adının `test` ile başlamasına bakıyor. Bu yüzden `blur=…/lists/test_blur.txt` gibi öneksiz bir dilim adı kilidi atlatabilir. K5 öncesi `liste.stem.startswith("test")` ya da `ccpd_<alt>__` deseni eklenmeli.

## Lisans ve etik
**MIT + Xu 2018 atfı; akademik kullanım bizim etik tercihimiz.**
- Kaynak: README (HEAD 02aaea15, WebFetch 2026-10-07) *"This dataset is open-source under MIT license."* ve *"If you are benefited from this dataset, please cite our paper."* (Xu et al., ECCV 2018, doi:10.1007/978-3-030-01261-8_16). LICENSE: "MIT License", "Copyright (c) 2017 CCPD".
- README'de "academic", "commercial", "non-commercial", "research only", "privacy", "permission" sözcükleri geçmez. Ticari kısıt ya da akademik-kullanım şartı **yazılı değildir**.
- Plakalar ve araç görüntüleri kişisel veri sayılabilir. Bu yüzden yalnız araştırma amaçlı kullanım, görüntüleri yeniden dağıtmama ve makalede yalnız toplu metrik ile az sayıda örnek görsel kullanma **bizim etik tercihimizdir**. Makalede veri sahibinin şartı olarak değil, bu şekilde yazılmalı.

## Literatürle uyum
| Kalem | Literatür / konu.md | Ölçülen | Uyum |
|---|---|---|---|
| ccpd_base | 199 996 (literatur-cipa §1.3) | 199 996 | ✓ |
| Toplam JPEG | 355 013 (+ Green 11 776 = Laroca'nın 366 789'u) | 355 013 | ✓ |
| train / val | ≈100 000 / ≈99 996 | 100 000 / 99 996 | ✓ |
| test | 141 982 | 141 982 giriş (100 579 benzersiz) | ✓ (benzersiz sayı yeni bilgi) |
| Laroca "≈157K test" | 157k | 141 982 | ✗: payda farklı (weather/Green dahil olabilir); protokolü etkilemez |
| Yakın-kopya | %19.1 (Laroca) | aynı plaka %18.13 / bayt-özdeş %0.90 / dHash0 %1.08 | Tanım farkı |
| konu.md "~300k görüntü" | ~300k | 355 013 dosya | Yaklaşık, ✓ |
| Etiket kaynağı | literatür: bbox alanı | köşe zarfı | Protokol farkı, beyan edilecek |

## Kapı kararı (K2): **YEŞİL**
- V1 sağlandı: gdown ve `veri_indir.py` ile programatik indirme.
- V2 sağlandı: sha256 eşleşti, 0 eksik dosya, 341 978/341 978 başlık 720×1160, damgalı kuyruk ve kapı geçti.
- V3 sağlandı: resmî split kullanıldı; seed'li türevler dosyada ve sha256'larıyla kayıtlı.
- V4 sağlandı: seçim yalnız val/weather türevlerinde yapılır.
- V5 sağlandı: ad çakışması 0; dev listelerinde testle bayt-özdeş sayısı **0**, arındırma sonrası taze sha1 ile doğrulandı; train↔test 1 238 ölçüldü ve beyan edildi.
- V6 sağlandı: MIT + atıf; etik tercih ayrıca beyan edildi.
- Eş oturumun önceki "SARI" kararının üç koşulundan (1) dev temizliği ve (3) temizlik öncesi koşumun işaretlenmesi yerine getirildi. (2) test_dedup ön-kaydı veri hazırlığının değil K5 protokolünün konusudur; aşağıda açık karar olarak duruyor.

## Açık kararlar (şefin; uygulanmadı)
1. **K5 test duyarlılık analizi (öneri):** resmî test (tüm + 6 alt küme; literatürle karşılaştırma) yanında, train∪val ile bayt-özdeş girişler çıkarılmış bir test alt kümesi. Bayt-özdeş dışlama: 1 271 (train) + 1 210 (val) = 2 481 giriş; train∩val bayt-özdeş = 0 olduğu için ayrık. İsteğe bağlı olarak aynı plaka + dHash ≤4 girişleri de çıkarılabilir. Ayrıca "tüm test" için benzersiz-görüntü düzeyi değer. Bu bir ön-kayıt kararıdır ve K5'ten, test içeriği açılmadan önce şef tarafından dondurulmalıdır. Eş oturumun yazdığı `test_dedup` kodu kararla uyumsuz olduğu için kaldırıldı; gerekirse karar sonrası eklenir.
2. Dev↔test dHash yakın-kopya temizliği (karar kapsamı dışı).

## Belirsizlikler
1. Bulanıklık alanının anlamı README'de belgelenmemiş; yön yalnız kalibrasyonla belirlendi (ρ = +0.867).
2. Köşe zarfı kararı literatürle mAP@0.5:0.95 karşılaştırmasını zayıflatır; mAP50 çıpası (doygun) etkilenmez.
3. Dev listelerinde dHash yakın-kopyaları (aynı plaka, farklı yeniden kodlama) kalmış olabilir; sayılmadı.
4. Bayt-özdeş train↔test görüntülerinde iki etiket var; hangisinin doğru olduğu bilinmiyor.
5. Etiket dosyası açma bu makinede ≈7 ms/dosya (Defender/IO); 100k train'in ilk `labels.cache` taraması birkaç dakika sürebilir (tek sefer).

## Değişiklik kaydı (dosyalar)
| Dosya | İşlem | sha256 |
|---|---|---|
| `scripts/ccpd_to_yolo.py` | Aşama 2: `etiket_kutusu`/`--etiket`, iş parçacıklı `kur`/`dogrula`, `valalt`, `sizinti --limit/--cikti/--metrics-out`, `dogrula --metrics-out`. Aşama 3: eş oturumun `onbellekli`/`_sha1` yardımcıları ve `kur`'un `ccpd_temiz_seed{k}.json` öncelikli okuması korundu. Eş oturumun `cmd_temizle`'si (dHash ≤4 ölçütü + test_dedup üretimi; karardan geniş) **yeniden yazıldı** (yalnız sha1, boyut/iç içe/train denetimli). `kur`'daki test_dedup ekleri geri alındı. `bolum_kur` artık dosyaları ve `labels.cache`'i siler | `d44a0970…7624` (ilk) → `b1c39ed6…ee4d` (aşama 2) → `110aa95c…8b75` (eş oturum) → **`fc49a90b…6e32`** |
| `scripts/test_ccpd_to_yolo.py` | sentetik val→test ve weather→test bayt-özdeş enjeksiyonu; 12 yeni `temizle` kontrolü; 31 → **43/43** | `a3013382…17a7` |
| yedekler | `scripts/ccpd_to_yolo.py.k2a2_oncesi.bak` (`d44a0970…`), `.k2_temizle_oncesi.bak` (`b1c39ed6…`), `test_ccpd_to_yolo.py.k2_temizle_oncesi.bak` | — |
| `scripts/manifest_say.py` | eş oturumun hatalı (MAX_PATH) sayım betiği, **silindi** (şef talimatı) | — |
| `data/splits/ccpd_temiz_seed0.json`, `data/hash/ccpd_sha1.tsv` | yeni (arındırma) | `de2dfc54…9a43`, `df54bc1e…ef45` |
| `data/splits/_denetim/dev_test_kesisim.{py,json}` | eş oturumun salt-okur çapraz ölçümü (korundu) | `fb43997a…19af`, `eb34d062…4a0a` |
| `data/yolo/kurulum_raporu.json` | 7 dev bölümü yeniden kuruldu | `495e4953…91e7` |

---

# CCPD2020 (CCPD-Green): ikinci veri seti, yalnız değerlendirme (Ek B, B1g)

*veri-hazirlayici · 2026-10-08 · GPU kullanılmadı (CPU/disk; iş parçacığı ≤4). Yukarıdaki CCPD2019 bölümleri ve dosyaları değiştirilmedi. 40 CCPD2019 meta dosyasının (lists, yaml, kurulum_raporu, splits, hash, damga) sha256'sı önce/sonra karşılaştırıldı: 40/40 aynı. Komutlar WS kökünden, `PY=env/.venv/Scripts/python.exe`, her çağrı `-I` ile koşuldu. Kuyruk/kosum.py damgası kullanılmadı; çıktı JSON'ları ve günlükler aşağıda listelenmiştir. Makine-okur karşılığı: `data/data_manifest.json` → `ccpd2020` anahtarı.*

| Alan | Değer |
|---|---|
| İndirme komutu | `$PY -I scripts/veri_indir_ccpd2020.py` (gdown, resmî Google Drive id **`1m8w1kFxnCEiqz_-t2vTcgrgqNIv986PR`**, 12:04:56–12:09:20, 264 sn) → `$PY -I scripts/veri_indir_ccpd2020.py --ac` (güvenli zip açma, 29 sn). Günlük `data/raw/ccpd2020/indir.log`, damga `data/raw/ccpd2020/.indirme_tamam` |
| Resmî kaynak / pin | github.com/detectRecog/CCPD, HEAD `02aaea15137c4d2fe662e57d257c6822356e9304` (`git ls-remote`, 2026-10-08; CCPD2019 ile aynı pin). README: *"UPdate on 16/09/2020. We add a new energy vehicle sub-dataset (CCPD-Green) which has an eight-digit license plate number."* Bağlantılar: Google Drive (yukarıdaki id) ve BaiduYun (kod ol3j; kullanılmadı). GD yanıtı: `Content-Disposition: CCPD2020.zip`, `Last-Modified: Wed, 16 Sep 2020 14:30:04 GMT`, `Content-Range: …/907711344` |
| Yedek ayna (kullanılmadı, hash referansı) | HF `htkien95/ccpd2020` @ `be503e89159f5e92a5306260b76b82a324d15a34`, `CCPD2020.zip` LFS oid. Aynı yükleyicinin `htkien95/ccpd2019` aynası K2'de resmî GD arşiviyle bayt-özdeş çıkmıştı |
| Ortam | gdown 6.4.1 venv'de zaten kuruluydu (`env/requirements.lock` satır 15). Yeni kurulum yapılmadı, lock değişmedi |
| Betikler | `scripts/veri_indir_ccpd2020.py` (yeni) `ada66a6e…95ba`; `scripts/ccpd_to_yolo.py` `fc49a90b…6e32` → **`0496acaa…e340`** (yalnız ekleme, aşağıda); `scripts/test_ccpd2020.py` (yeni) `4aed537e…42b1` |

## Bütünlük

| Kalem | Resmî / beklenen | Ölçülen |
|---|---|---|
| Arşiv boyutu | 907 711 344 B (GD Content-Range; HF LFS size) | **907 711 344 B** |
| Arşiv sha256 | Resmî kaynak hash **yayınlamaz**. Beklenen = HF aynasının LFS oid'i `7ce77266d2fa216e1903df47be800b25fa1f408b985920dbb5e15bc6cfd72271` | resmî GD indirmesinin sha256'sı **aynı** (`sha256_eslesme: true`). İki bağımsız kanal birebir aynı |
| Zip bütünlüğü | — | `ZipFile.testzip()` CRC hatası 0. 11 781 üye = 11 776 JPEG + 5 dizin. Reddedilen (zip-slip/symlink) 0 |
| Açılan | — | 11 776 yazılan, 0 atlanan, 0 reddedilen; 922 776 328 B (`du -sb` aynı) |
| Bölüm klasörleri | resmî ≈5 769 / 1 001 / 5 006 (görev tanımı; README sayı vermez) | `ccpd_green/train` **5 769** (449 024 027 B) · `val` **1 001** (77 768 039 B) · `test` **5 006** (395 984 262 B) |
| Görüntü boyutu | 720×1160 (CCPD2019 ile aynı) | **11 776 / 11 776** başlık 720×1160 |
| Ad biçimi | 7 alan; plaka **8** indeks (yeni enerji) | 7 alan 11 776/11 776; plaka uzunluğu 8: 11 776/11 776; ayrıştırılamayan **0**; README tablolarıyla çözülemeyen **0**; 'O' (karakter yok) içeren 0 |

Resmî bölme listesi arşivde yoktur; bölme **klasör bazlıdır**. Listeler klasörlerden sıralı olarak üretildi (bir kez; farklıysa `--zorla` gerekir):
`data/splits/ccpd2020_official/train.txt` `c968d6e0…1df0`, `val.txt` `1321abe4…a357`, `test.txt` `250d4c93…f357` (satır biçimi `ccpd_green/<bölüm>/<ad>.jpg`).
Komut: `$PY -I scripts/ccpd_to_yolo.py ccpd2020-dogrula --isci 4` → `data/splits/ccpd2020_dogrulama.json` (`fc36d078…84c9`).

## Etiket denetimi (CCPD2019 "Etiket tanımı" tablosunun karşılığı)
Etiket = **4 köşe zarfı** (`etiket_kutusu(..., "kose_zarfi")`; CCPD2019 ile aynı tanım ve aynı kod).

| Bölüm | n | bbox↔köşe-zarfı IoU medyan | p10 | p1 | min | IoU<0.75 | IoU<0.9 | IoU=1 | >3 px fark |
|---|---|---|---|---|---|---|---|---|---|
| train | 5 769 | 1.000 | 1.000 | 1.000 | 1.000 | 0 | 0 | 5 769 | 0 |
| val | 1 001 | 1.000 | 1.000 | 1.000 | 1.000 | 0 | 0 | 1 001 | 0 |
| test | 5 006 | 1.000 | 1.000 | 1.000 | 1.000 | 0 | 0 | 5 006 | 0 |

**Sonuç:** CCPD2020'de ad içindeki bbox alanı, 11 776 görüntünün hepsinde 4 köşenin zarfıyla birebir aynıdır. Bu durum CCPD2019 test alt kümeleri ve weather ile aynıdır; ccpd_base'deki sapma (medyan 0.838) burada yoktur. Etiket tanımı seçimi bu yüzden CCPD2020 sonuçlarını etkilemez; `kose_zarfi` ile `bbox` aynı etiketi üretir.
Diğer denetimler:
- bbox/köşe görüntü dışı: train 1, val **0**, test 2. Bunlar `yolo_satiri` içinde görüntüye kırpılır.
- README köşe sırası dışı (sağ-alt → sol-alt → sol-üst → sağ-üst): train 0, val 0, test 6 (eğik plakalar; zarf etkilenmez).
- Görsel denetim (yalnız val, 2 görüntü): çözülen plaka ile görüntüdeki plaka aynı (皖AD07454, 皖AD35322).

## Dağılım
- Tek sınıf `plate`, görüntü başına 1 kutu. Ultralytics `YOLODataset` (CPU) ccpd2020_val'i **1 001 görüntü / 1 001 kutu / sınıf {0}** olarak okudu. Test ultralytics ile açılmadı.
- Benzersiz plaka dizisi: train 1 913 · val 678 · test 1 850.
- İl: 皖 train 5 573/5 769 (%96.6), val 965/1 001 (%96.4), test 4 835/5 006 (%96.6); kalanlar 沪/苏/浙/粤…
- 3. karakter (yeni enerji tipi): D (elektrikli) train 5 220 · val 875 · test 4 260; F (hibrit) 540 · 126 · 739; rakam (büyük araç) 9 · 0 · 7.

## Sızıntı denetimi (CCPD2020 ↔ CCPD2019 ve CCPD2020 içi)
Komut: `$PY -I scripts/ccpd_to_yolo.py ccpd2020-sizinti --isci 4` (234.9 sn; günlük `data/raw/ccpd2020/sizinti.log`, rc=0) → `data/splits/ccpd2020_sizinti.json` (`8c7601e3…2ea2`).
Kapsam: diskteki **tüm** CCPD2019 JPEG'leri (355 013: train 100 000, val 99 996, test 141 982 giriş, weather 9 999, np 3 036, listelenmemiş 0). Tek okumada sha1 ve dHash hesaplandı. Yeni önbellekler: `data/hash/ccpd2019_sha1_dhash.tsv` (`4310ec6b…87a5`) ve `ccpd2020_sha1_dhash.tsv` (`c1547a02…f0f0`). Mevcut `ccpd_sha1.tsv` salt-okunur karşılaştırıldı: ortak 251 977, **uyumsuz 0**. dHash okunamayan: CCPD2019'da 15 (hepsi ccpd_np), CCPD2020'de 0.

| Denetim (CCPD2020 bölümü → CCPD2019'un tamamı) | train | **val** | test |
|---|---|---|---|
| **Bayt-özdeş (sha1)** | **0** | **0** | **0** |
| Aynı plaka dizisi (çözülmüş karakter) | 0 | 0 | 0 |
| dHash koşulsuz en küçük Hamming = 0 | 0 | 0 | 1 |
| dHash 1–4 | 58 | 8 | 38 |
| dHash 5–8 / 9–12 / >12 | 911 / 3 452 / 1 348 | 135 / 667 / 191 | 738 / 3 155 / 1 074 |
| Tanı: CCPD2020 plakasının ilk 7 karakteri = bir CCPD2019 plakası (gözlenen / karıştırma-null ort., 20 tekrar) | 537 / 537.2 | 86 / 92.3 | 552 / 558.3 |

Grup bazında (CCPD2019 train/val/test/weather/np ayrı) bayt-özdeş ve aynı-plaka sayıları da 18/18 hücrede **0**'dır (`bayt_ozdes_ccpd2019`, `ayni_plaka_ccpd2019`).
- **Aynı plaka = 0 yapısal bir sonuçtur:** 351 977 ayrıştırılabilir CCPD2019 plakasının hepsi 7 karakterli, CCPD2020'nin hepsi 8 karakterli. Bu yüzden ek bir **ilk-7 tanısı** yapıldı. Gözlenen eşleşme sayısı, plakaların 4–7. konumları karıştırılarak kurulan null ile aynı düzeydedir (val 86 / null 86–101). Eşleşmeler 皖AD+rakam ile 皖A+5 karakter desenlerinin rastlantısal çakışmasıdır; aynı araç kanıtı değildir.
- **dHash (koşulsuz):** Plaka koşulu kurulamadığı için CCPD2020 görüntüsü CCPD2019'un 355k görüntüsünün tümüyle karşılaştırıldı. 9×8'lik kaba özet, bu tabanda rastlantısal yakınlıklar üretir; en yakın çiftlerin hiçbiri sha1-özdeş değildir. Val'deki en yakın 2 çift (Hamming 2 ve 3) görsel olarak denetlendi: farklı araçlar, farklı sahne ve plakalar. Test'teki tek Hamming-0 çifti ad alanlarına göre farklıdır: CCPD2020 bbox 641×222 px yakın çekim 皖AF12388, CCPD2019 ccpd_blur bbox 211×74 px 皖AM5102. Test görüntüsüne görsel olarak **bakılmadı** (kilit). Çiftler `dhash_yakin_ciftler_le4` alanında (train 58, val 8, test 39); CCPD2019 tarafı base 77, blur 19, challenge 5, rotate 2, fn 2.
- **Sonuç:** CCPD2019 ile bayt düzeyinde ya da plaka düzeyinde kesişim **yoktur**. B1g (ince ayarsız val) için veri setleri arası sızıntı bulgusu yoktur.

CCPD2020 içi (bilgi; CCPD2020'de eğitim yapılmadığı için B1g'yi etkilemez):

| Denetim | train∩val | train∩test | val∩test |
|---|---|---|---|
| Bayt-özdeş | 0 | 0 | 0 |
| Aynı plaka (sağ bölümün görüntü sayısı) | **867 / 1 001 (%86.6)** (557 ortak plaka) | 1 732 / 5 006 (%34.6) (563) | 1 074 / 5 006 (276) |
| Aynı plaka + dHash ≤4 (train→) | 0 (≤8: 1) | 1 (≤8: 3) | — |

Train içinde 3 bayt-özdeş tekrar var (farklı ad). Bölme türü resmî ve klasör bazlıdır. Plaka ya da araç bazlı değildir, zaman sırası tanımsızdır. Val'in büyük kısmı train ile aynı araçları paylaşır; CCPD2020 üzerinde ince ayar yapan literatür sonuçlarıyla karşılaştırmada bu not edilmelidir.

## Split ve YOLO kurulumu (yalnız val ve test; train KURULMADI)
Komut: `$PY -I scripts/ccpd_to_yolo.py ccpd2020-kur --bolumler val,test --test --isci 4` (≈8 sn) → `data/yolo/ccpd2020_kurulum_raporu.json` (`120ff20d…6f26`; CCPD2019'un `kurulum_raporu.json` dosyasına yazılmadı).

| Bölüm | Örnek | Kaynak | Liste | sha256 | yaml |
|---|---|---|---|---|---|
| ccpd2020 train | 5 769 | resmî klasör | — | — | **kurulmadı** (ince ayar yok; `ccpd2020-kur` train'i reddeder) |
| **ccpd2020_val** | **1 001** | resmî klasör (tümü) | `data/yolo/lists/ccpd2020_val.txt` | `eaec1511…cbe7` | `data/yolo/yaml/ccpd2020_val.yaml` (`ecfb827e…3530`) |
| ccpd2020_test | 5 006 | resmî klasör (tümü) | `data/yolo/lists/ccpd2020_test.txt` | `172bc2f6…cbd0` | **`data/yolo/yaml/KILITLI_ccpd2020_test.yaml`** (`4b46affb…3b8d`) |

- Düzen: `data/yolo/ccpd2020_<b>/images/<b>__ccpd_green__<ad>.jpg` → raw'a **hardlink** (0 ek bayt; st_nlink ≥2 1 001/1 001 ve 5 006/5 006). Etiket `labels/*.txt` `0 cx cy w h`. En uzun liste satırı 210 karakter (<250). yaml `path:` 8.3 kısa yol `C:\Users\SLCONV~1\Desktop\YZMAKA~1\DENEY_~1\2-5-AG~1\data\yolo`.
- Bağımsız yeniden hesap: liste = resmî klasör (val 1 001, test 5 006; küme eşit); images = labels = liste; etiket ≠ köşe-zarfı satırı **0**.
- yaml `train:` alanı CCPD2019 `lists/proxy_train_s0.txt`'ye işaret eder. Bu yalnız Ultralytics şeması için gereklidir: yanlışlıkla eğitim başlatılsa bile CCPD2020 görüntüsü eğitime girmez. Kullanım (B1g): `model.val(data=data/yolo/yaml/ccpd2020_val.yaml, split='val')` ya da `rakip_kos --eval-listeler ccpd2020_val=data/yolo/yaml/ccpd2020_val.yaml`.
- **Test kilidi:** test hardlink adları `test__` ile başlar. Bu sayede `rakip_kos._yol_test_mi` (son 4 bileşenden biri `test` ile başlıyorsa RED) rakip_kos **değiştirilmeden** tetiklenir. Gerçek yapıtlarda `rk.test_nedeni`: `KILITLI_ccpd2020_test.yaml` → RED; `lists/ccpd2020_test.txt` (masum dilim adı `g2020` ile bile) → RED; `ccpd2020_test/images` dizini → RED; `ccpd2020_val.yaml` ve `ccpd2020_val.txt` → KABUL. `scripts/testler/test_kilit.py` HEPSİ GEÇTİ: 28 vaka (önceki 27 + gerçek `ccpd2020_val.yaml` KABUL). K5'te açılış `--test-kilidi-ac` ile yapılır.
- Test görüntülerine yalnız istatistik için dokunuldu: ad ayrıştırma, başlık boyutu, sha1/dHash, hardlink ve etiket yazımı. Görselleştirme ve model değerlendirmesi yapılmadı.

## Lisans ve etik
**MIT + Xu 2018 atfı; CCPD2019 ile aynı.** CCPD-Green aynı depoda (detectRecog/CCPD, HEAD 02aaea15) yayımlanır. README: *"This dataset is open-source under MIT license."* ve *"please cite our paper"* (Xu et al., ECCV 2018, doi:10.1007/978-3-030-01261-8_16). CCPD-Green için ayrı bir makale ya da ayrı lisans yazılmamıştır. Atıf: Xu 2018 + depo (CCPD-Green, 2020 güncellemesi). Ticari kısıt yazılı değildir. Plaka ve araç görüntüleri kişisel veri sayılabilir; CCPD2019'daki etik tercih aynen uygulanır: yalnız araştırma amaçlı, yeniden dağıtım yok, makalede toplu metrik ve az örnek görsel.

## Literatürle uyum
| Kalem | Literatür / görev tanımı | Ölçülen | Uyum |
|---|---|---|---|
| train / val / test | ≈5 769 / 1 001 / 5 006 | 5 769 / 1 001 / 5 006 | ✓ |
| CCPD-Green toplam | 11 776 (literatur-cipa §1.3: "doğrulanmadı") | **11 776** | ✓, artık disk sayımıyla doğrulandı |
| CCPD2019 + Green | 366 789 (Laroca 2023) | 355 013 + 11 776 = **366 789** | ✓ |
| Plaka uzunluğu | 8 karakter (README) | 8 (11 776/11 776) | ✓ |
| Etiket | literatür: bbox alanı | köşe zarfı = bbox alanı (IoU 1.000, 11 776/11 776) | ✓, CCPD2020'de tanım farkı yok |

## Belirsizlikler
1. Resmî hash yok. Beklenen hash tek bir aynadan (HF htkien95) geldi; resmî GD indirmesi bununla birebir eşleşti, yani iki kanal uyumlu. Bunun ötesinde bir kaynak doğrulaması yoktur.
2. Val küçük (1 001): mAP'nin örnekleme hatası CCPD2019 val5k'dan büyüktür. B1g'de güven aralığı (ör. bootstrap) raporlanmalıdır.
3. Test'teki tek dHash Hamming-0 çifti yalnız ad alanlarıyla "farklı görüntü" olarak değerlendirildi; görsel teyit test kilidi nedeniyle yapılmadı.
4. Kilit, dosya adı önekine (`test__`) dayanır; rakip_kos'un `TEST_ADLARI` kümesinde `ccpd2020_test` yoktur. Ek sağlamlık için K5 öncesi `ccpd2020_test` / `ccpd_green` + test deseninin `rakip_kos`'a eklenmesi önerilir (şef kararı; bu ajan rakip_kos'a dokunmadı).
5. CCPD2020 val/train plaka paylaşımı (%86.6), CCPD2020'de eğitilmiş literatür sonuçlarını iyimser yapar. Bizim protokolde eğitim olmadığından etkisizdir.

## Değişiklik kaydı (CCPD2020)
| Dosya | İşlem | sha256 |
|---|---|---|
| `scripts/ccpd_to_yolo.py` | **Yalnız ekleme:** `plaka_coz`, `kutu_iou`, `iou_ozet`, `g_ham`, `g_listeler`, `dhash64_bayt`, `_sha1_dhash`, `min_hamming`, `hamming_hist`, `cmd_g_dogrula`, `cmd_g_sizinti`, `g_bolum_kur`, `cmd_g_kur`; alt komutlar `ccpd2020-dogrula/-sizinti/-kur`; docstring'e 3 satır. Var olan tek satır değişikliği dağıtım sözlüğünün genişletilmesidir (`diff`: 3 ekleme bloğu + 1 satır değişimi; mevcut fonksiyon gövdeleri aynı). Mevcut test **43/43** (değişiklik öncesi ve sonrası) | `fc49a90b…6e32` → **`0496acaa…e340`**; yedek `scripts/ccpd_to_yolo.py.ccpd2020_oncesi.bak` (`fc49a90b…`) |
| `scripts/test_ccpd2020.py` | yeni: sentetik CCPD2019+2020 ağacı, 4 sızıntı enjeksiyonu, kilit RED/KABUL, CCPD2019 çıktılarının bayt-bayt değişmediği → **40/40** | `4aed537e…42b1` |
| `scripts/veri_indir_ccpd2020.py` | yeni (indirme + sha256 + güvenli zip açma) | `ada66a6e…95ba` |
| `data/raw/ccpd2020/` | `CCPD2020.zip`, `CCPD2020/ccpd_green/{train,val,test}`, `indir.log`, `sizinti.log`, `.indirme_tamam` | arşiv `7ce77266…2271` |
| `data/splits/ccpd2020_official/*.txt`, `ccpd2020_dogrulama.json`, `ccpd2020_sizinti.json` | yeni | yukarıda |
| `data/hash/ccpd2019_sha1_dhash.tsv`, `ccpd2020_sha1_dhash.tsv` | yeni önbellek (`ccpd_sha1.tsv` değişmedi) | yukarıda |
| `data/yolo/ccpd2020_{val,test}/`, `lists/ccpd2020_{val,test}.txt`, `yaml/ccpd2020_val.yaml`, `yaml/KILITLI_ccpd2020_test.yaml`, `ccpd2020_kurulum_raporu.json` | yeni (`ccpd2020_val/labels.cache` ultralytics okumasıyla oluştu) | yukarıda |

## Kapı kararı (CCPD2020, B1g veri ön-şartı): **YEŞİL**
V1 resmî GD'den gdown ile programatik indirme · V2 sha256 eşleşti, CRC 0 hata, 11 776/11 776 boyut · V3 resmî klasör bölmesi listelere yazıldı (sha256'lı) · V4 CCPD2020 hiçbir seçimde kullanılmaz, yalnız val değerlendirmesi; test KILITLI · V5 CCPD2019 ile bayt-özdeş 0, aynı plaka 0, dHash yakınları rastlantısal (görsel ve null denetimi) · V6 MIT + atıf.

---

# Ç4 dilimleri: `val_olcek_s0` (dev) ve `onay_olcek_s1` (onay) — Ek F §2

*deney-gelistirici · 2026-10-12 · CPU; model YOK. Kural kaynağı `hipotezler/K4-protokol-ek-F-calisma4.md` §2 (şef kararları: K7 kuantil 5/95, K6 test-alan karşılaştırması YAPILMAZ). Betik `scripts/c4_olcek_dilim.py` (`fba69d52…f7fe`; `ccpd_to_yolo.py` yardımcılarını içe aktarır, `ccpd_to_yolo.py` **değişmedi** `0496acaa…e340`; `kur` komutu ÇAĞRILMADI → mevcut dev/proxy/full yaml'ları yeniden yazılmadı, sha256'ları önce/sonra aynı). Bu bölüm ilk Ç4 koşumundan ÖNCE yazıldı.*

Komutlar (WS kökünden, `PY=env/.venv/Scripts/python.exe`, `-I`): `$PY -I scripts/c4_olcek_dilim.py uret` (10 s) → `kur` (6 s) → `dogrula`.

| Alan | Değer |
|---|---|
| Havuz V | arındırılmış resmî val = 99 996 − testle sha1 bayt-özdeş 1 177 = **98 819** (`ccpd_temiz_seed0.json` `kirli_liste`) |
| Öznitelik | alan = 4 köşe zarfı (etiket tanımı `kose_zarfi`) genişlik × yükseklik, orijinal px², dosya adından |
| Eşikler | `numpy.quantile(alan_V, [0.05, 0.95], method="linear")` → **q_alt = 10 985.0 px²**, **q_ust = 52 554.6 px²** |
| Uç havuzları | alt (alan ≤ q_alt) **4 942**; üst (alan ≥ q_ust) **4 941** (her uçta ≥ 3 000 ✓) |
| Aday (dev dışlaması sonrası) | alt 4 003 · üst 4 788 (dışlanan: onay_val_blur_s1 ∪ onay_weather_s1 ∪ onay_val_s1) |
| Aday (onay dışlaması sonrası) | alt **3 003** · üst 3 788 (dışlanan: val_olcek_s0 ∪ val_blur_s0 ∪ val_tilt_s0 ∪ val_db_s0 ∪ val_sec_s0 ∪ üç eski onay dilimi) |

| Liste | n | Seçim | Split JSON (sha256) | YOLO liste sha256 | yaml |
|---|---|---|---|---|---|
| **val_olcek_s0** | **2 000** (1 000 + 1 000) | her uçtan `sha256("0:"+yol)` sırasıyla ilk 1 000 | `data/splits/ccpd_c4_val_olcek_seed0.json` (`d135b3a2…4638`) | `data/yolo/lists/val_olcek_s0.txt` **`1bba7bcb0e141e27de6fc9b54a4c2d6bd96d315280b944c40133b1774c2af397`** | `data/yolo/yaml/dev_val_olcek_s0.yaml` (`2eff0659…acf7`) |
| **onay_olcek_s1** | **4 000** (2 000 + 2 000) | her uçtan `sha256("1:"+yol)` sırasıyla ilk 2 000 | `data/splits/ccpd_c4_onay_olcek_seed1.json` (`fc41ea9f…8b5a`) | `data/yolo/lists/onay_olcek_s1.txt` **`50648fa5df513c8ea337aba4bf35d5d1a8ab97a342da3365d4d403e14909e860`** | **yok** (mevcut onay dilimleri gibi) |

Kurulum: `data/yolo/{val_olcek_s0,onay_olcek_s1}/images` (raw'a hardlink) + `labels` (`0 cx cy w h`, köşe zarfı); rapor `data/yolo/c4_kurulum_raporu.json` (`7a501f9f…000f`; `kurulum_raporu.json`'a yazılmadı).

Denetimler (betik `assert`'leri; ihlalde DUR):
- train ile kesişim **0** (iki liste); resmî test adlarıyla kesişim **0**.
- **Testle bayt-özdeş 0**: 6 000 liste görüntüsünün sha1'i TAZE hesaplandı; test tarafı (141 982 dosya) `data/hash/ccpd_sha1.tsv` önbelleğinden (`df54bc1e…ef45`).
- İki liste kesişimi **0**; val_olcek_s0 ∩ eski onay dilimleri 0; onay_olcek_s1 ∩ {val_blur_s0, val_tilt_s0, val_db_s0, val_sec_s0, val5k_s0, proxy_val_s0} = 0; eski onay dilimleriyle 0.
- `dogrula`: liste = split, images = labels = liste (2 000 / 4 000), etiket ≠ köşe-zarfı satırı **0**; `rakip_kos.test_nedeni("val_olcek", dev_val_olcek_s0.yaml)` = kilitsiz; `onay_olcek_s1.txt` ve onay split JSON'u `k4_ortak.okuma_izni` ile ajan/B2 rollerine **kapalı** (onay kilit düzeni). k4_mekanik_kapi M7 komutta `onay_` dilimini zaten reddeder.

Betimsel (Ek F §2 tablosu; medyanlar):

| Küme | n | alan medyanı (px²) | zarf yüksekliği | bulaniklik | parlaklik |
|---|---|---|---|---|---|
| V (tümü) | 98 819 | 25 899 | 100 | 37 | 114 |
| alt uç havuzu | 4 942 | 9 126 | 58 | 17 | 114 |
| üst uç havuzu | 4 941 | 59 136 | 165 | 83 | 108 |
| val_olcek_s0 alt / üst | 1 000 / 1 000 | 9 016 / 59 513 | 58 / 167 | 16 / 80 | 112 / 105 |
| onay_olcek_s1 alt / üst | 2 000 / 2 000 | 9 222 / 58 998 | 58 / 165 | 20 / 84 | 115 / 108 |

val_olcek_s0'ın diğer dev dilimleriyle kesişimi (izinli, Ek F §2): val_blur_s0 **398**, val_db_s0 162, val_tilt_s0 346, val_sec_s0 686, proxy_val_s0 206.
**Not:** alt uçta (küçük plaka) `bulaniklik` medyanı 16–17'dir; val_blur eşiği ≤ 14 (bkz. Geliştirme dilimleri). Küçük plakalar bu alanda daha "bulanık" görünür; val_olcek ile val_blur sinyalleri kısmen örtüşür (398/2000). Bilinen sınırlılık (Ek F §2): CCPD-Base val'in alan uçları test alt kümelerinin uçları kadar aşırı olmayabilir; eşikler test dağılımına bakılarak AYARLANMADI.

---

# CRPD test — Ç4 HARİCİ, dokunulmamış, KİLİTLİ test seti (Ek F §11)

*veri-hazirlayici · 2026-10-12 · GPU yok, model yok. CRPD'ye hiçbir model uygulanmadı. Test görüntülerine yalnız istatistik için dokunuldu: başlık boyutu, sha1, dHash ve etiket metni. Görselleştirme yapılmadı. Yukarıdaki CCPD2019/CCPD2020 bölümleri ve dosyaları değiştirilmedi: `data/yolo` altındaki 38 meta dosyasının (lists, yaml, kurulum raporları; Ç4 dilimlerinden önceki küme) sha256'sı önce ve sonra **38/38 aynı**. Komutlar WS kökünden koşuldu; `PY=env/.venv/Scripts/python.exe`, her çağrı `-I` ile. Makine-okur karşılık: `data/data_manifest.json` → `crpd_c4_harici`; Ek F §11.1 için özet `data/splits/harici_crpd.json` (`828250cb…bba6`). Aday karşılaştırması ve seçim gerekçesi: `notlar/c4-harici-test-raporu.md`.*

| Alan | Değer |
|---|---|
| Veri seti | CRPD (Chinese Road Plate Dataset), Gong ve ark. "Unified Chinese License Plate Detection and Recognition with High Efficiency", arXiv 2205.03582; dergi sürümü JVCIR 86:103541 (2022). Dergi künyesi DBLP üzerinden alındı, yayıncı sayfasında doğrulanmadı |
| Resmî kaynak / pin | github.com/yxgong0/CRPD, HEAD **`0999f83dc9c13bac55bb573f710ff5fbdd45d6f7`** (2022-06-28; GitHub API, 2026-10-12). Depoda yalnız README.md var |
| İndirme komutu | `$PY -I scripts/veri_indir_crpd.py listele` (zip merkez dizinleri HTTP Range ile uzaktan okundu) → `$PY -I scripts/veri_indir_crpd.py indir --alt {multi,single,double} --sure 480..520`. Arşivler resmî GD kimlikleriyle indirildi (README): single `1IBBHlg4VXXYSzq6TJR5S-6i_hTyh-6dD`, double `14zZ8FG0dnjzAO84Rl4v76GuhYN22bY4C`, multi `1Ud1QB-y9kXCWf1J9pegpMUnW5wkPgvis`. Arşivin **yalnız test üyelerinin** bayt aralığı çekildi. Test üyeleri her zip'in başında bitişik duruyor. Single ve double ikişer çağrıda tamamlandı; aralık dosyası devam ettirilebilir. Zaman 15:32–15:54. Günlük `data/raw/crpd/indir.log` |
| Hedef makine / ortam | yerel, Windows 11; `env/.venv` (CPython 3.11). Yeni paket kurulmadı |
| Betikler | `scripts/veri_indir_crpd.py` `92088bde…53c1` (yeni) · `scripts/crpd_to_yolo.py` `aacb270b…ef13` (yeni; etiket kuralını `ccpd_to_yolo.py` `0496acaa…e340`'tan **import eder**, o dosya değişmedi) · `scripts/testler/test_crpd_to_yolo.py` `04d55ada…0a21` → **48/48** |

## Bütünlük
| Kalem | Resmî / beklenen | Ölçülen |
|---|---|---|
| Arşiv boyutu (GD Content-Range) | — | single 13 947 768 531 B · double 4 264 198 895 B · multi 1 106 543 684 B (tamamı indirilmedi) |
| Arşiv pini | Resmî hash **yok** | Last-Modified: single Mon, 27 Jun 2022 07:48:17 GMT · double Thu, 10 Mar 2022 14:32:26 GMT · multi Thu, 10 Mar 2022 14:43:36 GMT. Merkez dizin sha256: single `733a3609…0164`, double `465c787b…eaec`, multi `15891f9a…222c` (`data/raw/crpd/uyeler_*.json`). Her Range yanıtında Last-Modified eşitliği zorunlu tutuldu |
| Üye bütünlüğü | zip CRC32 | 5 014 üye (2 507 jpg + 2 507 txt) açıldı, **CRC/boyut hatası 0**. Damgalar `data/raw/crpd/.tamam_{single,double,multi}_test` |
| İndirilen aralık | — | 652 246 236 + 705 018 717 + 212 732 831 = 1 569 997 784 B. Açılan: CRPD_single 673 492 205 B, CRPD_double 726 039 522 B, CRPD_multi 218 238 546 B (`du -sb`) |
| Dosya düzeyi sha256 | — | `data/raw/crpd/{single,double,multi}_test_sha256.tsv` (liste sha256 `a9f6aa48…c33c`, `b7628f33…e077`, `1a8559aa…c5c5`) |
| Arşiv içeriği (bilgi; merkez dizinden) | makale: ≈25k / 6.25k / 2.3k | train/val/test: single 20 000 / 5 000 / **1 070** · double 4 000 / 1 000 / **1 102** · multi 1 000 / 250 / **335** (görüntü; her görüntünün eşleşen etiketi var) |
| Görüntü boyutu | — | 1920×1080: 1 873 · 1600×1200: 634 (2 507/2 507 okundu). 720×1160 (CCPD biçimi) **0** |
| Etiket biçimi | README: `x1 y1 x2 y2 x3 y3 x4 y4 type content` | 4 364/4 364 satır 10 alanlı, UTF-8. Hatalı satır **0**, plakasız görüntü 0, görüntü dışı köşe 0, README köşe sırası (sol-üst, sağ-üst, sağ-alt, sol-alt) dışı 0, kesirli koordinat 0, dejenere zarf 0. Görüntü↔etiket ad eşleşmesi 0 eksik (`$PY -I scripts/crpd_to_yolo.py dogrula` → `data/splits/crpd_dogrulama.json` `5864c656…6502`) |

Resmî test listeleri `$PY -I scripts/crpd_to_yolo.py resmi` ile zip üye listesinden bir kez yazıldı; diskteki dosyalarla birebir aynı (`data/splits/crpd_official/{single,double,multi}_test.txt`: `f99635e1…0c31`, `4429ed3b…59f3`, `1792047f…d38a`; özet `ozet.json`).

## Etiket tanımı
CCPD ile **aynı kural**: etiket = 4 köşenin eksen-hizalı **zarfı** (min/max), görüntüye kırpılmış biçimde, satır `0 cx cy w h`. Kod `ccpd_to_yolo.etiket_kutusu(..., "kose_zarfi")` ve `ccpd_to_yolo.yolo_satiri`'dir; kopya değil, import edilir. Görüntü başına birden çok plaka olabilir; her plaka bir satırdır. Etikette tip ayrımı yoktur: mavi, sarı, beyaz plakaların hepsi `plate` sınıfına gider. İçeriği okunamayan plakalar da kutu olarak tutulur.

Doğrulama:
- **Bağımsız yeniden hesap.** Ham etiket ve başlıktan, CCPD kodu kullanılmadan hesaplandı: 4 kümede 8 712 satır, uyumsuz **0**.
- **Elle 3 örnek** (ham satır → zarf → YOLO), hepsi üretilen dosyayla aynı:
  - single `41_0002` (1600×1200): köşeler x {941, 1049, 1052, 940}, y {387, 392, 427, 423} → zarf (940, 387, 1052, 427) → cx = 996/1600 = 0.622500, cy = 407/1200 = 0.339167, w = 112/1600 = 0.070000, h = 40/1200 = 0.033333.
  - double `37_0019` (1920×1080), 2. plaka: zarf (1055, 180, 1144, 211) → 0.572656 / 0.181019 / 0.046354 / 0.028704.
  - multi `37_0078` (1600×1200), 1. plaka: zarf (1122, 917, 1232, 956) → 0.735625 / 0.780417 / 0.068750 / 0.032500.
- Kırpma sonrası geçersiz kutu 0. Hiçbir köşe görüntü dışında değil, bu yüzden kırpma hiçbir etiketi değiştirmedi.
- **Bilgi:** zarf, 2 köşeden (sol-üst/sağ-alt) kurulan kutudan farklıdır. Örneğin `41_0002`'de x1 941 yerine 940 olur. Kural CCPD tarafıyla birebir aynıdır.

## Sızıntı denetimi
Komut: `$PY -I scripts/crpd_to_yolo.py sizinti --isci 4` (53.8 sn) → `data/splits/crpd_sizinti.json` (`cf08aa17…f47d`), günlük `data/raw/crpd/sizinti.log`.
- **Referans:** CCPD2019'un tüm 355 013 JPEG'i (train, val, test, weather, np) + CCPD2020'nin tüm 11 776 JPEG'i. Mevcut önbellekler `data/hash/ccpd20{19,20}_sha1_dhash.tsv` salt-okunur kullanıldı; dHash geçerli 366 774.
- **CRPD önbelleği:** `data/hash/crpd_test_sha1_dhash.tsv` (`5eb52dda…4b4b`).
- **Kopya kuralı (v2):** sha1 eş ∨ dHash64 ≤ 4 ∨ (dHash64 ≤ 8 ∧ dHash256 ≤ 32).
  - dHash64: `ccpd_to_yolo.dhash64_bayt` (1/8 gri, 9×8).
  - dHash256: tam çözünürlük gri, 17×16, aday çiftler için referans görüntü diskten okunur.
  - Sürüm notu: v1 (ilk koşum) `sha1 ∨ (d64≤8 ∧ d256≤32)` idi ve 1 görüntü çıkarıyordu. v2'de Ek F taslağı §11.1'in "sha1 / dHash ≤ 4 → çıkar" ölçütüyle uyum için `d64 ≤ 4` birleşime **eklendi**. Değişiklik hiçbir model sonucu yokken, yalnız hash sayıları biliniyorken yapıldı; yalnız daha muhafazakâr yöndedir.

| Denetim | CRPD test (2 507 görüntü / 4 364 plaka) → CCPD2019 ∪ CCPD2020 |
|---|---|
| **Bayt-özdeş (sha1)** | **0** |
| 720×1160 boyutlu CRPD görüntüsü | 0 |
| Aynı plaka dizisi (CRPD içeriği = çözülmüş CCPD plakası) | **0** çift. CRPD'de 皖 (CCPD'nin ili) ile başlayan plaka **0** (resmî sayım ilk karakter: 川 1 985, 桂 862, 云 624, 宁 207, 赣 188, 渝 182, 沪 165, 苏 88 …) |
| dHash64 en küçük Hamming (CCPD2019) | 0: 0 · 1–4: 4 · 5–8: 165 · 9–12: 1 011 · >12: 1 327 |
| dHash64 en küçük Hamming (CCPD2020) | 0: 0 · 1–4: 1 · 5–8: 18 · 9–12: 303 · >12: 2 185 |
| Aday çift (d64 ≤ 8) | 1 233 çift / 173 CRPD görüntüsü; dHash256: ≤32: 1 · 33–64: 283 · 65–96: 914 · >96: 35 |
| **Kopya (kural v2) → ÇIKARILDI** | **5 görüntü**: single `41_0311` (d64 = 7, d256 = 30, CCPD2020 test), `41_0428` (d64 = 4; CCPD2019 blur/challenge/fn + CCPD2020; d256 47–77), `52_0017` (d64 = 4, d256 = 73) · double `64_0222` (d64 = 4, d256 = 79) · multi `48_0899` (d64 = 3, d256 = 74) |
| CRPD içi | sha1 tekrar 0; dHash64 ≤ 4 çift 35 (aynı kamera/sahne; bilgi, çıkarılmadı) |

**Yorum:** Çıkarılan 5 görüntünün gerçek kopya olma olasılığı düşük:
- En-boy oranları farklı: 16:9 ve 4:3'e karşı 720×1160 dikey.
- Plaka kümeleri ayrık.
- dHash256 değerleri, tek çift dışında, 47–79 aralığında.
- `41_0311` birçok CCPD görüntüsüyle d256 30–39 veriyor; bu, genel ve dokusu düşük bir görüntü örüntüsüdür.

Kurala göre çıkarıldılar. Test görsel olarak teyit edilmedi (kilit).
**Sonuç:** CCPD2019 ve CCPD2020 ile bayt, plaka ve boyut düzeyinde kesişim yoktur. Algısal hash yakınlarının 5'i kuralla çıkarıldı.
Bölme türü resmî (CRPD yazarları), klasör bazlı. Kamera/sahne bazlı olup olmadığı belgelenmemiş. Zaman sırası tanımsız. CRPD'de eğitim yapılmadığı için CRPD train/test ilişkisi bu protokolde önemsizdir.

## Split ve YOLO kurulumu (KİLİTLİ; yalnız test)
Komut: `$PY -I scripts/crpd_to_yolo.py kur --test --isci 4` → `data/yolo/crpd_kurulum_raporu.json` (`3a9fe452…08f0`). `--test` olmadan RED verir. CCPD'nin kurulum raporlarına yazmaz.

| Küme | Görüntü | Plaka (kutu) | Kaynak | Liste sha256 | yaml (KİLİTLİ) |
|---|---|---|---|---|---|
| **crpd_test** (birleşik; önerilen birincil) | **2 502** | **4 356** | resmî test (single ∪ double ∪ multi) − 5 kopya; CRPD içi sha1 tekrarı 0 | `b10ef36f…dc82` | `KILITLI_crpd_test.yaml` `31eb9051…c526` |
| crpd_test_single | 1 067 | 1 067 | resmî 1 070 − 3 | `912fd673…acc6` | `KILITLI_crpd_test_single.yaml` `121ca534…39e2` |
| crpd_test_double | 1 101 | 2 202 | resmî 1 102 − 1 | `1d263702…2354` | `KILITLI_crpd_test_double.yaml` `16b68024…c7c7` |
| crpd_test_multi | 334 | 1 087 | resmî 335 − 1 | `8cf48e35…47c8` | `KILITLI_crpd_test_multi.yaml` `c6b1abc5…eec9` |
| CRPD train / val | — | — | **indirilmedi, kurulmadı** (ince ayar yok) | — | — |

- **Düzen:** `data/yolo/crpd_test*/images/test__crpd_<alt>__<ad>.jpg`, raw'a **hardlink** (st_nlink ≥ 3, 0 ek bayt). Etiketler `labels/*.txt`, listeler `data/yolo/lists/crpd_test*.txt` (8.3 kısa yol, en uzun satır 110 karakter).
- **yaml:** `path:` 8.3 kısa yol. `train:` alanı CCPD2019 `lists/proxy_train_s0.txt`'ye işaret eder; bu yalnız şema gereğidir, eğitim yoktur. Kullanım yalnız Ç4 sonunda, tek sefer: `model.val(data=…/KILITLI_crpd_test.yaml, split='val')`. Açılış prosedürü Ek F §11.3, `harici_degerlendir.py`.
- **Kilit (mevcut rakip_kos, değiştirilmeden):** 4 küme × (yaml, liste, images dizini) = 12/12 **RED**, masum dilim adı `harici` ile bile. Hardlink adları `test__` ile başladığı için `_yol_test_mi` tetiklenir; yaml adları `KILITLI_` ile başlar. `scripts/testler/test_kilit.py` → HEPSİ GEÇTİ.
- **Açık risk:** mevcut `--test-kilidi-ac` bayrağı CCPD testleriyle birlikte CRPD'yi de açar. Ayrı HARİCİ kilidi için önerilen ve scratch kopyada sınanmış diff: `notlar/c4-harici-test-kilit-onerisi.md`. Birleştirme şef işidir.
- Ultralytics bu listeleri henüz okumadı (bilerek). Etiket ayrıştırma sayımı, Ek F D3 kuru denetiminde model olmadan yapılabilir.

## Dağılım (yalnız etiketlerden; model yok)
Komut: `$PY -I scripts/crpd_to_yolo.py istatistik` → `data/splits/crpd_istatistik.json` (`f11403ca…c0e`).
- CCPD tarafı resmî listelerdeki dosya adlarından alınır: 4 köşe zarfı, 720×1160'a kırpılmış.
- "@640" sütunları imgsz = 640 letterbox ölçeğindeki boyuttur (ölçek = 640 / max(W, H)).
- Uç oranlar CCPD2019 train'in göreli alan p5 = 0.01300 ve p95 = 0.06367 eşiklerine göre hesaplanır.
- Bu kıyas şefin görev tanımı gereği betimseldir; Ek F §2 dilim tasarımında kullanılmaz.

| Küme | n plaka | göreli alan p10 / p50 / p90 | yükseklik@640 px p10 / p50 / p90 | genişlik@640 p50 | COCO@640 küçük / orta / büyük | h@640 < 8 px | < train p5 / > train p95 |
|---|---|---|---|---|---|---|---|
| crpd_test_single | 1 067 | 0.0018 / 0.0026 / 0.0046 | 12.0 / 15.0 / 21.2 | 42.67 | 0.8416 / 0.1584 / 0 | 3 | 1.0000 / 0 |
| crpd_test_double | 2 202 | 0.0009 / 0.0020 / 0.0031 | 9.0 / 12.8 / 16.8 | 37.0 | 0.9709 / 0.0291 / 0 | 85 | 1.0000 / 0 |
| crpd_test_multi | 1 087 | 0.0008 / 0.0015 / 0.0028 | 8.33 / 11.67 / 16.0 | 32.0 | 0.9844 / 0.0156 / 0 | 96 | 1.0000 / 0 |
| **crpd_test** | **4 356** | 0.0009 / 0.0021 / 0.0034 | 9.0 / **13.2** / 18.0 | 38.0 | **0.9426** / 0.0574 / 0 | 184 | **1.0000** / 0 |
| ccpd2019_train | 100 000 | 0.0161 / 0.0309 / 0.0551 | 38.62 / 55.17 / 80.55 | 139.59 | 0.0001 / 0.6317 / 0.3682 | 0 | 0.0498 / 0.0500 |
| ccpd2019_blur | 20 611 | 0.0075 / 0.0253 / 0.0507 | 27.59 / 50.76 / 77.24 | 124.69 | 0.0105 / 0.7252 / 0.2643 | 0 | 0.2107 / 0.0425 |
| ccpd2019_challenge | 50 003 | 0.0061 / 0.0182 / 0.0329 | 25.38 / 45.24 / 70.07 | 97.1 | 0.0163 / 0.9153 / 0.0684 | 0 | 0.3122 / 0.0063 |
| ccpd2019_db | 10 132 | 0.0167 / 0.0359 / 0.0726 | 40.28 / 61.79 / 98.76 | 144.0 | 0.0009 / 0.5075 / 0.4916 | 0 | 0.0594 / 0.1515 |
| ccpd2019_fn | 20 967 | 0.0047 / 0.0760 / 0.1125 | 21.52 / 87.17 / 144.0 | 161.66 | 0.0413 / 0.3585 / 0.6002 | 0 | 0.3998 / 0.6002 |
| ccpd2019_rotate | 10 053 | 0.0230 / 0.0425 / 0.0701 | 67.86 / 93.79 / 121.93 | 114.76 | 0.0001 / 0.3586 / 0.6413 | 0 | 0.0151 / 0.1463 |
| ccpd2019_tilt | 30 216 | 0.0250 / 0.0465 / 0.0819 | 70.62 / 97.1 / 135.72 | 119.72 | 0 / 0.2999 / 0.7001 | 0 | 0.0110 / 0.2411 |
| ccpd2020_test | 5 006 | 0.0115 / 0.0433 / 0.0613 | 33.1 / 55.17 / 73.38 | 194.21 | 0.0054 / 0.2091 / 0.7855 | 0 | 0.1173 / 0.0861 |

- **Ana bulgu: büyük ölçek kayması.**
  - CRPD plakalarının **%100'ü** CCPD2019 train'in göreli alan p5'inin altındadır. CCPD'nin en "küçük" alt kümesi fn'de bu oran %40.0, challenge'da %31.2'dir.
  - 640 girişte medyan plaka yüksekliği 13.2 px'tir (CCPD train 55.2 px). COCO-küçük oranı %94.3'tür (CCPD train %0.01). 184 plakanın yüksekliği 8 px'in altındadır.
  - Büyük plaka (CCPD train p95 üstü) **yoktur**. CCPD fn ikili dağılımlıdır (%40.0 küçük, %60.0 büyük); fn'nin "yakın, büyük plaka" ucunun CRPD'de karşılığı yoktur. CRPD, fn'nin yalnız "uzak" ucuna benzer ve ondan da küçüktür (fn p10 21.5 px'e karşı CRPD p50 13.2 px).
- **Plaka/görüntü:** single 1, double 2, multi 3.254 (3: 264, 4: 61, 5: 8, 7: 2; resmî sayım). Birleşikte 1.741.
- **Plaka tipi (resmî 4 364):** mavi 4 087, sarı tek satır 256, sarı çift satır 17, beyaz 4. İçerik uzunluğu: 7 karakter 4 360, 6 karakter 3, 8 karakter 1.
- **Dosya adı önekleri** (anlamı belgelenmemiş; kamera/sahne kimliği olabilir; resmî sayım): single {52: 736, 41: 334}; double {41: 219, 52: 212, 64: 175, 50: 172, 38: 172, 37: 152}; multi {41: 98, 48: 85, 52: 52, 64: 40, 50: 36, 37: 20, 38: 4}. Birleşikte **7 grup** var. Görüntüler bağımsız değildir; CRPD içi dHash64 ≤ 4 çift sayısı 35'tir.

## Lisans ve etik
**Açık lisans YOK. Yalnız atıf isteniyor. Form ya da onay gerekmiyor.**
- Depoda (HEAD 0999f83d) LICENSE dosyası yok; GitHub API `license: null`.
- README'de kullanım şartı, "academic/commercial/non-commercial/research" ifadesi geçmez. Yalnız BibTeX atıfı ve indirme bağlantıları verilir.
- Makale özeti: *"the code and dataset will be publicly available"*.
- Açık lisans olmadığından varsayılan telif geçerlidir. Bu yüzden **bizim kullanımımız:**
  - yalnız araştırma amaçlı, ticari olmayan değerlendirme;
  - görüntüleri ve türev etiketleri yeniden dağıtmama;
  - makalede toplu metrik verme, CRPD görüntüsü basmama;
  - Gong ve ark. 2022 atfı.
- Bu, lisans hakkı değil, risk beyanıdır. Makalede "CRPD is used for evaluation only, under the authors' public release without an explicit license; no images are redistributed" biçiminde yazılmalıdır.
- Plaka ve araç görüntüleri kişisel veri sayılabilir: CCPD için yazılan etik tercih aynen uygulanır.

## Literatürle uyum
| Kalem | Literatür | Ölçülen | Uyum |
|---|---|---|---|
| Test toplamı | "about 2.3k" (1k / 1k / 0.3k; §3.1) | 1 070 / 1 102 / 335 = **2 507** | ≈. Makale yuvarlıyor; ölçülen +%9 |
| Train / val | ≈25k / 6.25k (20k+4k+1k / 5k+1k+0.25k) | 25 000 / 6 250 (merkez dizin) | ✓ |
| Toplam görüntü | Tablo 1 toplamı: 26 659 + 6 242 + 1 232 + 371 = 34 504 | zip içeriği 33 757 | ✗: 747 fark. Açıklanmamış; yayın öncesi ayıklama olabilir. Testi etkilemez |
| Etiket | 4 köşe + tip + içerik | aynı, 10 alan | ✓ |
| Görüntü kaynağı | "electronic monitoring systems" | 1920×1080 / 1600×1200, küçük ve çoklu plaka | ✓ (nitel) |

## Belirsizlikler
1. Açık lisans yok (yukarıda).
2. Arşiv bütününün hash'i yok. Pin = boyut + Last-Modified + merkez dizin sha256; üye bütünlüğü CRC32 ile sağlandı. Kaynak tektir: Baidu aynası kullanılmadı ve karşılaştırılmadı.
3. 5 görüntü kural gereği çıkarıldı; büyük olasılıkla yanlış pozitif. Görsel teyit kilit nedeniyle yapılmadı.
4. Ölçek kayması (medyan 13 px @640) imgsz = 640 değerlendirmesinde taban etkisine (floor) yol açabilir. Kollar arası farklar sıkışabilir. Bu bir ön-kayıt konusudur (Ek F; şef ya da hipotez-tasarımcısı). Bkz. `notlar/c4-harici-test-raporu.md` §5.
5. 7 önek grubu ve 35 CRPD içi yakın çift var. Görüntü bazlı bootstrap güven aralıkları dar çıkabilir; grup bazlı yeniden örnekleme düşünülmeli.
6. CRPD'nin resmî bölmesinin kamera/sahne bazlı olup olmadığı belgelenmemiş. Bizim protokolde CRPD'de eğitim olmadığından etkisizdir.

## Değişiklik kaydı (CRPD)
| Dosya | İşlem | sha256 |
|---|---|---|
| `scripts/veri_indir_crpd.py` | yeni (uzak zip merkez dizini, Range ile bölüm indirme, CRC, damga) | `92088bde…53c1` |
| `scripts/crpd_to_yolo.py` | yeni (resmi, dogrula, sizinti, kur --test, istatistik). Kopya kuralı v1'den v2'ye (yukarıda) | `aacb270b…ef13` |
| `scripts/testler/test_crpd_to_yolo.py` | yeni, sentetik ağaç, 48/48 | `04d55ada…0a21` |
| `data/raw/crpd/` | `CRPD_{single,double,multi}/test/{images,labels}`, `uyeler_*.json`, `*_test_sha256.tsv`, `.tamam_*`, `_aralik_*.json`, `indir.log`, `dogrula.log`, `sizinti.log`, `kur.log`, `istatistik.log` | yukarıda |
| `data/splits/crpd_official/*`, `crpd_dogrulama.json`, `crpd_sizinti.json`, `crpd_istatistik.json`, `harici_crpd.json` | yeni | yukarıda |
| `data/hash/crpd_test_sha1_dhash.tsv` | yeni (CCPD önbellekleri değişmedi) | `5eb52dda…4b4b` |
| `data/yolo/crpd_test{,_single,_double,_multi}/`, `lists/crpd_test*.txt`, `yaml/KILITLI_crpd_test*.yaml`, `crpd_kurulum_raporu.json` | yeni | yukarıda |
| `data/data_manifest.json` | `crpd_c4_harici` anahtarı **eklendi** (eski anahtarlar birebir aynı). Yedek `data_manifest.json.c4_harici_oncesi.bak` | — |
| `data/data_manifest.md` | bu bölüm sona eklendi (deney-geliştiricinin Ç4 dilimleri bölümünden sonra). Yedek `data_manifest.md.c4_harici_oncesi.bak` | — |

## Kapı kararı (CRPD, Ç4 HARİCİ veri ön-şartı): **SARI**
- V1 sağlandı: resmî GD'den programatik indirme (Range).
- V2 sağlandı: CRC 0 hata, 2 507/2 507 boyut, etiket hatası 0.
- V3 sağlandı: resmî test listeleri sha256'larıyla yazıldı.
- V4 sağlandı: CRPD hiçbir seçimde kullanılmaz; yalnız KİLİTLİ test.
- V5 sağlandı: sha1 0, aynı plaka 0, 5 algısal yakın çıkarıldı.
- **V6 kısmi:** açık lisans yok; yalnız atıf. Kullanıcı veya şef onayı önerilir.
- **Ek risk:** ölçek kayması (taban etkisi). Ek F mühürlenmeden önce ele alınmalıdır.
