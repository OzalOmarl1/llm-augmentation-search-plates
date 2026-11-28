# -*- coding: utf-8 -*-
"""
surucu.py — B2 (ultralytics genetik arama) sürücüsü, GERİ BESLEMELİ. (makale için sonradan eklendi — deney-gelistirici)

Protokol §7.2 (+ §6.2, §10):
  * Operatör: kurulu ultralytics 8.4.174 `Tuner._mutate(n=9, sigma=0.2)` — GERÇEK fonksiyon çağrılır; ultralytics
    kaynağı DEĞİŞMEZ. Tuner nesnesi __init__ çağrılmadan kurulur (`object.__new__`: __init__ model ağırlığı yükler ve
    runs/ altına dizin açar); _mutate'in kullandığı alanlar (space, args, tune_file, mongodb, prefix) doldurulur.
  * Uzay: arama_uzayi.tune_uzayi('arama_uzayi/2', ek_aug_dahil=True) — 32 anahtar (Tuner.space'in 16 aug anahtarı +
    uzay/2'nin 16 ek boyutu). Politika: tune_politika_dosyasi(hyp, surum='arama_uzayi/2').
  * Geçmiş: Tuner'ın kendi NDJSON biçimi (<durum>/tune/tune_results.ndjson). 1. satır = B0 s1 (tune_varsayilan,
    uygunluk = S_bh(B0,1) = 0.96313).
  * Uygunluk = (S_bh(B0,1) + Δ̄_T) × 1[korumalar] (§6.2). Δ̄_T modun tarama istatistiği: Mod A / mod kararı öncesi
    Δ(v,1); Mod B ½[Δ(v,1)+Δ(v,2)]. B0 değerleri §1 sabitleri (k4_ortak.S_BH_B0). Korumalar §3 (tarama seed
    ortalaması): val ≥ 0.97907, val_tilt ≥ 0.98033, val_db ≥ 0.97331, her dilimde mAP50 ≥ 0.990.
  * RNG: `np.random.default_rng` çağrısı sürücüde TOHUM 0'lı TEK bir Generator'a sarılır; Generator durumu
    durum.json'a yazılır, böylece süreçler arası (her şef çağrısı ayrı süreç) akış kesintisiz ve tekrarlanabilir.
    (Her çağrıda yeniden tohum-0 vermek her adımda AYNI maske ve gürültü vektörünü üretirdi → yozlaşmış GA.)
  * Geri besleme ZORUNLU: önceki bütün mutasyonların uygunluğu (geçerli moda göre) bilinmeden yeni mutasyon önerilmez.
  * Teknik arıza (§4.1(c)): rc≠0/NaN → aynı politika aynı seed ile BİR kez yeniden istenir; ikinci arıza → uygunluk 0.
  * Bilgi akışı (§10): sürücü yalnız kendi koşumlarının (varyant öneki) sonuçlarını ve B0 s1 satırını okur; başka
    kolların .done/metrics dosyalarını AÇMAZ (config.json'a bakıp süzer); onay/test yolları k4_ortak.okuma_izni ile
    reddedilir.

Alt komutlar (orkestrasyon README.md'de):
  surucu.py baslat                         # durum.json + B0 geçmiş satırı (bir kez)
  surucu.py oner --kuyruk <ad> [--yaz]     # sıradaki koşum isteği(leri): eksik seed / yeniden koşum / yeni mutasyon
  surucu.py oku                            # tamamlanan B2 koşumlarını okur → uygunluk → Tuner geçmişi
  surucu.py mod --mod A|B                  # şefin §6.2 mod kararı (yalnız karar; σ̂_Δ bileşenleri verilmez)
  surucu.py durum                          # B2'nin kendi tablosu
Ortak seçenekler: --durum-dizini (vars. varyantlar/B2_tune) --varyant-onek (vars. B2_tune_m) --rejim proxy|duman

ÇALIŞMA 2 (Ç2, Ek C — deney-gelistirici, 2026-10-10): `surucu.py --calisma d2k <alt komut>` = --durum-dizini
varyantlar/B2_tune_d2k --varyant-onek B2_tune_d2k_m --rejim d2k. Tohum 0 (yeni Generator akışı), geçmişin 1. satırı
B0 d2k s1 (sonuclar/d2k-esikler.json), uygunluk Ç2 B0 değerleri ve Ç2 korumalarıyla (eşik dosyasının durum.json'daki
anlık görüntüsü; dosya sonradan değişirse sürücü DURUR), mod "B" SABİT (baslat'ta), en çok 6 mutasyon, satırlar
rejim d2k (D2K_KURAL, 60 dk). Ç1 durumu (varyantlar/B2_tune/) bu kipte hiç açılmaz.

ÇALIŞMA 3 (Ç3, Ek E §3.1 — deney-gelistirici, 2026-10-11): `surucu.py --calisma d2kb <alt komut>` = --durum-dizini
varyantlar/B2_tune_d2kb --varyant-onek B2_tune_d2kb_m --rejim d2kb. TOHUM 1 (durum.json "tohum"; Generator PCG64(1)),
geçmişin 1. satırı B0 d2kb s1 (sonuclar/d2kb-esikler.json), uygunluk Ç3 B0 değerleri ve korumalarıyla (eşik dosyası
anlık görüntüsü; değişirse DUR), mod B SABİT, en çok 6 mutasyon, satırlar rejim d2kb. Ç1/Ç2 durumları açılmaz.
Ç1/Ç2 davranışı değişmedi: Generator tohumu durum.json'daki "tohum"dan okunur (Ç1/Ç2 durumlarında 0).

ÇALIŞMA 4 (Ç4, Ek F §5.1 — deney-gelistirici, 2026-10-12): `surucu.py --calisma c4 <alt komut>` = --durum-dizini
varyantlar/B2_tune_c4 --varyant-onek B2_tune_c4_m --rejim c4. TOHUM 2, uzay arama_uzayi/3 (32 boyut; close_mosaic
[0,25]; A3' ile AYNI sözlük AU.ortak_uzay_sozlugu), mod B SABİT, en çok 6 mutasyon. Geçmiş: satır 1 = B0 (uygunluk
S_genis(B0,1)), satır 2 = ortak başlangıç m04 (Ç1 B2_tune_m04 politikası; uygunluk S_genis(B0,1) + Δ̄_T(m04) ×
1[§3 korumaları], s1+s2 c4-esikler.json'dan). Uygunluk = (S_genis(B0,1) + Δ̄_T) × 1[Ek F §3 korumaları] (Ç1 §6.2
biçimi, S_genis ile). Eşik dosyası (sonuclar/c4-esikler.json) anlık görüntüsü durum.json'da; değişirse DUR. Ek F mühürü
(.sha256) yoksa DUR. Ç1–Ç3 durumları açılmaz; durum.json'da `surum`/`ek_satirlar` yoksa eski yol (uzay/2, tek geçmiş satırı).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import types
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BURASI = Path(__file__).resolve().parent
WS = BURASI.parents[1]
sys.path.insert(0, str(WS / "scripts"))
sys.path.insert(0, str(WS / "varyantlar" / "_ortak"))
import k4_ortak as O  # noqa: E402
import arama_uzayi as AU  # noqa: E402

ROL = "B2"
V2 = O.V2
N_MUT = 9          # Tuner._mutate(n=9, sigma=0.2) — §7.2
SIGMA = 0.2
TOHUM = 0
OLCUM_MUTASYONLARI = (1, 2)   # §6.2: B2'de mutasyon 1 ve 2 s1 + s2 ile koşulur (eşleştirilmiş SD ölçümü)
MAKS_MUTASYON = {None: O.N_MOD["A"] - 1, "A": O.N_MOD["A"] - 1, "B": O.N_MOD["B"] - 1}  # 8 / 6 (B0 dahil N)


class SurucuHatasi(RuntimeError):
    pass


# ───────────── durum ─────────────
class Durum:
    def __init__(self, dizin: Path, varyant_onek: str = "B2_tune_m", rejim: str = "proxy"):
        self.dizin = Path(dizin)
        self.yol = self.dizin / "durum.json"
        self.tune_dizini = self.dizin / "tune"
        self.tune_file = self.tune_dizini / "tune_results.ndjson"
        self.onek = varyant_onek
        self.rejim = rejim
        self.d: dict = {}

    def var_mi(self) -> bool:
        return self.yol.exists()

    def yukle(self):
        if not self.yol.exists():
            raise SurucuHatasi(f"durum yok: {self.yol} — önce `baslat`")
        self.d = O.guvenli_oku_json(self.yol, ROL)
        if self.d.get("varyant_onek") != self.onek or self.d.get("rejim") != self.rejim:
            raise SurucuHatasi(f"durum dizini başka ayarla kurulmuş: onek={self.d.get('varyant_onek')} "
                               f"rejim={self.d.get('rejim')}")
        return self

    def kaydet(self):
        O.atomik_json(self.yol, self.d)
        self._tune_yaz()

    # Tuner geçmişi: B0 satırı + uygunluğu bilinen mutasyonlar (sıra = mutasyon sırası)
    def _tune_yaz(self):
        self.tune_dizini.mkdir(parents=True, exist_ok=True)
        satirlar = [self.d["b0"]["tune_satiri"]] + list(self.d.get("ek_satirlar") or [])  # (Ç4) satır 2 = m04
        for i, m in enumerate(self.d["mutasyonlar"], start=len(satirlar) + 1):
            if m.get("uygunluk") is not None:
                satirlar.append({"iteration": i, "fitness": m["uygunluk"], "hyperparameters": m["hyp"],
                                 "datasets": {"proxy": {"fitness": m["uygunluk"], "delta_T": m.get("delta_T")}},
                                 "_varyant": m["varyant"]})
        tmp = self.tune_file.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in satirlar), encoding="utf-8")
        tmp.replace(self.tune_file)

    def mutasyon(self, j: int) -> dict:
        return self.d["mutasyonlar"][j - 1]


# ───────────── uygunluk (saf fonksiyon; test edilir) ─────────────
def tarama_seedleri(mod) -> tuple:
    return O.TARAMA_SEEDLERI["B" if mod == "B" else "A"]


def gerekli_seedler(j: int, mod) -> tuple:
    s = set(tarama_seedleri(mod))
    if j in OLCUM_MUTASYONLARI:
        s |= {1, 2}
    return tuple(sorted(s))


def koruma_gecti(metrikler: list[dict], koruma_alt: dict = None, map50_alt: dict = None) -> tuple[bool, list[str]]:
    """§3 tarama korumaları: seed ortalamasına uygulanır. Eşitlik = geçer (sınırın ALTI ihlal).
    (Ç2, Ek C) koruma_alt / map50_alt verilirse (d2k-esikler.json) onlar; verilmezse Ç1 §3 sabitleri."""
    ihlal = []
    for k, alt in (koruma_alt or O.KORUMA_ALT).items():
        ort = sum(float(m[k]) for m in metrikler) / len(metrikler)
        if ort < alt:
            ihlal.append(f"{k} ort {ort:.5f} < {alt}")
    for k in O.MAP50_ANAHTARLARI:
        ort = sum(float(m[k]) for m in metrikler) / len(metrikler)
        alt = O.MAP50_ALT if map50_alt is None else map50_alt[k]
        if ort < alt:
            ihlal.append(f"{k} ort {ort:.4f} < {alt}")
    return (not ihlal), ihlal


def uygunluk_hesapla(sonuclar: dict, mod, s_bh_b0: dict = None, koruma_alt: dict = None,
                     map50_alt: dict = None) -> dict:
    """sonuclar: {seed(int): {"durum": TAMAM|ARIZA|OLDU_TEKNIK|MEKANIK, "metrics": {...}}}.
    → {"uygunluk": float|None, "delta_T": float|None, "neden": str}. None = henüz hesaplanamaz (eksik seed)."""
    b0 = s_bh_b0 or O.S_BH_B0
    S = tarama_seedleri(mod)
    if any((sonuclar.get(s) or {}).get("durum") == "MEKANIK" for s in S):
        return {"uygunluk": None, "delta_T": None, "neden": "MEKANİK kapı ihlali — şef incelemesi gerekir"}
    if any((sonuclar.get(s) or {}).get("durum") == "OLDU_TEKNIK" for s in S):
        return {"uygunluk": 0.0, "delta_T": None, "neden": "iki teknik arıza (§4.1(c)) → uygunluk 0"}
    if not all((sonuclar.get(s) or {}).get("durum") == "TAMAM" for s in S):
        return {"uygunluk": None, "delta_T": None, "neden": f"tarama seed'leri {S} tamamlanmadı"}
    ms = [sonuclar[s]["metrics"] for s in S]
    deltalar = [O.s_bh(m) - b0[s] for s in S for m in [sonuclar[s]["metrics"]]]
    dT = sum(deltalar) / len(deltalar)
    ok, ihlal = koruma_gecti(ms, koruma_alt, map50_alt)
    if not ok:
        return {"uygunluk": 0.0, "delta_T": dT, "neden": "koruma ihlali: " + "; ".join(ihlal)}
    return {"uygunluk": b0[1] + dT, "delta_T": dT, "neden": "ok"}


# ───────────── Tuner._mutate (gerçek) ─────────────
def _tuner(durum: Durum):
    from ultralytics.engine.tuner import Tuner

    t = object.__new__(Tuner)  # __init__ ağırlık yükler + dizin açar; _mutate yalnız aşağıdaki alanları kullanır
    surum = durum.d.get("surum", V2)  # (Ç4) uzay/3; Ç1–Ç3 durumları uzay/2 (değişmedi)
    t.space = AU.ortak_uzay_sozlugu(surum) if surum == AU.SURUM_3 else AU.tune_uzayi(surum, ek_aug_dahil=True)
    t.args = types.SimpleNamespace(**AU.tune_varsayilan(surum, ek_aug_dahil=True))
    t.mongodb = None
    t.tune_dir = durum.tune_dizini
    t.tune_file = durum.tune_file
    t.prefix = "Tuner: "
    return t


def gercek_mutate(durum: Durum) -> dict:
    """Kurulu ultralytics Tuner._mutate(n=9, sigma=0.2); np.random.default_rng → kalıcı tohum-0 Generator."""
    import numpy as np
    from ultralytics.engine import tuner as TM

    g = np.random.Generator(np.random.PCG64(int(durum.d.get("tohum", TOHUM))))  # (Ç3) Ç1/Ç2 durumunda 0
    if durum.d.get("rng_durumu"):
        g.bit_generator.state = durum.d["rng_durumu"]
    orj = TM.np.random.default_rng
    TM.np.random.default_rng = lambda *a, **k: g
    try:
        durum._tune_yaz()
        hyp = TM.Tuner._mutate(_tuner(durum), n=N_MUT, sigma=SIGMA)
    finally:
        TM.np.random.default_rng = orj
    durum.d["rng_durumu"] = g.bit_generator.state
    return {k: (int(v) if isinstance(v, (int,)) and not isinstance(v, bool) else float(v)) for k, v in hyp.items()}


# ───────────── Ç2 (d2k) eşik bağlamı (Ç2, Ek C — deney-gelistirici, 2026-10-10) ─────────────
def _esik_cekirdek_sha(E: dict) -> str:
    return O.sha256_metin(json.dumps({k: v for k, v in E.items() if k not in ("zaman", "kod_sha256")},
                                     ensure_ascii=False, sort_keys=True))


def d2kb_esik_oku() -> dict:
    """(Ç3, Ek E) sonuclar/d2kb-esikler.json — Ek E sha256 ile."""
    yol = O.D2KB_ESIK_YOLU
    if not yol.exists():
        raise SurucuHatasi(f"{yol} yok — önce P0 + `k4_karar.py --calisma d2kb esikler`")
    E = O.guvenli_oku_json(yol, ROL)
    if E.get("ek_e_sha256") != O.EK_E_SHA256 or E.get("calisma") != "d2kb":
        raise SurucuHatasi(f"{yol}: Ek E sha256/çalışma uyuşmuyor")
    return E


def _esik_oku(rejim: str) -> dict:
    if rejim == "c4":  # (Ç4, Ek F)
        return c4_esik_oku()
    return d2kb_esik_oku() if rejim == "d2kb" else d2k_esik_oku()


def d2k_esik_oku() -> dict:
    yol = O.D2K_ESIK_YOLU
    if not yol.exists():
        raise SurucuHatasi(f"{yol} yok — önce P0 + `k4_karar.py --calisma d2k esikler`")
    E = O.guvenli_oku_json(yol, ROL)
    if E.get("ek_c_sha256") != O.EK_C_SHA256:
        raise SurucuHatasi(f"{yol}: Ek C sha256 uyuşmuyor")
    return E


def _b0_baglami(durum: Durum) -> dict:
    """uygunluk_hesapla'ya verilecek B0/koruma bağlamı: Ç1'de boş (§1/§3 sabitleri), d2k'da durum.json anlık görüntüsü."""
    if durum.rejim not in ("d2k", "d2kb"):
        return {}
    e = durum.d["esikler"]
    return {"s_bh_b0": {int(s): float(v) for s, v in e["S_bh"].items()}, "koruma_alt": e["koruma_alt"],
            "map50_alt": e["map50_alt"]}


