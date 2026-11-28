```json
{
  "hsv_h": 0.015,
  "hsv_s": 0.7,
  "hsv_v": 0.4,
  "degrees": 0,
  "translate": 0.1,
  "scale": 0.5,
  "shear": 0,
  "perspective": 0,
  "fliplr": 0.5,
  "mosaic": 1,
  "mixup": 0,
  "motion_blur_p": 0.2,
  "motion_blur_k_max": 11,
  "gauss_blur_p": 0.15,
  "gauss_blur_sigma_max": 1.5,
  "jpeg_p": 0.1,
  "jpeg_kalite_alt": 40,
  "dusuk_isik_gama_p": 0.05,
  "dusuk_isik_gama_max": 1.8,
  "gurultu_p": 0.05,
  "gurultu_std_max": 0.06,
  "alt_ornek_buyut_p": 0.15,
  "alt_ornek_oran": 0.5,
  "sis_p": 0.15,
  "sis_yogunluk_max": 0.5,
  "dikey_olcek_p": 0.1,
  "dikey_olcek_oran_max": 1.15
}
```

Gerekçe:
Hata analizi, kaybın büyük kısmının bulanıklıkta (F1, val_blur'da yaklaşık +0.014 tavan payı) ve weather alan kaymasında (F2, yaklaşık +0.007) toplandığını gösteriyor. Eğim ve dönmede tavan payı yok. Bu yüzden ultralytics geometrisini ve renk ayarlarını B0'da bıraktım; böylece değişen tek şey hedeflediğim bozulumlar oluyor. F1 için orta şiddette ve orta olasılıkla hareket bulanıklığı, Gauss bulanıklığı, alt-örnekle-büyüt ve JPEG açtım. Bunların ikisi aynı zamanda küçük plaka hatasını (F4) da ele alıyor. F2 için orta yoğunlukta sis, biraz da gama ve gürültü koydum. Hafif dikey ölçek, F3'teki fazla uzun ve kısa kutu hatasına karşı. Şiddetleri bilerek ılımlı tuttum: aşırı bulanıklık keskin val görüntülerinde AP@0.95'i düşürebilir ve korumaları bozabilir. Bu ilk tur bir referans noktası. Hangi bileşenin etkili olduğunu sonraki turlarda tek tek ayırmayı planlıyorum.
