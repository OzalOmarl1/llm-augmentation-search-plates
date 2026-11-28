# Rakip Kurulumu — Ultralytics YOLOv8n, varsayılan augmentation (K3, aşama 1: verisiz hazırlık)

*rakip-kurucu · 2026-10-07 · veri (CCPD2019) henüz inmedi; tüm ölçümler coco8 ve sentetik CCPD-benzeri veriyle.*

## 1. Pin (R1)

| Kalem | Değer |
|---|---|
| Rakip | Ultralytics YOLOv8 (atıf `jocher_2023_yolov8`), varsayılan `default.yaml` augmentation |
| Koşumda kullanılan kod | pip paketi `ultralytics==8.4.174` (`env/requirements.lock`; yeni paket KURULMADI) |
| Referans klon | `rakip/ultralytics/` — tag **v8.4.174**, commit **`ac5c3c0099109dff0a372b5ec80778deb1dd9057`** (2026-10-06 16:48 +0200, "`ultralytics 8.4.174` Fix AutoBatch backward profiling…") |
| Klon ↔ kurulu paket | `diff -rq --strip-trailing-cr` → yalnız 2 README.md farkı (wheel'de yok). Python kaynağı birebir aynı; tek fark Windows `core.autocrlf=true` kaynaklı CRLF |
| `default.yaml` anlık görüntüsü | `rakip/default.yaml.snapshot` (kurulu paketten kopya) sha256 `1299e8ad7adaa983f45e2f12835bf4f2f4cc149c5178adf524a8478a19a53477` |
| Ağırlık | `rakip/weights/yolov8n.pt` (COCO ön-eğitimli), 6 549 796 B, sha256 **`f59b3d833e2ff32e194b5bb8e08d211dc7c5bdf144b90d2c8412c47ccfc83b36`**, kaynak `https://github.com/ultralytics/assets/releases/download/v8.4.0/yolov8n.pt` |
| Yardımcı varlık | `rakip/weights/weights/yolo26n.pt` sha256 `9b09cc8b…a8ad4fef`: ultralytics yalnız AMP denetimi için indiriyor, eğitimde kullanılmıyor |
| Ortam | torch 2.11.0+cu128, albumentations 2.0.8 (kurulu → varsayılan Blur/MedianBlur/ToGray/CLAHE p=0.01 AKTİF), Python 3.11.17, RTX 4050 Laptop 6 GB, sürücü 617.14 |
| Yamalar | **YOK.** `rakip/` ve site-packages içinde hiçbir dosya değiştirilmedi, bu yüzden `YAMALAR.md` oluşturulmadı. `--ek-aug` eklenti noktası rakip kaynağını değiştirmiyor; çalışma anında `YOLODataset.build_transforms`'u sınıf düzeyinde sarıyor (`scripts/ek_aug_yardim.py`). Bu sarma yalnız `--ek-aug` verilen varyant koşumlarında devreye giriyor, baseline'da hiç yüklenmiyor |

Model seçimi: Ana model **YOLOv8n** (3.0 M parametre, 8.1 GFLOPs). 6 GB VRAM'de batch 16 ile 2.15 GB yetiyor ve arama bütçesine (§5) ancak n boyu sığıyor. YOLOv8s (28.6 GFLOPs, yaklaşık 2.5–3 kat yavaş) tam rejimde 18–20 sa/koşum tutar. Yalnız bütçe artarsa ek deney olarak düşünülebilir; mevcut planda yeri yok.

## 2. Kurulum komutları (kopyala-çalıştır, Git Bash, WS kökünde)
```bash
# referans klon (denetim için; koşumlar pinli pip paketiyle)
git clone --depth 1 --branch v8.4.174 https://github.com/ultralytics/ultralytics.git rakip/ultralytics
git -C rakip/ultralytics rev-parse HEAD        # → ac5c3c0099109dff0a372b5ec80778deb1dd9057
cp env/.venv/Lib/site-packages/ultralytics/cfg/default.yaml rakip/default.yaml.snapshot
diff -rq --strip-trailing-cr --exclude=__pycache__ env/.venv/Lib/site-packages/ultralytics rakip/ultralytics/ultralytics
# ağırlık
mkdir -p rakip/weights && cd rakip/weights && PYTHONIOENCODING=utf-8 ../../env/.venv/Scripts/python.exe -c \
  "from ultralytics.utils.downloads import attempt_download_asset as d; d('yolov8n.pt')" && sha256sum yolov8n.pt && cd ../..
```

## 3. Metrik köprüsü `scripts/rakip_kos.py` (R2: rakibe dokunmaz)
- Resmî API kullanılıyor: `YOLO(w).train(**kw)`, `YOLO(best).val(...)` ve resmî callback'ler (`on_train_epoch_start/end`, `on_fit_epoch_end`, `on_pretrain_routine_start`).
- Argümanlar: `--data --model --epochs --imgsz --batch --seed --fraction --alt-kume-seed --val-liste --run-dir --aug-json --ek-aug --eval-listeler --workers --cihaz --val-batch --preds --plots --test-kilidi-ac --optimizer --lr0 --warmup-bias-lr` (son üçünün varsayılanı MuSGD / 0.01 / 0.0, bkz. §9).
- `deterministic=True`, `seed` her koşumda veriliyor, cihaz `device=0`. CUDA yoksa çıkış 97 veriliyor; CPU'ya sessiz düşüş yok. `YOLO_AUTOINSTALL=False` ile koşum içinde pip kurulumu engelleniyor.
- **Çıktılar:** `metrics.json` düz sözlük. Ana val (best.pt) için `mAP50, mAP50_95, precision, recall` ve deney sözleşmesindeki eşanlamlıları `val_mAP50, val_mAP50_95, val_precision, val_recall` yazılıyor. Her dilim için `<dilim>_mAP50, <dilim>_mAP50_95, <dilim>_precision, <dilim>_recall` ve `alt_grup` ekleniyor. Bunlara ek olarak `egitim_sn`(=`egitim_sure_sn`), `epoch`, `best_epoch`, `n_train`, `train_img_s(_kararli)`, `vram_tepe_mb`, `gpu`, `cihaz`, `val_fp16` ve `fe_mAP50(_95)` (ultralytics final_eval, yalnız bilgi) yazılıyor. **`test` önekli anahtar yazılırsa betik kendini durduruyor.** `progress.json` her epoch'ta güncelleniyor (`adim, loss, val_mAP50_95, val_mAP50, epoch_sn, vram_tepe_mb`). `preds_<dilim>.json.gz` görüntü başına en iyi 5 kutuyu tutuyor (conf ≥ 0.01, 0-tabanlı cls); K3.5 hata analizi bunu kullanacak. `rakip_cfg.json` sürümü, ağırlık sha256'sını, etkin argümanları ve **default.yaml.snapshot'tan farkları** kaydediyor. `data_kos.yaml` mutlak yollu ve `test` anahtarı silinmiş.
- **Test kilidi (§9'da genişletildi):** Şu durumlarda kaynak reddediliyor: dilim adı `test*` ya da `KILITLI*` ise; liste/yaml/dizin yolunun son 4 bileşeninden biri `test` ya da `KILITLI_` ile başlıyorsa veya resmî test adıysa (`test`, `ccpd_blur`…); yolda ya da liste satırlarının **tamamında** `ccpd_<blur|challenge|db|fn|rotate|tilt>__` veya `/ccpd_<alt>/` deseni geçiyorsa. Dilim yaml'larında `val` ve `train` hedefleri de denetleniyor. `--test-kilidi-ac` (yalnız K5) verilirse sonuçlar `test_kilitli.json`'a gidiyor. Eğitim data.yaml'ının kendisi, `val`'i ve `train`'i bayrak verilse bile test olamaz.
- **`--aug-json`** yalnız augmentation anahtarlarını kabul ediyor (`hsv_*, degrees, translate, scale, shear, perspective, flipud, fliplr, bgr, mosaic, mixup, cutmix, copy_paste(_mode), close_mosaic, multi_scale`). `lr0` gibi başka bir anahtar gelirse betik hata veriyor; amaç M2 tek-değişken kuralını korumak.
- **`--ek-aug <modül.py>`** iki kancayla çalışıyor. (1) `albu_listesi()` ile verilen Albumentations dönüşümleri, kurulu sürümün **varsayılan albu listesinin sonuna** ekleniyor ve ultralytics'in resmî `augmentations=` argümanıyla geçiriliyor; varsayılanlar korunuyor. (2) `uygula(trainer)`, `on_pretrain_routine_start` anında çağrılıyor. Bu kanca `ek_aug_yardim.donusum_ekle()` ile Albumentations dışı dönüşümleri (gerçekçi el-titremesi PSF'i, düşük ışık/gama, JPEG vb.) train zincirine ekleyebiliyor. Eklenen dönüşümler close_mosaic yeniden kurulumundan sonra da zincirde kalıyor; val ve dilimler etkilenmiyor. Denetim kaydı `{RUN_DIR}/ek_aug.json`'a yazılıyor. Bir sınırlama var: ultralytics checkpoint'e `augmentations` anahtarını yazmıyor, bu yüzden tek kayıt `ek_aug.json`.
- **`--fraction`**: Ultralytics'in kendi `fraction`'ı **sıralı listenin ilk N** görüntüsünü alıyor. CCPD dosya adı alan-oranıyla başladığı için bu küçük plakalara yanlı bir alt küme verir. `rakip_kos` bunun yerine `--alt-kume-seed` (varsayılan 0, bütün kollarda SABİT) ile seed'li rastgele bir liste yazıyor (`train_alt_kume.txt` ve sha256 içeren `alt_kume.json`).
- **Ana val ve dilim tutarlılığı:** Ana val de dilimlerle aynı yoldan, yani bağımsız `model.val` ile değerlendiriliyor: rect=True, AMP açıkken FP16, batch = 2×train batch (trainer validator'ıyla aynı ayarlar). Duman testinde ultralytics final_eval ile bağımsız val arasında 0.1772 / 0.1754 farkı çıktı; az eğitilmiş modelde FP16 ve batch gruplaması bu kadar fark yaratıyor. Aynı liste için ana val ve dilim değerleri **birebir eşit** çıktı.

## 4. Protokol eşleme ve farklar (R3)

Rakibin protokolü "ultralytics varsayılanı, tek komut eğitim" (`default.yaml.snapshot`). Literatürdeki YOLO–CCPD çalışmalarında epoch 100–300, imgsz 640 ve batch 16–50 kullanılmış (literatur-cipa.md §2.3).

| Ayar | Varsayılan (snapshot) | Bizim | Gerekçe | Baseline'a olası etkisi |
|---|---|---|---|---|
| epochs | 100 | **tam 30, proxy 30** (önerilen, §5) | 80 GPU-sa bütçe. 100k×100 epoch ≈ 24 sa/koşum, 6 tam koşum ≈ 145 sa > 80 | Aşağı sapma olası. **Yakınsama denetimi:** tam koşumda son 5 epoch'ta val mAP50-95 artışı < 0.002 olmalı; değilse rapora "az eğitim" sınırlılığı yazılır. İki kol aynı çizelgeyle koşuyor. lr çizelgesi (lrf) epoch sayısına göre ölçeklendiği için çizelge tamamlanıyor |
| train verisi | tümü | tam: resmî train'in tamamı (~100k); proxy: seed'li rastgele 10k | bütçe | proxy yalnız arama sinyali, makale sayısı değil |
| eğitim-içi val | data.yaml val | resmî val'in sabit, seed'li alt örneği (öneri: tam 5k, proxy 2k; `--val-liste`) | 100k val her epoch ≈ 11 dk sürer | best.pt seçimi alt örnekle yapılıyor; dağılım aynı |
| close_mosaic | 10 | 10 (değişmedi) | E=30 > 10 → 20 epoch mosaic, 10 epoch mosaic kapalı (literatur-cipa §6.7) | yok |
| batch / imgsz / workers | 16 / 640 / 8 | 16 / 640 / 8 (değişmedi) | Batch 32 hız kazandırmadı (137 ve 130 img/s). AutoBatch bu makinede batch=4 seçti (Windows/WDDM profil anomalisi), kullanılmadı | yok |
| seed / deterministic | 0 / True | 1,2,3 (her koşumda farklı) / True | R5 | yok. Determinizmin hız bedeli ölçüldü: **≈0** (8.3 ve 8.2 it/s) |
| fraction | 1.0 (ilk-N) | ultralytics'e 1.0 geçiyor; alt küme rakip_kos'ta seed'li rastgele | ilk-N CCPD'de yanlı | yok |
| plots | True | False | disk ve hız | metriği etkilemez |
| augmentations | albumentations kuruluysa Blur/MedianBlur/ToGray/CLAHE p=0.01 | aynen (albumentations 2.0.8 kurulu) | "varsayılan" bu kurulu durum olarak tanımlanıyor | yok |
| AMP | True | True | | yok |
| YOLO_AUTOINSTALL | True | False | Pinli ortam. faster-coco-eval kurulursa save_json'lu dilim mAP'i COCO-eval'e geçer ve tutarsızlık doğar; kuruluysa rakip_kos `--preds yok`'a düşüyor | metriği etkilemez |
| optimizer / lr0 / warmup_bias_lr | auto / (yok sayılır) / 0.1 → auto bunları **iterasyona göre** belirliyor | **MuSGD / 0.01 / 0.0, bütün rejimlerde sabit** (şef kararı 2026-10-07) | auto, iterasyon > 10000 ise MuSGD(0.01), değilse AdamW(lr_fit=0.002) seçiyor. Bu yüzden proxy (10k×30 ≈ 4 710 it.) AdamW ile, tam rejim (100k×30 ≈ 46 890 it.) MuSGD ile koşardı ve proxy arama sinyali finalle tutarsız olurdu. Sabit değer, auto'nun tam rejimde seçtiği ayarla **bit-bit eşdeğer** (§9) | Tam rejimde fark yok. Proxy ve duman auto'ya göre AdamW yerine MuSGD kullanıyor; bu bir sapma ama rakibin kendi tam-rejim seçimi |
| val conf / iou / max_det | 0.001 / 0.7 / 300 | aynen | | yok |
| model | yolov8n.pt | aynen (sha256 yukarıda) | | yok |
| optimizer | auto | auto (DEĞİŞMEDİ) | rakip varsayılanı. 8.4.174 kuralı: iterasyon=ceil(N/64)·E ≤10000 → AdamW lr 0.002 (warmup_bias_lr=0), >10000 → **MuSGD** lr 0.01. Duman (96) ve proxy (4710) **AdamW**, tam (46890) **MuSGD** | Kollar arası adil (aynı rejimde aynı optimizer). **Proxy→tam aktarımında optimizer değişiyor**; makalede beyan edilir. Literatür çıpaları eski sürümlerde (>10k iterasyonda SGD) üretildi. MuSGD kod yolu YOLOv8n'de doğrulandı (200×2 ep doğrudan API, rc=0) |
| warmup | warmup_epochs 3 | aynen | 8.4.174: min(3, E−1) epoch | duman (E=3) 2 epoch warmup |

Kapalı augmentation veya düşük lr gibi baseline'ı **zayıflatan bir ayar yok.** Yukarıdaki tek gerçek sapma epoch/veri bütçesi. Bu sapma §5'te açıkça tam koşum diye değil, "bütçe-kısıtlı tam rejim" diye adlandırılıyor.

## 5. Hız / VRAM ölçümü ve rejim önerisi

### Ölçümler (RTX 4050 Laptop 6 GB, imgsz 640, YOLOv8n, deterministic=True, AMP)
Sentetik CCPD-benzeri veri kullanıldı: 720×1160 JPEG (~300 KB, CCPD çözünürlüğü), 1024 train / 256 val (`scripts/testler/sentetik_ccpd_uret.py`).

| Ayar | kararlı train hızı | VRAM tepe (torch reserved) | not |
|---|---|---|---|
| batch 16, mosaic açık | **8.1 it/s ≈ 130 img/s** | **2.15 GB** (nvidia-smi toplam ≈ 2.9 GB, masaüstü dahil) | önerilen (varsayılan) |
| batch 16, mosaic kapalı | 8.2 it/s ≈ 131 img/s | 2.15 GB | close_mosaic fazı aynı hızda |
| batch 32, mosaic açık | 4.3 it/s ≈ 137 img/s | 3.9 GB (nvidia-smi 4.6 GB) | kazanç %5, VRAM 1.8 kat |
| batch 16, workers 14 | 8.2 it/s | — | darboğaz worker sayısı değil |
| batch 16, deterministic=False | 8.3 it/s | — | determinizmin bedeli ≈ 0 |
| AutoBatch (batch=-1) | batch 4 seçti | 1.25 GB | güvenilmez, kullanılmıyor |
| val (batch 32, rect, conf 0.001) | ≈ 170 img/s | — | |
| Sabit ek yük / koşum | ≈ 35–90 s | — | İlk epoch'ta Windows spawn işçileri ve AMP denetimi ≈ 20 s, ilk val ≈ 13 s, etiket önbelleği (100k'da ≈ 1–2 dk, tek sefer) |

Planlamada gerçek CCPD için temkinli değerler kullanıldı: **train 120 img/s, val 150 img/s.** Gerçek JPEG boyutu ve NMS yükü farklı olabileceği için ölçülen 130 / 170 değerleri ≈ %8–12 iskontoyla alındı.

### Rejimler
| Rejim | N (train) | E | eğitim-içi val | süre/koşum |
|---|---|---|---|---|
| Duman (K3 aşama 1) | 2 000 (seed'li) | 3 | 1k–2k | ≈ 3–5 dk |
| **Proxy** (K3 aşama 2 + K4 arama) | **10 000** (seed'li rastgele, `--alt-kume-seed 0`, tüm kollarda aynı) | **30** (> close_mosaic 10) | val 2k | train 300k/120 = 2500 s, val 30×13 s = 400 s, dilimler ≈ 20k/150 = 135 s, ek yük ≈ 90 s → **≈ 0.87 sa** |
| **Tam (bütçe-kısıtlı)** (K3 aşama 3 + K5 finalist) | **resmî train tamamı (~100k)** | **30** | val 5k | train 3.0M/120 = 25 000 s, val 30×33 s = 1000 s, dilimler + ek yük ≈ 350 s → **≈ 7.3 sa** |
| (Bilgi) Gerçek varsayılan | ~100k | 100 | 5k | ≈ 24 sa, 6 koşum ≈ 145 sa → **bütçeye sığmıyor** |

Alternatif tam rejim olarak (B) N=30k ve **E=100** (varsayılan epoch korunur) aynı maliyete (≈ 7 sa) geliyor. Yine de (A) 100k×30 önerildi, çünkü: (i) rakibe daha çok tekil veri veriyor, bu da daha güçlü bir baseline demek (saman adam riskini azaltır); (ii) proxy ile aynı epoch çizelgesini kullanıyor (20 mosaic + 10 temiz), yani proxy'den finale aktarım daha temiz. Seçim şefin. Hangisi seçilirse makalede "varsayılan 100 epoch değil, bütçe-kısıtlı" diye beyan edilecek.

### 80 GPU-saat bütçe hesabı
| Kalem | koşum | saat |
|---|---|---|
| Duman/ölçüm (coco8 + sentetik, **yapıldı**) | 13 + 4 doğrudan API | 0.25 |
| K3 aşama 1 duman (gerçek CCPD) | 1 | 0.1 |
| K3 aşama 2 ön-uçuş = proxy baseline (K4 referansı ve seed gürültüsü kestirimi olarak da kullanılır) | 3 seed | 2.6 |
| K3 aşama 3 tam baseline (K5 final baseline olarak da kullanılır, aynı seed'ler 1,2,3) | 3 | 21.9 |
| K4 arama: 8 tur × ≈3 varyant (proxy, 1 seed) | 24 | 20.9 |
| K5 finalist tam (seed 1,2,3) | 3 | 21.9 |
| K5 test değerlendirmesi (141 982 görüntü × 6 model / 150 img/s) | 6 | 1.6 |
| **Toplam planlı** | | **69.3** |
| Rezerv (yeniden koşum, ikinci finalist proxy doğrulaması 3×0.87 vb.) | | 10.7 |

Uyarılar: Bu tablo yalnız **bir** finalisti tam rejimde kaldırabiliyor. İkinci finalist ya da `model.tune()` GA kolu (M3) tam rejimde ≈ 22 sa daha ister ve bütçeye sığmaz. Bu durumda karşılaştırma "varsayılana karşı" diye çerçevelenmeli. Tam koşumlar arka arkaya ≈ 22 sa sürüyor; laptop **prize takılı** ve performans güç modunda olmalı. Duvar saatiyle bütçe ≈ 3 gün kesintisiz GPU eder.

## 6. Duman sonuçları (foreground, `kosum.py` damgalı; `runs/_smoke/`, leaderboard dışı)
| Koşum | veri | ayar | sonuç |
|---|---|---|---|
| smoke-coco8 s0, s1, s0(tekrar) | coco8 (4 train) | 1 ep, imgsz 320, b8 | rc=0, metrics.json + progress.json + preds yazıldı. mAP50-95 üçünde de 0.4466: tek iterasyonda accumulate=8 olduğu için **optimizer adımı yok**, coco8 seed testine uygun değil, sentetik veriye geçildi |
| smoke-synth s1 / s2 | sentetik 512 (fraction 0.5) | 3 ep, 640, b16 | val mAP50-95 **0.9236 / 0.9381** → seed'ler farklı (R5 ✓); mAP50 ikisinde de 0.995 (doygun) |
| smoke-synth s1 tekrar | aynı | aynı | **0.9235539822852086**, ilk s1 ile bit-bit aynı (determinizm ✓) |
| olcum-synth-b16 / b32 | sentetik 1024, close_mosaic=0 | 2–3 ep | §5 tablosu |
| smoke-ekaug s1 | sentetik 256 | 2 ep, `--ek-aug scripts/testler/sahte_ek_aug.py`, `--aug-json {"degrees":3}` | albumentations satırı varsayılan 4 dönüşüm + **MotionBlur(p=1)** (close_mosaic sonrası da). Sahte özel dönüşüm 8 **işçi** sürecinde ≈1000 kez çağrıldı. `ek_aug.json` yazıldı, `default.yaml` farkı `degrees 0→3` kaydedildi, best.pt temiz süreçte yükleniyor ✓ |
| smoke-valliste s3 | sentetik 256 | 3 ep, `--val-liste`, dilim = aynı liste | ana val = dilim = **0.17538** (birebir) ✓; fe (final_eval) 0.17717 (bilgi) |
| Koruma testleri | — | `test_a=…`, `ccpd_blur/` içeren liste, `--aug-json {"lr0":…}` | üçü de koşum başlamadan reddedildi ✓ |
| Beklenti kapısı kuru-çalıştırma | smoke-synth s1/s2 kopyası (geçici kök) | `kuyruk/k3-baseline.beklenti.json` aşama 2 | kurallar ayrıştı. Sentetik koşum kısa olduğu için `egitim_sure_sn` İHLAL verdi, bu beklenen davranış. **Bulgu:** kapı metriği `val_mAP50` seçilseydi CCPD'de doygunluk (0.995) yüzünden seed'ler bit-bit aynı çıkar ve kapı yanlış İHLAL verirdi. Bu yüzden kapı metriği **`val_mAP50_95`**, mAP50 çıpası `ikincil_aralik` olarak tanımlandı |
| **smoke-ccpd s1 (GERÇEK CCPD)** | proxy_s0.yaml, `--fraction 200 --alt-kume-seed 0` | 1 ep, 640, b16, 4 dev yaml dilimi (`--eval-listeler ad=dev_*.yaml`) | rc=0, 316 s (eğitim 126.8 s, dilim eval 184.1 s). metrics.json: val_mAP50_95 0.0034 (≈3 opt. adımı, beklenen), `val_blur/val_tilt/val_db/weather_dev_mAP50(_95)` + `alt_grup`, preds_*.json.gz ×4, progress.json, alt_kume.json (kaynak 10000→200) ✓. Gözlem: eğitilmemiş modelde 2k val ≈45–60 s (≈40 img/s; NMS + soğuk disk + Windows spawn), sentetik 170 img/s'den yavaş. `runs/_smoke/20261007-151648_smoke-ccpd_s1` |

## 7. Kuyruk `k3-baseline` (EKLENDİ 2026-10-07 15:40; 7 satır, `kuyruk/k3-baseline.jsonl`)
Ortak: `env/.venv/Scripts/python.exe scripts/rakip_kos.py --imgsz 640 --batch 16 --preds hepsi --run-dir {RUN_DIR} --eval-listeler "val_blur=data/yolo/yaml/dev_val_blur_s0.yaml,val_tilt=…dev_val_tilt_s0.yaml,val_db=…dev_val_db_s0.yaml,weather_dev=…dev_weather_dev_s0.yaml"` (dilim yaml'ının `val` listesi kullanılır; test kilidi denetiminden geçer).

| aşama | varyant | seed | veri | ek argüman | zaman sınırı | --kural |
|---|---|---|---|---|---|---|
| 1 | baseline_duman | 1 | proxy_s0.yaml | `--epochs 3 --fraction 2000 --alt-kume-seed 0` | 25 dk | nan_kes, sabit_sn 600, ilerleme_zorunlu_sn 900 |
| 2 | baseline_proxy | 1,2,3 | proxy_s0.yaml (train 10k, val 2k) | `--epochs 30` | 180 dk | nan_kes, min_adim 5, alt_sinir val_mAP50 0.5, sabit_sn 1200, ilerleme_zorunlu_sn 1800 |
| 3 | baseline | 1,2,3 | full_s0.yaml (train 100k, val5k) | `--epochs 30` | 900 dk | nan_kes, min_adim 3, alt_sinir val_mAP50 0.5, sabit_sn 3600, ilerleme_zorunlu_sn 4800 |

Toplam ≈ 0.1 + 3×(0.9–1.1) + 3×(7.3–8) ≈ **25–28 GPU-saat**, GPU sınıfı, `--paralel 1`. Zaman sınırları ölçülen hızın ≈1.5–2 katı (CPU yükü altında veri yükleme yavaşlarsa yanlış öldürme olmasın); takılma `sabit_sn` ile yakalanır.

## 8. Süre kaydı (R6)
Bu aşamada harcanan GPU süresi ≈ 0.25 sa (13 damgalı duman/ölçüm koşumu, toplam 660 s, ve ≈ 4 dk doğrudan API tanı koşumu). Koşum başına süre ve donanım `runs/_smoke/*/.done` ve `metrics.json` (`egitim_sn`, `gpu`) dosyalarında. K3 tam koşumları bitince toplam süre buraya eklenecek.

## 9. K3 öncesi düzeltmeler (şef talimatı, 2026-10-07)

### 9.1 Optimizer sabitleme
- **Kod (ultralytics 8.4.174 `engine/trainer.py`):**
  - Satır 1180: `optimizer=auto` için `("MuSGD", 0.01, 0.9) if iterations > 10000 else ("AdamW", lr_fit, 0.9)` dönüyor. lr_fit = 0.002·5/(4+nc) = 0.002 (nc=1). Burada `iterations = ceil(N / max(batch, 64)) · epochs` (satır 322).
  - auto ayrıca `args.lr0` ve `args.warmup_bias_lr=0.0` değerlerini yazıyor (satır 1181–1182).
- **Momentum eşdeğerliği:**
  - auto, `build_optimizer`'a momentum=0.9 veriyor; açık MuSGD ise `args.momentum=0.937` alıyor (satır 329).
  - Ancak warmup döngüsü (satır 519–535, `if ni < nw`) **her** iterasyonda param_group momentum'unu `np.interp(ni, [0, nw], [warmup_momentum=0.8, args.momentum=0.937])` ile üzerine yazıyor. Bu ilk iterasyonda, ilk `optimizer.step`'ten önce oluyor.
  - Warmup bittikten sonra momentum son warmup değerinde kalıyor: `0.937 − 0.137/nw`. Tam rejimde nw = 3·6 250 = 18 750 olduğundan bu ≈ 0.93699.
  - İki kolda da aynı değer oluşuyor. Başlangıçtaki 0.9 / 0.937 farkı hiçbir adımda kullanılmıyor (nw > 0 olduğu sürece, yani epochs ≥ 2; bütün rejimlerimiz ≥ 3 epoch).
- **Eşdeğerlik testi:** `scripts/testler/optimizer_esdegerlik.py`, çıktılar `runs/_smoke/optimizer_esdegerlik/`.
  - Kurulum: gerçek eğitim kod yolu, sentetik 64 görüntü, batch 16, epochs = 10001 → iterations = 10001 > 10000.
  - Karşılaştırma: auto ile `MuSGD, lr0=0.01, warmup_bias_lr=0.0` iki ayrı süreçte koştu.
  - Sonuç: aşağıdaki **8/8 kontrol GEÇTİ.**
    - optimizer sınıfı MuSGD = MuSGD.
    - args lr0 = 0.01 ve warmup_bias_lr = 0.0, iki kolda eşit.
    - `optimizer.defaults` (muon = 0.2, sgd = 1.0) eşit.
    - param_groups (sayı, parametre üyeliği, lr ve 3× başlık lr'si, weight_decay, nesterov, use_muon) eşit.
    - 12 warmup iterasyonu ve sonrasında, her batch'teki lr/momentum izi eşit.
    - Warmup sonrası momentum ikisinde de 0.925583 (= 0.8 + 0.137·11/12).
    - **3 epoch sonrası model ağırlıklarının sha256'sı bit-bit aynı** (`fba102c834e79aeb…`).
    - Kontrol: auto, kısa rejimde (30 epoch) **AdamW, lr0 = 0.002** seçiyor. Tutarsızlık böylece kanıtlandı.
- **rakip_kos.py:**
  - Eklenen argümanlar ve varsayılanları: `--optimizer MuSGD --lr0 0.01 --warmup-bias-lr 0.0`.
  - Bu değerler `rakip_cfg.json`'daki `train_kw` ve `default_snapshot_farki` alanlarına yazılıyor.
  - `metrics.json`'a `optimizer` (fiilî sınıf), `optimizer_arg`, `lr0`, `warmup_bias_lr` ve `momentum` yazılıyor.
- **Hız etkisi (ölçüldü):**
  - MuSGD (Newton–Schulz ortogonalleştirme) 7.4 it/s ≈ **118 img/s**; AdamW 8.1–8.2 it/s ≈ 130 img/s (≈ %9 yavaş). Ölçüm: sentetik veri, 640, b16, `runs/_smoke/*olcum-musgd-b16_s1`.
  - §5 planlamasında zaten 120 img/s kullanılmıştı. Yeni tahmin: proxy ≈ 0.9 sa, tam ≈ 7.6 sa, planlı toplam ≈ 71.9 sa (rezerv ≈ 8 sa).
  - `k3-baseline.beklenti.json` süre aralıkları (aşama 2 [900, 9500] s, aşama 3 [7200, 80000] s) bu değerleri kapsıyor. **Beklenti dosyası değiştirilmedi.**

### 9.2 Test kilidi genişletme + yaml dilim desteği
- Kilit kuralları §3'te. Birim test `scripts/testler/test_kilit.py` → **27/27 GEÇTİ.** Vakalar:
  - 14 red vakası: `test_blur/images/ccpd_blur__…` satırı, test klasörü olmadan yalnız `ccpd_tilt__` deseni, `./test_fn/` göreli satır, eski `/ccpd_blur/` biçimi, `KILITLI_*.yaml` ve `kilitli_*.yml`, masum adlı ama `val`'i `test_db/images`'a giden yaml, içeriği test olan liste, test dizini.
  - 6 001 satırlık listenin ortasındaki tek `ccpd_challenge__` satırı da yakalanıyor.
  - Veri ajanının 6 gerçek yaml'ı ile temiz liste ve dizinler **yanlış alarm vermiyor.**
  - `dilimleri_coz` bayraksız reddediyor; `--test-kilidi-ac` ile kabul edip test=True işaretliyor.
- **Bulunan hata (düzeltildi):** Kuyruktaki `--eval-listeler` değerleri **yaml** (ör. `data/yolo/yaml/dev_val_blur_s0.yaml`). Eski rakip_kos bunları doğrudan `val:` hedefi yapıyordu; ultralytics dilim aşamasında "görüntü yok" diye çökerdi. Artık dilim yaml'ının `val` hedefi mutlak yola çözülüyor. Kuyruktaki 7 satırın argümanları yeni kod üzerinde kuru doğrulandı (veri hazırlığı + dilim çözümü; eğitimsiz): train/val/dilimler doğru, hiçbiri test sayılmadı.

### 9.3 Kuyruk
`kuyruk/k3-baseline.jsonl`'ün 7 satırına da `--optimizer MuSGD --lr0 0.01 --warmup-bias-lr 0.0` eklendi (`--run-dir`'den önce). Eski dosya `data/_smoke/k3-baseline.jsonl.onceki` olarak saklandı. Kuyruk **BAŞLATILMADI** (`kuyruk.py liste` → BAŞLATILMAMIŞ).