def _d2k_esik_degismedi(durum: Durum):
    E = _esik_oku(durum.rejim)
    if _esik_cekirdek_sha(E) != durum.d["esikler"]["cekirdek_sha256"]:
        raise SurucuHatasi(f"{durum.rejim}-esikler.json B2 durumu kurulduktan sonra "
                           f"DEĞİŞTİ — sürücü durdu (M1, şef incelemesi)")


# ───────────── alt komutlar ─────────────
def baslat(durum: Durum, zorla: bool = False, runs: Path | None = None) -> dict:
    # (Ç2, Ek C — deney-gelistirici, 2026-10-10) runs varsayılanı çağrı anında O.RUNS (eskiden içe-aktarma anında
    # bağlanıyordu; üretimde aynı yol, yalnız yamalı test ortamında fark eder).
    runs = O.RUNS if runs is None else runs
    if durum.var_mi() and not zorla:
        raise SurucuHatasi(f"durum zaten var: {durum.yol} (yeniden başlatma geçmişi siler → --zorla)")
    if durum.rejim == "d2k":
        return _baslat_d2k(durum, runs)
    if durum.rejim == "d2kb":  # (Ç3, Ek E §3.1)
        return _baslat_d2kb(durum, runs)
    if durum.rejim == "c4":  # (Ç4, Ek F §5.1)
        return _baslat_c4(durum)
    b0_run = O.B0_PROXY_RUNLAR[1]
    done = Path(runs) / b0_run / ".done"
    s_b0 = O.S_BH_B0[1]
    dogrulama = "run bulunamadı (§1 sabiti kullanıldı)"
    if done.exists():
        m = O.guvenli_oku_json(done, ROL).get("metrics") or {}
        ham = O.s_bh(m)
        if round(ham, 5) != s_b0:
            raise SurucuHatasi(f"B0 s1 S_bh {ham} §1 değeri {s_b0} ile uyuşmuyor")
        dogrulama = f"{b0_run} S_bh={ham:.8f} → 5 ondalık {s_b0} (§1) OK"
    hyp0 = AU.tune_varsayilan(V2, ek_aug_dahil=True)
    durum.d = {"_aciklama": "B2 sürücü durumu (varyantlar/B2_tune/surucu.py). Elle düzenleme.",
               "olusturma": O.simdi(), "surum": V2, "operator": f"ultralytics Tuner._mutate(n={N_MUT}, sigma={SIGMA})",
               "tohum": TOHUM, "rng_durumu": None, "varyant_onek": durum.onek, "rejim": durum.rejim, "mod": None,
               "b0": {"run_id": b0_run, "S_bh": s_b0, "dogrulama": dogrulama,
                      "tune_satiri": {"iteration": 1, "fitness": s_b0, "hyperparameters": hyp0,
                                      "datasets": {"proxy": {"fitness": s_b0, "S_bh": s_b0}}, "_varyant": "B0"}},
               "mutasyonlar": [], "gunluk": [f"{O.simdi()} baslat: {dogrulama}"]}
    durum.kaydet()
    return durum.d


