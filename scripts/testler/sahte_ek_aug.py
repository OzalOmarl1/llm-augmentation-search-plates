# -*- coding: utf-8 -*-
"""SAHTE eklenti — yalnız rakip_kos.py --ek-aug birim/duman testi için (varyant DEĞİL).
Yol 1: albu_listesi() → MotionBlur(p=1) varsayılan Albumentations listesinin sonuna eklenir.
Yol 2: uygula(trainer) → İşaretDonusum train zincirine (Albumentations sonrası) eklenir; her çağrıda
{RUN_DIR}/ek_aug_isaret.txt'ye "pid görüntü-şekli" satırı yazar (işçi süreçlerinde çalıştığının kanıtı)."""
import os

import albumentations as A

from ek_aug_yardim import donusum_ekle


class IsaretDonusum:
    def __init__(self, hedef: str):
        self.hedef = hedef

    def __call__(self, labels):
        with open(self.hedef, "a", encoding="utf-8") as f:
            f.write(f"{os.getpid()} {tuple(labels['img'].shape)}\n")
        return labels

    def __repr__(self):
        return f"IsaretDonusum(hedef={self.hedef!r})"


def albu_listesi():
    return [A.MotionBlur(blur_limit=(7, 15), p=1.0)]


def uygula(trainer):
    donusum_ekle(trainer, IsaretDonusum(os.path.join(os.environ["RUN_DIR"], "ek_aug_isaret.txt")),
                 konum="albumentations_sonrasi")
