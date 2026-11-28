# K4 Ç4 tarama kararları (Ek F §6.2) · rol sef · 2026-10-14T00:09:59

## A3'
| politika | Δ̄_T | W ort | sonuç | neden |
|---|---|---|---|---|
| B2_tune_m04_c4 (ortak) | +0.00178 | +0.00076 | ELENDİ (sıra 3) | ok |
| A3_llm_c4_j01 | +0.00032 | -0.00085 | ÖLDÜR | (b) koruma ihlali: val_blur_mAP50_95 ort 0.96014 < 0.96054 (dilim alt sınırı); val_tilt_mAP50_95 ort 0.98132 < 0.98189 (dilim alt sınırı) |
| A3_llm_c4_j02 | +0.00151 | +0.00012 | ELENDİ (sıra 4) | ok |
| A3_llm_c4_j03 | +0.00246 | +0.00099 | DOĞRULAMAYA | ok |
| A3_llm_c4_j04 | +0.00130 | -0.00013 | ELENDİ (sıra 5) | ok |
| A3_llm_c4_j05 | +0.00113 | +0.00031 | ELENDİ (sıra 6) | ok |
| A3_llm_c4_j06 | +0.00256 | +0.00090 | DOĞRULAMAYA | ok |

## B2'
| politika | Δ̄_T | W ort | sonuç | neden |
|---|---|---|---|---|
| B2_tune_m04_c4 (ortak) | +0.00178 | +0.00076 | DOĞRULAMAYA | ok |
| B2_tune_c4_m01 | +0.00097 | -0.00236 | ÖLDÜR | (b) koruma ihlali: val_olcek_mAP50_95 ort 0.97244 < 0.97436 (dilim alt sınırı) |
| B2_tune_c4_m02 | +0.00159 | -0.00024 | DOĞRULAMAYA | ok |
| B2_tune_c4_m03 | -0.00325 | -0.00664 | ÖLDÜR | (b) koruma ihlali: val_blur_mAP50_95 ort 0.95764 < 0.96054 (dilim alt sınırı); val_tilt_mAP50_95 ort 0.97770 < 0.98189 (dilim alt sınırı); val_db_mAP50_95 ort 0.97057 < 0.97479 (dilim alt sınırı); val_olcek_mAP50_95 ort 0.96816 < 0.97436 (dilim alt sınırı); val_mAP50_95 ort 0.97752 < 0.97967 (genel val alt sınırı) |
| B2_tune_c4_m04 | -0.02350 | -0.02956 | ÖLDÜR | (b) koruma ihlali: val_blur_mAP50_95 ort 0.93470 < 0.96054 (dilim alt sınırı); weather_dev_mAP50_95 ort 0.94697 < 0.96895 (dilim alt sınırı); val_tilt_mAP50_95 ort 0.96503 < 0.98189 (dilim alt sınırı); val_db_mAP50_95 ort 0.95194 < 0.97479 (dilim alt sınırı); val_olcek_mAP50_95 ort 0.94524 < 0.97436 (dilim alt sınırı); val_mAP50_95 ort 0.95970 < 0.97967 (genel val alt sınırı) |
| B2_tune_c4_m05 | -0.01414 | -0.01975 | ÖLDÜR | (b) koruma ihlali: val_blur_mAP50_95 ort 0.94202 < 0.96054 (dilim alt sınırı); weather_dev_mAP50_95 ort 0.95970 < 0.96895 (dilim alt sınırı); val_tilt_mAP50_95 ort 0.97330 < 0.98189 (dilim alt sınırı); val_db_mAP50_95 ort 0.96064 < 0.97479 (dilim alt sınırı); val_olcek_mAP50_95 ort 0.95505 < 0.97436 (dilim alt sınırı); val_mAP50_95 ort 0.96791 < 0.97967 (genel val alt sınırı) |
| B2_tune_c4_m06 | +0.00125 | +0.00006 | ELENDİ (sıra 3) | ok |