def _baslat_d2k(durum: Durum, runs: Path) -> dict:
    """(Ç2, Ek C §3) Yeni durum: tohum 0, geçmiş 1. satır = B0 d2k s1 (d2k-esikler.json; run .done ile sınanır), mod B."""
    E = d2k_esik_oku()
    if E["futility"]["karar"] != "DEVAM":
        raise SurucuHatasi(f"futility {E['futility']['karar']} (Ek C §2) — Ç2 B2 araması başlatılmaz")
    b0_run, s_b0 = E["b0_runlar"]["1"], float(E["S_bh"]["1"])
    done = Path(runs) / b0_run / ".done"
    if not done.exists():
        raise SurucuHatasi(f"B0 d2k s1 koşumu bulunamadı: {done}")
    ham = O.s_bh(O.guvenli_oku_json(done, ROL).get("metrics") or {})
    if abs(ham - s_b0) > 1e-12:
        raise SurucuHatasi(f"B0 d2k s1 S_bh {ham} eşik dosyasındaki {s_b0} ile uyuşmuyor")
    dogrulama = f"{b0_run} S_bh={ham:.8f} = d2k-esikler.json S_bh[1] OK"
    hyp0 = AU.tune_varsayilan(V2, ek_aug_dahil=True)
    durum.d = {"_aciklama": "B2 sürücü durumu — Ç2 D2k (varyantlar/B2_tune/surucu.py --calisma d2k; Ek C §3). "
                            "Elle düzenleme.",
               "olusturma": O.simdi(), "surum": V2, "operator": f"ultralytics Tuner._mutate(n={N_MUT}, sigma={SIGMA})",
               "tohum": TOHUM, "rng_durumu": None, "varyant_onek": durum.onek, "rejim": durum.rejim, "mod": O.D2K_MOD,
               "calisma": "d2k",
               "esikler": {"kaynak": O._p(O.D2K_ESIK_YOLU), "cekirdek_sha256": _esik_cekirdek_sha(E),
                           "S_bh": E["S_bh"], "koruma_alt": E["koruma_alt"], "map50_alt": E["map50_alt"]},
               "b0": {"run_id": b0_run, "S_bh": s_b0, "dogrulama": dogrulama,
                      "tune_satiri": {"iteration": 1, "fitness": s_b0, "hyperparameters": hyp0,
                                      "datasets": {"d2k": {"fitness": s_b0, "S_bh": s_b0}}, "_varyant": "B0"}},
               "mutasyonlar": [], "gunluk": [f"{O.simdi()} baslat (Ç2 d2k, mod B SABİT): {dogrulama}"]}
    durum.kaydet()
    return durum.d


