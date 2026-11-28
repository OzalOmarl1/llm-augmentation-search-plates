# -*- coding: utf-8 -*-
"""
ek_aug_yardim.py — `rakip_kos.py --ek-aug <modül>` eklenti noktasının yardımcıları.

Rakip kaynak dosyalarına (ultralytics 8.4.174, pip paketi ve WS/rakip/ultralytics klonu) DOKUNMADAN
train dataset'ine ek bozulum (augmentation) eklemenin iki yolu:

1) YERLEŞİK YOL (tercih edilen) — Albumentations dönüşümleri:
   Eklenti modülü `albu_listesi() -> list[A.BasicTransform]` tanımlar. rakip_kos.py bu listeyi,
   ultralytics'in KURULU sürümdeki varsayılan Albumentations listesinin (Blur/MedianBlur/ToGray/CLAHE
   p=0.01 ...) SONUNA ekler ve ultralytics'in resmî `augmentations=` train argümanıyla geçirir.
   Varsayılanlar korunur → varyant ile baseline arasında tek değişken (M2) yalnız eklenen dönüşümdür.
   Albumentations adımı pipeline'da Mosaic → RandomPerspective → MixUp → CutMix → **Albumentations**
   → RandomHSV → flip sırasındadır (görüntü bu noktada imgsz boyutunda, ör. 640).

2) SERBEST KANCA — `uygula(trainer)`:
   rakip_kos.py bunu ultralytics `on_pretrain_routine_start` callback'inde (dataloader'lar kurulmadan
   önce) çağırır. Albumentations dışı dönüşüm (ör. gerçekçi el-titremesi PSF'i, düşük ışık gama+gürültü)
   eklemek için `donusum_ekle(...)` kullanılır: `YOLODataset.build_transforms` SINIF düzeyinde sarılır
   (örnek düzeyinde değil → Windows spawn ile işçilere pickle edilebilir) ve close_mosaic yeniden
   kurulumundan sonra da dönüşüm yerinde kalır. Yalnız augment=True (train) dataset'i etkilenir;
   val/dilim değerlendirmesi ETKİLENMEZ.

Dönüşüm sınıfları eklenti modülünün ÜST düzeyinde tanımlanmalıdır (işçi süreçleri sınıfı modül adıyla
import eder; rakip_kos.py eklenti klasörünü sys.path'e ekler ve spawn bunu işçilere taşır).
Dönüşüm imzası: `__call__(self, labels: dict) -> dict`; labels["img"] uint8 BGR HxWx3 (imgsz boyutunda),
labels["instances"] bbox'ları taşır. Geometri değiştiren dönüşüm bbox'u da güncellemek ZORUNDADIR.
"""
from __future__ import annotations

import json
from pathlib import Path

# (dönüşüm nesnesi, konum) — konum: "albumentations_sonrasi" | "albumentations_oncesi" | "format_oncesi"
_KAYIT: list[tuple[object, str]] = []
_YAMALANDI = False


def varsayilan_albu_listesi():
    """Kurulu ultralytics sürümünün varsayılan Albumentations listesini (yeni nesneler) döndürür."""
    from ultralytics.data.augment import Albumentations

    a = Albumentations(p=1.0)
    if a.transform is None:
        raise RuntimeError("albumentations kurulu değil ya da başlatılamadı — ek_aug yolu 1 kullanılamaz")
    return list(a.transform.transforms)


def _yamala():
    global _YAMALANDI
    if _YAMALANDI:
        return
    from ultralytics.data.augment import Albumentations
    from ultralytics.data.dataset import YOLODataset

    orijinal = YOLODataset.build_transforms

    def build_transforms_ek(self, hyp=None):
        T = orijinal(self, hyp)
        if not getattr(self, "augment", False) or not _KAYIT:
            return T
        liste = T.transforms
        albu_i = next((i for i, t in enumerate(liste) if isinstance(t, Albumentations)), None)
        for d, konum in _KAYIT:
            if konum == "format_oncesi" or albu_i is None:
                liste.insert(len(liste) - 1, d)  # son eleman Format (etiket biçimleyici)
            elif konum == "albumentations_oncesi":
                liste.insert(albu_i, d)
                albu_i += 1
            else:  # albumentations_sonrasi
                liste.insert(albu_i + 1, d)
                albu_i += 1
        return T

    build_transforms_ek.__wrapped__ = orijinal
    YOLODataset.build_transforms = build_transforms_ek
    _YAMALANDI = True


def donusum_ekle(trainer, donusum, konum: str = "albumentations_sonrasi"):
    """Train Compose zincirine özel dönüşüm ekler (rakip kaynağına dokunmadan, sınıf düzeyi sarma)."""
    if konum not in {"albumentations_sonrasi", "albumentations_oncesi", "format_oncesi"}:
        raise ValueError(f"bilinmeyen konum: {konum}")
    _yamala()
    _KAYIT.append((donusum, konum))
    kayit_yaz(trainer, {"tur": "donusum", "sinif": f"{type(donusum).__module__}.{type(donusum).__qualname__}",
                        "konum": konum, "repr": repr(donusum)})


def kayit_yaz(trainer, satir: dict):
    """{RUN_DIR}/ek_aug.json — hangi ek dönüşümlerin eklendiğinin denetim kaydı."""
    import os

    rd = os.environ.get("RUN_DIR")
    if not rd:
        return
    p = Path(rd) / "ek_aug.json"
    eski = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
    eski.append(satir)
    p.write_text(json.dumps(eski, ensure_ascii=False, indent=2), encoding="utf-8")
