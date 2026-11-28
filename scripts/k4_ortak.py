# -*- coding: utf-8 -*-
"""
k4_ortak.py — K4 (manipülasyon döngüsü) betiklerinin ORTAK sabitleri ve yardımcıları.
(makale için sonradan eklendi — deney-gelistirici, K4b)

Tek kaynak: hipotezler/K4-protokol.md (v2) + hipotezler/K4-protokol-ek-A.md (çelişkide Ek A geçerli).
Bu dosyadaki sayılar protokolden KOPYALANMIŞTIR ve değiştirilmez (M1). k4_karar.py `b0-dogrula` alt komutu,
B0 değerlerini run id'lerden yeniden okuyup buradaki §1/§3 tablolarıyla eşitliğini sınar.

Kullananlar: scripts/k4_karar.py, scripts/k4_kartlar.py, scripts/k4_mekanik_kapi.py, scripts/k4_kuyruk_uret.py,
scripts/onay_degerlendir.py, varyantlar/B2_tune/surucu.py.

BİLGİ AKIŞI (§10): `okuma_izni(yol, rol)` ajan/B1/B2 rolleri için onay ve test sonuçlarına giden her yolu
REDDEDER. B2 sürücüsü ve k4_karar'ın şef-dışı alt komutları dosya okumayı `guvenli_oku_*` üzerinden yapar.
Bu kod düzeyinde bir denetimdir; aynı Windows kullanıcısı altında işletim sistemi düzeyinde yalıtım yoktur
(beyan: notlar/eksik-kod-teklifi-k4b.md).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
from datetime import datetime
from pathlib import Path

WS = Path(__file__).resolve().parents[1]
RUNS = WS / "runs"
KUYRUK_DIZINI = WS / "kuyruk"
SONUCLAR = WS / "sonuclar"
ONAY_DIZINI = SONUCLAR / "onay"
PY = WS / "env" / ".venv" / "Scripts" / "python.exe"
RAKIP_KOS = WS / "scripts" / "rakip_kos.py"
EK_AUG_MODUL = WS / "varyantlar" / "_ortak" / "ek_aug_bozulum.py"
PROXY_YAML = WS / "data" / "yolo" / "yaml" / "proxy_s0.yaml"
FULL_YAML = WS / "data" / "yolo" / "yaml" / "full_s0.yaml"
SKILL_SCRIPTS = WS.parents[1] / ".claude" / "skills" / "konudan-makale" / "scripts"
KUYRUK_PY = SKILL_SCRIPTS / "kuyruk.py"
POLITIKA_KAYDI = WS / "varyantlar" / "k4_politikalar.json"

V2 = "arama_uzayi/2"

# §6.1 ortak komut — kuyruk/k3-baseline-v3.jsonl satır 1–3 ile AYNI (yalnız --aug-json/--ek-aug eklenir)
EVAL_LISTELER = ("val_blur=data/yolo/yaml/dev_val_blur_s0.yaml,val_tilt=data/yolo/yaml/dev_val_tilt_s0.yaml,"
                 "val_db=data/yolo/yaml/dev_val_db_s0.yaml,weather_dev=data/yolo/yaml/dev_weather_dev_s0.yaml")
PROXY_KURAL = '{"nan_kes":true,"min_adim":5,"alt_sinir":{"val_mAP50":0.5},"sabit_sn":1200,"ilerleme_zorunlu_sn":1800}'
PROXY_ZAMAN_DK = 180.0
TAM_KURAL = '{"nan_kes":true,"min_adim":3,"alt_sinir":{"val_mAP50":0.5},"sabit_sn":3600,"ilerleme_zorunlu_sn":4800}'
TAM_ZAMAN_DK = 900.0
DUMAN_KURAL = '{"nan_kes":true,"sabit_sn":600,"ilerleme_zorunlu_sn":900}'
DUMAN_ZAMAN_DK = 25.0
# (Ç2, Ek C — deney-gelistirici, 2026-10-10) D2k = proxy komutu + --fraction 2000 --alt-kume-seed 0 (30 epoch).
# Süre çıpası: k4_duman_B0 (2k×3) epoch_sn 14.4 s, egitim 114.8 s, toplam 190 s → 30 epoch ≈ 450–700 s.
# min_adim 10: düşük veride yavaş öğrenen saldırgan politikalar erken (5. epoch) öldürülmesin (öldürme = teknik
# arıza → ÖLDÜR olurdu, rakibe karşı yanlılık); val_mAP50 ≥ 0.5 alt sınırı M3 ile aynı. sabit_sn 600 son dilim
# değerlendirmesini (proxy/duman ölçümü 75–88 s) rahat kapsar.
D2K_KURAL = '{"nan_kes":true,"min_adim":10,"alt_sinir":{"val_mAP50":0.5},"sabit_sn":600,"ilerleme_zorunlu_sn":900}'
D2K_ZAMAN_DK = 60.0

# ───────────── §1 sabit referans değerleri (B0 = ultralytics 8.4.174 varsayılanı, proxy 10k×30) ─────────────
B0_PROXY_RUNLAR = {1: "20261007-170711_baseline_proxy_s1", 2: "20261007-175049_baseline_proxy_s2",
                   3: "20261007-183444_baseline_proxy_s3"}
B0_TAM_RUNLAR = {1: "20261007-191756_baseline_s1", 2: "20261008-012926_baseline_s2"}  # s3 koşuyor (k3-baseline-v4)
B0_PROXY_VARYANT = "baseline_proxy"
B0_TAM_VARYANT = "baseline"
B0_TABLO = {  # §1 tablo (5 ondalık); k4_karar b0-dogrula ile run id'lerden yeniden doğrulanır
    "val_mAP50_95": {1: 0.98019, 2: 0.98149, 3: 0.98250, "ort": 0.98139, "sd": 0.00116},
    "val_blur_mAP50_95": {1: 0.95826, 2: 0.96200, 3: 0.96240, "ort": 0.96089, "sd": 0.00228},
    "weather_dev_mAP50_95": {1: 0.96800, 2: 0.97082, 3: 0.97160, "ort": 0.97014, "sd": 0.00190},
    "S_bh": {1: 0.96313, 2: 0.96641, 3: 0.96700, "ort": 0.96551, "sd": 0.00209},
    "val_tilt_mAP50_95": {1: 0.98137, 2: 0.98266, 3: 0.98355, "ort": 0.98253, "sd": 0.00110},
    "val_db_mAP50_95": {1: 0.97418, 2: 0.97592, 3: 0.97601, "ort": 0.97537, "sd": 0.00103},
}
S_BH_B0 = {k: v for k, v in B0_TABLO["S_bh"].items() if isinstance(k, int)}  # §4: k=1,2,3
SIGMA_B0 = 0.00209          # §1 tek-koşum SD
SIGMA_IND = 0.00296         # §1 √2·σ (protokol yuvarlaması; ham veri 0.00295)
MOD_ESIK = 0.00207          # §6.2 = 0.7·σ_ind
N_MOD = {"A": 9, "B": 7}    # §6.2 kol başına N (B0 dahil)
TARAMA_SEEDLERI = {"A": (1,), "B": (1, 2)}
DOGRULAMA_SEEDLERI = {"A": (2, 3), "B": (3,)}
OLCUM_KARTLARI = {"ajan": ("H01", "H02"), "B1": ("k00", "k01"), "B2": ("m01", "m02")}  # §6.2

# ───────────── Çalışma 2 (düşük-veri D2k) — hipotezler/K4-protokol-ek-C-calisma2.md (Ç2, Ek C — deney-gelistirici,
# 2026-10-10). Ç1 sabitleri yukarıda DEĞİŞMEZ; Ç2'nin B0 değerleri/korumaları P0'dan (B0 d2k s1–s5) hesaplanır ve
# sonuclar/d2k-esikler.json'a yazılır (k4_karar.py --calisma d2k esikler). ─────────────
EK_C = WS / "hipotezler" / "K4-protokol-ek-C-calisma2.md"
EK_C_SHA256 = "d0baa2ecf4186667c0eb69672691193d6d4588659de7227a8a2319e4331cbffa"
B0_D2K_VARYANT = "baseline_d2k"
D2K_SONEK = "_d2k"                  # ajan/B1/H08/H09 varyant adları: <Ç1 adı>_d2k
B2_D2K_ONEK = "B2_tune_d2k_m"       # B2 d2k mutasyonları: B2_tune_d2k_m01, …
D2K_ESIK_YOLU = SONUCLAR / "d2k-esikler.json"
B2_D2K_DIZINI = WS / "varyantlar" / "B2_tune_d2k"
D2K_H08_DIZINI = WS / "varyantlar" / "H08_doz_d2k"
D2K_H09_DIZINI = WS / "varyantlar" / "H09_birlesim_d2k"
D2K_P0_SEEDLERI = (1, 2, 3, 4, 5)   # Ek C §2
D2K_MOD = "B"                       # Ek C §2: Mod B SABİT (s1+s2, N=7)
D2K_FUTILITY_ESIK = 0.955           # Ek C §2: B0 D2k S_bh 5-seed ort > 0.955 → DUR
D2K_MAP50_PAY = 0.010               # Ek C §2: her dilimde mAP50 ≥ B0 ort(mAP50) − 0.010
D2K_M2_TABAN = 0.0021               # Ek C §2: m2 = max(SD(B0 S_onay, 5 seed), 0.0021)
D2K_B1_K = (0, 1, 2, 3, 4, 5)       # Ek C §3: B1 k00–k05
D2K_AJAN_KARTLARI = ("H01", "H02", "H03", "H04", "H05", "H06", "H07")  # H01–H04 + Mod B yedekleri (§6.2)


def d2k_adi_mi(varyant) -> bool:
    """Ç2 varyant adı mı (baseline_d2k, *_d2k, B2_tune_d2k_m*)."""
    v = str(varyant)
    return v == B0_D2K_VARYANT or v.endswith(D2K_SONEK) or v.startswith(B2_D2K_ONEK)


def d2k_varyant(c1_varyant: str) -> str:
    """Ç1 ajan/B1 varyant adı → Ç2 adı (H01_altornek → H01_altornek_d2k; B1_rs_k00 → B1_rs_k00_d2k)."""
    if d2k_adi_mi(c1_varyant):
        raise ValueError(f"zaten Ç2 adı: {c1_varyant}")
    return f"{c1_varyant}{D2K_SONEK}"


# ───────────── Çalışma 3 (rejim d2kb, geri beslemeli LLM ajanı A3) — hipotezler/K4-protokol-ek-E-calisma3.md
# (Ç3, Ek E — deney-gelistirici, 2026-10-11). Ç1/Ç2 sabitleri DEĞİŞMEZ. d2kb = d2k komutu + --alt-kume-seed 1
# (Ç2: 0). Varyant adları: baseline_d2kb (B0) · A3_llm_jNN_d2kb (A3) · B1_rs_kNN_d2kb (B1 k06–k11) ·
# B2_tune_d2kb_mNN (B2, tohum 1). Ç2 adlarıyla ÇAKIŞMAZ: "_d2kb" "_d2k" ile bitmez, "B2_tune_d2kb_m" "B2_tune_d2k_m"
# ile başlamaz. ─────────────
EK_E = WS / "hipotezler" / "K4-protokol-ek-E-calisma3.md"
EK_E_SHA256 = "10b44acd90494a6f2cdf4be68ed438db207510cf2d115ed4af1005869085537a"
B0_D2KB_VARYANT = "baseline_d2kb"
D2KB_SONEK = "_d2kb"
B2_D2KB_ONEK = "B2_tune_d2kb_m"
A3_ONEK = "A3_llm_j"                 # A3_llm_j01_d2kb … A3_llm_j06_d2kb
D2KB_ESIK_YOLU = SONUCLAR / "d2kb-esikler.json"
B2_D2KB_DIZINI = WS / "varyantlar" / "B2_tune_d2kb"
B1_D2KB_DIZINI = WS / "varyantlar" / "B1_rastgele_d2kb"   # k08–k11 (k06/k07 = Ç1 dosyaları, aynı sha)
A3_DIZINI = WS / "varyantlar" / "A3_llm"
A3_SABLON = WS / "varyantlar" / "A3_llm" / "istem.md"     # sabit şablon (Ek E §3.2) — içe aktarma anında sabit
HATA_ANALIZI = WS / "sonuclar" / "hata-analizi.md"          # K3.5 (Ç1'den ÖNCE yazıldı; istemde AYNEN)
D2KB_ALT_KUME_SEED = 1               # Ek E §1
D2KB_P0_SEEDLERI = (1, 2, 3, 4, 5)   # Ek E §2
D2KB_MOD = "B"                       # Ek E §2: Mod B sabit (tarama s1+s2; doğrulama s3; E1 s4,s5)
D2KB_FUTILITY_ESIK = 0.955           # Ek E §2 (Ç2 ile aynı kural)
D2KB_MAP50_PAY = 0.010               # Ek E §2
D2KB_M3_TABAN = 0.0021               # Ek E §5.1: m3 = max(SD(B0 S_onay), 0.0021)
D2KB_TUR_SAYISI = 6                  # Ek E §3: kol başına 6 politika × {s1, s2}
D2KB_B1_K = (6, 7, 8, 9, 10, 11)     # Ek E §3.3: tur j → k(05+j)
D2KB_KURAL = D2K_KURAL               # rejim aynı (2k×30) → aynı erken durdurma / süre sınırı
D2KB_ZAMAN_DK = D2K_ZAMAN_DK
A3_MODEL = "claude-opus-5-5"         # Ek E §3.2 (alt-ajan)


def d2kb_adi_mi(varyant) -> bool:
    """Ç3 varyant adı mı (baseline_d2kb, *_d2kb, B2_tune_d2kb_m*)."""
    v = str(varyant)
    return v == B0_D2KB_VARYANT or v.endswith(D2KB_SONEK) or v.startswith(B2_D2KB_ONEK)


def calisma_adi(varyant) -> str:
    """Varyant adının ait olduğu çalışma: 'd2kb' | 'd2k' | 'c1' (tablo_kur ad/rejim uyum denetimi)."""
    if d2kb_adi_mi(varyant):
        return "d2kb"
    if d2k_adi_mi(varyant):
        return "d2k"
    return "c1"


def a3_varyant(j: int) -> str:
    return f"{A3_ONEK}{int(j):02d}{D2KB_SONEK}"


def b1_d2kb_varyant(k: int) -> str:
    return f"B1_rs_k{int(k):02d}{D2KB_SONEK}"


# ───────────── §3 koruma kuralları ─────────────
KORUMA_ALT = {"val_mAP50_95": 0.97907, "val_tilt_mAP50_95": 0.98033, "val_db_mAP50_95": 0.97331}
MAP50_ALT = 0.990
DILIMLER = ("val", "val_blur", "val_tilt", "val_db", "weather_dev")
MAP50_ANAHTARLARI = tuple(f"{d}_mAP50" for d in DILIMLER)
ZORUNLU_METRIKLER = (("val_mAP50_95", "val_blur_mAP50_95", "weather_dev_mAP50_95", "val_tilt_mAP50_95",
                      "val_db_mAP50_95") + MAP50_ANAHTARLARI)

# ───────────── §4 / §8 eşikleri ─────────────
VARSAYILAN_INCELE = 0.0094   # §4.1 kart eşiği yoksa
D2K_INCELE_TAVAN = 0.995      # Ek C-1 (şef, 2026-10-10): mAP50-95 tavanı (Ç1 K3.5)
D2K_INCELE_C1_B0 = 0.96551    # Ek C-1: Ç1 B0 proxy S_bh 3-seed ort (§1)
TAM_INCELE = 0.0084          # §4.3(5)
M_PROXY = 0.0021             # §8.1 etki eşiği (σ)
M_TAM_TABAN = 0.0010
DELTA_TAM_TABAN = 0.0010     # §3 δ_tam = max(2·SD_tam, 0.0010)
MALIYET_ESIK_SA = 0.80       # §6.2 maliyet aşımı kuralı
EPS = 1e-12                  # eşitlik toleransı (Δ̄_T = 0 → ÖLDÜR; kayan nokta artığı sıfır sayılır)

# ───────────── Çalışma 4 (genişletilmiş sinyal S_genis, uzay/3, ortak m04 sıcak başlangıç, HARİCİ test) —
# hipotezler/K4-protokol-ek-F-calisma4.md (Ç4, Ek F — deney-gelistirici, 2026-10-12). Ç1–Ç3 sabitleri DEĞİŞMEZ.
# Rejim c4 = Ç1 proxy komutu (10k×30) + --eval-listeler'e val_olcek (eğitim aynı; yalnız değerlendirme eklenir).
# Varyant adları: baseline_c4 (B0 R/s6–s13) · B2_tune_m04_c4 (m04 yeniden koşumları) · A3_llm_c4_jNN (A3') ·
# A3_soguk_c4_jNN (A3'-soğuk, §8.4) · B2_tune_c4_mNN (B2', tohum 2) · c4_duman_* (D1). Ç1–Ç3 regex'leriyle ÇAKIŞMAZ.
# Ek F TASLAK iken sha256 sabit kodlanmaz: mühür = yanındaki `K4-protokol-ek-F-calisma4.md.sha256` (k5_ortak deseni);
# karar/kuyruk araçları mühür yoksa DURUR (yalnız GPU'suz kuru denetimler mühürsüz çalışır).
EK_F = WS / "hipotezler" / "K4-protokol-ek-F-calisma4.md"
V3 = "arama_uzayi/3"
C4_DILIMLER = ("val_blur", "weather_dev", "val_tilt", "val_db", "val_olcek")   # Ek F §1.1 S_genis
C4_EVAL_LISTELER = EVAL_LISTELER + ",val_olcek=data/yolo/yaml/dev_val_olcek_s0.yaml"  # Ek F §2 / §6.1
C4_MAP50_ANAHTARLARI = tuple(f"{d}_mAP50" for d in ("val",) + C4_DILIMLER)     # Ek F §3.1 mAP50 ≥ 0.990
C4_ZORUNLU_METRIKLER = ZORUNLU_METRIKLER + ("val_olcek_mAP50_95", "val_olcek_mAP50")
B0_C4_VARYANT = "baseline_c4"
M04_C4_VARYANT = "B2_tune_m04_c4"
A3C4_ONEK = "A3_llm_c4_j"
A3S_C4_ONEK = "A3_soguk_c4_j"
B2_C4_ONEK = "B2_tune_c4_m"
C4_DUMAN_ONEK = "c4_duman_"
B2_C4_DIZINI = WS / "varyantlar" / "B2_tune_c4"
A3_C4_SABLON = WS / "varyantlar" / "A3_llm" / "istem_c4.md"
C4_ESIK_YOLU = SONUCLAR / "c4-esikler.json"
C4_R_YOLU = SONUCLAR / "c4-r-karari.json"
C4_P0_YOLU = SONUCLAR / "c4-p0" / "val_olcek_p0.json"
C4_DONDURMA_YOLU = SONUCLAR / "c4-dondurma.json"
HARICI_DIZINI = SONUCLAR / "harici"
M04_POLITIKA = WS / "varyantlar" / "B2_tune" / "politika_m04.json"     # Ç1 B2_tune_m04 (şef kararı K2)
M04_SHA256 = "3e4abb828b34eec56cd38a1e63ca8c63c897e3762772da71653d52bca70d8ed5"
PROXY_TRAIN_S0_SHA256 = "7016b7c1da9ec30a535b7562ed373d343fb65adbcfd98304d456eb565d495bb5"  # data_manifest Split
C4_VAL_OLCEK_YAML = WS / "data" / "yolo" / "yaml" / "dev_val_olcek_s0.yaml"
C4_VAL_OLCEK_LISTE_SHA256 = "1bba7bcb0e141e27de6fc9b54a4c2d6bd96d315280b944c40133b1774c2af397"  # data_manifest Ç4 dilimleri
C4_C1_B0_RUNLAR = {1: "20261007-170711_baseline_proxy_s1", 2: "20261007-175049_baseline_proxy_s2",
                   3: "20261007-183444_baseline_proxy_s3", 4: "20261009-020216_baseline_proxy_s4",
                   5: "20261009-024454_baseline_proxy_s5"}                 # Ek F §1.3
C4_C1_M04_RUNLAR = {1: "20261009-195425_B2_tune_m04_s1", 2: "20261009-220925_B2_tune_m04_s2",
                    3: "20261010-061922_B2_tune_m04_s3", 4: "20261010-070018_B2_tune_m04_s4",
                    5: "20261010-074001_B2_tune_m04_s5"}                   # Ek F §1.3
C4_P0_SEEDLERI = (1, 2, 3, 4, 5)
C4_MOD = "B"                                   # tarama s1+s2 (Mod B sabit; Ek F §1.1)
C4_TARAMA_SEEDLERI = (1, 2)
C4_DOGRULAMA_SEEDLERI = (3,)
C4_FINAL_SEEDLERI = tuple(range(4, 14))        # Ek F §6.4: s4–s13, n = 10
C4_TUR_SAYISI = 6                              # Ek F §5.1: kol başına 6 yeni politika
C4_TOHUM_B2 = 2                                # Ek F §5.1 (Ç1 0, Ç3 1)
C4_KORUMA_K = 2                                # Ek F §3.1 / §3.3
C4_KORUMA_TABAN = 0.0010                       # Ek F §3.1
C4_MAP50_ALT = 0.990                           # Ek F §3.1
C4_INCELE_TABAN = VARSAYILAN_INCELE            # 0.0094 × c (Ek F §6.2)
C4_R_ARALIK = (0.97737, 0.98661)               # Ek F §7.2 beklenti E (durdurucu): B0 5-seed ort ± 4·SD
C4_R_VAL_REF, C4_R_VAL_TOL = 0.98019, 0.0005   # Ek F §7.2 yeniden kullanım (şef kararı K4)
C4_R_SBH_REF, C4_R_SBH_TOL = 0.96313, 0.0010
C4_FUTILITY_OLCEK = 0.990                      # Ek F §4.2 (şef kararı K5)
C4_M4_TABAN = 0.0021                           # Ek F §8.1
C4_HARICI_INCELE = 0.030                       # Ek F §11.4
C4_KURAL = PROXY_KURAL                         # rejim = Ç1 proxy (10k×30) → aynı erken durdurma
C4_ZAMAN_DK = PROXY_ZAMAN_DK


class EkFMuhurHatasi(RuntimeError):
    """Ek F mühürlenmemiş ya da mühürden sonra değişmiş (M1)."""


def ek_f_dogrula(ek_f: Path | None = None) -> str:
    """Ek F sha256 = yanındaki `<ad>.sha256` (ilk sözcük). Mühür dosyası yoksa ya da uyuşmazsa EkFMuhurHatasi.
    Ç4 karar/kuyruk/sürücü araçları bunu ÇAĞIRIR (mühürsüz Ç4 koşumu yok, Ek F §0.3)."""
    p = Path(ek_f or EK_F)
    sp = p.with_name(p.name + ".sha256")
    if not p.exists():
        raise EkFMuhurHatasi(f"Ek F yok: {p}")
    if not sp.exists():
        raise EkFMuhurHatasi(f"Ek F MÜHÜRLENMEMİŞ ({sp.name} yok) — Ç4 araçları mühürden önce yalnız kuru çalışır "
                             f"(Ek F §0.3 Ö1–Ö5)")
    beklenen = sp.read_text(encoding="utf-8").split()[0].strip().lower()
    sha = sha256_dosya(p)
    if not re.fullmatch(r"[0-9a-f]{64}", beklenen) or sha != beklenen:
        raise EkFMuhurHatasi(f"Ek F sha256 {sha[:12]}… ≠ mühür {beklenen[:12]}… — ön-kayıt değişmiş (M1); DUR")
    return sha


def c4_adi_mi(varyant) -> bool:
    v = str(varyant)
    return (v in (B0_C4_VARYANT, M04_C4_VARYANT) or v.startswith((A3C4_ONEK, A3S_C4_ONEK, B2_C4_ONEK))
            or v.startswith(C4_DUMAN_ONEK))


def a3c4_varyant(j: int, soguk: bool = False) -> str:
    return f"{A3S_C4_ONEK if soguk else A3C4_ONEK}{int(j):02d}"


def s_genis(m: dict, dilimler=C4_DILIMLER) -> float:
    """Ek F §1.1: S_genis = (1/5)·[val_blur + weather_dev + val_tilt + val_db + val_olcek]_mAP50_95 (dilimler
    şef kararı K5(a) ile 4'e inebilir — c4-esikler.json `dilimler`)."""
    return sum(float(m[f"{d}_mAP50_95"]) for d in dilimler) / len(dilimler)


def c4_basarili_mi(k: dict) -> tuple[bool, str]:
    """basarili_mi + Ç4 dilim metrikleri (val_olcek) var ve sonlu."""
    ok, neden = basarili_mi(k)
    if not ok:
        return ok, neden
    m = k.get("metrics") or {}
    eksik = [x for x in C4_ZORUNLU_METRIKLER if x not in m]
    if eksik:
        return False, f"eksik Ç4 metrik: {eksik}"
    nan = [x for x in C4_ZORUNLU_METRIKLER if not sonlu(m[x])]
    if nan:
        return False, f"NaN/Inf: {nan}"
    return True, "ok"


# ───────────── bilgi akışı (§10) ─────────────
ROLLER = ("sef", "ajan", "B1", "B2")
_ONAY_RE = re.compile(r"(^|[/\\_])onay(_|[/\\]|\.|$)", re.IGNORECASE)
_HARICI_RE = re.compile(r"(^|[/\\_])harici(_|[/\\]|\.|$)", re.IGNORECASE)  # (Ç4) HARİCİ (Ek F §9)


class BilgiAkisiIhlali(PermissionError):
    """§10: bu rol bu kaynağı göremez."""


def okuma_izni(yol, rol: str) -> None:
    """rol ∈ ROLLER. sef dışındaki roller için: sonuclar/onay/ altı, adı 'onay_' içeren her yol, test_kilitli.json
    ve KILITLI_* yolları REDDEDİLİR (BilgiAkisiIhlali). Şef her şeyi okuyabilir (ama aktarmaz)."""
    if rol not in ROLLER:
        raise ValueError(f"bilinmeyen rol: {rol!r} (izinli: {ROLLER})")
    if rol == "sef":
        return
    p = Path(yol)
    try:
        r = p.resolve()
    except OSError:
        r = p
    s = str(r).replace("\\", "/")
    onay = ONAY_DIZINI.resolve()
    if r == onay or onay in r.parents:
        raise BilgiAkisiIhlali(f"§10: rol {rol} onay sonuçlarını okuyamaz: {r}")
    parcalar = s.lower().split("/")[-4:]
    if any(_ONAY_RE.search(x) for x in parcalar):
        raise BilgiAkisiIhlali(f"§10: rol {rol} onay dilimine ait yolu okuyamaz: {r}")
    if any(x == "test_kilitli.json" or x.startswith("kilitli_") for x in parcalar):
        raise BilgiAkisiIhlali(f"§10: rol {rol} test kaynağını okuyamaz: {r}")
    # (Ç4, Ek F §9 — deney-gelistirici, 2026-10-12) HARİCİ test sonuçları/yolları arama rollerine KAPALI
    harici = HARICI_DIZINI.resolve()
    if r == harici or harici in r.parents or any(_HARICI_RE.search(x) for x in parcalar):
        raise BilgiAkisiIhlali(f"§10 / Ek F §9: rol {rol} HARİCİ kaynağını okuyamaz: {r}")


def guvenli_oku_metin(yol, rol: str) -> str:
    okuma_izni(yol, rol)
    return Path(yol).read_text(encoding="utf-8")


def guvenli_oku_json(yol, rol: str):
    return json.loads(guvenli_oku_metin(yol, rol))


# ───────────── yardımcılar ─────────────
def simdi() -> str:
    return datetime.now().isoformat(timespec="seconds")


def sha256_dosya(p, n=1 << 20) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(n), b""):
            h.update(b)
    return h.hexdigest()


