```json
{"hsv_h": 0.015, "hsv_s": 0.7, "hsv_v": 0.4, "degrees": 0.0, "translate": 0.1, "scale": 0.25, "shear": 0.0, "perspective": 0.0, "fliplr": 0.5, "mosaic": 0.1, "mixup": 0.0, "motion_blur_p": 0.0, "motion_blur_k_max": 9, "gauss_blur_p": 0.0, "gauss_blur_sigma_max": 1.2, "jpeg_p": 0.0, "jpeg_kalite_alt": 40, "dusuk_isik_gama_p": 0.0, "dusuk_isik_gama_max": 1.8, "gurultu_p": 0.0, "gurultu_std_max": 0.06, "alt_ornek_buyut_p": 0.0, "alt_ornek_oran": 0.5, "sis_p": 0.0, "sis_yogunluk_max": 0.45, "dikey_olcek_p": 0.0, "dikey_olcek_oran_max": 1.15}
```

Gerekçe:
Turlar 3, 4 ve 5'te mosaic ile scale birlikte düşürüldü (0.6/0.4, sonra 0.35/0.35, sonra 0.2/0.3). Δ̄_T her adımda arttı: +0.00134, +0.00154, +0.00273. Her iki tohumda da sonuç pozitifti ve korumaların hepsi geçti. Kazanç yalnız S_bh'de kalmadı; val, val_tilt ve val_db de arttı. Fotometrik bozulumlar (tur 1–2) ise iki tohumda da zarar verdi. Bu yüzden onları kapalı tutuyorum.

Bunun mekanizması şu olabilir: hata, yüksek IoU eşiklerindeki birkaç piksellik lokalizasyondan geliyor. Mosaic ve geniş ölçek oynatması ise plaka ölçeğini ve bağlamını değerlendirme dağılımından uzaklaştırıyor. Bu da AP@0.95'i aşındırıyor. Son turda aynı eğilimi bir adım daha sürdürüyorum: mosaic 0.1, scale 0.25. Bu adım ılımlı; mosaic'i tamamen kapatmıyorum, çünkü 2 000 görüntülük az veri rejiminde biraz çeşitlilik kalsın istiyorum. Diğer bütün boyutlar tur 5 ile aynı. Böylece tek değişkenin etkisi temiz biçimde okunabilir.