TOHUM_D2KB = 1  # Ek E §3.1


def _baslat_d2kb(durum: Durum, runs: Path) -> dict:
    """(Ç3, Ek E §3.1) Yeni durum: TOHUM 1, geçmiş 1. satır = B0 d2kb s1 (d2kb-esikler.json; run .done ile sınanır),
    mod B. _baslat_d2k ile aynı yapı; yalnız eşik dosyası, tohum ve etiketler Ç3."""
    E = d2kb_esik_oku()
    if E["futility"]["karar"] != "DEVAM":
        raise SurucuHatasi(f"futility {E['futility']['karar']} (Ek E §2) — Ç3 B2 araması başlatılmaz")
    b0_run, s_b0 = E["b0_runlar"]["1"], float(E["S_bh"]["1"])
    done = Path(runs) / b0_run / ".done"
    if not done.exists():
        raise SurucuHatasi(f"B0 d2kb s1 koşumu bulunamadı: {done}")
    ham = O.s_bh(O.guvenli_oku_json(done, ROL).get("metrics") or {})
    if abs(ham - s_b0) > 1e-12:
        raise SurucuHatasi(f"B0 d2kb s1 S_bh {ham} eşik dosyasındaki {s_b0} ile uyuşmuyor")
    dogrulama = f"{b0_run} S_bh={ham:.8f} = d2kb-esikler.json S_bh[1] OK"
    hyp0 = AU.tune_varsayilan(V2, ek_aug_dahil=True)
    durum.d = {"_aciklama": "B2 sürücü durumu — Ç3 D2k-b (varyantlar/B2_tune/surucu.py --calisma d2kb; Ek E §3.1). "
                            "Elle düzenleme.",
               "olusturma": O.simdi(), "surum": V2, "operator": f"ultralytics Tuner._mutate(n={N_MUT}, sigma={SIGMA})",
               "tohum": TOHUM_D2KB, "rng_durumu": None, "varyant_onek": durum.onek, "rejim": durum.rejim,
               "mod": O.D2KB_MOD, "calisma": "d2kb",
               "esikler": {"kaynak": O._p(O.D2KB_ESIK_YOLU), "cekirdek_sha256": _esik_cekirdek_sha(E),
                           "S_bh": E["S_bh"], "koruma_alt": E["koruma_alt"], "map50_alt": E["map50_alt"]},
               "b0": {"run_id": b0_run, "S_bh": s_b0, "dogrulama": dogrulama,
                      "tune_satiri": {"iteration": 1, "fitness": s_b0, "hyperparameters": hyp0,
                                      "datasets": {"d2kb": {"fitness": s_b0, "S_bh": s_b0}}, "_varyant": "B0"}},
               "mutasyonlar": [], "gunluk": [f"{O.simdi()} baslat (Ç3 d2kb, tohum {TOHUM_D2KB}, mod B SABİT): "
                                             f"{dogrulama}"]}
    durum.kaydet()
    return durum.d


def _sonuc_durumu(m: dict, s: int) -> dict:
    return (m.get("sonuclar") or {}).get(str(s)) or {}


def _istek_bekliyor(m: dict, s: int) -> bool:
    """Seed s için kuyruğa yazılmış ama sonucu okunmamış istek var mı."""
    ist = [x for x in m.get("istekler", []) if int(x["seed"]) == s]
    sd = _sonuc_durumu(m, s).get("durum")
    if sd in ("TAMAM", "OLDU_TEKNIK", "MEKANIK"):
        return False
    n_ariza = int(_sonuc_durumu(m, s).get("ariza", 0))
    return len(ist) > n_ariza


def _uygunluklari_guncelle(durum: Durum):
    for m in durum.d["mutasyonlar"]:
        sonuc = {int(s): v for s, v in (m.get("sonuclar") or {}).items()}
        if durum.rejim == "c4":  # (Ç4, Ek F §5.1) S_genis × Ek F §3 korumaları
            u = uygunluk_hesapla_c4(sonuc, durum.d["esikler"])
        else:
            u = uygunluk_hesapla(sonuc, durum.d.get("mod"), **_b0_baglami(durum))
        m["uygunluk"], m["delta_T"], m["uygunluk_neden"] = u["uygunluk"], u["delta_T"], u["neden"]