def sha256_metin(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def atomik_json(p: Path, veri, indent=2):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=indent), encoding="utf-8")
    os.replace(tmp, p)


def _p(x) -> str:
    return Path(x).as_posix()


def sonlu(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def s_bh(m: dict) -> float:
    """§2: S_bh = ½(val_blur_mAP50_95 + weather_dev_mAP50_95)."""
    return 0.5 * (float(m["val_blur_mAP50_95"]) + float(m["weather_dev_mAP50_95"]))


def s_onay(m: dict) -> float:
    """§4.3: S_onay = ½(onay_val_blur_s1 + onay_weather_s1) (mAP50-95)."""
    return 0.5 * (float(m["onay_val_blur_s1_mAP50_95"]) + float(m["onay_weather_s1_mAP50_95"]))


# ───────────── §6.1 ortak komut + kuyruk satırı ─────────────
def ortak_komut(seed: int, aug_json=None, ek_aug: bool = False, rejim: str = "proxy") -> list[str]:
    """§6.1 komutu. rejim: proxy (10k×30) | duman (proxy_s0'dan 2k×3, k3 duman satırı + workers 4) | tam (100k×30)
    | d2k (Ç2, Ek C §1: proxy komutu + --fraction 2000 --alt-kume-seed 0; 2k×30).
    Sıra kuyruk/k3-baseline-v3.jsonl ile aynı; --aug-json/--ek-aug SONA eklenir."""
    data = FULL_YAML if rejim == "tam" else PROXY_YAML
    k = [_p(PY), _p(RAKIP_KOS), "--data", _p(data), "--seed", str(int(seed))]
    if rejim == "duman":
        k += ["--epochs", "3", "--imgsz", "640", "--batch", "16", "--fraction", "2000", "--alt-kume-seed", "0"]
    elif rejim in ("proxy", "tam"):
        k += ["--epochs", "30", "--imgsz", "640", "--batch", "16"]
    elif rejim == "d2k":  # (Ç2, Ek C — deney-gelistirici, 2026-10-10) duman ile aynı argüman yeri, 30 epoch
        k += ["--epochs", "30", "--imgsz", "640", "--batch", "16", "--fraction", "2000", "--alt-kume-seed", "0"]
    elif rejim == "d2kb":  # (Ç3, Ek E §1 — deney-gelistirici, 2026-10-11) d2k + TEK fark: alt küme tohumu 1
        k += ["--epochs", "30", "--imgsz", "640", "--batch", "16", "--fraction", "2000", "--alt-kume-seed",
              str(D2KB_ALT_KUME_SEED)]
    elif rejim == "c4":  # (Ç4, Ek F §6.1) Ç1 proxy komutu birebir; TEK fark --eval-listeler'de val_olcek
        k += ["--epochs", "30", "--imgsz", "640", "--batch", "16"]
    elif rejim == "c4_duman":  # (Ç4, Ek F §7.1 D1) Ç1 duman biçimi (2k×3) + val_olcek değerlendirmesi
        k += ["--epochs", "3", "--imgsz", "640", "--batch", "16", "--fraction", "2000", "--alt-kume-seed", "0"]
    else:
        raise ValueError(f"bilinmeyen rejim: {rejim}")
    k += ["--optimizer", "MuSGD", "--lr0", "0.01", "--warmup-bias-lr", "0.0", "--run-dir", "{RUN_DIR}",
          "--eval-listeler", C4_EVAL_LISTELER if rejim in ("c4", "c4_duman") else EVAL_LISTELER, "--preds", "hepsi",
          "--workers", "4"]
    if aug_json is not None:
        k += ["--aug-json", _p(aug_json)]
    if ek_aug:
        k += ["--ek-aug", _p(EK_AUG_MODUL)]
    return k


def kuyruk_satiri(varyant: str, seed, komut: list[str], etiket: str = "", hipotez=None, ebeveyn=None,
                  gpu_zorunlu: bool = True, asama: int = 2, zaman_siniri_dk=None, kural=None) -> dict:
    """kuyruk.py `ekle` alt komutunun yazdığı JSON ile BİREBİR aynı anahtar ve sıra (cmd_ekle)."""
    return {"varyant": varyant, "seed": str(seed), "etiket": etiket, "hipotez": hipotez, "ebeveyn": ebeveyn,
            "gpu_zorunlu": bool(gpu_zorunlu), "asama": int(asama), "zaman_siniri_dk": zaman_siniri_dk,
            "kural": kural, "komut": list(komut)}


def kuyruk_dosyasina_ekle(yol: Path, satirlar: list[dict]) -> int:
    """kuyruk.py ekle ile aynı biçimde (json.dumps ensure_ascii=False, satır başına bir koşum) sona ekler."""
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    with open(yol, "a", encoding="utf-8") as f:
        for j in satirlar:
            f.write(json.dumps(j, ensure_ascii=False) + "\n")
    return sum(1 for x in yol.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#"))


def mekanik_kapi_satiri(kuyruk_adi: str, asama: int) -> dict:
    """Kuyruğun SON aşaması: k4_mekanik_kapi.py (CPU, saniyeler). rc≠0 → kuyruk damgasında basarisiz=1."""
    k = [_p(PY), _p(WS / "scripts" / "k4_mekanik_kapi.py"), "--kuyruk", kuyruk_adi, "--run-dir", "{RUN_DIR}"]
    return kuyruk_satiri("k4_mekanik_kapi", 0, k, etiket=f"§11.6 mekanik kapı ({kuyruk_adi}; CPU)",
                         gpu_zorunlu=False, asama=asama, zaman_siniri_dk=10.0, kural=None)


# ───────────── koşum taraması ─────────────
def _arg(komut: list, ad: str):
    for i, x in enumerate(komut or []):
        if x == ad and i + 1 < len(komut):
            return komut[i + 1]
        if isinstance(x, str) and x.startswith(ad + "="):
            return x.split("=", 1)[1]
    return None


def rejim_bul(komut: list) -> str:
    """proxy | tam | duman | d2k | ?. (Ç2, Ek C — deney-gelistirici, 2026-10-10) --fraction + --epochs 30 + proxy_s0
    = d2k; --fraction ile başka her şey (k3/k4 duman: --epochs 3) eskisi gibi duman."""
    data = str(_arg(komut, "--data") or "")
    if _arg(komut, "--fraction") is not None:
        if str(_arg(komut, "--epochs")) == "30" and data.replace("\\", "/").endswith("proxy_s0.yaml"):
            # (Ç3, Ek E §1 — deney-gelistirici, 2026-10-11) --alt-kume-seed 1 → d2kb; başka her şey eskisi gibi d2k
            if str(_arg(komut, "--alt-kume-seed")) == str(D2KB_ALT_KUME_SEED):
                return "d2kb"
            return "d2k"
        return "duman"
    if data.replace("\\", "/").endswith("full_s0.yaml"):
        return "tam"
    if data.replace("\\", "/").endswith("proxy_s0.yaml"):
        # (Ç4, Ek F §6.1 — deney-gelistirici, 2026-10-12) val_olcek değerlendirmesi olan proxy komutu = c4; mevcut
        # (Ç1) proxy koşumlarında val_olcek yok → rejimleri değişmez
        if any(p.split("=", 1)[0].strip() == "val_olcek" for p in str(_arg(komut, "--eval-listeler") or "").split(",")):
            return "c4"
        return "proxy"
    return "?"


def kosum_oku(rd: Path, rol: str = "sef", cfg_suzgec=None) -> dict | None:
    """Tek run klasörü → kayıt (config.json + .done). config.json yoksa None. cfg_suzgec(config)->bool verilirse ve
    False dönerse .done (sonuç) HİÇ AÇILMADAN None döner (§10: B2 sürücüsü başka kolların sonucunu okumaz)."""
    rd = Path(rd)
    cfg, done = rd / "config.json", rd / ".done"
    if not cfg.exists():
        return None
    c = guvenli_oku_json(cfg, rol)
    if cfg_suzgec is not None and not cfg_suzgec(c):
        return None
    d = guvenli_oku_json(done, rol) if done.exists() else None
    komut = c.get("komut") or []
    aug = _arg(komut, "--aug-json")
    return {"run_id": c.get("run_id", rd.name), "rd": rd, "varyant": c.get("varyant"),
            "seed": int(c["seed"]) if str(c.get("seed", "")).lstrip("-").isdigit() else c.get("seed"),
            "kuyruk": c.get("kuyruk"), "asama": c.get("asama"), "baslangic": c.get("baslangic", ""),
            "komut": komut, "rejim": rejim_bul(komut), "aug_json": aug,
            "ek_aug": _arg(komut, "--ek-aug") is not None, "bitti": d is not None,
            "rc": None if d is None else d.get("rc"), "metrics": (d or {}).get("metrics") or {}}


def kosumlari_tara(runs: Path = RUNS, rol: str = "sef", suzgec=None, cfg_suzgec=None) -> list[dict]:
    """runs/ altındaki bütün damgalı ya da damgasız koşumlar (baslangic sırasıyla). suzgec(kayit)->bool;
    cfg_suzgec(config)->bool sonuç dosyası açılmadan önce uygulanır."""
    out = []
    runs = Path(runs)
    if not runs.exists():
        return out
    for d in sorted(runs.iterdir()):
        if not d.is_dir() or d.name in ("kuyruklar", "_smoke"):
            continue
        try:
            k = kosum_oku(d, rol, cfg_suzgec)
        except (json.JSONDecodeError, OSError):
            continue
        if k is None:
            continue
        if suzgec is None or suzgec(k):
            out.append(k)
    out.sort(key=lambda k: (k["baslangic"], k["run_id"]))
    return out


def basarili_mi(k: dict) -> tuple[bool, str]:
    """Teknik başarı: damgalı, rc=0, zorunlu metriklerin hepsi var ve sonlu (§4.1(c): rc≠0 ya da NaN = arıza)."""
    if not k.get("bitti"):
        return False, "damgasız (bitmemiş/koşuyor)"
    if k.get("rc") != 0:
        return False, f"rc={k.get('rc')}"
    m = k.get("metrics") or {}
    eksik = [x for x in ZORUNLU_METRIKLER if x not in m]
    if eksik:
        return False, f"eksik metrik: {eksik}"
    nan = [x for x in ZORUNLU_METRIKLER if not sonlu(m[x])]
    if nan:
        return False, f"NaN/Inf: {nan}"
    return True, "ok"


def politika_beklenen_etkin(pol: dict) -> list[str]:
    """Politika dosyasının `_ek_aug`'undan p>0 grupları, ek_aug_bozulum zincir sırasıyla."""
    import sys

    sys.path.insert(0, str(WS / "varyantlar" / "_ortak"))
    import arama_uzayi as AU  # noqa: E402

    ek = pol.get("_ek_aug") or {}
    surum = ek.get("_surum", pol.get("_surum", AU.SURUM_1))
    zincir = AU.tanim(surum).zincir
    return [g for g in zincir if g in ek and float(ek[g].get("p", 0)) > 0]


# ───────────── ön-kayıtlı beklenti dosyaları (beklenti_kontrol.py biçimi) ─────────────
_K_SURE = ("rakip/KURULUM.md + k3-baseline-v3 aşama 2: B0 proxy toplam_sn 2469–2632 (ort 0.714 sa); alt ≈0.35×, üst "
           "≈3.6× (CPU'ya düşüş/takılma teşhisi; ek_aug CPU yükü için +%12 plan payı §6.5 aralığın içinde)")
_K_B0 = ("K4-protokol §1: B0 proxy val_mAP50_95 0.98019/0.98149/0.98250; alt 0.90 = k3-baseline-v4 kaynak alanı (proxy "
         "min 0.980 − 0.08 → kurulum hatası sınırı), üst 1.0 metrik tanımı")
_K_MAP50 = "K4-protokol §11.6 mekanik kapı: val_mAP50 ≥ 0.5 (öğrenmiyor/boru hattı kırık sınırı); üst 1.0 metrik tanımı"


def beklenti_proxy(kuyruk_adi: str, n_min: int, aciklama_ek: str = "") -> dict:
    """K4 proxy kuyruğu beklentisi. Aşama 2 = eğitim satırları (mekanik + B0 kurulum çıpası), aşama 3 = mekanik kapı
    satırı (k4_mekanik_kapi.py; ek_aug.json etkin listesi, sha256, plasebo, §10). BİLİMSEL karar (ÖLDÜR/ADAY/TUT)
    kuyruk kapısında DEĞİL, kartlardaki ön-kayıtlı kurallarla k4_karar.py'de verilir: kapının sonuca göre büyük
    koşumu durdurması bu deney için anlamsızdır (her satır bağımsız bir değerlendirmedir)."""
    return {
        "_aciklama": (f"ÖN-KAYIT ({kuyruk_adi}; K4 proxy, protokol v2 + Ek A). Kuyruk ilk kez başlatılmadan önce yazıldı "
                      f"({simdi()}); sonra DEĞİŞTİRİLMEZ (M1). {aciklama_ek}").strip(),
        "metrik": "val_mAP50_95", "yon": "max",
        "asama": {
            "2": {"aciklama": "PROXY 10k×30 (§6.1) — mekanik: rc, NaN, val_mAP50 ≥ 0.5, B0 kurulum çıpası, seed/kol "
                              "bağlılığı (plasebo yok)",
                  "kurallar": [
                      {"tur": "sonlu"},
                      {"tur": "min_kosum", "n": int(n_min)},
                      {"tur": "farkli_seedler_farkli"},
                      {"tur": "kollar_farkli"},
                      {"tur": "aralik", "varyant": B0_PROXY_VARYANT, "alt": 0.90, "ust": 1.0, "kaynak": _K_B0},
                      {"tur": "ikincil_aralik", "metrik": "val_mAP50", "alt": 0.5, "ust": 1.0, "kaynak": _K_MAP50},
                      {"tur": "ikincil_aralik", "metrik": "egitim_sure_sn", "alt": 900, "ust": 9500, "kaynak": _K_SURE},
                  ]},
            "3": {"aciklama": "MEKANİK KAPI satırı (k4_mekanik_kapi.py, CPU) — kendi rc'si kuyruk damgasına yazılır",
                  "kurallar": [{"tur": "min_kosum", "n": 1}]},
        },
        "_mekanik_kapi": "aşama 3 satırı: M1 rc=0 · M2 NaN yok · M3 val_mAP50≥0.5 · M4 politika sha256 = kayıt · M5 "
                         "ek_aug.json var ve etkin = politika · M6 plasebo yok · M7 test_/onay_ anahtarı/dilimi yok",
        "_bilimsel_beklenti": "hipotezler/H0x.md (bant + İNCELE eşiği) ve K4-protokol §4 — koşumdan ÖNCE yazıldı; "
                              "k4_karar.py tarama/dogrulama uygular",
    }


_K_D2K_SURE = ("k4_duman_B0 (2k×3, workers 4): epoch_sn 14.4 s, egitim_sure_sn 114.8 s → 2k×30 ≈ 430–600 s; alt 150 s "
               "(≈0.3×: koşum gerçekten 30 epoch mu), üst 3600 s (≈6×: CPU'ya düşüş/takılma teşhisi)")
_K_D2K_B0 = ("Ek C (Ç2) — B0 D2k için literatür/ölçüm çıpası YOK (rejim yeni); alt sınır YALNIZ MEKANİK: val_mAP50_95 ≥ 0.5 "
             "(öğrenmiyor/kurulum kırık sınırı; k4_duman_B0 2k×3 bile 0.862), üst 1.0 metrik tanımı. Bilimsel kural yok.")


def beklenti_d2k(kuyruk_adi: str, n_min: int, aciklama_ek: str = "") -> dict:
    """(Ç2, Ek C — deney-gelistirici, 2026-10-10) D2k kuyruğu beklentisi — YALNIZ MEKANİK. Aşama 2 = eğitim satırları,
    aşama 3 = mekanik kapı satırı. B0 d2k satırı varsa val_mAP50_95 ∈ [0.5, 1]; her koşumda val_mAP50 ∈ [0.5, 1]
    ve egitim_sure_sn makul. Bilimsel karar (ÖLDÜR/ADAY/TUT, futility) kuyruk kapısında değil, k4_karar.py
    --calisma d2k'da (Ek C §2–§3)."""
    return {
        "_aciklama": (f"ÖN-KAYIT ({kuyruk_adi}; K4 Çalışma 2 D2k = proxy_s0'dan --fraction 2000 --alt-kume-seed 0 × 30 "
                      f"epoch, hipotezler/K4-protokol-ek-C-calisma2.md sha256 {EK_C_SHA256[:12]}…). Kuyruk ilk kez "
                      f"başlatılmadan önce yazıldı ({simdi()}); sonra DEĞİŞTİRİLMEZ (M1). {aciklama_ek}").strip(),
        "metrik": "val_mAP50_95", "yon": "max",
        "asama": {
            "2": {"aciklama": "D2K 2k×30 (Ek C §1) — mekanik: rc, NaN, val_mAP50 ≥ 0.5, B0 d2k val_mAP50_95 ≥ 0.5, seed/kol "
                              "bağlılığı (plasebo yok), süre makul",
                  "kurallar": [
                      {"tur": "sonlu"},
                      {"tur": "min_kosum", "n": int(n_min)},
                      {"tur": "farkli_seedler_farkli"},
                      {"tur": "kollar_farkli"},
                      {"tur": "aralik", "varyant": B0_D2K_VARYANT, "alt": 0.5, "ust": 1.0, "kaynak": _K_D2K_B0},
                      {"tur": "ikincil_aralik", "metrik": "val_mAP50", "alt": 0.5, "ust": 1.0, "kaynak": _K_MAP50},
                      {"tur": "ikincil_aralik", "metrik": "egitim_sure_sn", "alt": 150, "ust": 3600, "kaynak": _K_D2K_SURE},
                  ]},
            "3": {"aciklama": "MEKANİK KAPI satırı (k4_mekanik_kapi.py, CPU) — kendi rc'si kuyruk damgasına yazılır",
                  "kurallar": [{"tur": "min_kosum", "n": 1}]},
        },
        "_mekanik_kapi": "aşama 3 satırı: M1 rc=0 · M2 NaN yok · M3 val_mAP50≥0.5 · M4 politika sha256 = kayıt · M5 "
                         "ek_aug.json var ve etkin = politika · M6 plasebo yok · M7 test_/onay_ anahtarı/dilimi yok",
        "_bilimsel_beklenti": "YOK (kuyruk kapısında). Ek C §2 futility ve §3 tarama/doğrulama kuralları k4_karar.py "
                              "--calisma d2k esikler|tarama|dogrulama ile uygulanır.",
    }


_K_D2KB_B0 = ("Ek E (Ç3) — B0 D2k-b (alt küme tohumu 1) için çıpa YOK; alt sınır YALNIZ MEKANİK: val_mAP50_95 ≥ 0.5 "
              "(öğrenmiyor/kurulum kırık sınırı), üst 1.0 metrik tanımı. Bilimsel kural yok.")


def beklenti_d2kb(kuyruk_adi: str, n_min: int, aciklama_ek: str = "") -> dict:
    """(Ç3, Ek E — deney-gelistirici, 2026-10-11) D2k-b kuyruğu beklentisi — beklenti_d2k ile aynı MEKANİK kurallar,
    B0 = baseline_d2kb. Bilimsel karar k4_karar.py --calisma d2kb'de (Ek E §2–§3)."""
    return {
        "_aciklama": (f"ÖN-KAYIT ({kuyruk_adi}; K4 Çalışma 3 D2k-b = proxy_s0'dan --fraction 2000 --alt-kume-seed "
                      f"{D2KB_ALT_KUME_SEED} × 30 epoch, hipotezler/K4-protokol-ek-E-calisma3.md sha256 "
                      f"{EK_E_SHA256[:12]}…). Kuyruk ilk kez başlatılmadan önce yazıldı ({simdi()}); sonra "
                      f"DEĞİŞTİRİLMEZ (M1). {aciklama_ek}").strip(),
        "metrik": "val_mAP50_95", "yon": "max",
        "asama": {
            "2": {"aciklama": "D2K-B 2k×30 (Ek E §1) — mekanik: rc, NaN, val_mAP50 ≥ 0.5, B0 d2kb val_mAP50_95 ≥ 0.5, "
                              "seed/kol bağlılığı (plasebo yok), süre makul",
                  "kurallar": [
                      {"tur": "sonlu"},
                      {"tur": "min_kosum", "n": int(n_min)},
                      {"tur": "farkli_seedler_farkli"},
                      {"tur": "kollar_farkli"},
                      {"tur": "aralik", "varyant": B0_D2KB_VARYANT, "alt": 0.5, "ust": 1.0, "kaynak": _K_D2KB_B0},
                      {"tur": "ikincil_aralik", "metrik": "val_mAP50", "alt": 0.5, "ust": 1.0, "kaynak": _K_MAP50},
                      {"tur": "ikincil_aralik", "metrik": "egitim_sure_sn", "alt": 150, "ust": 3600, "kaynak": _K_D2K_SURE},
                  ]},
            "3": {"aciklama": "MEKANİK KAPI satırı (k4_mekanik_kapi.py, CPU) — kendi rc'si kuyruk damgasına yazılır",
                  "kurallar": [{"tur": "min_kosum", "n": 1}]},
        },
        "_mekanik_kapi": "aşama 3 satırı: M1 rc=0 · M2 NaN yok · M3 val_mAP50≥0.5 · M4 politika sha256 = kayıt · M5 "
                         "ek_aug.json var ve etkin = politika · M6 plasebo yok · M7 test_/onay_ anahtarı/dilimi yok · "
                         "M8 alt küme n=2000, tohum 1, sha = ilk B0 d2kb, sha ≠ Ç2 (d2k) alt kümesi",
        "_bilimsel_beklenti": "YOK (kuyruk kapısında). Ek E §2 futility ve §3 tarama/doğrulama kuralları k4_karar.py "
                              "--calisma d2kb esikler|tarama|dogrulama ile uygulanır.",
    }


def beklenti_duman(kuyruk_adi: str, n_min: int) -> dict:
    return {
        "_aciklama": (f"ÖN-KAYIT ({kuyruk_adi}; K4 duman 2k×3, workers 4). Kuyruk başlatılmadan önce yazıldı ({simdi()});"
                      " sonra DEĞİŞTİRİLMEZ (M1). Amaç: uzay/2'nin 8 ek grubu açıkken kod yolu + CPU maliyeti, B1/B2 "
                      "politika dosyaları ve B2 sürücüsü geri besleme yolu."),
        "metrik": "val_mAP50_95", "yon": "max",
        "asama": {
            "1": {"aciklama": "DUMAN — kod yolu çalışıyor mu, kollar farklı mı, maliyet makul mü",
                  "kurallar": [
                      {"tur": "sonlu"},
                      {"tur": "min_kosum", "n": int(n_min)},
                      {"tur": "kollar_farkli"},
                      {"tur": "aralik", "alt": 0.05, "ust": 1.0,
                       "kaynak": "k3-baseline.beklenti.json aşama 1 (≈94 optimizer adımı, 2/3'ü warmup); B0 duman "
                                 "ölçümü 0.884 (orkestrasyon_durumu 15:52)"},
                      {"tur": "ikincil_aralik", "metrik": "val_mAP50", "alt": 0.5, "ust": 1.0, "kaynak": _K_MAP50 +
                       " · B0 duman ölçümü 0.995"},
                      {"tur": "ikincil_aralik", "metrik": "egitim_sure_sn", "alt": 30, "ust": 1800,
                       "kaynak": "k3 duman 335 s (workers 8); üst sınır 1800 s ≈ 5.4× (ek_aug 8 grup CPU yükü: sis 12, "
                                 "motion 16, dikey 5, alt_ornek 4 ms/görüntü, teklif notu) + CPU'ya düşüş teşhisi"},
                      {"tur": "sure_orani", "referans": "k4_duman_B0", "en_cok": 4.0},
                  ]},
            "2": {"aciklama": "MEKANİK KAPI satırı (k4_mekanik_kapi.py, CPU)",
                  "kurallar": [{"tur": "min_kosum", "n": 1}]},
        },
        "_mekanik_kapi": "aşama 2 satırı: M1–M7 (k4_mekanik_kapi.py)",
    }


# ───────────── Ç4 beklenti dosyaları (Ek F §7; deney-gelistirici, 2026-10-12) ─────────────
_K_C4_SURE = ("Ek F §12.1: B0 10k proxy toplam_sn 2 445–2 632 s (ort 2 542.9); CPU 2026-10-12'den beri ≈%20 yavaş; Ç1 B1 "
              "yoğun ek_aug en uzun 3 975.7 s → alt 900 s (≈0.35×: 30 epoch koşmadı mı), üst 9 500 s (≈3.7×: CPU'ya "
              "düşüş/takılma teşhisi) — Ç1 beklenti_proxy aralığı")
_K_C4_R = ("Ek F §7.2 beklenti E (DURDURUCU): B0 s1 Ç4 koşullarında val_mAP50_95 ∈ [0.97737, 0.98661] = Ç1 B0 5-seed ort "
           "0.98199 ± 4·SD (0.00116); dışındaysa kuyruk DURUR, boru hattı teşhisi")
_K_C4_MEKANIK = ("aşama 3 satırı (k4_mekanik_kapi.py): M1 rc · M2 NaN · M3 val_mAP50≥0.5 · M4 politika sha256 = kayıt · M5 "
                 "ek_aug.json etkin = politika · M6 plasebo yok · M7 test_/onay_ yok · M9 (Ç4) 5 dilim anahtarı var, "
                 "harici_ anahtarı/yolu yok, args.yaml close_mosaic/flipud/bgr/cutmix/copy_paste = politika, close_mosaic "
                 "olayı epoch (epochs − close_mosaic)'ta, eğitim listesi sha = proxy_train_s0 (7016b7c1…5bb5)")


def beklenti_c4(kuyruk_adi: str, n_min: int, aciklama_ek: str = "", r_kurali: bool = False) -> dict:
    """(Ç4, Ek F §7.3) Tam aşama kuyruğu beklentisi — YALNIZ MEKANİK (aşama 2 eğitim satırları, aşama 3 mekanik kapı).
    Politika etkisiyle düşük val DURDURUCU DEĞİL (Ek F §7.3: karar kuralıdır, k4_karar --calisma c4). r_kurali=True:
    ön-uçuş R (§7.2) — baseline_c4 val_mAP50_95 ∈ [0.97737, 0.98661] DURDURUCU aralık."""
    kurallar = [{"tur": "sonlu"}, {"tur": "min_kosum", "n": int(n_min)}, {"tur": "farkli_seedler_farkli"},
                {"tur": "kollar_farkli"},
                {"tur": "ikincil_aralik", "metrik": "val_mAP50", "alt": 0.5, "ust": 1.0, "kaynak": _K_MAP50},
                {"tur": "ikincil_aralik", "metrik": "egitim_sure_sn", "alt": 900, "ust": 9500, "kaynak": _K_C4_SURE}]
    if r_kurali:
        kurallar.insert(2, {"tur": "aralik", "varyant": B0_C4_VARYANT, "alt": C4_R_ARALIK[0], "ust": C4_R_ARALIK[1],
                            "kaynak": _K_C4_R})
    else:
        kurallar.insert(2, {"tur": "aralik", "varyant": B0_C4_VARYANT, "alt": 0.90, "ust": 1.0, "kaynak": _K_B0})
    return {
        "_aciklama": (f"ÖN-KAYIT ({kuyruk_adi}; K4 Çalışma 4 = Ç1 proxy 10k×30 + val_olcek değerlendirmesi, "
                      f"hipotezler/K4-protokol-ek-F-calisma4.md). Kuyruk ilk kez başlatılmadan önce yazıldı ({simdi()}); "
                      f"sonra DEĞİŞTİRİLMEZ (M1). {aciklama_ek}").strip(),
        "metrik": "val_mAP50_95", "yon": "max",
        "asama": {
            "2": {"aciklama": "Ç4 10k×30 (Ek F §6.1) — mekanik: rc, NaN, val_mAP50 ≥ 0.5, B0 çıpası, seed/kol bağlılığı, "
                              "süre" + (" + R (§7.2) DURDURUCU aralık" if r_kurali else ""),
                  "kurallar": kurallar},
            "3": {"aciklama": "MEKANİK KAPI satırı (k4_mekanik_kapi.py, CPU; Ç4 M9 dahil)",
                  "kurallar": [{"tur": "min_kosum", "n": 1}]},
        },
        "_mekanik_kapi": _K_C4_MEKANIK,
        "_bilimsel_beklenti": "YOK (kuyruk kapısında). Ek F §3/§6 korumaları ve tarama/doğrulama/final kuralları "
                              "k4_karar.py --calisma c4 ile uygulanır; politika etkisiyle düşük val durdurucu değildir.",
    }


def beklenti_c4_duman(kuyruk_adi: str, n_min: int = 1) -> dict:
    """(Ç4, Ek F §7.1 D1) uzay/3 uç politikası 2k×3 duman. Aşama 1 = eğitim, aşama 2 = mekanik kapı (D1 kapısı:
    close_mosaic olayı epoch 1, ek_aug etkin 8 grup, args.yaml = politika, val_olcek anahtarı, test_/onay_/harici_ yok)."""
    return {
        "_aciklama": (f"ÖN-KAYIT ({kuyruk_adi}; Ç4 duman D1, Ek F §7.1). Kuyruk başlatılmadan önce yazıldı ({simdi()}); "
                      f"sonra DEĞİŞTİRİLMEZ (M1)."),
        "metrik": "val_mAP50_95", "yon": "max",
        "asama": {
            "1": {"aciklama": "DUMAN D1 — uzay/3 uç politikası kod yolu (close_mosaic 2, 5 yerel anahtar, 8 ek grup)",
                  "kurallar": [
                      {"tur": "sonlu"}, {"tur": "min_kosum", "n": int(n_min)},
                      {"tur": "aralik", "alt": 0.05, "ust": 1.0,
                       "kaynak": "k4-duman.beklenti.json aşama 1 (2k×3 ≈94 optimizer adımı); Ç1 B0 duman 0.884"},
                      {"tur": "ikincil_aralik", "metrik": "val_mAP50", "alt": 0.5, "ust": 1.0, "kaynak": _K_MAP50},
                      {"tur": "ikincil_aralik", "metrik": "egitim_sure_sn", "alt": 30, "ust": 2200,
                       "kaynak": "k4_duman_hepsi8 (8 ek grup, 2k×3) ölçümü + CPU ≈%20 yavaş (Ek F §12.1) + pay"}]},
            "2": {"aciklama": "MEKANİK KAPI satırı (k4_mekanik_kapi.py --c4-duman; D1 kapısı)",
                  "kurallar": [{"tur": "min_kosum", "n": 1}]},
        },
        "_mekanik_kapi": "D1: " + _K_C4_MEKANIK + " — duman: close_mosaic olayı epoch 1 (= 3 − 2), ek_aug etkin = 8 grup",
    }