def _politika_yaz(durum: Durum, j: int, hyp: dict) -> dict:
    ad = f"{durum.onek}{j:02d}"
    yol = durum.dizin / f"politika_m{j:02d}.json"
    icerik = AU.tune_politika_dosyasi(hyp, durum.d.get("surum", V2),
                                      aciklama=f"B2 Tuner._mutate m{j:02d} (n={N_MUT}, sigma={SIGMA}, "
                                               f"tohum {durum.d.get('tohum', TOHUM)}; geri beslemeli)"
                                      + (" — Ç2 D2k (Ek C §3)" if durum.rejim == "d2k" else "")
                                      + (" — Ç3 D2k-b (Ek E §3.1)" if durum.rejim == "d2kb" else "")
                                      + (" — Ç4 B2' (Ek F §5.1; uzay/3, ortak m04 başlangıcı)" if durum.rejim == "c4"
                                         else ""))
    if yol.exists():
        raise SurucuHatasi(f"politika dosyası zaten var (üzerine yazılmaz): {yol}")
    yol.write_text(json.dumps(icerik, ensure_ascii=False, indent=2), encoding="utf-8")
    sha = O.sha256_dosya(yol)
    yol.with_name(yol.name + ".sha256").write_text(f"{sha}  {yol.name}\n", encoding="utf-8")
    return {"varyant": ad, "politika": O._p(yol), "sha256": sha, "ek_aug_gerek": AU.ek_aug_etkin(icerik["_ek_aug"]),
            "beklenen_etkin": O.politika_beklenen_etkin(icerik), "ozet": AU.politika_ozeti(icerik["_politika"])}


def _politika_kaydet(bilgi: dict, kayit_yolu: Path):
    kayit = json.loads(kayit_yolu.read_text(encoding="utf-8")) if kayit_yolu.exists() else {"politikalar": {}}
    yol = Path(bilgi["politika"])
    rel = O._p(yol.relative_to(O.WS)) if O.WS in yol.resolve().parents else O._p(yol)
    kayit.setdefault("politikalar", {})[bilgi["varyant"]] = {
        "kol": "B2" if not bilgi["varyant"].startswith("k4_duman_") else "B2_duman", "yol": rel, "sha256": bilgi["sha256"], "ek_aug_gerek": bilgi["ek_aug_gerek"],
        "beklenen_etkin": bilgi["beklenen_etkin"], "ozet": bilgi["ozet"], "uretim": O.simdi()}
    O.atomik_json(kayit_yolu, kayit)


def _satir(durum: Durum, m: dict, seed: int, neden: str) -> dict:
    komut = O.ortak_komut(seed, aug_json=m["politika"], ek_aug=m["ek_aug_gerek"], rejim=durum.rejim)
    ebeveyn = O.B0_PROXY_RUNLAR[1]
    if durum.rejim == "duman":
        kural, zs, asama = O.DUMAN_KURAL, O.DUMAN_ZAMAN_DK, 1
    elif durum.rejim == "d2k":  # (Ç2, Ek C)
        kural, zs, asama, ebeveyn = O.D2K_KURAL, O.D2K_ZAMAN_DK, 2, durum.d["b0"]["run_id"]
    elif durum.rejim == "d2kb":  # (Ç3, Ek E)
        kural, zs, asama, ebeveyn = O.D2KB_KURAL, O.D2KB_ZAMAN_DK, 2, durum.d["b0"]["run_id"]
    elif durum.rejim == "c4":  # (Ç4, Ek F §6.1)
        kural, zs, asama, ebeveyn = O.C4_KURAL, O.C4_ZAMAN_DK, 2, durum.d["b0"]["run_id"]
    else:
        kural, zs, asama = O.PROXY_KURAL, O.PROXY_ZAMAN_DK, 2
    return O.kuyruk_satiri(m["varyant"], seed, komut, etiket=f"B2 Tuner._mutate {m['varyant']} s{seed} ({neden})",
                           hipotez="B2", ebeveyn=ebeveyn, asama=asama, zaman_siniri_dk=zs, kural=kural)


def oner(durum: Durum, kuyruk: str, kayit_yolu: Path = O.POLITIKA_KAYDI, yalniz_seedler=None) -> list[dict]:
    """Sıradaki koşum istek(ler)i. Öncelik: (1) yeniden koşum (tek teknik arıza) / eksik seed (ör. Mod B'ye geçince
    s2) — yalnız ESKİ mutasyonlar; (2) hepsinin uygunluğu biliniyorsa YENİ mutasyon (gerçek Tuner._mutate).
    Bekleyen (kuyruğa yazılmış, okunmamış) istek varsa ve uygunluk bilinmiyorsa SurucuHatasi (geri besleme zorunlu)."""
    if durum.rejim in ("d2k", "d2kb", "c4"):
        _d2k_esik_degismedi(durum)
    _uygunluklari_guncelle(durum)
    mod = durum.d.get("mod")
    satirlar = []
    for j, m in enumerate(durum.d["mutasyonlar"], start=1):
        if m.get("uygunluk") is None and any(_sonuc_durumu(m, s).get("durum") == "MEKANIK"
                                             for s in gerekli_seedler(j, mod)):
            raise SurucuHatasi(f"{m['varyant']}: mekanik kapı ihlali — şef incelemeden B2 ilerlemez")
        for s in (gerekli_seedler(j, mod) if durum.rejim != "duman" else
                  tuple(sorted({int(x["seed"]) for x in m.get("istekler", [])}))):
            sd = _sonuc_durumu(m, s)
            if sd.get("durum") in ("TAMAM", "OLDU_TEKNIK"):
                continue
            if _istek_bekliyor(m, s):
                continue
            neden = "yeniden koşum (1. teknik arıza, §4.1(c))" if sd.get("durum") == "ARIZA" else "eksik seed"
            satirlar.append(_satir(durum, m, s, neden))
            m.setdefault("istekler", []).append({"seed": s, "kuyruk": kuyruk, "zaman": O.simdi(), "neden": neden})
    if satirlar:
        durum.d["gunluk"].append(f"{O.simdi()} oner → {kuyruk}: " + ", ".join(f"{x['varyant']}/s{x['seed']}"
                                                                         for x in satirlar))
        durum.kaydet()
        return satirlar
    bilinmeyen = [m["varyant"] for m in durum.d["mutasyonlar"] if m.get("uygunluk") is None]
    if bilinmeyen:
        raise SurucuHatasi(f"geri besleme bekleniyor: {bilinmeyen} uygunluğu bilinmiyor (koşumlar bitince `oku`)")
    j = len(durum.d["mutasyonlar"]) + 1
    if j > MAKS_MUTASYON[mod]:
        raise SurucuHatasi(f"bütçe doldu: mod {mod or '(karar yok)'} için en çok {MAKS_MUTASYON[mod]} mutasyon (§6.2)")
    hyp = gercek_mutate(durum)
    bilgi = _politika_yaz(durum, j, hyp)
    m = {"j": j, "varyant": bilgi["varyant"], "hyp": hyp, "politika": bilgi["politika"], "sha256": bilgi["sha256"],
         "ek_aug_gerek": bilgi["ek_aug_gerek"], "beklenen_etkin": bilgi["beklenen_etkin"], "ozet": bilgi["ozet"],
         "onerilme": O.simdi(), "gecmis_uzunlugu": 1 + j - 1, "istekler": [], "sonuclar": {}, "uygunluk": None}
    durum.d["mutasyonlar"].append(m)
    _politika_kaydet(bilgi, kayit_yolu)
    seedler = gerekli_seedler(j, mod)
    if yalniz_seedler is not None:  # YALNIZ duman sandığı (rejim duman): kısaltılmış istek
        if durum.rejim != "duman":
            raise SurucuHatasi("yalniz_seedler yalnız duman rejiminde kullanılabilir (proxy'de §6.2 seed kuralı)")
        seedler = tuple(x for x in seedler if x in set(yalniz_seedler))
    for s in seedler:
        satirlar.append(_satir(durum, m, s, "yeni mutasyon"))
        m["istekler"].append({"seed": s, "kuyruk": kuyruk, "zaman": O.simdi(), "neden": "yeni mutasyon"})
    durum.d["gunluk"].append(f"{O.simdi()} oner → {kuyruk}: yeni {m['varyant']} seed'ler "
                             f"{[x['seed'] for x in satirlar]} ({bilgi['ozet'][:120]})")
    durum.kaydet()
    return satirlar


def oku(durum: Durum, runs: Path = O.RUNS, kayit_yolu: Path = O.POLITIKA_KAYDI) -> list[str]:
    """Bekleyen isteklerin koşumlarını okur (yalnız kendi varyantları; diğer kolların sonuç dosyası açılmaz)."""
    import k4_mekanik_kapi as MK

    if durum.rejim in ("d2k", "d2kb", "c4"):
        _d2k_esik_degismedi(durum)
    adlar = {m["varyant"]: m for m in durum.d["mutasyonlar"]}
    K = O.kosumlari_tara(Path(runs), ROL, cfg_suzgec=lambda c: c.get("varyant") in adlar)
    if durum.rejim == "d2k":  # (Ç2, Ek C) yalnız d2k rejimli koşumlar; M8 alt küme referansı (B0 d2k)
        K = [k for k in K if k["rejim"] == "d2k"]
        ref = MK.d2k_alt_kume_ref(Path(runs), "sef")
    refb = {}
    if durum.rejim == "d2kb":  # (Ç3, Ek E) yalnız d2kb rejimli koşumlar; M8 = ilk B0 d2kb + Ç2'den farklı
        K = [k for k in K if k["rejim"] == "d2kb"]
        refb = MK.alt_kume_refleri("d2kb", Path(runs), "sef")
    if durum.rejim == "c4":  # (Ç4, Ek F) yalnız c4 rejimli koşumlar; M9 kosum_denetle içinde
        K = [k for k in K if k["rejim"] == "c4"]
    zorunlu = O.C4_ZORUNLU_METRIKLER if durum.rejim == "c4" else O.ZORUNLU_METRIKLER
    kayit = json.loads(kayit_yolu.read_text(encoding="utf-8")) if kayit_yolu.exists() else None
    olaylar = []
    for v, m in adlar.items():
        for s in sorted({int(x["seed"]) for x in m.get("istekler", [])}):
            denemeler = [k for k in K if k["varyant"] == v and k["seed"] == s and k["bitti"]]
            ariza, sonuc = 0, None
            for k in denemeler:  # başlangıç sırasıyla; İLK başarılı deneme kullanılır
                ok, neden = O.basarili_mi(k)
                if not ok:
                    ariza += 1
                    if ariza >= 2:
                        sonuc = {"durum": "OLDU_TEKNIK", "ariza": ariza, "run_id": k["run_id"], "neden": neden}
                        break
                    continue
                ihlal = (MK.kosum_denetle(k, kayit, None, ROL, alt_kume_ref=ref) if durum.rejim == "d2k"
                         else MK.kosum_denetle(k, kayit, None, ROL, **refb) if durum.rejim == "d2kb"
                         else MK.kosum_denetle(k, kayit, None, ROL))
                if ihlal:
                    sonuc = {"durum": "MEKANIK", "ariza": ariza, "run_id": k["run_id"], "ihlal": ihlal}
                else:
                    mm = {x: float(k["metrics"][x]) for x in zorunlu}
                    sonuc = {"durum": "TAMAM", "ariza": ariza, "run_id": k["run_id"], "metrics": mm,
                             "S_bh": O.s_bh(mm), "sure_sn": k["metrics"].get("toplam_sn")}
                    if durum.rejim == "c4":
                        sonuc["S_genis"] = O.s_genis(mm, tuple(durum.d["esikler"]["dilimler"]))
                break
            if sonuc is None and ariza:
                sonuc = {"durum": "ARIZA", "ariza": ariza, "run_id": denemeler[-1]["run_id"]}
            if sonuc is None:
                continue
            eski = (m.get("sonuclar") or {}).get(str(s))
            if eski != sonuc:
                m.setdefault("sonuclar", {})[str(s)] = sonuc
                olaylar.append(f"{v}/s{s}: {sonuc['durum']}" + (f" S_bh={sonuc['S_bh']:.5f}" if "S_bh" in sonuc else ""))
    _uygunluklari_guncelle(durum)
    if olaylar:
        durum.d["gunluk"].append(f"{O.simdi()} oku: " + "; ".join(olaylar))
    durum.kaydet()
    return olaylar


def mod_ayarla(durum: Durum, mod: str):
    if mod not in ("A", "B"):
        raise SurucuHatasi("mod A ya da B")
    if durum.d.get("mod") not in (None, mod):
        raise SurucuHatasi(f"mod zaten {durum.d['mod']} — ön-kayıtlı karar değiştirilmez"
                           + (" (Ç2: Mod B SABİT, Ek C §2)" if durum.rejim == "d2k" else "")
                           + (" (Ç3: Mod B SABİT, Ek E §2)" if durum.rejim == "d2kb" else "")
                           + (" (Ç4: Mod B SABİT, Ek F §1.1)" if durum.rejim == "c4" else ""))
    durum.d["mod"] = mod
    _uygunluklari_guncelle(durum)
    durum.d["gunluk"].append(f"{O.simdi()} mod {mod} (şef kararı, §6.2)")
    durum.kaydet()


def tablo(durum: Durum) -> str:
    if durum.rejim == "c4":
        return tablo_c4(durum)
    L = [f"B2 sürücü · {durum.d['surum']} · {durum.d['operator']} · tohum {durum.d['tohum']} · mod "
         f"{durum.d.get('mod') or '(karar yok → s1)'} · rejim {durum.rejim}",
         f"{'j':>2} {'varyant':<18} {'s1':>9} {'s2':>9} {'uygunluk':>9}  neden"]
    L.append(f"{0:>2} {'B0 (geçmiş 1)':<18} {durum.d['b0']['S_bh']:>9.5f} {'':>9} {durum.d['b0']['S_bh']:>9.5f}  §1")
    for m in durum.d["mutasyonlar"]:
        h = []
        for s in (1, 2):
            sd = _sonuc_durumu(m, s)
            h.append(f"{sd['S_bh']:.5f}" if "S_bh" in sd else (sd.get("durum") or ("istek" if _istek_bekliyor(m, s)
                                                                                    else "-")))
        u = m.get("uygunluk")
        L.append(f"{m['j']:>2} {m['varyant']:<18} {h[0]:>9} {h[1]:>9} {('%.5f' % u) if u is not None else '?':>9}  "
                 f"{m.get('uygunluk_neden', '')}")
    return "\n".join(L)


# ───────────── Ç4 (Ek F §5.1 — deney-gelistirici, 2026-10-12) ─────────────
def c4_esik_oku() -> dict:
    """sonuclar/c4-esikler.json (Ek F §4.1) — Ek F mühürü ile; futility DEVAM olmalı."""
    import k4_karar as KR

    sha = O.ek_f_dogrula()
    E = KR.c4_esik_oku()
    if E is None:
        raise SurucuHatasi(f"{O.C4_ESIK_YOLU} yok — önce P0 + `k4_karar.py --calisma c4 esikler`")
    if E.get("ek_f_sha256") != sha:
        raise SurucuHatasi("c4-esikler.json başka bir Ek F mühürüyle yazılmış (M1)")
    if E["futility"]["karar"] not in ("DEVAM", "DEVAM_4_DILIM"):
        raise SurucuHatasi(f"futility {E['futility']['karar']} (Ek F §4.2) — Ç4 B2' araması başlatılmaz")
    return E


def uygunluk_hesapla_c4(sonuclar: dict, e: dict) -> dict:
    """(Ç4) sonuclar: {seed: {"durum", "metrics"}}; e: durum.json eşik anlık görüntüsü. Uygunluk = S_genis(B0,1) + Δ̄_T
    (s1+s2, eşleştirilmiş) × 1[Ek F §3.1 korumaları]. None = henüz hesaplanamaz."""
    import k4_karar as KR

    S = O.C4_TARAMA_SEEDLERI
    if any((sonuclar.get(s) or {}).get("durum") == "MEKANIK" for s in S):
        return {"uygunluk": None, "delta_T": None, "neden": "MEKANİK kapı ihlali — şef incelemesi gerekir"}
    if any((sonuclar.get(s) or {}).get("durum") == "OLDU_TEKNIK" for s in S):
        return {"uygunluk": 0.0, "delta_T": None, "neden": "iki teknik arıza (§6.2(c)) → uygunluk 0"}
    if not all((sonuclar.get(s) or {}).get("durum") == "TAMAM" for s in S):
        return {"uygunluk": None, "delta_T": None, "neden": f"tarama seed'leri {S} tamamlanmadı"}
    ms = [sonuclar[s]["metrics"] for s in S]
    dl = [O.s_genis(sonuclar[s]["metrics"], tuple(e["dilimler"])) - float(e["S_genis_B0"][str(s)]) for s in S]
    dT = KR.sifir_kirp(sum(dl) / len(dl))
    kor = KR.c4_koruma(ms, e)
    taban = float(e["S_genis_B0"]["1"])
    if not kor["gecti"]:
        return {"uygunluk": 0.0, "delta_T": dT, "neden": "koruma ihlali: " + "; ".join(kor["ihlal"])}
    return {"uygunluk": taban + dT, "delta_T": dT, "neden": "ok"}


def _baslat_c4(durum: Durum) -> dict:
    """(Ç4, Ek F §5.1) Yeni durum: TOHUM 2, uzay/3, mod B; geçmiş satır 1 = B0, satır 2 = ortak başlangıç m04 (iki
    satır da c4-esikler.json'daki s1+s2 değerlendirmeleriyle; run .done'ı açılmaz — eşik dosyası P0'da doğrulandı)."""
    E = c4_esik_oku()
    if O.sha256_dosya(O.M04_POLITIKA) != O.M04_SHA256:
        raise SurucuHatasi(f"{O.M04_POLITIKA} sha256 ön-kayıttakinden farklı (şef kararı K2: Ç1 m04)")
    m04 = json.loads(O.M04_POLITIKA.read_text(encoding="utf-8"))
    S3 = AU.SURUM_3
    p_m04 = AU.b2_dosyasindan_politika(m04)
    hyp_m04 = {k: p_m04[k] for k in AU.ortak_uzay_sozlugu(S3)}
    e = {"kaynak": O._p(O.C4_ESIK_YOLU), "cekirdek_sha256": _esik_cekirdek_sha(E), "dilimler": E["dilimler"],
         "S_genis_B0": E["S_genis"]["B0"], "S_genis_m04": E["S_genis"]["m04"], "koruma_alt": E["koruma_alt"],
         "genel_val_alt": E["genel_val_alt"], "map50_alt": E["map50_alt"], "ek_f_sha256": E["ek_f_sha256"]}
    taban = float(E["S_genis"]["B0"]["1"])
    um = uygunluk_hesapla_c4({s: {"durum": "TAMAM", "metrics": E["m04_metrikler"][str(s)]}
                              for s in O.C4_TARAMA_SEEDLERI}, e)
    hyp0 = AU.tune_varsayilan(S3, ek_aug_dahil=True)
    b0_run = E["kaynak_runlar"]["B0"]["1"]
    durum.d = {"_aciklama": "B2' sürücü durumu — Ç4 (varyantlar/B2_tune/surucu.py --calisma c4; Ek F §5.1). Elle "
                            "düzenleme.",
               "olusturma": O.simdi(), "surum": S3, "operator": f"ultralytics Tuner._mutate(n={N_MUT}, sigma={SIGMA})",
               "tohum": O.C4_TOHUM_B2, "rng_durumu": None, "varyant_onek": durum.onek, "rejim": durum.rejim,
               "mod": O.C4_MOD, "calisma": "c4", "esikler": e,
               "b0": {"run_id": b0_run, "S_genis": taban, "dogrulama": f"c4-esikler.json S_genis[B0][1] = {taban:.8f}",
                      "tune_satiri": {"iteration": 1, "fitness": taban, "hyperparameters": hyp0,
                                      "datasets": {"c4": {"fitness": taban, "S_genis": taban}}, "_varyant": "B0"}},
               "m04": {"politika": O._p(O.M04_POLITIKA.relative_to(O.WS)), "sha256": O.M04_SHA256,
                       "run_id": E["kaynak_runlar"]["m04"], "uygunluk": um["uygunluk"], "delta_T": um["delta_T"],
                       "neden": um["neden"]},
               "ek_satirlar": [{"iteration": 2, "fitness": um["uygunluk"], "hyperparameters": hyp_m04,
                                "datasets": {"c4": {"fitness": um["uygunluk"], "delta_T": um["delta_T"]}},
                                "_varyant": "m04 (ortak başlangıç, Ç1 B2_tune_m04)"}],
               "mutasyonlar": [], "gunluk": [f"{O.simdi()} baslat (Ç4, tohum {O.C4_TOHUM_B2}, uzay/3, mod B SABİT): "
                                             f"B0 S_genis {taban:.5f}; m04 uygunluk {um['uygunluk']} ({um['neden']})"]}
    durum.kaydet()
    return durum.d


def tablo_c4(durum: Durum) -> str:
    L = [f"B2' sürücü (Ç4) · {durum.d['surum']} · {durum.d['operator']} · tohum {durum.d['tohum']} · mod "
         f"{durum.d.get('mod')}",
         f"{'j':>2} {'varyant':<20} {'s1':>9} {'s2':>9} {'uygunluk':>9}  neden"]
    L.append(f"{0:>2} {'B0 (geçmiş 1)':<20} {float(durum.d['esikler']['S_genis_B0']['1']):>9.5f} "
             f"{float(durum.d['esikler']['S_genis_B0']['2']):>9.5f} {durum.d['b0']['S_genis']:>9.5f}  S_genis")
    mm = durum.d["m04"]
    u = mm["uygunluk"]
    L.append(f"{0:>2} {'m04 (geçmiş 2)':<20} {float(durum.d['esikler']['S_genis_m04']['1']):>9.5f} "
             f"{float(durum.d['esikler']['S_genis_m04']['2']):>9.5f} {('%.5f' % u) if u is not None else '?':>9}  "
             f"{mm['neden']}")
    for m in durum.d["mutasyonlar"]:
        h = []
        for s in (1, 2):
            sd = _sonuc_durumu(m, s)
            h.append(f"{sd['S_genis']:.5f}" if "S_genis" in sd else (sd.get("durum") or ("istek" if _istek_bekliyor(m, s)
                                                                                          else "-")))
        u = m.get("uygunluk")
        L.append(f"{m['j']:>2} {m['varyant']:<20} {h[0]:>9} {h[1]:>9} {('%.5f' % u) if u is not None else '?':>9}  "
                 f"{m.get('uygunluk_neden', '')}")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--durum-dizini", default=str(BURASI))
    ap.add_argument("--varyant-onek", default="B2_tune_m")
    ap.add_argument("--rejim", default="proxy", choices=["proxy", "duman", "d2k", "d2kb", "c4"])
    ap.add_argument("--calisma", default="c1", choices=["c1", "d2k", "d2kb", "c4"],
                    help="d2k = --durum-dizini varyantlar/B2_tune_d2k --varyant-onek B2_tune_d2k_m --rejim d2k (Ek C) · "
                         "d2kb = varyantlar/B2_tune_d2kb, B2_tune_d2kb_m, rejim d2kb, tohum 1 (Ek E)")
    ap.add_argument("--runs", default=str(O.RUNS))
    ap.add_argument("--kayit", default=str(O.POLITIKA_KAYDI))
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("baslat")
    b.add_argument("--zorla", action="store_true")
    o = sp.add_parser("oner")
    o.add_argument("--kuyruk", required=True)
    o.add_argument("--yaz", action="store_true", help="satırları kuyruk/<ad>.jsonl'a ekle (+ beklenti + mekanik satır)")
    sp.add_parser("oku")
    md = sp.add_parser("mod")
    md.add_argument("--mod", required=True, choices=["A", "B"])
    sp.add_parser("durum")
    a = ap.parse_args(argv)
    if a.calisma == "d2k":  # (Ç2, Ek C — deney-gelistirici, 2026-10-10)
        a.durum_dizini, a.varyant_onek, a.rejim = str(O.B2_D2K_DIZINI), O.B2_D2K_ONEK, "d2k"
    elif a.calisma == "d2kb":  # (Ç3, Ek E — deney-gelistirici, 2026-10-11)
        a.durum_dizini, a.varyant_onek, a.rejim = str(O.B2_D2KB_DIZINI), O.B2_D2KB_ONEK, "d2kb"
    elif a.calisma == "c4":  # (Ç4, Ek F — deney-gelistirici, 2026-10-12)
        a.durum_dizini, a.varyant_onek, a.rejim = str(O.B2_C4_DIZINI), O.B2_C4_ONEK, "c4"
    elif a.rejim in ("d2k", "d2kb", "c4"):
        ap.error("d2k/d2kb/c4 rejimi yalnız --calisma d2k|d2kb|c4 ile (ayrı durum dizini ve önek zorunlu)")
    durum = Durum(Path(a.durum_dizini), a.varyant_onek, a.rejim)
    try:
        if a.cmd == "baslat":
            baslat(durum, a.zorla, Path(a.runs))
            print(tablo(durum))
            return 0
        durum.yukle()
        if a.cmd == "oner":
            satirlar = oner(durum, a.kuyruk, Path(a.kayit))
            for s in satirlar:
                print(f"İSTEK {s['varyant']} s{s['seed']} → {a.kuyruk}: {s['etiket']}")
            if a.yaz:
                kd = O.KUYRUK_DIZINI / f"{a.kuyruk}.jsonl"
                yeni = not kd.exists()
                n = O.kuyruk_dosyasina_ekle(kd, satirlar + ([O.mekanik_kapi_satiri(a.kuyruk, 3)] if yeni else []))
                bk = O.KUYRUK_DIZINI / f"{a.kuyruk}.beklenti.json"
                if not bk.exists():
                    bf = (O.beklenti_d2k if durum.rejim == "d2k" else O.beklenti_d2kb if durum.rejim == "d2kb"
                          else O.beklenti_c4 if durum.rejim == "c4" else O.beklenti_proxy)
                    O.atomik_json(bk, bf(a.kuyruk, len(satirlar), "B2 sürücü adımı (surucu.py oner)."))
                print(f"yazıldı → {kd} (toplam {n} satır){' + beklenti' if yeni else ''}. Kuyruğu ŞEF başlatır.")
            else:
                print(json.dumps(satirlar, ensure_ascii=False, indent=1))
        elif a.cmd == "oku":
            for x in oku(durum, Path(a.runs), Path(a.kayit)):
                print("OKUNDU", x)
            print(tablo(durum))
        elif a.cmd == "mod":
            mod_ayarla(durum, a.mod)
            print(tablo(durum))
        elif a.cmd == "durum":
            print(tablo(durum))
    except (SurucuHatasi, O.EkFMuhurHatasi) as e:
        print(f"SÜRÜCÜ: {e}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
