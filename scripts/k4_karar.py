# -*- coding: utf-8 -*-
"""
k4_karar.py — K4 ön-kayıtlı KARAR betiği (hipotezler/K4-protokol.md v2 + Ek A). (makale için sonradan eklendi —
deney-gelistirici, K4b). Kurallar SONUÇTAN ÖNCE yazıldı; bu betik onları yalnız UYGULAR.

İçerik (saf fonksiyonlar; scripts/testler/test_k4_karar.py sentetik veriyle sınar):
  b0_dogrula        §1/§3: B0 değerleri run id'lerden okunur, 5 ondalıkta tabloyla eşitliği doğrulanır
  delta             §4: Δ(v,k) = S_bh(v,k) − S_bh(B0,k)  (k=1..3 §1 sabiti; k=4,5 B0 E1 koşumlarının ham değeri)
  mod_karari        §6.2: σ̂_Δ² = (1/m)Σ[Δ(i,1)−Δ(i,2)]²/2, ρ̂ = 1 − σ̂_Δ²/σ_ind²; σ̂_Δ ≤ 0.00207 → A (N=9) değilse B (N=7)
  tarama_karari     §4.1 + §3: ÖLDÜR (a Δ̄_T≤0 · b koruma · c iki teknik arıza) / İNCELE / ADAY; ilk-2 → doğrulama
  dogrulama_karari  §4.2: TUT / ÖLDÜR; kol finalisti (TUT yoksa B0)
  h08 / h09         H08.md / H09.md seçim kuralları (k4_kartlar üreticileriyle politika + secim.json)
  anytime           §7.3: en iyi Δ̄_T – değerlendirme sayısı; 5. ve son kesit
  istatistik (§8)   Holm–Bonferroni, eşleştirilmiş t (H_A, df=2), havuzlanmış-varyans t (H_B/H_C, n=5 Ek A2;
                    df<6 → df=n−1), tam rejim koruma alt sınırı, görüntü düzeyi eşleştirilmiş bootstrap (2000)
  tam_esikler       §3: δ_tam = max(2·SD_tam, 0.0010), m_tam = max(SD_tam(S_bh), 0.0010) — YALNIZ B0'dan
  maliyet           §6.2 maliyet aşımı kuralı (tur 1 ort. proxy süresi > 0.80 sa → N−1)

CLI (rapor sonuclar/k4-karar*.md|json):
  k4_karar.py b0-dogrula | tarama [--mod A|B] [--rol sef|ajan] | mod | dogrulama --mod A|B | h08 --mod A|B
              | h09 --mod A|B | anytime --mod A|B | tam-esikler | maliyet | dondur --etap proxy|tam --mod A|B
              | istatistik (YALNIZ şef; onay sonuçlarını okur)
--rol ajan: yalnız ajan kolu satırları ve mod KARARI yazılır (σ̂_Δ bileşenleri ve rakip kollar gizli, §10).

ÇALIŞMA 2 (Ç2, Ek C — deney-gelistirici, 2026-10-10; hipotezler/K4-protokol-ek-C-calisma2.md):
  k4_karar.py --calisma d2k esikler            # P0: B0 d2k s1–s5 → sonuclar/d2k-esikler.json (korumalar, futility)
  k4_karar.py --calisma d2k tarama|mod|dogrulama|h08|h09|anytime|dondur|istatistik
--calisma varsayılanı c1 (Ç1 davranışı bit-bit aynı). d2k'da: rejim d2k (komuttan), B0 = baseline_d2k, B0 değerleri ve
korumalar d2k-esikler.json'dan, Mod B SABİT (--mod gerekmez; verilirse B olmalı), çıktılar sonuclar/k4-d2k-*.json,
H08/H09 politikaları varyantlar/H08_doz_d2k/ ve varyantlar/H09_birlesim_d2k/ (Ç1 dosyalarına dokunulmaz).
Futility (Ek C §2) DUR ise esikler dışındaki bütün d2k alt komutları rc=4 ile durur.

ÇALIŞMA 3 (Ç3, Ek E — deney-gelistirici, 2026-10-11; hipotezler/K4-protokol-ek-E-calisma3.md):
  k4_karar.py --calisma d2kb esikler           # P0: B0 d2kb s1–s5 → sonuclar/d2kb-esikler.json (korumalar, futility,
                                               #     İNCELE ölçeği Ek C-1 formülü)
  k4_karar.py --calisma d2kb tarama|mod|dogrulama|anytime|dondur|istatistik
Rejim d2kb (komutta --alt-kume-seed 1), B0 = baseline_d2kb, Mod B SABİT, çıktılar sonuclar/k4-d2kb-*.json. Ajan kolu =
A3 (A3_llm_j01..j06_d2kb; kol adı tabloda 'ajan', kimlik 'jNN'); H08/H09 YOK. İstatistik: birincil H3_A/B/C (Holm,
iki yönlü, eşleştirilmiş t, m3 = max(SD B0 S_onay, 0.0021)), ikincil H3_R1–R4 (Holm, tek yönlü). Ç1/Ç2 dalları
değişmedi (d2kb fonksiyonları Ç2 fonksiyonlarını SARAR, onları değiştirmez).

ÇALIŞMA 4 (Ç4, Ek F — deney-gelistirici, 2026-10-12; hipotezler/K4-protokol-ek-F-calisma4.md, mühür .sha256 dosyası):
  k4_karar.py --calisma c4 esikler [--sef-karari a|b]   # P0: R kararı (c4-r-karari.json) + c4-esikler.json
  k4_karar.py --calisma c4 tarama|dogrulama|final|anytime|maliyet|dondur|istatistik [--bootstrap N]
Ayrı ayrıştırıcı (main_c4); yalnız yeni c4_* fonksiyonları. Rejim c4 (Ç1 proxy + val_olcek değerlendirmesi). Sinyal
S_genis (5 dilim ort.), korumalar §3 (m04 referanslı dilim alt sınırları, k=2, havuzlanmış σ, taban 0.0010 + B0 genel
val + mAP50 ≥ 0.990), İNCELE 0.0094·c, tarama s1+s2 → ilk-2 → s3 doğrulama (finalist = s1–s3 ort. Δ en büyük TUT; TUT
yoksa m04 (taramada korumayı geçtiyse) yoksa B0), final s4–s13, dondurma (c4-dondurma.json), istatistik §8 (H4_A,
H4_B, Holm, m4, atlama; Ş1 etiketi; İ1 onay S_onay3; İ2 R1/R2; betimsel W(v,k), anytime, küçülme, A3'-soğuk).
HARİCİ = CRPD (Ek F §11.1b): birincil metrik crpd_test @ imgsz 1920 mAP50-95; imgsz 640 ve single/double/multi betimsel;
bilgilendiricilik etiketi (B0 10 seed ort. mAP50 @1920 < 0.50 → "alan dışı, düşük bilgilendiricilik"); --bootstrap N:
dosya adı önek grubu (7 grup) düzeyinde blok bootstrap GA (betimsel).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import statistics as st
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI))
import k4_ortak as O  # noqa: E402

EPS = O.EPS

# ───────────── kol/varyant tanıma ─────────────
# (Ç2, Ek C — deney-gelistirici, 2026-10-10) Ç2 adları: H0x_*_d2k (ajan; _KART_RE zaten eşler), B1_rs_kNN_d2k,
# B2_tune_d2k_mNN, baseline_d2k. Ç1 adlarının eşlemesi değişmedi.
_KART_RE = re.compile(r"^(H0\d)_")
# (Ç3, Ek E — deney-gelistirici, 2026-10-11) Ç3 adları: B1_rs_kNN_d2kb, B2_tune_d2kb_mNN, A3_llm_jNN_d2kb (kol 'ajan').
_B1_RE = re.compile(r"^B1_rs_(k\d+)(?:_d2kb?)?$")
_B2_RE = re.compile(r"^B2_tune_(?:d2kb?_)?(m\d+)$")
_A3_RE = re.compile(r"^A3_llm_(j\d+)_d2kb$")


def kol_bul(varyant: str) -> tuple[str | None, str | None]:
    """varyant → (kol, politika kimliği). B0: ('B0','B0'); ajan: ('ajan','H01'); B1: ('B1','k00'); B2: ('B2','m01').
    Ç2 adları aynı kola/kimliğe eşlenir (H01_altornek_d2k → ajan/H01, B1_rs_k00_d2k → B1/k00, B2_tune_d2k_m01 → B2/m01,
    baseline_d2k → B0). Hangi çalışmaya ait olduğu rejimden (komut) ve O.d2k_adi_mi'den çıkar."""
    v = str(varyant)
    if v in (O.B0_PROXY_VARYANT, O.B0_TAM_VARYANT, O.B0_D2K_VARYANT, O.B0_D2KB_VARYANT):
        return "B0", "B0"
    m = _KART_RE.match(v)
    if m:
        return "ajan", m.group(1)
    m = _A3_RE.match(v)
    if m:
        return "ajan", m.group(1)
    m = _B1_RE.match(v)
    if m:
        return "B1", m.group(1)
    m = _B2_RE.match(v)
    if m:
        return "B2", m.group(1)
    return None, None


# ───────────── koşum → hücre (varyant, seed) durumu ─────────────
def hucre_durumu(denemeler: list[dict], mekanik=None) -> dict:
    """Aynı (varyant, seed, rejim) için başlangıç sırasıyla denemeler → {"durum", "metrics", "run_id", "ariza", ...}.
    durum: TAMAM | ARIZA_1 (bir kez yeniden koşulur, sayaca girmez) | OLDU_TEKNIK (iki arıza, §4.1(c)) |
    MEKANIK (mekanik kapı ihlali → şef) | KOSUYOR | EKSIK. İLK başarılı deneme kullanılır (sonradan koşulan
    mükerrer başarılı deneme yok sayılır ve işaretlenir — seçim yapılmaz)."""
    if not denemeler:
        return {"durum": "EKSIK"}
    ariza, kullanilan, mukerrer = 0, None, 0
    for k in denemeler:
        if not k.get("bitti"):
            continue
        ok, neden = O.basarili_mi(k)
        if not ok:
            if kullanilan is None:
                ariza += 1
                if ariza >= 2:
                    return {"durum": "OLDU_TEKNIK", "ariza": ariza, "run_id": k["run_id"], "neden": neden}
            continue
        if kullanilan is None:
            kullanilan = k
        else:
            mukerrer += 1
    if kullanilan is None:
        if any(not k.get("bitti") for k in denemeler):
            return {"durum": "KOSUYOR", "ariza": ariza}
        return {"durum": "ARIZA_1", "ariza": ariza, "run_id": denemeler[-1]["run_id"]}
    ihlal = mekanik(kullanilan) if mekanik else []
    if ihlal:
        return {"durum": "MEKANIK", "ihlal": ihlal, "run_id": kullanilan["run_id"], "ariza": ariza}
    return {"durum": "TAMAM", "metrics": kullanilan["metrics"], "run_id": kullanilan["run_id"], "ariza": ariza,
            "baslangic": kullanilan["baslangic"], "mukerrer_yok_sayilan": mukerrer}


def tablo_kur(kosumlar: list[dict], rejim: str = "proxy", mekanik=None) -> dict:
    """→ {varyant: {"kol", "pid", "sira", "seedler": {seed: hücre}}}. sira = ilk koşumun başlangıcı (eşitlik kuralı)."""
    gr: dict = {}
    for k in kosumlar:
        if k["rejim"] != rejim:
            continue
        kol, pid = kol_bul(k["varyant"])
        if kol is None:
            continue
        # (Ç2, Ek C) Ç1/Ç2 tabloları karışmaz; (Ç3, Ek E) Ç3 adları yalnız d2kb rejiminde — gürültülü hata
        if O.calisma_adi(k["varyant"]) != {"d2k": "d2k", "d2kb": "d2kb"}.get(rejim, "c1"):
            raise ValueError(f"varyant adı/rejim uyumsuz: {k['varyant']} (run {k['run_id']}) rejim {k['rejim']} — Ç2 "
                             f"adları yalnız d2k, Ç3 adları yalnız d2kb, Ç1 adları yalnız proxy/tam rejiminde koşulur")
        v = gr.setdefault(k["varyant"], {"kol": kol, "pid": pid, "sira": k["baslangic"], "_d": {}})
        v["sira"] = min(v["sira"], k["baslangic"])
        v["_d"].setdefault(int(k["seed"]), []).append(k)
    for v in gr.values():
        v["seedler"] = {s: hucre_durumu(sorted(d, key=lambda x: x["baslangic"]), mekanik) for s, d in v.pop("_d").items()}
    return gr


# ───────────── çalışma bağlamı (Ç2, Ek C — deney-gelistirici, 2026-10-10) ─────────────
class Calisma:
    """Bir çalışmanın karar bağlamı: rejim, B0 varyantı, B0 sabitleri (seed → değer; olmayan seed ham B0 koşumundan),
    korumalar (metrik → alt sınır), dilim mAP50 alt sınırları, sabit mod ve çıktı öneki. C1 = Ç1 (K4-protokol v2
    §1/§3 sabitleri; davranış değişmedi). Ç2 bağlamı Calisma.d2k(esikler) ile sonuclar/d2k-esikler.json'dan kurulur."""

    def __init__(self, ad, rejim, b0_varyant, s_bh_sabit, metrik_sabit, koruma_alt, map50_alt, sabit_mod=None,
                 onek="k4-", incele_olcek=1.0):
        self.ad, self.rejim, self.b0_varyant = ad, rejim, b0_varyant
        self.s_bh_sabit, self.metrik_sabit = s_bh_sabit, metrik_sabit
        self.koruma_alt, self.map50_alt = koruma_alt, map50_alt
        self.sabit_mod, self.onek = sabit_mod, onek
        self.incele_olcek = float(incele_olcek)  # Ek C-1: Ç2 İNCELE eşikleri tavan payına ölçeklenir (Ç1 = 1.0)

    @classmethod
    def d2k(cls, E: dict) -> "Calisma":
        """E = sonuclar/d2k-esikler.json içeriği (anahtarlar JSON'da metin; burada int seed'e çevrilir)."""
        S = {int(s): float(v) for s, v in E["S_bh"].items()}
        M = {ad: {int(s): float(v) for s, v in d.items() if str(s).isdigit()} for ad, d in E["metrikler"].items()}
        return cls("d2k", "d2k", O.B0_D2K_VARYANT, S, M, {k: float(v) for k, v in E["koruma_alt"].items()},
                   {k: float(v) for k, v in E["map50_alt"].items()}, sabit_mod=O.D2K_MOD, onek="k4-d2k-",
                   incele_olcek=float(E["incele_olcek"]))  # Ek C-1 (şef, 2026-10-10): anahtar ZORUNLU


    @classmethod
    def d2kb(cls, E: dict) -> "Calisma":
        """(Ç3, Ek E) E = sonuclar/d2kb-esikler.json içeriği. Yapı Ç2 ile aynı; İNCELE ölçeği Ek C-1 formülü (Ek E §2)."""
        S = {int(s): float(v) for s, v in E["S_bh"].items()}
        M = {ad: {int(s): float(v) for s, v in d.items() if str(s).isdigit()} for ad, d in E["metrikler"].items()}
        return cls("d2kb", "d2kb", O.B0_D2KB_VARYANT, S, M, {k: float(v) for k, v in E["koruma_alt"].items()},
                   {k: float(v) for k, v in E["map50_alt"].items()}, sabit_mod=O.D2KB_MOD, onek="k4-d2kb-",
                   incele_olcek=float(E["incele_olcek"]))


C1 = Calisma("c1", "proxy", O.B0_PROXY_VARYANT, O.S_BH_B0,
             {ad: {s: tab[s] for s in (1, 2, 3)} for ad, tab in O.B0_TABLO.items()}, O.KORUMA_ALT,
             {k: O.MAP50_ALT for k in O.MAP50_ANAHTARLARI}, sabit_mod=None, onek="k4-")


# ───────────── B0 ─────────────
def b0_s_bh(tablo: dict, seed: int, C: Calisma | None = None) -> float | None:
    """§4: k=1..3 → §1 sabiti; k≥4 (E1) → B0 proxy koşumunun ham S_bh'si. (Ç2: d2k-esikler.json s1–s5.)"""
    C = C or C1
    if seed in C.s_bh_sabit:
        return C.s_bh_sabit[seed]
    h = (tablo.get(C.b0_varyant) or {}).get("seedler", {}).get(seed)
    return O.s_bh(h["metrics"]) if h and h["durum"] == "TAMAM" else None


def b0_metrik(tablo: dict, ad: str, seed: int, C: Calisma | None = None) -> float | None:
    C = C or C1
    if ad in C.metrik_sabit and seed in C.metrik_sabit[ad]:
        return C.metrik_sabit[ad][seed]
    h = (tablo.get(C.b0_varyant) or {}).get("seedler", {}).get(seed)
    return float(h["metrics"][ad]) if h and h["durum"] == "TAMAM" else None


def b0_dogrula(metrikler: dict[int, dict]) -> dict:
    """§1/§3 tablosu = run id'lerden yeniden hesap (5 ondalık). metrikler: {1: metrics.json, 2: ..., 3: ...}."""
    sonuc, hata = {}, []
    for ad, tab in O.B0_TABLO.items():
        v = {s: (O.s_bh(metrikler[s]) if ad == "S_bh" else float(metrikler[s][ad])) for s in (1, 2, 3)}
        hes = {**{s: round(x, 5) for s, x in v.items()}, "ort": round(st.mean(v.values()), 5),
               "sd": round(st.stdev(v.values()), 5)}
        for k in (1, 2, 3, "ort", "sd"):
            if abs(hes[k] - tab[k]) > 5e-9:
                hata.append(f"{ad}[{k}] hesap {hes[k]} ≠ §1 {tab[k]}")
        sonuc[ad] = hes
        if ad in O.KORUMA_ALT:
            alt = round(st.mean(v.values()) - 2 * st.stdev(v.values()), 5)
            if abs(alt - O.KORUMA_ALT[ad]) > 5e-9:
                hata.append(f"§3 {ad} alt sınır hesap {alt} ≠ {O.KORUMA_ALT[ad]}")
            sonuc[ad]["koruma_alt"] = alt
    for s in (1, 2, 3):
        for k in O.MAP50_ANAHTARLARI:
            if float(metrikler[s][k]) < O.MAP50_ALT:
                hata.append(f"B0 s{s} {k}={metrikler[s][k]} < {O.MAP50_ALT}")
    return {"gecti": not hata, "hata": hata, "hesap": sonuc}


# ───────────── §3 korumaları ve §4 Δ ─────────────
def koruma(metrikler: list[dict], C: Calisma | None = None) -> dict:
    """Seed ortalamasına uygulanır. Sınırın ALTI ihlal; eşitlik geçer. mAP50 < 0.990 → ÖLDÜR + İNCELE bayrağı
    (§3 'boru hattı şüphesi'; kartların öldürme kuralı). Ç2: korumalar ve dilim mAP50 sınırları d2k-esikler.json."""
    C = C or C1
    ihlal, boru = [], []
    for k, alt in C.koruma_alt.items():
        ort = st.mean(float(m[k]) for m in metrikler)
        if ort < alt:
            ihlal.append(f"{k} ort {ort:.5f} < {alt}")
    for k in O.MAP50_ANAHTARLARI:
        ort = st.mean(float(m[k]) for m in metrikler)
        if ort < C.map50_alt[k]:
            boru.append(f"{k} ort {ort:.4f} < {C.map50_alt[k]}")
    return {"gecti": not ihlal and not boru, "ihlal": ihlal + boru, "boru_hatti_suphesi": bool(boru)}


def deltalar(tablo: dict, varyant: str, seedler, ad: str = "S_bh", C: Calisma | None = None) -> list[float] | None:
    out = []
    for s in seedler:
        h = tablo[varyant]["seedler"].get(s)
        if not h or h["durum"] != "TAMAM":
            return None
        if ad == "S_bh":
            b = b0_s_bh(tablo, s, C)
            x = O.s_bh(h["metrics"])
        else:
            b = b0_metrik(tablo, ad, s, C)
            x = float(h["metrics"][ad])
        if b is None:
            return None
        out.append(x - b)
    return out


def sifir_kirp(x: float) -> float:
    return 0.0 if abs(x) <= EPS else x


# ───────────── §6.2 mod kuralı ─────────────
def olcum_varyantlari(tablo: dict) -> list[str]:
    out = []
    for v, r in tablo.items():
        if r["kol"] in O.OLCUM_KARTLARI and r["pid"] in O.OLCUM_KARTLARI[r["kol"]]:
            out.append(v)
    return sorted(out, key=lambda v: (r_kol_sira(tablo[v]["kol"]), tablo[v]["pid"]))


def r_kol_sira(kol):
    return {"ajan": 0, "B1": 1, "B2": 2}.get(kol, 9)


def mod_karari(tablo: dict, C: Calisma | None = None) -> dict:
    """§6.2. 6 ölçüm politikası × {s1, s2}. Her iki seed'de korumayı geçen m politika (m<3 → mevcut bütün çiftler).
    Bekleyen hücre varsa karar yok (None). İki teknik arızalı politika kümeden düşer. (Ç2'de mod SABİT B; bu fonksiyon
    yalnız betimsel σ̂_Δ ve H09 toplanabilirlik eşiği için çağrılır.)"""
    olc = olcum_varyantlari(tablo)
    beklenen = sum(len(v) for v in O.OLCUM_KARTLARI.values())
    bekleyen, ciftler = [], []
    for v in olc:
        h1, h2 = (tablo[v]["seedler"].get(s, {"durum": "EKSIK"}) for s in (1, 2))
        durumlar = {h1["durum"], h2["durum"]}
        if durumlar & {"EKSIK", "KOSUYOR", "ARIZA_1", "MEKANIK"}:
            bekleyen.append(v)
            continue
        if "OLDU_TEKNIK" in durumlar:
            continue
        d = deltalar(tablo, v, (1, 2), C=C)
        k1, k2 = koruma([h1["metrics"]], C)["gecti"], koruma([h2["metrics"]], C)["gecti"]
        ciftler.append({"varyant": v, "kol": tablo[v]["kol"], "d1": d[0], "d2": d[1], "koruma_iki_seed": k1 and k2})
    eksik_politika = beklenen - len(olc)
    if bekleyen or eksik_politika > 0:
        return {"mod": None, "neden": f"bekleyen ölçüm: {bekleyen} · koşulmamış politika sayısı {max(0, eksik_politika)}",
                "ciftler": ciftler}
    secili = [c for c in ciftler if c["koruma_iki_seed"]]
    kume = "koruma-geçen" if len(secili) >= 3 else "tümü (m<3 kuralı)"
    if len(secili) < 3:
        secili = ciftler
    if not secili:
        return {"mod": None, "neden": "kullanılabilir ölçüm çifti yok (hepsi teknik arıza) → şef kararı", "ciftler": ciftler}
    m = len(secili)
    s2 = sum((c["d1"] - c["d2"]) ** 2 / 2 for c in secili) / m
    s = math.sqrt(s2)
    mod = "A" if s <= O.MOD_ESIK else "B"
    return {"mod": mod, "sigma_delta": s, "sigma_delta2": s2, "df": m, "m": m, "kume": kume,
            "rho": 1 - s2 / O.SIGMA_IND ** 2, "esik": O.MOD_ESIK, "N": O.N_MOD[mod], "ciftler": ciftler,
            "kullanilan": [c["varyant"] for c in secili]}


# ───────────── §4.1 tarama ─────────────
def incele_esigi(varyant: str, pid: str, kol: str, ek: dict | None = None) -> dict:
    import k4_kartlar as KK

    if ek and varyant in ek:
        return ek[varyant]
    if kol == "ajan" and pid in KK.KARTLAR:
        return dict(KK.KARTLAR[pid]["incele"])
    return {"S_bh": O.VARSAYILAN_INCELE}


def politika_tarama(tablo: dict, varyant: str, mod: str | None, incele_ek: dict | None = None,
                    C: Calisma | None = None) -> dict:
    r = tablo[varyant]
    S = O.TARAMA_SEEDLERI["B" if mod == "B" else "A"]
    hucreler = [r["seedler"].get(s, {"durum": "EKSIK"}) for s in S]
    dur = [h["durum"] for h in hucreler]
    base = {"varyant": varyant, "kol": r["kol"], "pid": r["pid"], "sira": r["sira"], "seedler": list(S),
            "gecici": mod is None}
    if "OLDU_TEKNIK" in dur:
        return {**base, "karar": "ÖLDÜR", "neden": "(c) iki teknik arıza"}
    if "MEKANIK" in dur:
        return {**base, "karar": "İNCELE-MEKANİK", "neden": "mekanik kapı ihlali: " + "; ".join(
            sum((h.get("ihlal", []) for h in hucreler), []))}
    if any(d in ("EKSIK", "KOSUYOR", "ARIZA_1") for d in dur):
        yk = [s for s, h in zip(S, hucreler) if h["durum"] == "ARIZA_1"]
        return {**base, "karar": "BEKLİYOR", "neden": f"seed durumları {dict(zip(S, dur))}", "yeniden_kos": yk}
    d = deltalar(tablo, varyant, S, C=C)
    dT = sifir_kirp(st.mean(d))
    kor = koruma([h["metrics"] for h in hucreler], C)
    ikincil = {ad: st.mean(deltalar(tablo, varyant, S, ad, C)) for ad in
               ("val_blur_mAP50_95", "weather_dev_mAP50_95", "val_mAP50_95")}
    out = {**base, "delta_T": dT, "deltalar": d, "koruma": kor, "ikincil_delta": ikincil}
    if not kor["gecti"]:
        return {**out, "karar": "ÖLDÜR", "neden": "(b) koruma ihlali: " + "; ".join(kor["ihlal"]),
                "incele_bayragi": kor["boru_hatti_suphesi"]}
    if dT <= 0:
        return {**out, "karar": "ÖLDÜR", "neden": f"(a) Δ̄_T = {dT:+.5f} ≤ 0"}
    es = incele_esigi(varyant, r["pid"], r["kol"], incele_ek)
    if C is not None and C.incele_olcek != 1.0:  # Ek C-1: bütün İNCELE anahtarları k ile çarpılır
        es = {ad: e * C.incele_olcek for ad, e in es.items()}
    asim = []
    if dT > es["S_bh"]:
        asim.append(f"Δ̄_T {dT:+.5f} > {es['S_bh']}")
    for ad, e in es.items():
        if ad != "S_bh" and ikincil.get(ad) is not None and ikincil[ad] > e:
            asim.append(f"Δ{ad} {ikincil[ad]:+.5f} > {e}")
    if asim:
        return {**out, "karar": "İNCELE", "neden": "görülmemiş kadar iyi: " + "; ".join(asim), "esik": es}
    return {**out, "karar": "ADAY", "neden": "ok", "esik": es}


def tarama_karari(tablo: dict, mod: str | None, incele_ek: dict | None = None, C: Calisma | None = None) -> dict:
    """Her kol için §4.1 kararları + ADAY sıralaması (Δ̄_T azalan; eşitlikte ÖNCE KOŞULAN). İlk 2 → DOĞRULAMA.
    Ç2 (C.sabit_mod = 'B'): mod parametresi B olmalı (Ek C §2, Mod B SABİT)."""
    if C is not None and C.sabit_mod is not None and mod != C.sabit_mod:
        raise ValueError(f"çalışma {C.ad}: mod SABİT {C.sabit_mod} (Ek C §2), gelen {mod!r}")
    kollar: dict = {}
    for v, r in tablo.items():
        if r["kol"] == "B0":
            continue
        kollar.setdefault(r["kol"], []).append(politika_tarama(tablo, v, mod, incele_ek, C))
    for kol, L in kollar.items():
        adaylar = sorted([x for x in L if x["karar"] == "ADAY"], key=lambda x: (-x["delta_T"], x["sira"]))
        for i, x in enumerate(adaylar, start=1):
            x["sira_no"] = i
            x["sonuc"] = "DOĞRULAMAYA" if i <= 2 else f"ELENDİ (sıra {i})"
        for x in L:
            x.setdefault("sonuc", x["karar"])
        L.sort(key=lambda x: x["sira"])
    return kollar


# ───────────── §4.2 doğrulama ─────────────
def dogrulama_karari(tablo: dict, tarama: dict, mod: str, C: Calisma | None = None) -> dict:
    if C is not None and C.sabit_mod is not None and mod != C.sabit_mod:
        raise ValueError(f"çalışma {C.ad}: mod SABİT {C.sabit_mod} (Ek C §2), gelen {mod!r}")
    out = {}
    for kol, L in tarama.items():
        kararlar = []
        for x in L:
            if x["sonuc"] != "DOĞRULAMAYA":
                continue
            v = x["varyant"]
            F = O.DOGRULAMA_SEEDLERI[mod]
            hs = {s: tablo[v]["seedler"].get(s, {"durum": "EKSIK"}) for s in (1, 2, 3)}
            dur = {s: h["durum"] for s, h in hs.items()}
            if any(d == "OLDU_TEKNIK" for d in dur.values()):
                kararlar.append({"varyant": v, "karar": "ÖLDÜR", "neden": "(c) iki teknik arıza", "sira": x["sira"]})
                continue
            if any(d != "TAMAM" for d in dur.values()):
                kararlar.append({"varyant": v, "karar": "BEKLİYOR", "neden": f"seed durumları {dur}", "sira": x["sira"],
                                 "yeniden_kos": [s for s, d in dur.items() if d == "ARIZA_1"]})
                continue
            taze = sifir_kirp(st.mean(deltalar(tablo, v, F, C=C)))
            kor = koruma([hs[s]["metrics"] for s in (1, 2, 3)], C)
            tut = taze > 0 and kor["gecti"]
            neden = "ok" if tut else ("taze-seed Δ ≤ 0" if taze <= 0 else "3-seed koruma ihlali: " + "; ".join(kor["ihlal"]))
            kararlar.append({"varyant": v, "karar": "TUT" if tut else "ÖLDÜR", "taze_delta": taze, "taze_seedler": list(F),
                             "koruma3": kor, "neden": neden, "sira": x["sira"]})
        tutlar = sorted([k for k in kararlar if k["karar"] == "TUT"], key=lambda k: (-k["taze_delta"], k["sira"]))
        bekleyen = any(k["karar"] == "BEKLİYOR" for k in kararlar)
        finalist = None if bekleyen else (tutlar[0]["varyant"] if tutlar else "B0")
        out[kol] = {"kararlar": kararlar, "finalist": finalist,
                    "not": "TUT yok → finalist B0 (ajan için B-çıkışı sinyali)" if finalist == "B0" else ""}
    return out


# ───────────── H08 / H09 ─────────────
def _adaylar_kart(tarama: dict) -> dict:
    """Ajan kolu, §4.1'e göre ADAY sınıfı (sıra kesiminden bağımsız) → {kart: Δ̄_T}."""
    return {x["pid"]: x["delta_T"] for x in tarama.get("ajan", []) if x["karar"] == "ADAY"}


def h08_uygula(tarama: dict, mod: str, h07_kosuldu: bool, politika_oku, sonek: str = "") -> dict:
    import k4_kartlar as KK

    ad = {k: v for k, v in _adaylar_kart(tarama).items() if k in KK.TEK_GRUP_KARTLARI}
    sec = KK.h08_secim(ad, mod, h07_kosuldu)
    if sec["E"] is None:
        return {"secim": sec, "politika": None}
    p, den = KK.h08_politika(sec["E"], politika_oku(sec["E"]))
    return {"secim": sec, "politika": p, "denetim": den, "varyant": f"H08_doz_{sec['E']}{sonek}",
            "incele": KK.KARTLAR[sec["E"]]["incele"]}


def h09_uygula(tarama: dict, h08_E: str | None, politika_oku, sigma_delta: float, n_tarama: int,
               sonek: str = "") -> dict:
    import k4_kartlar as KK

    ad = _adaylar_kart(tarama)
    sec = KK.h09_secim(ad, h08_E)
    if sec["R1"] is None:
        return {"secim": sec, "politika": None}
    p, den = KK.h09_politika(politika_oku(sec["R1"]), politika_oku(sec["R2"]), sec["R2_grup"])
    def es(k):
        return KK.KARTLAR[h08_E if k == "H08" else k]["incele"]
    e1, e2 = es(sec["R1"]), es(sec["R2"])
    incele = {a: max(e1.get(a, -1), e2.get(a, -1)) for a in set(e1) | set(e2)}
    toplam = ad[sec["R1"]] + ad[sec["R2"]] + 2 * sigma_delta / math.sqrt(n_tarama)
    return {"secim": sec, "politika": p, "denetim": den, "varyant": f"H09_birlesim_{sec['R1']}_{sec['R2']}{sonek}",
            "incele": incele, "incele_toplanabilirlik_ustu": toplam}


# ───────────── §7.3 anytime ─────────────
def anytime(tarama: dict) -> dict:
    """Kol başına: değerlendirme 1 = B0 (Δ=0), sonra politikalar koşum sırasıyla. En iyi = korumayı geçen ve teknik
    olarak geçerli politikalar arasında en büyük Δ̄_T. 5. ve son değerlendirme kesiti."""
    out = {}
    for kol, L in tarama.items():
        satir = [{"n": 1, "varyant": "B0", "delta_T": 0.0, "en_iyi": 0.0}]
        en = 0.0
        for x in sorted(L, key=lambda x: x["sira"]):
            if "delta_T" not in x:
                continue
            gecerli = x.get("koruma", {}).get("gecti", False)
            if gecerli:
                en = max(en, x["delta_T"])
            satir.append({"n": len(satir) + 1, "varyant": x["varyant"], "delta_T": x["delta_T"], "gecerli": gecerli,
                          "en_iyi": en})
        out[kol] = {"satirlar": satir, "kesit_5": satir[4]["en_iyi"] if len(satir) >= 5 else None,
                    "kesit_son": satir[-1]["en_iyi"], "n": len(satir)}
    return out


# ───────────── §8 istatistik ─────────────
def holm(pvals: dict[str, float]) -> dict[str, float]:
    """Holm–Bonferroni düzeltilmiş p (monoton, ≤1)."""
    sira = sorted(pvals.items(), key=lambda kv: kv[1])
    m, out, onceki = len(sira), {}, 0.0
    for i, (k, p) in enumerate(sira):
        q = min(1.0, max(onceki, (m - i) * p))
        out[k] = q
        onceki = q
    return out


def t_p(t: float, df: int) -> float:
    from scipy import stats

    return float(2 * stats.t.sf(abs(t), df))


def t_kritik(df: int, alfa_tek: float = 0.025) -> float:
    from scipy import stats

    return float(stats.t.ppf(1 - alfa_tek, df))


def eslestirilmis_t(D: list[float]) -> dict:
    n = len(D)
    if n < 2:
        raise ValueError("eşleştirilmiş t için n ≥ 2")
    ort, sd = st.mean(D), st.stdev(D)
    if sd == 0:
        t = math.copysign(math.inf, ort) if ort else 0.0
        p = 0.0 if ort else 1.0
    else:
        t = ort / (sd / math.sqrt(n))
        p = t_p(t, n - 1)
    return {"test": "eşleştirilmiş t", "n": n, "df": n - 1, "ort": ort, "sd": sd, "t": t, "p": p,
            "t_c": t_kritik(n - 1)}


def havuz_sd(gruplar: list[list[float]]) -> tuple[float, int]:
    """Politika-içi seed SD'lerinin havuzu: s² = ΣΣ(x−x̄ᵢ)² / Σ(nᵢ−1)."""
    ss, df = 0.0, 0
    for g in gruplar:
        if len(g) < 2:
            continue
        m = st.mean(g)
        ss += sum((x - m) ** 2 for x in g)
        df += len(g) - 1
    if df == 0:
        raise ValueError("havuz için en az bir grupta n ≥ 2 gerekir")
    return math.sqrt(ss / df), df


def havuzlanmis_t(D: list[float], sigma_delta_onay: float, df_havuz: int) -> dict:
    """§8.1 H_B/H_C. σ̂_D = √2·σ̂_Δ,onay; t = D̄/(σ̂_D/√n), df = df_havuz. df_havuz < 6 → df=n−1 eşleştirilmiş t."""
    if df_havuz < 6:
        r = eslestirilmis_t(D)
        r["not"] = f"havuz df={df_havuz} < 6 → karşılaştırma başına df=n−1"
        return r
    n = len(D)
    sD = math.sqrt(2) * sigma_delta_onay
    t = st.mean(D) / (sD / math.sqrt(n))
    return {"test": "havuzlanmış-varyans t", "n": n, "df": df_havuz, "ort": st.mean(D), "sigma_D": sD, "t": t,
            "p": t_p(t, df_havuz), "t_c": t_kritik(df_havuz)}


def anlamli(p_holm: float, etki: float, m: float) -> bool:
    return p_holm < 0.05 and abs(etki) >= m


def tam_koruma(deltalar_: list[float], delta_tam: float) -> dict:
    """§8.1 korumalar (tam): Δ̄'nin alt tek yönlü %95 sınırı ≥ −δ_tam (df = n−1; n=3 → t=2.920)."""
    n = len(deltalar_)
    tc = t_kritik(n - 1, 0.05)
    alt = st.mean(deltalar_) - tc * st.stdev(deltalar_) / math.sqrt(n)
    return {"alt_sinir": alt, "t": tc, "esik": -delta_tam, "gecti": alt >= -delta_tam}


def tam_esikler(b0_tam: dict[int, dict]) -> dict:
    """§3: yalnız B0 tam s1–s3'ten. δ_tam = max(2·SD, 0.0010) her koruma metriği; m_tam = max(SD(S_bh), 0.0010)."""
    if sorted(b0_tam) != [1, 2, 3]:
        raise ValueError(f"B0 tam için s1–s3 gerekli, gelen {sorted(b0_tam)}")
    out = {"kaynak": "K4-protokol §3/§8.1; yalnız B0 tam rejim s1–s3", "delta_tam": {}}
    for k in O.KORUMA_ALT:
        sd = st.stdev(float(b0_tam[s][k]) for s in (1, 2, 3))
        out["delta_tam"][k] = {"sd": sd, "delta": max(2 * sd, O.DELTA_TAM_TABAN)}
    sds = st.stdev(O.s_bh(b0_tam[s]) for s in (1, 2, 3))
    out["S_bh"] = {s: O.s_bh(b0_tam[s]) for s in (1, 2, 3)}
    out["sd_S_bh"] = sds
    out["m_tam"] = max(sds, O.M_TAM_TABAN)
    return out


# ── görüntü düzeyi eşleştirilmiş bootstrap (onay dilimleri; §8.1 ikincil) ──
def _iou(a, b):
    import numpy as np

    ax1, ay1, ax2, ay2 = a[:, 0:1], a[:, 1:2], a[:, 2:3], a[:, 3:4]
    bx1, by1, bx2, by2 = b[:, 0], b[:, 1], b[:, 2], b[:, 3]
    iw = np.clip(np.minimum(ax2, bx2) - np.maximum(ax1, bx1), 0, None)
    ih = np.clip(np.minimum(ay2, by2) - np.maximum(ay1, by1), 0, None)
    inter = iw * ih
    ua = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - inter
    return inter / np.maximum(ua, 1e-12)


def goruntu_eslesme(preds: list[dict], gt: dict[str, list]) -> dict:
    """Ultralytics DetectionValidator.match_predictions (açgözlü, IoU sıralı) ile görüntü başına doğru-pozitif matrisi.
    preds: COCO [{"image_id","bbox":[x,y,w,h],"score","category_id"}]; gt: {image_id: [[x1,y1,x2,y2], ...]} (tek sınıf).
    → {image_id: (tp (N×10 bool), conf (N,), n_gt)}."""
    import numpy as np

    iouv = np.linspace(0.5, 0.95, 10)
    by: dict = {}
    for p in preds:
        by.setdefault(str(p["image_id"]), []).append(p)
    out = {}
    for iid, kutular in gt.items():
        P = by.get(str(iid), [])
        g = np.array(kutular, dtype=float).reshape(-1, 4)
        conf = np.array([p["score"] for p in P], dtype=float)
        tp = np.zeros((len(P), 10), dtype=bool)
        if len(P) and len(g):
            pb = np.array([[p["bbox"][0], p["bbox"][1], p["bbox"][0] + p["bbox"][2], p["bbox"][1] + p["bbox"][3]]
                           for p in P], dtype=float)
            iou = _iou(g, pb)  # L×D
            for i, thr in enumerate(iouv):
                mt = np.array(np.nonzero(iou >= thr)).T
                if mt.shape[0]:
                    if mt.shape[0] > 1:
                        mt = mt[iou[mt[:, 0], mt[:, 1]].argsort()[::-1]]
                        mt = mt[np.unique(mt[:, 1], return_index=True)[1]]
                        mt = mt[np.unique(mt[:, 0], return_index=True)[1]]
                    tp[mt[:, 1].astype(int), i] = True
        out[str(iid)] = (tp, conf, len(g))
    return out


def map50_95(eslesme: dict, ids) -> float:
    """Ultralytics ap_per_class (101 nokta) ile mAP50-95; ids yinelenebilir (bootstrap)."""
    import numpy as np
    from ultralytics.utils.metrics import ap_per_class

    tps, confs, nt = [], [], 0
    for i in ids:
        tp, c, n = eslesme[i]
        tps.append(tp)
        confs.append(c)
        nt += n
    tp = np.concatenate(tps) if tps else np.zeros((0, 10), bool)
    conf = np.concatenate(confs) if confs else np.zeros(0)
    if nt == 0:
        return float("nan")
    if len(conf) == 0:
        return 0.0
    r = ap_per_class(tp, conf, np.zeros(len(conf)), np.zeros(nt))
    return float(r[5].mean()) if len(r[5]) else 0.0


def goruntu_bootstrap(A: dict, B: dict, B_n: int = 2000, tohum: int = 0) -> dict:
    """Eşleştirilmiş görüntü düzeyi bootstrap. A, B: {"dilim": [eşleşme_seed1, eşleşme_seed2, ...]} — aynı dilimlerde
    aynı seed sırasıyla. Her örnekte her dilim için görüntüler yerine-koyarak çekilir (iki model ve bütün seed'ler için
    AYNI indeksler); D_b = ort_k [S(A_k) − S(B_k)], S = dilimlerin ortalaması (S_onay = ½(blur + weather)).
    → nokta tahmini, %95 yüzdelik GA, iki yönlü bootstrap p."""
    import numpy as np

    dilimler = sorted(A)
    if sorted(B) != dilimler or any(len(A[d]) != len(B[d]) for d in dilimler):
        raise ValueError("A ve B aynı dilim/seed yapısında olmalı")
    ids = {d: sorted(A[d][0]) for d in dilimler}
    for d in dilimler:
        for e in A[d] + B[d]:
            if sorted(e) != ids[d]:
                raise ValueError(f"{d}: görüntü kümeleri modeller arasında farklı")

    def D(secim):
        fark = []
        for k in range(len(A[dilimler[0]])):
            sa = st.mean(map50_95(A[d][k], secim[d]) for d in dilimler)
            sb = st.mean(map50_95(B[d][k], secim[d]) for d in dilimler)
            fark.append(sa - sb)
        return st.mean(fark)

    nokta = D(ids)
    rng = np.random.default_rng(tohum)
    ornek = []
    for _ in range(B_n):
        secim = {d: [ids[d][i] for i in rng.integers(0, len(ids[d]), len(ids[d]))] for d in dilimler}
        ornek.append(D(secim))
    ornek = np.array(ornek)
    p = float(min(1.0, 2 * min((ornek <= 0).mean(), (ornek >= 0).mean())))
    return {"nokta": nokta, "ga95": [float(np.percentile(ornek, 2.5)), float(np.percentile(ornek, 97.5))],
            "p_bootstrap": p, "B": B_n, "tohum": tohum, "sd": float(ornek.std(ddof=1))}


# ───────────── §6.2 maliyet ─────────────
def maliyet(kosumlar: list[dict], kuyruk: str = "k4-tur1") -> dict:
    sure = [k["metrics"].get("toplam_sn") for k in kosumlar if k["kuyruk"] == kuyruk and k["rejim"] == "proxy"
            and O.basarili_mi(k)[0] and kol_bul(k["varyant"])[0] in ("ajan", "B1", "B2")]
    sure = [s for s in sure if O.sonlu(s)]
    if not sure:
        return {"n": 0, "karar": None}
    ort = st.mean(sure) / 3600
    return {"n": len(sure), "ort_sa": ort, "esik_sa": O.MALIYET_ESIK_SA, "asim": ort > O.MALIYET_ESIK_SA,
            "karar": "N bütün kollarda 1 azaltılır (Mod A'da H06, Mod B'de H04 düşer)" if ort > O.MALIYET_ESIK_SA
            else "N değişmez"}


# ───────────── CLI ─────────────
def _kosumlar(rol="sef"):
    return O.kosumlari_tara(O.RUNS, rol, cfg_suzgec=lambda c: kol_bul(c.get("varyant"))[0] is not None)


def _tablo(rol="sef", rejim="proxy"):
    import k4_mekanik_kapi as MK

    kayit = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8")) if O.POLITIKA_KAYDI.exists() else None
    b0 = MK.b0_degerleri_topla(O.RUNS, rol)
    # (Ç2, Ek C — deney-gelistirici, 2026-10-10) d2k: M8 alt küme denetimi (bütün kollarda AYNI 2k alt küme, Ek C §1)
    # (Ç3, Ek E — deney-gelistirici, 2026-10-11) d2kb: M8 referansı ilk B0 d2kb + Ç2 alt kümesinden farklılık
    ek = MK.alt_kume_refleri(rejim, O.RUNS, rol) if rejim in ("d2k", "d2kb") else {}

    def mek(k):
        if kol_bul(k["varyant"])[0] == "B0":
            return []
        return MK.kosum_denetle(k, kayit, b0, rol, **ek)
    return tablo_kur(_kosumlar(rol), rejim, mek)


def _politika_oku(kart: str) -> dict:
    import k4_kartlar as KK

    return json.loads((O.WS / "varyantlar" / KK.KARTLAR[kart]["dizin"] / "politika.json").read_text(
        encoding="utf-8"))["_politika"]


def _yaz(ad: str, veri, md: str | None = None):
    O.atomik_json(O.SONUCLAR / f"{ad}.json", veri)
    if md:
        (O.SONUCLAR / f"{ad}.md").write_text(md, encoding="utf-8")
    print(md or json.dumps(veri, ensure_ascii=False, indent=1, default=str))


def _tarama_md(tar: dict, mod, rol: str, baslik: str = "K4 tarama kararları (§4.1)") -> str:
    L = [f"# {baslik} — mod {mod or '(karar yok → s1, GEÇİCİ)'} · rol {rol} · {O.simdi()}", ""]
    for kol in sorted(tar, key=r_kol_sira):
        if rol == "ajan" and kol != "ajan":
            continue
        L += [f"## {kol}", "| varyant | Δ̄_T | sonuç | neden |", "|---|---|---|---|"]
        for x in tar[kol]:
            d = f"{x['delta_T']:+.5f}" if "delta_T" in x else "—"
            L.append(f"| {x['varyant']} | {d} | {x['sonuc']} | {x['neden']} |")
        L.append("")
    return "\n".join(L)


def main(argv=None):
    # (Ç2, Ek C — deney-gelistirici, 2026-10-10) --calisma önce ayrıştırılır: c1'de ayrıştırıcı ve davranış ESKİSİYLE
    # aynı (zorunlu --mod/--etap korunur); d2k'da --mod isteğe bağlı (SABİT B), dondur --etap d2k, `esikler` eklenir.
    # (Ç3, Ek E — deney-gelistirici, 2026-10-11) d2kb: ayrıştırıcı d2k ile aynı (--mod isteğe bağlı, esikler), dondur
    # --etap d2kb.
    on = argparse.ArgumentParser(add_help=False)
    on.add_argument("--calisma", default="c1", choices=["c1", "d2k", "d2kb", "c4"])
    calisma = on.parse_known_args(argv)[0].calisma
    if calisma == "c4":  # (Ç4, Ek F — deney-gelistirici, 2026-10-12) ayrı ayrıştırıcı; Ç1–Ç3 ayrıştırıcısına girmez
        return main_c4(argv)
    d2k = calisma in ("d2k", "d2kb")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--calisma", default="c1", choices=["c1", "d2k", "d2kb"],
                    help="c1 = Çalışma 1 (varsayılan) · d2k = Çalışma 2 düşük-veri (Ek C) · d2kb = Çalışma 3 (Ek E)")
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("b0-dogrula")
    t = sp.add_parser("tarama")
    t.add_argument("--mod", choices=["A", "B"])
    t.add_argument("--rol", default="sef", choices=["sef", "ajan"])
    m = sp.add_parser("mod")
    m.add_argument("--rol", default="sef", choices=["sef", "ajan"])
    for ad in ("dogrulama", "h08", "h09", "anytime"):
        x = sp.add_parser(ad)
        x.add_argument("--mod", required=not d2k, choices=["A", "B"])
        if ad == "h08":
            x.add_argument("--h07-kosuldu", action="store_true")
        if ad == "h09":
            x.add_argument("--h08-E", default=None)
    sp.add_parser("tam-esikler")
    sp.add_parser("maliyet")
    d = sp.add_parser("dondur")
    if d2k:
        d.add_argument("--etap", default=calisma, choices=[calisma])
        d.add_argument("--e1-dusuruldu", default=None,
                       help="Ek C §5 / Ek E §6 bütçe düşme sırası gereği E1 koşulmadıysa GEREKÇE (yoksa finalist s4,s5 "
                            "zorunlu)")
    else:
        d.add_argument("--etap", required=True, choices=["proxy", "tam"])
    d.add_argument("--mod", required=not d2k, choices=["A", "B"])
    d.add_argument("--ek-run", default="", help="virgülle ek run id (ör. tam rejim modelleri)")
    sp.add_parser("istatistik")
    if d2k:
        e = sp.add_parser("esikler", help="Ek C §2 / Ek E §2 P0: B0 s1–s5 → sonuclar/<calisma>-esikler.json")
        e.add_argument("--zorla", action="store_true",
                       help="farklı içerikle yeniden yaz (YALNIZ hiçbir B0-dışı d2k koşumu yokken)")
    a = ap.parse_args(argv)
    if a.calisma == "d2kb":
        return main_d2kb(a)
    if a.calisma == "d2k":
        return main_d2k(a)
    rol = getattr(a, "rol", "sef")

    if a.cmd == "b0-dogrula":
        M = {s: O.guvenli_oku_json(O.RUNS / r / ".done", rol)["metrics"] for s, r in O.B0_PROXY_RUNLAR.items()}
        r = b0_dogrula(M)
        r["runlar"] = O.B0_PROXY_RUNLAR
        _yaz("k4-b0-dogrulama", r)
        return 0 if r["gecti"] else 2
    if a.cmd == "tam-esikler":
        tb = _tablo(rol, "tam")
        hs = (tb.get(O.B0_TAM_VARYANT) or {}).get("seedler", {})
        if any(hs.get(s, {}).get("durum") != "TAMAM" for s in (1, 2, 3)):
            print(f"B0 tam s1–s3 tamamlanmadı: { {s: hs.get(s, {}).get('durum') for s in (1, 2, 3)} }")
            return 3
        _yaz("k4-tam-esikler", tam_esikler({s: hs[s]["metrics"] for s in (1, 2, 3)}))
        return 0
    if a.cmd == "maliyet":
        _yaz("k4-maliyet", maliyet(_kosumlar(rol)))
        return 0
    if a.cmd == "istatistik":  # --mod almaz; tarama tablosuna ihtiyaç duymaz (şef düzeltmesi 2026-10-10)
        return cmd_istatistik(a)
    tb = _tablo(rol)
    if a.cmd == "mod":
        r = mod_karari(tb)
        if rol == "ajan":  # §10(4): ajan yalnız KARARI görür
            r = {"mod": r["mod"], "N": r.get("N")}
        _yaz("k4-mod-karari" if rol == "sef" else "k4-mod-karari-ajan", r)
        return 0
    if a.cmd == "tarama":
        tar = tarama_karari(tb, a.mod)
        if rol == "ajan":
            tar = {"ajan": tar.get("ajan", [])}
        _yaz("k4-tarama" if rol == "sef" else "k4-tarama-ajan", tar, _tarama_md(tar, a.mod, rol))
        return 0
    tar = tarama_karari(tb, a.mod)
    if a.cmd == "dogrulama":
        _yaz("k4-dogrulama", dogrulama_karari(tb, tar, a.mod))
    elif a.cmd == "anytime":
        _yaz("k4-anytime", anytime(tar))
    elif a.cmd == "h08":
        r = h08_uygula(tar, a.mod, a.h07_kosuldu, _politika_oku)
        hedef = O.WS / "varyantlar" / "H08_doz"
        O.atomik_json(hedef / "secim.json", {**r, "zaman": O.simdi(), "mod": a.mod})
        if r["politika"] is not None:
            import k4_kartlar as KK
            KK.politika_dosyasi_yaz(hedef / "politika.json", r["politika"], f"H08 doz tırmanması E={r['secim']['E']}")
        print(json.dumps(r, ensure_ascii=False, indent=1, default=str))
    elif a.cmd == "h09":
        mk = mod_karari(tb)
        n = len(O.TARAMA_SEEDLERI[a.mod])
        def pol(k):
            if k == "H08":
                return json.loads((O.WS / "varyantlar" / "H08_doz" / "politika.json").read_text(
                    encoding="utf-8"))["_politika"]
            return _politika_oku(k)
        r = h09_uygula(tar, a.h08_E, pol, mk.get("sigma_delta") or 0.0, n)
        hedef = O.WS / "varyantlar" / "H09_birlesim"
        O.atomik_json(hedef / "secim.json", {**r, "zaman": O.simdi(), "mod": a.mod})
        if r["politika"] is not None:
            import k4_kartlar as KK
            KK.politika_dosyasi_yaz(hedef / "politika.json", r["politika"],
                                    f"H09 birleşim R1={r['secim']['R1']} R2={r['secim']['R2']}")
        print(json.dumps(r, ensure_ascii=False, indent=1, default=str))
    elif a.cmd == "dondur":
        dg = dogrulama_karari(tb, tar, a.mod)
        modeller = set()
        for kol, r in dg.items():
            for k in r["kararlar"]:
                for s, h in tb[k["varyant"]]["seedler"].items():
                    if h["durum"] == "TAMAM":
                        modeller.add(h["run_id"])
        for s, h in (tb.get(O.B0_PROXY_VARYANT) or {}).get("seedler", {}).items():
            if h["durum"] == "TAMAM":
                modeller.add(h["run_id"])
        modeller |= {x for x in a.ek_run.split(",") if x}
        L = sorted(modeller)
        kayit = {"etap": a.etap, "zaman": O.simdi(), "mod": a.mod, "finalistler": {k: r["finalist"] for k, r in dg.items()},
                 "modeller": {r: {"best_pt_sha256": O.sha256_dosya(O.RUNS / r / "ul" / "train" / "weights" / "best.pt")}
                              for r in L}}
        _yaz(f"k4-dondurma-{a.etap}", kayit)
    elif a.cmd == "istatistik":
        return cmd_istatistik(a)
    return 0


# ───────────── Çalışma 2 (Ç2, Ek C — deney-gelistirici, 2026-10-10) ─────────────
D2K_ESIK_CEKIRDEK_DISI = ("zaman", "kod_sha256")


def d2k_esikler_hesapla(b0: dict[int, dict], runlar: dict[int, str]) -> dict:
    """Ek C §2 (YALNIZ B0 d2k s1–s5'ten): her korunan metrik (Ç1 §3: val, val_tilt, val_db mAP50-95) için alt sınır =
    ort − 2·SD (örneklem SD, n−1); her dilim mAP50 alt sınırı = B0 ort(o dilimin mAP50'si) − 0.010; S_bh s1..s5;
    futility: S_bh 5-seed ort > 0.955 → DUR. m2 onaydan sonra (istatistik) hesaplanır. Değerler HAM (yuvarlanmaz)."""
    if sorted(b0) != list(O.D2K_P0_SEEDLERI):
        raise ValueError(f"B0 d2k için s1–s5 gerekli, gelen {sorted(b0)}")
    S = list(O.D2K_P0_SEEDLERI)
    met = {}
    for ad in list(O.ZORUNLU_METRIKLER) + ["S_bh"]:
        v = {s: (O.s_bh(b0[s]) if ad == "S_bh" else float(b0[s][ad])) for s in S}
        met[ad] = {**{str(s): v[s] for s in S}, "ort": st.mean(v.values()), "sd": st.stdev(v.values())}
    ort = met["S_bh"]["ort"]
    return {
        "_aciklama": "Ç2 (D2k) B0 kalibrasyonu — hipotezler/K4-protokol-ek-C-calisma2.md §2. YALNIZ B0'dan; seçim yok. "
                     "k4_karar.py --calisma d2k esikler üretir; tarama/doğrulama/B2 sürücüsü buradan okur.",
        "ek_c_sha256": O.EK_C_SHA256, "zaman": O.simdi(), "calisma": "d2k", "rejim": "d2k",
        "b0_varyant": O.B0_D2K_VARYANT, "b0_runlar": {str(s): runlar[s] for s in S},
        "metrikler": met,
        "S_bh": {str(s): met["S_bh"][str(s)] for s in S}, "S_bh_ort": ort, "S_bh_sd": met["S_bh"]["sd"],
        "koruma_alt": {k: met[k]["ort"] - 2 * met[k]["sd"] for k in O.KORUMA_ALT},
        "koruma_formul": "alt = B0 5-seed ort − 2·SD (Ç1 §3 formülü; Ek C §2)",
        "map50_alt": {k: met[k]["ort"] - O.D2K_MAP50_PAY for k in O.MAP50_ANAHTARLARI},
        "map50_formul": "her dilimde alt = o dilimin B0 5-seed ort(mAP50) − 0.010 (Ek C §2; dilim başına okuma)",
        "futility": {"esik": O.D2K_FUTILITY_ESIK, "S_bh_ort": ort,
                     "karar": "DUR" if ort > O.D2K_FUTILITY_ESIK else "DEVAM",
                     "kural": "B0 D2k S_bh 5-seed ort > 0.955 → Ç2 P0'dan sonra DURUR, yalnız P0 raporlanır (Ek C §2)"},
        "incele_olcek": max(1.0, (O.D2K_INCELE_TAVAN - ort) / (O.D2K_INCELE_TAVAN - O.D2K_INCELE_C1_B0)),
        "incele_formul": "k = max(1, (0.995 − S̄_bh(B0 d2k)) / (0.995 − 0.96551)) — Ek C-1 (sha256 5be1083b…)",
        "m2": None, "m2_not": "m2 = max(SD(B0 S_onay, 5 seed), 0.0021) — onaydan sonra `--calisma d2k istatistik`",
        "mod": O.D2K_MOD, "N": O.N_MOD[O.D2K_MOD], "tarama_seedleri": list(O.TARAMA_SEEDLERI[O.D2K_MOD]),
        "dogrulama_seedleri": list(O.DOGRULAMA_SEEDLERI[O.D2K_MOD]),
    }


def _esik_cekirdek(E: dict) -> dict:
    return {k: v for k, v in E.items() if k not in D2K_ESIK_CEKIRDEK_DISI}


def d2k_esik_oku(yol=None) -> dict | None:
    yol = Path(yol or O.D2K_ESIK_YOLU)
    if not yol.exists():
        return None
    E = json.loads(yol.read_text(encoding="utf-8"))
    if E.get("ek_c_sha256") != O.EK_C_SHA256:
        raise ValueError(f"{yol}: Ek C sha256 {E.get('ek_c_sha256')} ≠ {O.EK_C_SHA256}")
    return E


def ek_c_dogrula():
    """Ön-kayıt dosyası değişmedi mi (M1)."""
    if O.sha256_dosya(O.EK_C) != O.EK_C_SHA256:
        raise SystemExit(f"HATA: {O.EK_C.name} sha256 ön-kayıttakinden farklı — Ç2 araçları durdu (M1)")


def d2k_b0_uyum(tablo: dict, E: dict) -> None:
    """Tablodaki B0 d2k hücreleri d2k-esikler.json ile aynı koşumlar ve aynı S_bh mi (sessiz kayma yok)."""
    hs = (tablo.get(O.B0_D2K_VARYANT) or {}).get("seedler", {})
    for s in O.D2K_P0_SEEDLERI:
        h = hs.get(s) or {}
        if h.get("durum") != "TAMAM" or h.get("run_id") != E["b0_runlar"][str(s)]:
            raise ValueError(f"B0 d2k s{s}: tablo {h.get('durum')}/{h.get('run_id')} ≠ eşik dosyası "
                             f"{E['b0_runlar'][str(s)]}")
        if abs(O.s_bh(h["metrics"]) - float(E["S_bh"][str(s)])) > 1e-12:
            raise ValueError(f"B0 d2k s{s}: S_bh tablo ≠ eşik dosyası")


def permutasyon_tek_yonlu(a: list[float], b: list[float]) -> dict:
    """H0: değiş-tokuş edilebilirlik; H1: ort(a) > ort(b). Tam permütasyon (C(n_a+n_b, n_a) bölüşüm); p = P(fark* ≥
    fark_gözlenen), gözlenen bölüşüm dahil; eşitlikler (1e-12) ≥ sayılır (muhafazakâr)."""
    from itertools import combinations

    if not a or not b:
        raise ValueError("permütasyon için iki grup da boş olmamalı")
    x = list(a) + list(b)
    n1, n = len(a), len(a) + len(b)
    gozlenen = st.mean(a) - st.mean(b)
    toplam = sum(x)
    say = ge = 0
    for c in combinations(range(n), n1):
        sa = sum(x[i] for i in c)
        fark = sa / n1 - (toplam - sa) / (n - n1)
        say += 1
        if fark >= gozlenen - 1e-12:
            ge += 1
    return {"test": "tek yönlü tam permütasyon (ortalama farkı, a > b)", "n_a": n1, "n_b": n - n1,
            "ort_a": st.mean(a), "ort_b": st.mean(b), "fark": gozlenen, "permutasyon": say, "p": ge / say}


def fisher_tek_yonlu(a_gecen: int, a_n: int, b_gecen: int, b_n: int) -> dict:
    """H1: geçme oranı a > b. 2×2 [[a_geçen, a_kalan], [b_geçen, b_kalan]], scipy fisher_exact alternative='greater'."""
    from scipy import stats

    tablo = [[a_gecen, a_n - a_gecen], [b_gecen, b_n - b_gecen]]
    oran, p = stats.fisher_exact(tablo, alternative="greater")
    return {"test": "tek yönlü Fisher kesin testi (a > b)", "tablo": tablo, "oran_a": a_gecen / a_n if a_n else None,
            "oran_b": b_gecen / b_n if b_n else None, "odds_ratio": float(oran), "p": float(p)}


def d2k_ikincil(tarama: dict) -> dict:
    """Ek C §6.2 (ayrı Holm ailesi): H2_R1/R2 ajanın politikalarının tarama Δ̄_T ortalaması > B2 / B1 (tam
    permütasyon); H2_R3/R4 koruma-geçme oranı ajan > B2 / B1 (Fisher). Δ̄_T'si olmayan (iki teknik arıza) politika
    permütasyondan düşer, Fisher'da 'geçmedi' sayılır (payda = kolun politika sayısı). Betimsel: en kötü Δ̄_T."""
    kol = {}
    for k in ("ajan", "B1", "B2"):
        L = tarama.get(k, [])
        dT = [x["delta_T"] for x in L if "delta_T" in x]
        kol[k] = {"n_politika": len(L), "varyantlar": [x["varyant"] for x in L], "delta_T": dT,
                  "gecen": sum(1 for x in L if (x.get("koruma") or {}).get("gecti")),
                  "bekleyen": [x["varyant"] for x in L if x["karar"] in ("BEKLİYOR", "İNCELE-MEKANİK")],
                  "en_kotu": min(dT) if dT else None, "ort": st.mean(dT) if dT else None,
                  "medyan": st.median(dT) if dT else None}
        if kol[k]["n_politika"] != O.N_MOD[O.D2K_MOD] - 1:
            kol[k]["uyari"] = f"politika sayısı {kol[k]['n_politika']} ≠ {O.N_MOD[O.D2K_MOD] - 1} (Ek C §3)"
    eksik = {k: v["bekleyen"] for k, v in kol.items() if v["bekleyen"] or not v["n_politika"]}
    if eksik:
        return {"kollar": kol, "testler": None, "durum": f"tarama tamamlanmadı: {eksik}"}
    T = {"H2_R1": permutasyon_tek_yonlu(kol["ajan"]["delta_T"], kol["B2"]["delta_T"]),
         "H2_R2": permutasyon_tek_yonlu(kol["ajan"]["delta_T"], kol["B1"]["delta_T"]),
         "H2_R3": fisher_tek_yonlu(kol["ajan"]["gecen"], kol["ajan"]["n_politika"], kol["B2"]["gecen"],
                                   kol["B2"]["n_politika"]),
         "H2_R4": fisher_tek_yonlu(kol["ajan"]["gecen"], kol["ajan"]["n_politika"], kol["B1"]["gecen"],
                                   kol["B1"]["n_politika"])}
    T["H2_R1"]["karsilastirma"] = T["H2_R3"]["karsilastirma"] = "ajan > B2"
    T["H2_R2"]["karsilastirma"] = T["H2_R4"]["karsilastirma"] = "ajan > B1"
    hp = holm({k: v["p"] for k, v in T.items()})
    for k, q in hp.items():
        T[k]["p_holm"] = q
        T[k]["anlamli"] = q < 0.05
    return {"kollar": kol, "testler": T, "aile": "ikincil (Ek C §6.2), Holm–Bonferroni α=0.05, tek yönlü",
            "anlamlilik": "p_holm < 0.05 (§6.2 etki eşiği tanımlamaz)"}


def d2k_birincil(S: dict, finalistler: dict, b0_varyant: str = O.B0_D2K_VARYANT) -> dict:
    """Ek C §6.1: H2_A ajan finalisti vs B0, H2_B ajan vs B2 finalisti, H2_C ajan vs B1 finalisti; S_onay eşleştirilmiş
    (seed başına), eşleştirilmiş t (df = n−1, iki yönlü), Holm (aile α 0.05). Finalist B0 ise karşılaştırma B0 ile;
    iki taraf aynıysa test atlanır. Anlamlı = p_holm < 0.05 VE |etki| ≥ m2, m2 = max(SD(B0 S_onay, 5 seed), 0.0021).
    S: {varyant: {seed: S_onay}}."""
    b0 = S[b0_varyant]
    sd_b0 = st.stdev(b0[s] for s in sorted(b0))
    m2 = max(sd_b0, O.D2K_M2_TABAN)

    def v(kol):
        f = finalistler.get(kol)
        return b0_varyant if f in (None, "B0") else f
    aj = v("ajan")
    testler = {}
    for ad, rakip in (("H2_A", b0_varyant), ("H2_B", v("B2")), ("H2_C", v("B1"))):
        if aj == rakip:
            testler[ad] = {"atlandi": "iki taraf aynı", "ajan": aj, "rakip": rakip}
            continue
        ortak = sorted(set(S[aj]) & set(S[rakip]))
        D = [S[aj][s] - S[rakip][s] for s in ortak]
        testler[ad] = {**eslestirilmis_t(D), "seedler": ortak, "D": D, "ajan": aj, "rakip": rakip, "m": m2}
        if len(ortak) != len(O.D2K_P0_SEEDLERI):
            testler[ad]["uyari"] = f"n = {len(ortak)} ≠ 5 (Ek C §6.1; E1 düşürüldüyse beyan edilir)"
    hp = holm({k: t["p"] for k, t in testler.items() if "p" in t})
    for k, q in hp.items():
        testler[k]["p_holm"] = q
        testler[k]["anlamli"] = anlamli(q, testler[k]["ort"], m2)
    return {"m2": m2, "sd_b0_S_onay": sd_b0, "m2_taban": O.D2K_M2_TABAN, "b0_S_onay": b0, "finalistler": finalistler,
            "testler": testler, "aile": "birincil (Ek C §6.1), Holm–Bonferroni α=0.05, iki yönlü"}


def _d2k_hazir_mi(tar: dict, kartlar) -> list[str]:
    """H08/H09 kural girdisi KESİN mi: verilen ajan kartlarının hepsi tabloda ve hiçbiri BEKLİYOR/İNCELE-MEKANİK değil."""
    aj = {x["pid"]: x for x in tar.get("ajan", [])}
    sorun = [f"{k} koşulmadı" for k in kartlar if k not in aj]
    sorun += [f"{x['varyant']} {x['karar']}" for x in aj.values() if x["karar"] in ("BEKLİYOR", "İNCELE-MEKANİK")]
    return sorun


def _kural_ciktisi_yaz(hedef: Path, r: dict, aciklama: str) -> int:
    """secim.json + politika.json (Ç2 dizinine). Dosya zaten varsa: aynı politika → dokunma; farklı → HATA (M1)."""
    import k4_kartlar as KK

    sy = hedef / "secim.json"
    if sy.exists():
        eski = json.loads(sy.read_text(encoding="utf-8"))
        if eski.get("politika") == r["politika"] and eski.get("varyant") == r.get("varyant"):
            print(f"{sy} zaten var ve aynı → yeniden yazılmadı")
            return 0
        print(f"HATA: {sy} farklı içerikle zaten var — kural çıktısı yeniden üretilmez (M1)")
        return 2
    O.atomik_json(sy, {**r, "zaman": O.simdi(), "mod": O.D2K_MOD, "calisma": "d2k"})
    if r["politika"] is not None:
        KK.politika_dosyasi_yaz(hedef / "politika.json", r["politika"], aciklama)
    print(json.dumps(r, ensure_ascii=False, indent=1, default=str))
    return 0


def cmd_d2k_esikler(a) -> int:
    tb = _tablo("sef", "d2k")
    hs = (tb.get(O.B0_D2K_VARYANT) or {}).get("seedler", {})
    dur = {s: (hs.get(s) or {}).get("durum", "EKSIK") for s in O.D2K_P0_SEEDLERI}
    if any(d != "TAMAM" for d in dur.values()):
        print(f"B0 d2k s1–s5 tamamlanmadı: {dur}")
        return 3
    E = d2k_esikler_hesapla({s: hs[s]["metrics"] for s in O.D2K_P0_SEEDLERI},
                            {s: hs[s]["run_id"] for s in O.D2K_P0_SEEDLERI})
    E["kod_sha256"] = O.sha256_dosya(Path(__file__))
    yol = O.D2K_ESIK_YOLU
    if yol.exists():
        eski = json.loads(yol.read_text(encoding="utf-8"))
        if _esik_cekirdek(eski) == _esik_cekirdek(E):
            print(f"{yol.name} zaten var ve aynı → yeniden yazılmadı")
            E = eski
        elif not a.zorla:
            print(f"HATA: {yol.name} farklı içerikle var — üzerine yazılmaz (--zorla yalnız B0-dışı d2k koşumu yokken)")
            return 2
        elif any(r["kol"] != "B0" for r in tb.values()):
            print("HATA: B0-dışı d2k koşumları var — eşikler artık değiştirilemez (M1)")
            return 2
        else:
            O.atomik_json(yol, E)
    else:
        O.atomik_json(yol, E)
    f = E["futility"]
    print(json.dumps({"S_bh": E["S_bh"], "S_bh_ort": E["S_bh_ort"], "S_bh_sd": E["S_bh_sd"],
                      "koruma_alt": E["koruma_alt"], "map50_alt": E["map50_alt"], "futility": f}, ensure_ascii=False,
                     indent=1))
    print(f"FUTILITY (Ek C §2): S_bh ort {f['S_bh_ort']:.5f} {'>' if f['karar'] == 'DUR' else '≤'} {f['esik']} → "
          f"{f['karar']}" + (" — Ç2 P0'dan sonra DURUR, yalnız P0 raporlanır" if f["karar"] == "DUR" else ""))
    return 0


def cmd_d2k_istatistik(C: Calisma, E: dict) -> int:
    O.okuma_izni(O.ONAY_DIZINI, "sef")
    tb = _tablo("sef", "d2k")
    d2k_b0_uyum(tb, E)
    tar = tarama_karari(tb, C.sabit_mod, C=C)
    r = {"calisma": "d2k", "zaman": O.simdi(), "ikincil_6_2": d2k_ikincil(tar), "anytime": anytime(tar)}
    pp = O.ONAY_DIZINI / "d2k" / "onay_sonuclari.json"
    if pp.exists():
        harita = {k["run_id"]: (k["varyant"], k["seed"]) for k in _kosumlar("sef")}
        S = onay_tablosu(json.loads(pp.read_text(encoding="utf-8")), harita)
        dz = json.loads((O.SONUCLAR / "k4-d2k-dondurma.json").read_text(encoding="utf-8"))
        r["birincil_6_1"] = d2k_birincil(S, dz["finalistler"])
    else:
        r["birincil_6_1"] = {"durum": f"onay sonucu yok: {pp} (önce dondur + onay_degerlendir --etap d2k)"}
    _yaz("k4-d2k-istatistik", r)
    return 0 if pp.exists() else 3


def main_d2k(a) -> int:
    """--calisma d2k dalı (Ek C). Ç1 dalına hiç girmez."""
    import k4_kartlar as KK

    ek_c_dogrula()
    rol = getattr(a, "rol", "sef")
    if a.cmd in ("b0-dogrula", "tam-esikler", "maliyet"):
        print(f"--calisma d2k: '{a.cmd}' Ç1'e özgü (Ç2 karşılığı: esikler)")
        return 2
    if a.cmd == "esikler":
        return cmd_d2k_esikler(a)
    E = d2k_esik_oku()
    if E is None:
        print(f"{O.D2K_ESIK_YOLU} yok — önce P0 (B0 d2k s1–s5) + `k4_karar.py --calisma d2k esikler`")
        return 3
    if E["futility"]["karar"] == "DUR":
        print(f"FUTILITY DUR (Ek C §2: B0 D2k S_bh ort {E['futility']['S_bh_ort']:.5f} > {E['futility']['esik']}) — "
              f"Ç2 P0'dan sonra durdu; '{a.cmd}' koşulmaz")
        return 4
    C = Calisma.d2k(E)
    if getattr(a, "mod", None) not in (None, C.sabit_mod):
        print(f"--calisma d2k: Mod {C.sabit_mod} SABİT (Ek C §2); --mod {a.mod} kabul edilmez")
        return 2
    mod = C.sabit_mod
    if a.cmd == "istatistik":
        return cmd_d2k_istatistik(C, E)
    tb = _tablo(rol, "d2k")
    d2k_b0_uyum(tb, E)
    if a.cmd == "mod":
        r = {"mod": mod, "N": O.N_MOD[mod], "sabit": True, "kaynak": "Ek C §2 — Mod B SABİT (sonuçtan bağımsız)"}
        if rol == "sef":
            r["betimsel_sigma"] = mod_karari(tb, C)
        _yaz("k4-d2k-mod-karari" if rol == "sef" else "k4-d2k-mod-karari-ajan", r)
        return 0
    tar = tarama_karari(tb, mod, C=C)
    if a.cmd == "tarama":
        if rol == "ajan":
            tar = {"ajan": tar.get("ajan", [])}
        _yaz("k4-d2k-tarama" if rol == "sef" else "k4-d2k-tarama-ajan", tar,
             _tarama_md(tar, mod, rol, "K4 Ç2 (D2k) tarama kararları (§4.1, Ek C §3)"))
        return 0
    if a.cmd == "dogrulama":
        _yaz("k4-d2k-dogrulama", dogrulama_karari(tb, tar, mod, C))
        return 0
    if a.cmd == "anytime":
        _yaz("k4-d2k-anytime", anytime(tar))
        return 0
    if a.cmd == "h08":
        sorun = _d2k_hazir_mi(tar, KK.H08_ADAY_KUMESI[mod] + (("H07",) if a.h07_kosuldu else ()))
        if sorun:
            print(f"H08 kural girdisi kesin değil: {sorun}")
            return 3
        r = h08_uygula(tar, mod, a.h07_kosuldu, _politika_oku, sonek=O.D2K_SONEK)
        E_ = r["secim"]["E"]
        return _kural_ciktisi_yaz(O.D2K_H08_DIZINI, r, f"Ç2 (D2k) H08 doz tırmanması E={E_}")
    if a.cmd == "h09":
        h8 = O.D2K_H08_DIZINI / "secim.json"
        if not h8.exists():
            print(f"{h8} yok — önce `--calisma d2k h08` (H09 kuralı H08 sonucunu da içerir)")
            return 3
        h8s = json.loads(h8.read_text(encoding="utf-8"))
        h08_E = h8s["secim"].get("E") if h8s.get("politika") is not None else None
        if a.h08_E not in (None, h08_E):
            print(f"--h08-E {a.h08_E} ≠ Ç2 H08 seçimi {h08_E}")
            return 2
        kartlar = tuple(KK.H08_ADAY_KUMESI[mod]) + (("H08",) if h08_E else ())
        sorun = _d2k_hazir_mi(tar, kartlar)
        if sorun:
            print(f"H09 kural girdisi kesin değil: {sorun}")
            return 3

        def pol(k):
            if k == "H08":
                return json.loads((O.D2K_H08_DIZINI / "politika.json").read_text(encoding="utf-8"))["_politika"]
            return _politika_oku(k)
        r = h09_uygula(tar, h08_E, pol, mod_karari(tb, C).get("sigma_delta") or 0.0, len(O.TARAMA_SEEDLERI[mod]),
                       sonek=O.D2K_SONEK)
        if r["politika"] is None:
            return _kural_ciktisi_yaz(O.D2K_H09_DIZINI, r, "")
        return _kural_ciktisi_yaz(O.D2K_H09_DIZINI, r,
                                  f"Ç2 (D2k) H09 birleşim R1={r['secim']['R1']} R2={r['secim']['R2']}")
    if a.cmd == "dondur":
        dg = dogrulama_karari(tb, tar, mod, C)
        bekleyen = [k for k, r in dg.items() if r["finalist"] is None]
        if bekleyen:
            print(f"doğrulama tamamlanmadı (finalist belli değil): {bekleyen}")
            return 3
        e1_eksik = [f"{r['finalist']}/s{s}" for r in dg.values() if r["finalist"] != "B0" for s in (4, 5)
                    if (tb[r["finalist"]]["seedler"].get(s) or {}).get("durum") != "TAMAM"]
        if e1_eksik and not a.e1_dusuruldu:
            print(f"E1 eksik: {e1_eksik} — önce `k4_kuyruk_uret.py d2k-e1` (bütçe gereği düşürüldüyse --e1-dusuruldu "
                  f"\"<gerekçe>\", Ek C §5)")
            return 3
        modeller = set()
        for kol, r in dg.items():
            for k in r["kararlar"]:
                for s, h in tb[k["varyant"]]["seedler"].items():
                    if h["durum"] == "TAMAM":
                        modeller.add(h["run_id"])
        for s, h in (tb.get(C.b0_varyant) or {}).get("seedler", {}).items():
            if h["durum"] == "TAMAM":
                modeller.add(h["run_id"])
        modeller |= {x for x in a.ek_run.split(",") if x}
        L = sorted(modeller)
        kayit = {"etap": "d2k", "calisma": "d2k", "zaman": O.simdi(), "mod": mod,
                 "finalistler": {k: r["finalist"] for k, r in dg.items()},
                 "e1_eksik": e1_eksik, "e1_dusuruldu_gerekce": a.e1_dusuruldu,
                 "modeller": {r: {"best_pt_sha256": O.sha256_dosya(O.RUNS / r / "ul" / "train" / "weights" / "best.pt")}
                              for r in L}}
        _yaz("k4-d2k-dondurma", kayit)
        return 0
    print(f"bilinmeyen alt komut: {a.cmd}")
    return 2


# ───────────── Çalışma 3 (Ç3, Ek E — deney-gelistirici, 2026-10-11) ─────────────
# Ç2 fonksiyonları DEĞİŞTİRİLMEDİ; Ç3 karşılıkları onları sarar (aynı formül, Ek E adları ve dosyaları).
def ek_e_dogrula():
    """Ön-kayıt dosyası (Ek E) değişmedi mi (M1)."""
    if O.sha256_dosya(O.EK_E) != O.EK_E_SHA256:
        raise SystemExit(f"HATA: {O.EK_E.name} sha256 ön-kayıttakinden farklı — Ç3 araçları durdu (M1)")


def d2kb_esikler_hesapla(b0: dict[int, dict], runlar: dict[int, str]) -> dict:
    """Ek E §2 (YALNIZ B0 d2kb s1–s5): korumalar = ort − 2·SD (Ç2 formülü), dilim mAP50 alt = ort − 0.010, futility
    S_bh ort > 0.955 → DUR, İNCELE ölçeği Ek C-1 formülü (Ç3 B0'ıyla). Hesap d2k_esikler_hesapla ile AYNI (o
    fonksiyon çağrılır); yalnız Ek E kimlikleri yazılır. m3 onaydan sonra (istatistik)."""
    if sorted(b0) != list(O.D2KB_P0_SEEDLERI):
        raise ValueError(f"B0 d2kb için s1–s5 gerekli, gelen {sorted(b0)}")
    assert O.D2KB_P0_SEEDLERI == O.D2K_P0_SEEDLERI and O.D2KB_FUTILITY_ESIK == O.D2K_FUTILITY_ESIK
    assert O.D2KB_MAP50_PAY == O.D2K_MAP50_PAY
    E = d2k_esikler_hesapla(b0, runlar)
    ort = E["S_bh_ort"]
    for k in ("ek_c_sha256", "m2", "m2_not"):
        E.pop(k)
    E.update({
        "_aciklama": "Ç3 (D2k-b) B0 kalibrasyonu — hipotezler/K4-protokol-ek-E-calisma3.md §2. YALNIZ B0 d2kb s1–s5'ten; "
                     "seçim yok. k4_karar.py --calisma d2kb esikler üretir; tarama/doğrulama/B2 ve A3 sürücüleri "
                     "buradan okur.",
        "ek_e_sha256": O.EK_E_SHA256, "calisma": "d2kb", "rejim": "d2kb", "alt_kume_seed": O.D2KB_ALT_KUME_SEED,
        "b0_varyant": O.B0_D2KB_VARYANT,
        "koruma_formul": "alt = B0 d2kb 5-seed ort − 2·SD (Ç2 formülü; Ek E §2)",
        "map50_formul": "her dilimde alt = o dilimin B0 d2kb 5-seed ort(mAP50) − 0.010 (Ek E §2)",
        "futility": {"esik": O.D2KB_FUTILITY_ESIK, "S_bh_ort": ort,
                     "karar": "DUR" if ort > O.D2KB_FUTILITY_ESIK else "DEVAM",
                     "kural": "B0 D2k-b S_bh 5-seed ort > 0.955 → Ç3 DURUR (Ek E §2; Ç2 ile aynı kural)"},
        "incele_formul": "k = max(1, (0.995 − S̄_bh(B0 d2kb)) / (0.995 − 0.96551)) — Ek C-1 formülü (Ek E §2)",
        "m3": None, "m3_not": "m3 = max(SD(B0 d2kb S_onay, 5 seed), 0.0021) — onaydan sonra `--calisma d2kb istatistik`",
    })
    return E


def d2kb_esik_oku(yol=None) -> dict | None:
    yol = Path(yol or O.D2KB_ESIK_YOLU)
    if not yol.exists():
        return None
    E = json.loads(yol.read_text(encoding="utf-8"))
    if E.get("ek_e_sha256") != O.EK_E_SHA256 or E.get("calisma") != "d2kb":
        raise ValueError(f"{yol}: Ek E sha256/çalışma uyuşmuyor ({E.get('ek_e_sha256')}, {E.get('calisma')})")
    return E


def d2kb_b0_uyum(tablo: dict, E: dict) -> None:
    """Tablodaki B0 d2kb hücreleri d2kb-esikler.json ile aynı koşumlar ve aynı S_bh mi (sessiz kayma yok)."""
    hs = (tablo.get(O.B0_D2KB_VARYANT) or {}).get("seedler", {})
    for s in O.D2KB_P0_SEEDLERI:
        h = hs.get(s) or {}
        if h.get("durum") != "TAMAM" or h.get("run_id") != E["b0_runlar"][str(s)]:
            raise ValueError(f"B0 d2kb s{s}: tablo {h.get('durum')}/{h.get('run_id')} ≠ eşik dosyası "
                             f"{E['b0_runlar'][str(s)]}")
        if abs(O.s_bh(h["metrics"]) - float(E["S_bh"][str(s)])) > 1e-12:
            raise ValueError(f"B0 d2kb s{s}: S_bh tablo ≠ eşik dosyası")


def d2kb_ikincil(tarama: dict) -> dict:
    """Ek E §5.2 (ayrı Holm ailesi, tek yönlü): H3_R1/R2 A3'ün 6 politikasının tarama Δ̄_T ortalaması > B2 / B1 (tam
    permütasyon 6 vs 6); H3_R3/R4 koruma-geçme oranı A3 > B2 / B1 (Fisher). Hesap d2k_ikincil ile AYNI (tabloda A3
    kolu 'ajan' adını taşır); yalnız test adları/aile metni Ek E."""
    r = d2k_ikincil(tarama)
    for v in r["kollar"].values():
        if "uyari" in v:
            v["uyari"] = v["uyari"].replace("Ek C §3", "Ek E §3")
    if "ajan" in r["kollar"]:
        r["kollar"]["ajan"]["not"] = "ajan kolu = A3 (geri beslemeli LLM ajanı, Ek E §3.2)"
    if r["testler"] is None:
        return r
    T = {}
    for k, v in r["testler"].items():
        v = dict(v)
        v["karsilastirma"] = v["karsilastirma"].replace("ajan", "A3")
        T[k.replace("H2_", "H3_")] = v
    return {"kollar": r["kollar"], "testler": T, "aile": "ikincil (Ek E §5.2), Holm–Bonferroni α=0.05, tek yönlü",
            "anlamlilik": r["anlamlilik"]}


def d2kb_birincil(S: dict, finalistler: dict) -> dict:
    """Ek E §5.1: H3_A A3 finalisti vs B0, H3_B A3 vs B2 finalisti, H3_C A3 vs B1 finalisti; S_onay eşleştirilmiş t
    (df = n−1, iki yönlü), Holm (aile α 0.05). Anlamlı = p_holm < 0.05 VE |etki| ≥ m3, m3 = max(SD(B0 S_onay),
    0.0021). Hesap d2k_birincil ile AYNI (taban 0.0021 iki ekte aynı); yalnız adlar Ek E."""
    assert O.D2KB_M3_TABAN == O.D2K_M2_TABAN
    r = d2k_birincil(S, finalistler, b0_varyant=O.B0_D2KB_VARYANT)
    T = {}
    for k, v in r["testler"].items():
        v = dict(v)
        if "uyari" in v:
            v["uyari"] = v["uyari"].replace("Ek C §6.1", "Ek E §5.1")
        if "ajan" in v:
            v["A3"] = v.pop("ajan")
        T[k.replace("H2_", "H3_")] = v
    return {"m3": r["m2"], "sd_b0_S_onay": r["sd_b0_S_onay"], "m3_taban": O.D2KB_M3_TABAN, "b0_S_onay": r["b0_S_onay"],
            "finalistler": finalistler, "testler": T,
            "aile": "birincil (Ek E §5.1), Holm–Bonferroni α=0.05, iki yönlü"}


def cmd_d2kb_esikler(a) -> int:
    tb = _tablo("sef", "d2kb")
    hs = (tb.get(O.B0_D2KB_VARYANT) or {}).get("seedler", {})
    dur = {s: (hs.get(s) or {}).get("durum", "EKSIK") for s in O.D2KB_P0_SEEDLERI}
    if any(d != "TAMAM" for d in dur.values()):
        print(f"B0 d2kb s1–s5 tamamlanmadı: {dur}")
        return 3
    E = d2kb_esikler_hesapla({s: hs[s]["metrics"] for s in O.D2KB_P0_SEEDLERI},
                             {s: hs[s]["run_id"] for s in O.D2KB_P0_SEEDLERI})
    E["kod_sha256"] = O.sha256_dosya(Path(__file__))
    yol = O.D2KB_ESIK_YOLU
    if yol.exists():
        eski = json.loads(yol.read_text(encoding="utf-8"))
        if _esik_cekirdek(eski) == _esik_cekirdek(E):
            print(f"{yol.name} zaten var ve aynı → yeniden yazılmadı")
            E = eski
        elif not a.zorla:
            print(f"HATA: {yol.name} farklı içerikle var — üzerine yazılmaz (--zorla yalnız B0-dışı d2kb koşumu yokken)")
            return 2
        elif any(r["kol"] != "B0" for r in tb.values()):
            print("HATA: B0-dışı d2kb koşumları var — eşikler artık değiştirilemez (M1)")
            return 2
        else:
            O.atomik_json(yol, E)
    else:
        O.atomik_json(yol, E)
    f = E["futility"]
    print(json.dumps({"S_bh": E["S_bh"], "S_bh_ort": E["S_bh_ort"], "S_bh_sd": E["S_bh_sd"],
                      "koruma_alt": E["koruma_alt"], "map50_alt": E["map50_alt"], "incele_olcek": E["incele_olcek"],
                      "futility": f}, ensure_ascii=False, indent=1))
    print(f"FUTILITY (Ek E §2): S_bh ort {f['S_bh_ort']:.5f} {'>' if f['karar'] == 'DUR' else '≤'} {f['esik']} → "
          f"{f['karar']}" + (" — Ç3 P0'dan sonra DURUR" if f["karar"] == "DUR" else ""))
    return 0


def cmd_d2kb_istatistik(C: Calisma, E: dict) -> int:
    O.okuma_izni(O.ONAY_DIZINI, "sef")
    tb = _tablo("sef", "d2kb")
    d2kb_b0_uyum(tb, E)
    tar = tarama_karari(tb, C.sabit_mod, C=C)
    r = {"calisma": "d2kb", "zaman": O.simdi(), "ikincil_5_2": d2kb_ikincil(tar), "anytime": anytime(tar)}
    pp = O.ONAY_DIZINI / "d2kb" / "onay_sonuclari.json"
    if pp.exists():
        harita = {k["run_id"]: (k["varyant"], k["seed"]) for k in _kosumlar("sef")}
        S = onay_tablosu(json.loads(pp.read_text(encoding="utf-8")), harita)
        dz = json.loads((O.SONUCLAR / "k4-d2kb-dondurma.json").read_text(encoding="utf-8"))
        r["birincil_5_1"] = d2kb_birincil(S, dz["finalistler"])
    else:
        r["birincil_5_1"] = {"durum": f"onay sonucu yok: {pp} (önce dondur + onay_degerlendir --etap d2kb)"}
    _yaz("k4-d2kb-istatistik", r)
    return 0 if pp.exists() else 3


def main_d2kb(a) -> int:
    """--calisma d2kb dalı (Ek E). Ç1/Ç2 dallarına hiç girmez."""
    ek_e_dogrula()
    rol = getattr(a, "rol", "sef")
    if a.cmd in ("b0-dogrula", "tam-esikler", "maliyet"):
        print(f"--calisma d2kb: '{a.cmd}' Ç1'e özgü (Ç3 karşılığı: esikler)")
        return 2
    if a.cmd in ("h08", "h09"):
        print(f"--calisma d2kb: '{a.cmd}' YOK — Ç3 ajan kolu A3 (geri beslemeli LLM, Ek E §3.2); kural kartı yok")
        return 2
    if a.cmd == "esikler":
        return cmd_d2kb_esikler(a)
    E = d2kb_esik_oku()
    if E is None:
        print(f"{O.D2KB_ESIK_YOLU} yok — önce P0 (B0 d2kb s1–s5) + `k4_karar.py --calisma d2kb esikler`")
        return 3
    if E["futility"]["karar"] == "DUR":
        print(f"FUTILITY DUR (Ek E §2: B0 D2k-b S_bh ort {E['futility']['S_bh_ort']:.5f} > {E['futility']['esik']}) — "
              f"Ç3 P0'dan sonra durdu; '{a.cmd}' koşulmaz")
        return 4
    C = Calisma.d2kb(E)
    if getattr(a, "mod", None) not in (None, C.sabit_mod):
        print(f"--calisma d2kb: Mod {C.sabit_mod} SABİT (Ek E §2); --mod {a.mod} kabul edilmez")
        return 2
    mod = C.sabit_mod
    if a.cmd == "istatistik":
        return cmd_d2kb_istatistik(C, E)
    tb = _tablo(rol, "d2kb")
    d2kb_b0_uyum(tb, E)
    if a.cmd == "mod":
        r = {"mod": mod, "N": O.N_MOD[mod], "sabit": True, "kaynak": "Ek E §2 — Mod B SABİT (sonuçtan bağımsız)"}
        if rol == "sef":
            r["betimsel_sigma"] = mod_karari(tb, C)
        _yaz("k4-d2kb-mod-karari" if rol == "sef" else "k4-d2kb-mod-karari-ajan", r)
        return 0
    tar = tarama_karari(tb, mod, C=C)
    if a.cmd == "tarama":
        if rol == "ajan":
            tar = {"ajan": tar.get("ajan", [])}
        _yaz("k4-d2kb-tarama" if rol == "sef" else "k4-d2kb-tarama-ajan", tar,
             _tarama_md(tar, mod, rol, "K4 Ç3 (D2k-b) tarama kararları (§4.1, Ek E §3; ajan = A3)"))
        return 0
    if a.cmd == "dogrulama":
        _yaz("k4-d2kb-dogrulama", dogrulama_karari(tb, tar, mod, C))
        return 0
    if a.cmd == "anytime":
        _yaz("k4-d2kb-anytime", anytime(tar))
        return 0
    if a.cmd == "dondur":
        dg = dogrulama_karari(tb, tar, mod, C)
        bekleyen = [k for k, r in dg.items() if r["finalist"] is None]
        if bekleyen:
            print(f"doğrulama tamamlanmadı (finalist belli değil): {bekleyen}")
            return 3
        e1_eksik = [f"{r['finalist']}/s{s}" for r in dg.values() if r["finalist"] != "B0" for s in (4, 5)
                    if (tb[r["finalist"]]["seedler"].get(s) or {}).get("durum") != "TAMAM"]
        if e1_eksik and not a.e1_dusuruldu:
            print(f"E1 eksik: {e1_eksik} — önce `k4_kuyruk_uret.py d2kb-e1` (bütçe gereği düşürüldüyse --e1-dusuruldu "
                  f"\"<gerekçe>\", Ek E §6)")
            return 3
        modeller = set()
        for kol, r in dg.items():
            for k in r["kararlar"]:
                for s, h in tb[k["varyant"]]["seedler"].items():
                    if h["durum"] == "TAMAM":
                        modeller.add(h["run_id"])
        for s, h in (tb.get(C.b0_varyant) or {}).get("seedler", {}).items():
            if h["durum"] == "TAMAM":
                modeller.add(h["run_id"])
        modeller |= {x for x in a.ek_run.split(",") if x}
        L = sorted(modeller)
        kayit = {"etap": "d2kb", "calisma": "d2kb", "zaman": O.simdi(), "mod": mod,
                 "finalistler": {k: r["finalist"] for k, r in dg.items()},
                 "e1_eksik": e1_eksik, "e1_dusuruldu_gerekce": a.e1_dusuruldu,
                 "modeller": {r: {"best_pt_sha256": O.sha256_dosya(O.RUNS / r / "ul" / "train" / "weights" / "best.pt")}
                              for r in L}}
        _yaz("k4-d2kb-dondurma", kayit)
        return 0
    print(f"bilinmeyen alt komut: {a.cmd}")
    return 2


# ───────────── §8 birincil aile (şef; onay sonuçları) ─────────────
def onay_tablosu(onay: dict, harita: dict) -> dict:
    """onay: onay_degerlendir.py çıktısı {"modeller": {run_id: {"metrikler": {...}}}}; harita: run_id → (varyant, seed).
    → {varyant: {seed: S_onay}}."""
    out: dict = {}
    for rid, r in onay["modeller"].items():
        v, s = harita[rid]
        out.setdefault(v, {})[int(s)] = O.s_onay(r["metrikler"])
    return out


def istatistik_hesapla(S_proxy: dict, finalistler: dict, S_tam: dict | None = None, tam_esik: dict | None = None,
                       ajan_tam_varyant: str | None = None) -> dict:
    """§8.1. S_proxy/S_tam: {varyant: {seed: S_onay}} (B0 = 'baseline_proxy' / 'baseline'); finalistler: {kol: varyant
    ya da 'B0'}. H_A (tam, eşleştirilmiş t df=n−1), H_B/H_C (proxy, havuzlanmış-varyans t; df<6 → df=n−1), Holm,
    'anlamlı' = Holm p < 0.05 VE |etki| ≥ m."""
    b0p = S_proxy[O.B0_PROXY_VARYANT]
    havuz = []
    for v, d in S_proxy.items():
        if v == O.B0_PROXY_VARYANT:
            continue
        g = [d[s] - b0p[s] for s in sorted(d) if s in b0p]
        if len(g) >= 2:
            havuz.append(g)
    sd_onay, df_h = havuz_sd(havuz)
    sonuc = {"sigma_delta_onay": sd_onay, "df_havuz": df_h, "testler": {}}
    aj = finalistler.get("ajan")
    aj_v = O.B0_PROXY_VARYANT if aj in (None, "B0") else aj
    for ad, kol in (("H_B", "B1"), ("H_C", "B2")):
        rv = finalistler.get(kol)
        rv = O.B0_PROXY_VARYANT if rv in (None, "B0") else rv
        if aj_v == rv:
            sonuc["testler"][ad] = {"atlandi": "iki finalist aynı (ikisi de B0)"}
            continue
        ortak = sorted(set(S_proxy[aj_v]) & set(S_proxy[rv]))
        D = [S_proxy[aj_v][s] - S_proxy[rv][s] for s in ortak]
        r = havuzlanmis_t(D, sd_onay, df_h)
        sonuc["testler"][ad] = {**r, "seedler": ortak, "ajan": aj_v, "rakip": rv, "m": O.M_PROXY}
    if S_tam is not None and ajan_tam_varyant:
        b0t = S_tam[O.B0_TAM_VARYANT]
        ortak = sorted(set(S_tam[ajan_tam_varyant]) & set(b0t))
        D = [S_tam[ajan_tam_varyant][s] - b0t[s] for s in ortak]
        mt = (tam_esik or {}).get("m_tam", O.M_TAM_TABAN)
        sonuc["testler"]["H_A"] = {**eslestirilmis_t(D), "seedler": ortak, "m": mt}
    p = {k: v["p"] for k, v in sonuc["testler"].items() if "p" in v}
    hp = holm(p) if p else {}
    for k, q in hp.items():
        r = sonuc["testler"][k]
        r["p_holm"] = q
        r["anlamli"] = anlamli(q, r["ort"], r["m"])
    return sonuc


def cmd_istatistik(a) -> int:
    O.okuma_izni(O.ONAY_DIZINI, "sef")
    pp = O.ONAY_DIZINI / "proxy" / "onay_sonuclari.json"
    if not pp.exists():
        print(f"onay sonucu yok: {pp}")
        return 3
    harita = {k["run_id"]: (k["varyant"], k["seed"]) for k in _kosumlar("sef")}
    S_p = onay_tablosu(json.loads(pp.read_text(encoding="utf-8")), harita)
    dz = json.loads((O.SONUCLAR / "k4-dondurma-proxy.json").read_text(encoding="utf-8"))
    tp = O.ONAY_DIZINI / "tam" / "onay_sonuclari.json"
    S_t, aj_t, te = None, None, None
    if tp.exists():
        S_t = onay_tablosu(json.loads(tp.read_text(encoding="utf-8")), harita)
        aj_t = dz["finalistler"].get("ajan")
        te_yol = O.SONUCLAR / "k4-tam-esikler.json"
        te = json.loads(te_yol.read_text(encoding="utf-8")) if te_yol.exists() else None
    r = istatistik_hesapla(S_p, dz["finalistler"], S_t, te, aj_t if aj_t not in (None, "B0") else None)
    _yaz("k4-istatistik", r)
    return 0



# ═════════════ Çalışma 4 (Ç4, Ek F — deney-gelistirici, 2026-10-12) ═════════════
# hipotezler/K4-protokol-ek-F-calisma4.md. Ç1–Ç3 fonksiyonlarına DOKUNULMAZ; burada yalnız yeni c4_* fonksiyonları.
# Tablo anahtarı = politika: "B0", "m04" (ortak başlangıç; iki kolun ortak değerlendirmesi), aksi hâlde varyant adı
# (A3_llm_c4_jNN / B2_tune_c4_mNN / A3_soguk_c4_jNN). B0 ve m04'ün P0 seed'leri (s1–s5) c4-esikler.json'dan okunur
# (Ç1 run'ları + P0 val_olcek değerlendirmesi ya da R başarısızsa Ç4 yeniden koşumları; §7.2).
C4_ESIK_CEKIRDEK_DISI = ("zaman", "kod_sha256")
_C4_A3 = re.compile(r"^A3_llm_c4_(j\d+)$")
_C4_A3S = re.compile(r"^A3_soguk_c4_(j\d+)$")
_C4_B2 = re.compile(r"^B2_tune_c4_(m\d+)$")
C4_KOLLAR = ("A3", "B2")        # birincil arama kolları (A3' ve B2')
C4_KOL_ADI = {"A3": "A3'", "B2": "B2'", "A3s": "A3'-soğuk", "B0": "B0", "m04": "m04 (ortak başlangıç)"}
C4_PLAN_BIRIM_PAY = 1.15        # Ek F §12.1: plan birimi = ölçülen × 1.15
C4_TAVAN_SA = 70.0              # Ek F §12 Ç4 tavanı


def c4_kol_bul(varyant):
    """Ç4 varyantı → (kol, kimlik). B0: ('B0','B0'); m04 yeniden koşumu: ('m04','m04'); A3': ('A3','j01');
    A3'-soğuk: ('A3s','j01'); B2': ('B2','m01'); başka her şey (Ç1–Ç3 adları dahil): (None, None)."""
    v = str(varyant)
    if v == O.B0_C4_VARYANT:
        return "B0", "B0"
    if v == O.M04_C4_VARYANT:
        return "m04", "m04"
    for kol, rx in (("A3", _C4_A3), ("A3s", _C4_A3S), ("B2", _C4_B2)):
        m = rx.match(v)
        if m:
            return kol, m.group(1)
    return None, None


def c4_anahtar(varyant):
    kol, _ = c4_kol_bul(varyant)
    if kol in ("B0", "m04"):
        return kol
    return str(varyant) if kol else None


def _AU():
    p = str(O.WS / "varyantlar" / "_ortak")
    if p not in sys.path:
        sys.path.insert(0, p)
    import arama_uzayi as AU
    return AU


# ───────────── tablo ─────────────
def c4_tablo(kosumlar: list[dict], E: dict, mekanik=None) -> dict:
    """→ {anahtar: {"kol", "pid", "varyant", "sira", "seedler": {seed: hücre}}}. Yalnız rejim c4 koşumları; B0/m04'ün
    eşik dosyasındaki seed'leri (kaynak_runlar) koşumlardan DEĞİL eşik dosyasından gelir (aynı seed'in R koşumu ya da
    yeniden koşumu tabloya ikinci kez girmez). hücre_durumu (Ç1 §4.1(c) arıza kuralı) aynen kullanılır."""
    sabit = {k: {int(s): r for s, r in E["kaynak_runlar"][k].items()} for k in ("B0", "m04")}
    kullanilan = {r for d in sabit.values() for r in d.values()}
    gr: dict = {}
    for k in kosumlar:
        if k["rejim"] != "c4":
            continue
        key = c4_anahtar(k["varyant"])
        if key is None or k["run_id"] in kullanilan:
            continue
        s = int(k["seed"])
        if key in sabit and s in sabit[key]:
            continue
        kol, pid = c4_kol_bul(k["varyant"])
        v = gr.setdefault(key, {"kol": kol, "pid": pid, "varyant": k["varyant"], "sira": k["baslangic"], "_d": {}})
        v["sira"] = min(v["sira"], k["baslangic"])
        v["_d"].setdefault(s, []).append(k)
    for v in gr.values():
        v["seedler"] = {s: hucre_durumu(sorted(d, key=lambda x: x["baslangic"]), mekanik)
                        for s, d in v.pop("_d").items()}
    for key, alan, var in (("B0", "b0_metrikler", O.B0_C4_VARYANT), ("m04", "m04_metrikler", O.M04_C4_VARYANT)):
        v = gr.setdefault(key, {"kol": key, "pid": key, "varyant": var, "sira": "", "seedler": {}})
        v["sira"] = ""  # m04 Ç1'de (ya da R başarısızsa P0'da) koşuldu → eşitlikte ÖNCE koşulan (Ek F §6.2)
        for s, r in sabit[key].items():
            v["seedler"][s] = {"durum": "TAMAM", "metrics": E[alan][str(s)], "run_id": r, "ariza": 0,
                               "baslangic": "", "kaynak": "c4-esikler.json"}
    return gr


# ───────────── sinyal, korumalar, Δ, W ─────────────
def c4_s(m: dict, E: dict) -> float:
    return O.s_genis(m, tuple(E["dilimler"]))


def c4_koruma(metrikler: list[dict], E: dict) -> dict:
    """Ek F §3.1: her dilimde ort ≥ alt_d (m04 referanslı), val ort ≥ B0 ort − 2·SD_B0, her dilimde (val dahil)
    mAP50 ort ≥ 0.990 (altı = boru hattı şüphesi → İNCELE bayrağı). Eşitlik geçer."""
    ihlal, boru = [], []
    for k, alt in E["koruma_alt"].items():
        ort = st.mean(float(m[k]) for m in metrikler)
        if ort < alt:
            ihlal.append(f"{k} ort {ort:.5f} < {alt:.5f} (dilim alt sınırı)")
    ort = st.mean(float(m["val_mAP50_95"]) for m in metrikler)
    if ort < E["genel_val_alt"]:
        ihlal.append(f"val_mAP50_95 ort {ort:.5f} < {E['genel_val_alt']:.5f} (genel val alt sınırı)")
    for k in O.C4_MAP50_ANAHTARLARI:
        ort = st.mean(float(m[k]) for m in metrikler)
        if ort < E["map50_alt"]:
            boru.append(f"{k} ort {ort:.4f} < {E['map50_alt']}")
    return {"gecti": not ihlal and not boru, "ihlal": ihlal + boru, "boru_hatti_suphesi": bool(boru)}


def _c4_hucre(T, key, s):
    h = (T.get(key) or {}).get("seedler", {}).get(s)
    return h if h and h.get("durum") == "TAMAM" else None


def c4_deltalar(T: dict, key: str, seedler, E: dict) -> list[float] | None:
    """Δ(v,k) = S_genis(v,k) − S_genis(B0,k), eşleştirilmiş (aynı seed). Eksik hücre → None."""
    out = []
    for s in seedler:
        h, b = _c4_hucre(T, key, s), _c4_hucre(T, "B0", s)
        if h is None or b is None:
            return None
        out.append(c4_s(h["metrics"], E) - c4_s(b["metrics"], E))
    return out


def c4_W(T: dict, key: str, s: int, E: dict) -> float | None:
    """Ek F §1.2 ikincil: göreli en kötü dilim W(v,k) = min_d [S_d(v,k) − S_d(B0,k)]."""
    h, b = _c4_hucre(T, key, s), _c4_hucre(T, "B0", s)
    if h is None or b is None:
        return None
    return min(float(h["metrics"][f"{d}_mAP50_95"]) - float(b["metrics"][f"{d}_mAP50_95"]) for d in E["dilimler"])


def c4_dilim_delta(T: dict, key: str, seedler, E: dict) -> dict | None:
    out = {}
    for d in ("val",) + tuple(O.C4_DILIMLER):
        v = []
        for s in seedler:
            h, b = _c4_hucre(T, key, s), _c4_hucre(T, "B0", s)
            if h is None or b is None:
                return None
            v.append(float(h["metrics"][f"{d}_mAP50_95"]) - float(b["metrics"][f"{d}_mAP50_95"]))
        out[d] = st.mean(v)
    return out


# ───────────── tarama (Ek F §6.2) ─────────────
def c4_politika_tarama(T: dict, key: str, E: dict) -> dict:
    r = T[key]
    S = O.C4_TARAMA_SEEDLERI
    hucreler = [r["seedler"].get(s, {"durum": "EKSIK"}) for s in S]
    dur = [h["durum"] for h in hucreler]
    base = {"anahtar": key, "varyant": r["varyant"], "kol": r["kol"], "pid": r["pid"], "sira": r["sira"],
            "seedler": list(S)}
    if "OLDU_TEKNIK" in dur:
        return {**base, "karar": "ÖLDÜR", "neden": "(c) iki teknik arıza"}
    if "MEKANIK" in dur:
        return {**base, "karar": "İNCELE-MEKANİK", "neden": "mekanik kapı ihlali: " + "; ".join(
            sum((h.get("ihlal", []) for h in hucreler), []))}
    if any(d in ("EKSIK", "KOSUYOR", "ARIZA_1") for d in dur):
        return {**base, "karar": "BEKLİYOR", "neden": f"seed durumları {dict(zip(S, dur))}",
                "yeniden_kos": [s for s, h in zip(S, hucreler) if h["durum"] == "ARIZA_1"]}
    d = c4_deltalar(T, key, S, E)
    dT = sifir_kirp(st.mean(d))
    kor = c4_koruma([h["metrics"] for h in hucreler], E)
    W = {s: c4_W(T, key, s, E) for s in S}
    out = {**base, "delta_T": dT, "deltalar": d, "koruma": kor, "W": W, "W_ort": st.mean(W.values()),
           "dilim_delta": c4_dilim_delta(T, key, S, E),
           "S_genis": {s: c4_s(h["metrics"], E) for s, h in zip(S, hucreler)}}
    if not kor["gecti"]:
        return {**out, "karar": "ÖLDÜR", "neden": "(b) koruma ihlali: " + "; ".join(kor["ihlal"]),
                "incele_bayragi": kor["boru_hatti_suphesi"]}
    if dT <= 0:
        return {**out, "karar": "ÖLDÜR", "neden": f"(a) Δ̄_T = {dT:+.5f} ≤ 0"}
    if dT > E["incele_esik"]:
        return {**out, "karar": "İNCELE", "neden": f"görülmemiş kadar iyi: Δ̄_T {dT:+.5f} > {E['incele_esik']:.5f} "
                                                   f"(0.0094·c, §6.2)", "esik": E["incele_esik"]}
    return {**out, "karar": "ADAY", "neden": "ok", "esik": E["incele_esik"]}


def c4_tarama(T: dict, E: dict) -> dict:
    """Kol başına tarama kararları. A3' ve B2' havuzu = {m04} ∪ kolun 6 yeni politikası (m04 iki kolda AYNI karar,
    `ortak: True`). ADAY sırası Δ̄_T azalan, eşitlikte ÖNCE koşulan (m04 en önce); ilk 2 → DOĞRULAMAYA.
    A3'-soğuk (A3s): yalnız tarama, doğrulama yok (Ek F §8.4)."""
    kollar = {"A3": [], "B2": [], "A3s": []}
    for key, r in T.items():
        if r["kol"] in kollar:
            kollar[r["kol"]].append(c4_politika_tarama(T, key, E))
    m04 = c4_politika_tarama(T, "m04", E) if "m04" in T else None
    for kol in C4_KOLLAR:
        L = sorted(kollar[kol], key=lambda x: x["sira"])
        if m04 is not None:
            L.insert(0, {**m04, "ortak": True})
        adaylar = sorted([x for x in L if x["karar"] == "ADAY"], key=lambda x: (-x["delta_T"], x["sira"]))
        for i, x in enumerate(adaylar, start=1):
            x["sira_no"] = i
            x["sonuc"] = "DOĞRULAMAYA" if i <= 2 else f"ELENDİ (sıra {i})"
        for x in L:
            x.setdefault("sonuc", x["karar"])
        kollar[kol] = L
    kollar["A3s"] = sorted(kollar["A3s"], key=lambda x: x["sira"])
    for x in kollar["A3s"]:
        x["sonuc"] = f"{x['karar']} (ablasyon; doğrulama yok, §8.4)"
    if not kollar["A3s"]:
        kollar.pop("A3s")
    return kollar


# ───────────── doğrulama (Ek F §6.3) ─────────────
def c4_dogrulama(T: dict, tar: dict, E: dict) -> dict:
    """İlk 2 × s3. TUT: Δ(v,3) > 0 VE s1–s3 ortalamasıyla §3 korumaları. Kol finalisti: TUT'lar arasında s1–s3 ort.
    Δ en büyük (eşitlikte önce koşulan). TUT yoksa: m04 (taramada korumaları geçtiyse) yoksa B0. Kol taraması tamam
    değilse (6 politika yok / BEKLİYOR / İNCELE-MEKANİK) finalist None."""
    out = {}
    for kol in C4_KOLLAR:
        L = tar.get(kol, [])
        yeni = [x for x in L if not x.get("ortak")]
        sorun = [f"{x['varyant']} {x['karar']}" for x in L if x["karar"] in ("BEKLİYOR", "İNCELE-MEKANİK")]
        if len(yeni) < O.C4_TUR_SAYISI:
            sorun.append(f"{len(yeni)}/{O.C4_TUR_SAYISI} yeni politika taranmış")
        incele = [x["varyant"] for x in L if x["karar"] == "İNCELE"]
        kararlar = []
        for x in L:
            if x.get("sonuc") != "DOĞRULAMAYA":
                continue
            key = x["anahtar"]
            hs = {s: T[key]["seedler"].get(s, {"durum": "EKSIK"}) for s in (1, 2, 3)}
            dur = {s: h["durum"] for s, h in hs.items()}
            if any(d == "OLDU_TEKNIK" for d in dur.values()):
                kararlar.append({"anahtar": key, "karar": "ÖLDÜR", "neden": "(c) iki teknik arıza", "sira": x["sira"]})
                continue
            if any(d != "TAMAM" for d in dur.values()):
                kararlar.append({"anahtar": key, "karar": "BEKLİYOR", "neden": f"seed durumları {dur}",
                                 "sira": x["sira"], "yeniden_kos": [s for s, d in dur.items() if d == "ARIZA_1"]})
                continue
            d123 = c4_deltalar(T, key, (1, 2, 3), E)
            d3 = sifir_kirp(d123[2])
            kor3 = c4_koruma([hs[s]["metrics"] for s in (1, 2, 3)], E)
            tut = d3 > 0 and kor3["gecti"]
            neden = "ok" if tut else ("Δ(v,3) ≤ 0" if d3 <= 0 else "s1–s3 koruma ihlali: " + "; ".join(kor3["ihlal"]))
            kararlar.append({"anahtar": key, "karar": "TUT" if tut else "ÖLDÜR", "delta_3": d3, "deltalar_123": d123,
                             "delta_ort_123": sifir_kirp(st.mean(d123)), "koruma3": kor3, "neden": neden,
                             "sira": x["sira"], "W": {s: c4_W(T, key, s, E) for s in (1, 2, 3)}})
        m04x = next((x for x in L if x["anahtar"] == "m04"), None)
        m04_gecti = bool(m04x and (m04x.get("koruma") or {}).get("gecti"))
        if sorun or any(k["karar"] == "BEKLİYOR" for k in kararlar):
            out[kol] = {"kararlar": kararlar, "finalist": None, "geri_donus": None,
                        "not": "kesin değil: " + "; ".join(sorun + [k["anahtar"] for k in kararlar
                                                                    if k["karar"] == "BEKLİYOR"])}
            continue
        tutlar = sorted([k for k in kararlar if k["karar"] == "TUT"], key=lambda k: (-k["delta_ort_123"], k["sira"]))
        if tutlar:
            fin, geri, notu = tutlar[0]["anahtar"], False, "TUT içinde s1–s3 ort. Δ en büyük (§6.3)"
        elif m04_gecti:
            fin, geri, notu = "m04", True, "TUT yok → ortak başlangıç m04 (taramada korumaları geçti; §6.3 sapma)"
        else:
            fin, geri, notu = "B0", True, "TUT yok ve m04 taramada korumayı geçmedi → B0 (§6.3)"
        out[kol] = {"kararlar": kararlar, "finalist": fin, "geri_donus": geri, "not": notu,
                    "incele_bekleyen": incele}
    return out


# ───────────── politika kimliği (eğitimde etkili içerik; Ek F §6.4 "sha256 eşit") ─────────────
def c4_politika_kimligi(key: str, kayit: dict | None = None) -> str:
    """Eğitimi belirleyen içeriğin sha256'sı (uzay/3 tam politikasına normalleştirilmiş). B0 = varsayılan; m04 = Ç1
    politika dosyası (uzay/2 B2 dosyası → uzay/3). Aynı kimlik = aynı eğitim (ör. A3' m04'ü aynen önerirse)."""
    AU = _AU()
    if key == "B0":
        p = AU.varsayilan_politika(AU.SURUM_3)
    else:
        if key == "m04":
            yol = O.M04_POLITIKA
        else:
            kayit = kayit if kayit is not None else json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8"))
            r = (kayit.get("politikalar") or {}).get(key)
            if r is None:
                raise ValueError(f"{key} politika kaydında yok")
            yol = O.WS / r["yol"]
        d = json.loads(Path(yol).read_text(encoding="utf-8"))
        if d.get("_surum") == AU.SURUM_3:
            p = AU.dogrula(d["_politika"], AU.SURUM_3)  # uzay/3 dosyasında _politika tam 32 boyut
        elif "_b2_yerel" in d:
            p = AU.b2_dosyasindan_politika(d)
        else:
            p = AU.yukselt(d["_politika"], AU.SURUM_3)
    return O.sha256_metin(json.dumps(p, sort_keys=True))


# ───────────── final (Ek F §6.4) ─────────────
def c4_final(T: dict, tar: dict, dg: dict, E: dict, kimlik: dict | None = None) -> dict:
    """Finalistler (A3', B2') ve B0 × s4–s13. İki finalist aynı politikaysa (kimlik eşit) tek kol. → {"finalistler",
    "politikalar": {anahtar: {...}}, "eksik": [(anahtar, seed)], "durum"}. Final koruması (§3.1, s4–s13 ort.)."""
    fin = {kol: (dg.get(kol) or {}).get("finalist") for kol in C4_KOLLAR}
    if any(v is None for v in fin.values()):
        return {"durum": "BEKLİYOR", "neden": f"finalist belli değil: {fin}", "finalistler": fin}
    kimlik = kimlik if kimlik is not None else {k: c4_politika_kimligi(k) for k in set(fin.values()) | {"B0", "m04"}}
    roller: dict = {}
    for kol, key in fin.items():
        roller.setdefault(key, []).append(kol)
    roller.setdefault("B0", []).append("B0")
    F = O.C4_FINAL_SEEDLERI
    pol, eksik = {}, []
    tar_dt = {x["anahtar"]: x.get("delta_T") for L in tar.values() for x in L}
    for key, rl in roller.items():
        hs = {s: ((T.get(key) or {}).get("seedler") or {}).get(s, {"durum": "EKSIK"}) for s in F}
        e = [s for s, h in hs.items() if h["durum"] != "TAMAM"]
        eksik += [(key, s) for s in e]
        x = {"roller": rl, "kimlik": kimlik[key], "seed_durumlari": {s: h["durum"] for s, h in hs.items()},
             "eksik_seedler": e}
        if not e and all(_c4_hucre(T, "B0", s) for s in F):
            ms = [hs[s]["metrics"] for s in F]
            d = [0.0] * len(F) if key == "B0" else c4_deltalar(T, key, F, E)
            x.update({"S_genis_ort": st.mean(c4_s(m, E) for m in ms), "delta_final": st.mean(d), "deltalar": d,
                      "koruma_final": c4_koruma(ms, E),
                      "W_ort": st.mean(c4_W(T, key, s, E) for s in F) if key != "B0" else 0.0,
                      "dilim_delta": c4_dilim_delta(T, key, F, E) if key != "B0" else None,
                      "run_id": {s: hs[s]["run_id"] for s in F}})
            if key != "B0" and tar_dt.get(key) is not None:
                x["kuculme"] = tar_dt[key] - x["delta_final"]  # §8.3: Δ̄_T(s1,s2) − Δ̄_final(s4–s13)
        pol[key] = x
    ayni = kimlik[fin["A3"]] == kimlik[fin["B2"]]
    return {"durum": "TAMAM" if not eksik else "EKSİK", "finalistler": fin, "ayni_politika": ayni,
            "kimlik": {k: kimlik[k] for k in pol}, "politikalar": pol, "eksik": eksik,
            "final_seedleri": list(F)}


# ───────────── anytime (Ek F §8.2) ─────────────
def c4_anytime(tar: dict) -> dict:
    """Kol başına: değerlendirme 1 = B0 (Δ=0), A3'/B2' için 2 = m04 (ortak), sonra yeni politikalar koşum sırasıyla.
    En iyi = korumayı geçen politikalar arasında en büyük Δ̄_T. Kesit 5 ve son."""
    out = {}
    for kol, L in tar.items():
        satir = [{"n": 1, "varyant": "B0", "delta_T": 0.0, "en_iyi": 0.0}]
        en = 0.0
        for x in L:  # L zaten sira düzeninde (m04 başta)
            if "delta_T" not in x:
                continue
            g = (x.get("koruma") or {}).get("gecti", False)
            if g:
                en = max(en, x["delta_T"])
            satir.append({"n": len(satir) + 1, "varyant": x["varyant"], "delta_T": x["delta_T"], "gecerli": g,
                          "en_iyi": en})
        out[kol] = {"satirlar": satir, "kesit_5": satir[4]["en_iyi"] if len(satir) >= 5 else None,
                    "kesit_son": satir[-1]["en_iyi"], "n": len(satir)}
    return out


# ───────────── P0 eşikleri (Ek F §4.1) ─────────────
def c4_r_karari(m: dict, run_id: str) -> dict:
    """Ek F §7.2: beklenti E (durdurucu) val ∈ [0.97737, 0.98661]; yeniden kullanım |val − 0.98019| ≤ 0.0005 VE
    |S_bh − 0.96313| ≤ 0.0010 (şef kararı K4)."""
    val, sbh = float(m["val_mAP50_95"]), O.s_bh(m)
    e = O.C4_R_ARALIK[0] <= val <= O.C4_R_ARALIK[1]
    fv, fs = val - O.C4_R_VAL_REF, sbh - O.C4_R_SBH_REF
    yk = e and abs(fv) <= O.C4_R_VAL_TOL + EPS and abs(fs) <= O.C4_R_SBH_TOL + EPS
    return {"run_id": run_id, "val_mAP50_95": val, "S_bh": sbh, "E_aralik": list(O.C4_R_ARALIK), "E_gecti": e,
            "fark_val": fv, "fark_S_bh": fs, "tolerans": {"val": O.C4_R_VAL_TOL, "S_bh": O.C4_R_SBH_TOL},
            "yeniden_kullanim": bool(yk), "toplam_sn": m.get("toplam_sn"),
            "karar": ("DUR — beklenti E ihlali: kuyruk durur, boru hattı teşhisi (§7.2, §15)" if not e else
                      "Ç1 B0 s1–s5 ve m04 s1–s5 run'ları yeniden kullanılır (§7.2)" if yk else
                      "Ç1 run'ları KULLANILMAZ: B0 s2–s5 + m04 s1–s5 Ç4'te yeniden koşulur (≤ 9; §7.2, düşme D1)")}


def c4_esikler_hesapla(b0: dict[int, dict], m04: dict[int, dict], kaynak: dict, r_karari: dict,
                       dilimler=O.C4_DILIMLER, sef_karari: str | None = None, sigma_betimsel: dict | None = None,
                       p0_kaynak: dict | None = None) -> dict:
    """Ek F §3.1 / §4.1 / §4.2 / §6.2. b0, m04: {seed: metrics (C4_ZORUNLU_METRIKLER dahil)} s1–s5. Değerler HAM."""
    S = list(O.C4_P0_SEEDLERI)
    if sorted(b0) != S or sorted(m04) != S:
        raise ValueError(f"B0 ve m04 için s1–s5 gerekli (B0 {sorted(b0)}, m04 {sorted(m04)})")
    met = {}
    for pol, M in (("B0", b0), ("m04", m04)):
        met[pol] = {}
        for ad in O.C4_ZORUNLU_METRIKLER:
            v = {s: float(M[s][ad]) for s in S}
            met[pol][ad] = {**{str(s): v[s] for s in S}, "ort": st.mean(v.values()), "sd": st.stdev(v.values())}
    dil_tam = list(O.C4_DILIMLER)
    futility_ort = met["B0"]["val_olcek_mAP50_95"]["ort"]
    doygun = futility_ort >= O.C4_FUTILITY_OLCEK
    if doygun and sef_karari == "a":
        dilimler, fk = [d for d in dil_tam if d != "val_olcek"], "DEVAM_4_DILIM"
    elif doygun and sef_karari == "b":
        fk = "DUR"
    elif doygun:
        fk = "SEF_KARARI_GEREKLI"
    else:
        fk = "DEVAM"
    dilimler = list(dilimler)
    koruma, koruma_bilgi = {}, {}
    for d in dil_tam:
        k = f"{d}_mAP50_95"
        sb, sm = met["B0"][k]["sd"], met["m04"][k]["sd"]
        sig = math.sqrt((sb ** 2 + sm ** 2) / 2)
        marj = max(O.C4_KORUMA_K * sig, O.C4_KORUMA_TABAN)
        koruma[k] = met["m04"][k]["ort"] - marj
        koruma_bilgi[k] = {"ref_m04_ort": met["m04"][k]["ort"], "sd_B0": sb, "sd_m04": sm, "sigma_havuz": sig,
                           "marj": marj, "alt": koruma[k]}
    genel = met["B0"]["val_mAP50_95"]["ort"] - 2 * met["B0"]["val_mAP50_95"]["sd"]
    sg = {pol: {str(s): O.s_genis(M[s], tuple(dilimler)) for s in S} for pol, M in (("B0", b0), ("m04", m04))}
    ort_b0 = st.mean(sg["B0"].values())
    c = max(1.0, (O.D2K_INCELE_TAVAN - ort_b0) / (O.D2K_INCELE_TAVAN - O.D2K_INCELE_C1_B0))
    return {
        "_aciklama": "Ç4 P0 kalibrasyonu — hipotezler/K4-protokol-ek-F-calisma4.md §3.1/§4.1. YALNIZ B0 ve m04 s1–s5'ten; "
                     "seçim yok. k4_karar.py --calisma c4 esikler üretir; tarama/doğrulama/final, B2' ve A3' sürücüleri "
                     "buradan okur. Sonradan DEĞİŞMEZ (M1).",
        "calisma": "c4", "ek_f_sha256": None, "zaman": O.simdi(), "rejim": "c4", "dilimler": dilimler,
        "dilimler_tam": dil_tam, "r_karari": r_karari, "kaynak_runlar": {k: {str(s): v for s, v in d.items()}
                                                                       for k, d in kaynak.items()},
        "p0_kaynak": p0_kaynak,
        "b0_metrikler": {str(s): {k: float(b0[s][k]) for k in O.C4_ZORUNLU_METRIKLER} for s in S},
        "m04_metrikler": {str(s): {k: float(m04[s][k]) for k in O.C4_ZORUNLU_METRIKLER} for s in S},
        "metrik_ozet": met, "S_genis": sg, "S_genis_ort": {k: st.mean(v.values()) for k, v in sg.items()},
        "S_genis_sd": {k: st.stdev(v.values()) for k, v in sg.items()},
        "koruma_alt": koruma, "koruma_bilgi": koruma_bilgi,
        "koruma_formul": "alt_d = ref_d(m04 5-seed ort) − max(2·σ_d, 0.0010), σ_d = √[(SD_B0,d² + SD_m04,d²)/2] (§3.1)",
        "genel_val_alt": genel, "genel_val_formul": "val_mAP50_95 ≥ B0 5-seed ort − 2·SD_B0 (Ç1 §3; §3.1)",
        "map50_alt": O.C4_MAP50_ALT, "map50_anahtarlari": list(O.C4_MAP50_ANAHTARLARI),
        "incele_olcek": c, "incele_esik": O.C4_INCELE_TABAN * c,
        "incele_formul": "Δ̄_T > 0.0094·c, c = max(1, (0.995 − S̄_genis(B0)) / (0.995 − 0.96551)) (§6.2)",
        "futility": {"esik": O.C4_FUTILITY_OLCEK, "val_olcek_B0_ort": futility_ort, "doygun": doygun,
                     "sef_karari": sef_karari, "karar": fk,
                     "kural": "P0'da val_olcek B0 5-seed ort ≥ 0.990 → ŞEF KARARI (a: S_genis 4 dilim, sapma beyanı; "
                              "b: Ç4 P0'da biter) (§4.2, K5)"},
        "sigma_delta_betimsel": sigma_betimsel,
        "mod": O.C4_MOD, "tarama_seedleri": list(O.C4_TARAMA_SEEDLERI),
        "dogrulama_seedleri": list(O.C4_DOGRULAMA_SEEDLERI), "final_seedleri": list(O.C4_FINAL_SEEDLERI),
        "tur_sayisi": O.C4_TUR_SAYISI,
    }


def c4_esik_oku(yol=None) -> dict | None:
    yol = Path(yol or O.C4_ESIK_YOLU)
    if not yol.exists():
        return None
    E = json.loads(yol.read_text(encoding="utf-8"))
    if E.get("calisma") != "c4":
        raise ValueError(f"{yol}: çalışma {E.get('calisma')} ≠ c4")
    return E


def c4_esik_cekirdek_sha(E: dict) -> str:
    return O.sha256_metin(json.dumps({k: v for k, v in E.items() if k not in C4_ESIK_CEKIRDEK_DISI},
                                     ensure_ascii=False, sort_keys=True))


def c4_sigma_betimsel(runs=None) -> dict:
    """Ek F §4.1(3) betimsel: Ç1 Mod B ölçüm politikalarının (H01, H02, k00, k01, m01, m02; s1+s2) σ̂_Δ'sı, S_bh ve
    4-dilim ortalaması (blur, weather, tilt, db) ile. σ̂² = (1/m) Σ [Δ(i,1) − Δ(i,2)]² / 2 (Ç1 §6.2 formülü)."""
    tb = _tablo("sef", "proxy")
    olc = olcum_varyantlari(tb)
    out = {}
    for ad, fn in (("S_bh", O.s_bh), ("S_4dilim", lambda m: O.s_genis(m, ("val_blur", "weather_dev", "val_tilt",
                                                                          "val_db")))):
        terimler, kullanilan = [], []
        for v in olc:
            d = []
            for s in (1, 2):
                h, b = tb[v]["seedler"].get(s) or {}, (tb.get(O.B0_PROXY_VARYANT) or {}).get("seedler", {}).get(s) or {}
                if h.get("durum") != "TAMAM" or b.get("durum") != "TAMAM":
                    break
                d.append(fn(h["metrics"]) - fn(b["metrics"]))
            if len(d) == 2:
                terimler.append((d[0] - d[1]) ** 2 / 2)
                kullanilan.append(v)
        out[ad] = {"sigma_delta": math.sqrt(st.mean(terimler)) if terimler else None, "m": len(terimler),
                   "kullanilan": kullanilan}
    out["not"] = ("betimsel; seçimde KULLANILMAZ. Ç1 mod kararı (koruma-geçen alt küme) σ̂_Δ(S_bh) = 0.00315 idi; burada "
                  "bütün tamam çiftler (B0 s1/s2 Ç1 run'larının ham değeri)")
    return out


# ───────────── istatistik (Ek F §8) ─────────────
def _wilcoxon(D: list[float]) -> dict:
    try:
        from scipy import stats

        if all(abs(x) < 1e-15 for x in D):
            return {"p": None, "not": "bütün farklar 0"}
        r = stats.wilcoxon(D, alternative="two-sided")
        return {"istatistik": float(r.statistic), "p": float(r.pvalue)}
    except Exception as e:  # betimsel; hata kararı etkilemez
        return {"p": None, "hata": str(e)}


def c4_birincil(H: dict, fin: dict, kimlik: dict, final_koruma: dict | None = None, m04_kimlik: str | None = None,
                aile: str = "birincil (Ek F §8.1): HARİCİ mAP50-95, Holm α=0.05, iki yönlü") -> dict:
    """H4_A: A3' − B2', H4_B: A3' − B0; D_k, k = 4..13, eşleştirilmiş t (df 9). Atlama: iki taraf aynı kimlik (Holm m =
    yapılan test sayısı). Anlamlı: Holm p < 0.05 VE |D̄| ≥ m4, m4 = max(SD_B0 (10 seed), 0.0021). Kart kararı: TUT /
    ÖLDÜR / ATLANDI; |D̄| > 0.030 → İNCELE bayrağı; A3' finalisti s4–s13 koruma ihlali → TUT verilmez.
    Ş1: A3' finalisti m04 kimliğindeyse H4_B 'ortak başlangıç vs B0' etiketlenir; H4_B HİÇBİR durumda ajan-ayarlayıcı
    kanıtı değildir (yalnız H4_A)."""
    F = list(O.C4_FINAL_SEEDLERI)
    A, B = fin["A3"], fin["B2"]
    b0 = H["B0"]
    eksik_b0 = [s for s in F if s not in b0]
    if eksik_b0:
        raise ValueError(f"B0 HARİCİ değerleri eksik seed {eksik_b0} — uydurulmaz")
    sd_b0 = st.stdev(b0[s] for s in F)
    m4 = max(sd_b0, O.C4_M4_TABAN)
    testler = {}
    for ad, x, y in (("H4_A", A, B), ("H4_B", A, "B0")):
        if kimlik[x] == kimlik[y]:
            testler[ad] = {"atlandi": "iki taraf aynı politika (kimlik eşit)", "x": x, "y": y, "karar": "ATLANDI"}
            continue
        eksik = [s for s in F if s not in H.get(x, {}) or s not in H.get(y, {})]
        if eksik:
            raise ValueError(f"{ad}: eksik seed {eksik} — eşleştirilmiş test kurulamaz (uydurulmaz)")
        D = [H[x][s] - H[y][s] for s in F]
        testler[ad] = {**eslestirilmis_t(D), "x": x, "y": y, "seedler": F, "D": D, "wilcoxon": _wilcoxon(D), "m4": m4}
    hp = holm({k: t["p"] for k, t in testler.items() if "p" in t})
    for k, q in hp.items():
        t = testler[k]
        t["p_holm"] = q
        t["anlamli"] = anlamli(q, t["ort"], m4)
        t["incele"] = abs(t["ort"]) > O.C4_HARICI_INCELE
        kor = (final_koruma or {}).get(A)
        t["a3_final_koruma_gecti"] = None if kor is None else bool(kor.get("gecti"))
        if t["anlamli"] and t["ort"] > 0 and t["a3_final_koruma_gecti"] is not False:
            t["karar"] = "TUT"
        elif t["anlamli"] and t["ort"] > 0:
            t["karar"] = "TUT VERİLMEDİ (A3' finalisti s4–s13 koruma ihlali; kart (3))"
        else:
            t["karar"] = "ÖLDÜR"
        if q < 0.05 and t["ort"] < 0:
            t["yon"] = "B2' üstün" if k == "H4_A" else "B0 üstün"
        if t["incele"]:
            t["karar"] += " + İNCELE (|D̄| > 0.030; sızıntı/etiket/boru hattı denetimi, sonuç değişmez §11.4)"
    if "H4_B" in testler:
        b = testler["H4_B"]
        b["ajan_vs_ayarlayici_kaniti"] = False
        if m04_kimlik is not None and kimlik[A] == m04_kimlik:
            b["etiket"] = ("ortak başlangıç (B2'nin Ç1'de bulduğu m04) vs B0 — A3' finalisti m04'e çözüldü; AJAN "
                           "KANITI SAYILMAZ (Ş1)")
        else:
            b["etiket"] = "A3' finalisti vs B0 — 'ajan ayarlayıcıdan iyidir' iddiasını tek başına desteklemez (Ş1)"
    return {"aile": aile, "m4": m4, "sd_b0": sd_b0, "m4_taban": O.C4_M4_TABAN, "finalistler": fin,
            "kimlik_esit": {"A3=B2": kimlik[A] == kimlik[B], "A3=B0": kimlik[A] == kimlik["B0"]},
            "testler": testler, "holm_m": len(hp)}


C4_HARICI_KUME = "crpd_test"          # Ek F §11.1/§11.1b birincil küme
C4_HARICI_IMGSZ = (1920, 640)          # birincil, ikincil (betimsel)
C4_BILGI_ESIK_MAP50 = 0.50             # Ek F §11.1b bilgilendiricilik: B0 10 seed ort. mAP50 (1920) < 0.50


def c4_harici_tablosu(harici: dict, dz: dict, imgsz: int = 1920, kume: str = C4_HARICI_KUME,
                      metrik: str = "mAP50_95") -> tuple[dict, dict]:
    """harici_degerlendir.py çıktısı → (H {anahtar: {seed: değer}} = `kume` @ imgsz, alt kümeler {alt: {anahtar: {seed:
    değer}}} betimsel). Birincil = crpd_test @ 1920 mAP50-95 (Ek F §11.1b)."""
    fm = dz["final_modeller"]
    H, Ha = {}, {}
    for run, A in harici["modeller"].items():
        if run not in fm:
            continue
        r = (A.get(f"imgsz_{imgsz}") or {}).get(kume)
        if r is None:
            continue
        key, s = fm[run]["anahtar"], int(fm[run]["seed"])
        H.setdefault(key, {})[s] = float(r[metrik])
        for alt, v in (r.get("alt_kumeler") or {}).items():
            Ha.setdefault(alt, {}).setdefault(key, {})[s] = float(v[metrik])
    return H, Ha


def c4_bilgilendiricilik(H50: dict) -> dict:
    """Ek F §11.1b yorum kuralı (karar değiştirmez): B0 10 seed ort. HARİCİ mAP50 (1920) < 0.50 → 'alan dışı, düşük
    bilgilendiricilik'; anlamsızlık 'saptanmadı' diye yazılır, 'etki yok' diye yazılmaz (§14 okuma 2)."""
    b0 = [H50["B0"][s] for s in O.C4_FINAL_SEEDLERI if s in H50.get("B0", {})]
    if len(b0) != len(O.C4_FINAL_SEEDLERI):
        return {"durum": f"B0 mAP50 eksik ({len(b0)}/{len(O.C4_FINAL_SEEDLERI)})"}
    ort = st.mean(b0)
    dusuk = ort < C4_BILGI_ESIK_MAP50
    return {"B0_mAP50_1920_ort": ort, "esik": C4_BILGI_ESIK_MAP50, "dusuk_bilgilendiricilik": dusuk,
            "etiket": ("alan dışı, düşük bilgilendiricilik — anlamsız sonuç 'saptanmadı' diye yazılır, 'etki yok' "
                       "diye yazılmaz" if dusuk else "bilgilendirici (B0 mAP50 ≥ 0.50)")}


def c4_onay_tablosu(onay: dict, dz: dict) -> dict:
    """onay_degerlendir --etap c4 çıktısı → {anahtar: {seed: S_onay3}}, S_onay3 = ⅓(onay_val_blur_s1 + onay_weather_s1 +
    onay_olcek_s1) (Ek F §6.5) + genel koruma onay_val_s1."""
    fm = dz["final_modeller"]
    out, genel = {}, {}
    for run, r in onay["modeller"].items():
        if run not in fm:
            continue
        m = r["metrikler"]
        key, s = fm[run]["anahtar"], int(fm[run]["seed"])
        out.setdefault(key, {})[s] = (float(m["onay_val_blur_s1_mAP50_95"]) + float(m["onay_weather_s1_mAP50_95"])
                                      + float(m["onay_olcek_s1_mAP50_95"])) / 3
        genel.setdefault(key, {})[s] = float(m["onay_val_s1_mAP50_95"])
    return {"S_onay3": out, "onay_val_s1": genel}


def c4_ikincil_guvenilirlik(tar: dict) -> dict:
    """İ2 (Ek F §8.2; Ek E §5.2 biçimi, tek yönlü, ayrı Holm): R1 tarama Δ̄_T ort. A3' > B2' (tam permütasyon 6 vs 6;
    ortak m04 hariç), R2 koruma-geçme oranı A3' > B2' (Fisher). Δ̄_T'si olmayan politika permütasyondan düşer,
    Fisher'da geçmedi sayılır (payda = kolun yeni politika sayısı)."""
    kol = {}
    for k in C4_KOLLAR:
        L = [x for x in tar.get(k, []) if not x.get("ortak")]
        dT = [x["delta_T"] for x in L if "delta_T" in x]
        kol[k] = {"n_politika": len(L), "delta_T": dT, "gecen": sum(1 for x in L if (x.get("koruma") or {}).get("gecti")),
                  "bekleyen": [x["varyant"] for x in L if x["karar"] in ("BEKLİYOR", "İNCELE-MEKANİK")],
                  "ort": st.mean(dT) if dT else None, "en_kotu": min(dT) if dT else None}
    if any(v["bekleyen"] or not v["delta_T"] for v in kol.values()):
        return {"kollar": kol, "testler": None, "durum": "tarama tamamlanmadı"}
    T_ = {"R1": permutasyon_tek_yonlu(kol["A3"]["delta_T"], kol["B2"]["delta_T"]),
          "R2": fisher_tek_yonlu(kol["A3"]["gecen"], kol["A3"]["n_politika"], kol["B2"]["gecen"],
                                 kol["B2"]["n_politika"])}
    for v in T_.values():
        v["karsilastirma"] = "A3' > B2'"
    for k, q in holm({k: v["p"] for k, v in T_.items()}).items():
        T_[k]["p_holm"] = q
        T_[k]["anlamli"] = q < 0.05
    return {"kollar": kol, "testler": T_, "aile": "ikincil İ2 (Ek F §8.2), Holm α=0.05, tek yönlü"}


def c4_ikincil_onay(Ot: dict, fin: dict, kimlik: dict) -> dict:
    """İ1: H4_A', H4_B' aynı çiftler S_onay3 üzerinde, n = 10, eşleştirilmiş t, ayrı Holm (Ek F §8.2)."""
    F = list(O.C4_FINAL_SEEDLERI)
    S = Ot["S_onay3"]
    A, B = fin["A3"], fin["B2"]
    testler = {}
    for ad, x, y in (("H4_A'", A, B), ("H4_B'", A, "B0")):
        if kimlik[x] == kimlik[y]:
            testler[ad] = {"atlandi": "iki taraf aynı politika"}
            continue
        eksik = [s for s in F if s not in S.get(x, {}) or s not in S.get(y, {})]
        if eksik:
            testler[ad] = {"atlandi": f"eksik seed {eksik} (onay değerlendirmesi eksik; uydurulmaz)"}
            continue
        D = [S[x][s] - S[y][s] for s in F]
        testler[ad] = {**eslestirilmis_t(D), "x": x, "y": y, "D": D}
    for k, q in holm({k: t["p"] for k, t in testler.items() if "p" in t}).items():
        testler[k]["p_holm"] = q
        testler[k]["anlamli_holm_005"] = q < 0.05
    genel = {k: {"ort": st.mean(v.values()), "n": len(v)} for k, v in Ot["onay_val_s1"].items()}
    return {"aile": "ikincil İ1 (Ek F §8.2): S_onay3, Holm α=0.05, iki yönlü", "testler": testler,
            "onay_val_s1_betimsel": genel}


def c4_politika_ozeti(key: str, kayit: dict | None = None) -> dict:
    """Betimsel: politikanın mosaic / close_mosaic / scale / translate değerleri (Ek F §8.2 'seçilen değerler')."""
    AU = _AU()
    try:
        if key == "B0":
            p = AU.varsayilan_politika(AU.SURUM_3)
        elif key == "m04":
            p = AU.b2_dosyasindan_politika(json.loads(O.M04_POLITIKA.read_text(encoding="utf-8")))
        else:
            kayit = kayit if kayit is not None else json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8"))
            d = json.loads((O.WS / kayit["politikalar"][key]["yol"]).read_text(encoding="utf-8"))
            p = d["_politika"] if d.get("_surum") == AU.SURUM_3 else AU.yukselt(d["_politika"], AU.SURUM_3)
    except Exception as e:  # betimsel
        return {"hata": str(e)}
    return {k: p.get(k) for k in ("mosaic", "close_mosaic", "scale", "translate", "mixup", "cutmix", "flipud")}


def c4_grup_anahtari(image_id) -> str:
    """CRPD dosya adı önek grubu (Ek F §11.1b; notlar/c4-harici-test-raporu.md §5-3: 7 grup): 'test__crpd_single__41_0002'
    → '41' (hardlink adının son '__' parçasının ilk '_' öncesi)."""
    return Path(str(image_id)).name.split("__")[-1].split("_")[0]


def grup_bootstrap(A: list[dict], B: list[dict], grup_fn=c4_grup_anahtari, B_n: int = 2000, tohum: int = 0) -> dict:
    """Önek grubu düzeyinde eşleştirilmiş BLOK bootstrap (betimsel GA; Ek F §11.1b). A, B: seed sırasıyla görüntü
    eşleşmeleri (goruntu_eslesme çıktısı; aynı görüntü kümesi). Her örnekte gruplar yerine-koyarak çekilir, seçilen
    grupların BÜTÜN görüntüleri (tekrarlı) iki modelde ve bütün seed'lerde AYNI kullanılır; D_b = ort_k [mAP(A_k) −
    mAP(B_k)]. → nokta, %95 yüzdelik GA, iki yönlü bootstrap p, grup sayısı."""
    import numpy as np

    ids = sorted(A[0])
    for e in A + B:
        if sorted(e) != ids:
            raise ValueError("görüntü kümeleri modeller/seed'ler arasında farklı")
    gruplar: dict = {}
    for i in ids:
        gruplar.setdefault(grup_fn(i), []).append(i)
    adlar = sorted(gruplar)

    def D(secim):
        return st.mean(map50_95(a, secim) - map50_95(b, secim) for a, b in zip(A, B))
    nokta = D(ids)
    rng = np.random.default_rng(tohum)
    orn = []
    for _ in range(B_n):
        sec = [i for g in rng.integers(0, len(adlar), len(adlar)) for i in gruplar[adlar[g]]]
        orn.append(D(sec))
    orn = np.array(orn)
    p = float(min(1.0, 2 * min((orn <= 0).mean(), (orn >= 0).mean())))
    return {"nokta": nokta, "ga95": [float(np.percentile(orn, 2.5)), float(np.percentile(orn, 97.5))],
            "p_bootstrap": p, "B": B_n, "tohum": tohum, "n_grup": len(adlar),
            "grup_boyutlari": {g: len(gruplar[g]) for g in adlar}, "birim": "dosya adı önek grubu (blok)"}


def c4_bootstrap(dz: dict, harici_dizin: Path, fin: dict, kimlik: dict, B_n: int = 2000, imgsz: int = 1920,
                 kume: str = C4_HARICI_KUME) -> dict:
    """Destekleyici (betimsel): H4_A/H4_B çiftleri için önek grubu düzeyinde blok bootstrap (10 seed, crpd_test @ imgsz),
    harici_degerlendir'in <run>/preds_<küme>_<imgsz>.json.gz ve gt_<küme>.json.gz dosyalarından."""
    import gzip

    harici_dizin = Path(harici_dizin)
    gp = harici_dizin / f"gt_{kume}.json.gz"
    if not gp.exists():
        return {"durum": f"{gp.name} yok — bootstrap atlandı"}
    gt = json.loads(gzip.open(gp, "rt", encoding="utf-8").read())
    run_bul = {(v["anahtar"], int(v["seed"])): r for r, v in dz["final_modeller"].items()}

    def es(key):
        L = []
        for s in O.C4_FINAL_SEEDLERI:
            pp = harici_dizin / run_bul[(key, s)] / f"preds_{kume}_{imgsz}.json.gz"
            preds = json.loads(gzip.open(pp, "rt", encoding="utf-8").read()) if pp.exists() else []
            L.append(goruntu_eslesme(preds, gt))
        return L
    out = {}
    for ad, x, y in (("H4_A", fin["A3"], fin["B2"]), ("H4_B", fin["A3"], "B0")):
        out[ad] = {"atlandi": True} if kimlik[x] == kimlik[y] else grup_bootstrap(es(x), es(y), B_n=B_n)
    n_grup = len({c4_grup_anahtari(i) for i in gt})
    return {"kume": kume, "imgsz": imgsz, "n_grup": n_grup,
            "uyari": None if n_grup == 7 else f"grup sayısı {n_grup} ≠ 7 (veri-hazırlayıcı raporu)",
            "testler": out, "not": "betimsel destekleyici GA; birincil karar seed düzeyindeki eşleştirilmiş t (§8.1)"}


# ───────────── maliyet (Ek F §12.3 tetikleyici 1) ─────────────
C4_PLAN = (  # (kalem, adet, birim: "kosum" = u_plan, aksi hâlde sabit GPU-sa/adet) — Ek F §12.2
    ("Duman D1 (+ yedek)", 2, 0.11), ("Ön-uçuş R", 1, "kosum"), ("P0 val_olcek (10 model)", 10, 0.01),
    ("Tarama A3'", 12, "kosum"), ("Tarama B2'", 12, "kosum"), ("Doğrulama", 4, "kosum"),
    ("Final A3' finalisti", 10, "kosum"), ("Final B2' finalisti", 10, "kosum"), ("Final B0 s6–s13", 8, "kosum"),
    ("HARİCİ (30 model)", 30, 0.022), ("Onay İ1", 30, 0.033), ("Teknik arıza rezervi", 2, "kosum"),
    ("CCPD test betimsel", 26, 0.193), ("Ablasyon A3'-soğuk", 12, "kosum"))
C4_DUSME = (("D1", ("Ablasyon A3'-soğuk",)), ("D2", ("CCPD test betimsel",)), ("D3", ("Onay İ1",)),
            ("D4", ("Doğrulama",)), ("D5", ("Final A3' finalisti", "Final B2' finalisti", "Final B0 s6–s13")))


def c4_maliyet(kosumlar: list[dict], kuyruk: str = "c4-tur1") -> dict:
    sure = [k["metrics"].get("toplam_sn") for k in kosumlar if k.get("kuyruk") == kuyruk and k["rejim"] == "c4"
            and O.basarili_mi(k)[0] and c4_kol_bul(k["varyant"])[0] in ("A3", "B2")]
    sure = [s for s in sure if O.sonlu(s)]
    if not sure:
        return {"n": 0, "karar": None}
    u = st.mean(sure) / 3600
    up = u * C4_PLAN_BIRIM_PAY

    def toplam(dusen=(), d5=False):
        t = 0.0
        for ad, n, b in C4_PLAN:
            if ad in dusen:
                continue
            if d5 and ad.startswith("Final"):
                n = n - 2
            t += n * (up if b == "kosum" else b)
        return t
    dusen, adimlar = [], []
    zorunlu_d1 = u > 0.95
    proj = toplam()
    for kod, kalemler in C4_DUSME:
        if not (proj > C4_TAVAN_SA or (kod == "D1" and zorunlu_d1)):
            break
        if kod == "D5":
            proj = toplam(dusen, d5=True)
        else:
            dusen += list(kalemler)
            proj = toplam(dusen)
        adimlar.append({"dusen": kod, "projeksiyon_sa": proj})
    return {"n": len(sure), "kuyruk": kuyruk, "u_olc_sa": u, "u_plan_sa": up, "pay": C4_PLAN_BIRIM_PAY,
            "projeksiyon_ilk_sa": toplam(), "tavan_sa": C4_TAVAN_SA, "u_olc_gt_095": zorunlu_d1,
            "dusme_adimlari": adimlar, "son_projeksiyon_sa": proj,
            "not": "Ek F §12.3 tetikleyici 1 (plan, harcanan hariç); tetikleyici 2 (harcanan + kalan) şefte"}


# ───────────── CLI ─────────────
def _c4_kosumlar(rol="sef"):
    return O.kosumlari_tara(O.RUNS, rol, cfg_suzgec=lambda c: c4_kol_bul(c.get("varyant"))[0] is not None)


def _c4_tablo(E: dict, rol="sef"):
    import k4_mekanik_kapi as MK

    kayit = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8")) if O.POLITIKA_KAYDI.exists() else None
    b0 = MK.b0_degerleri_topla(O.RUNS, rol)

    def mek(k):
        if c4_kol_bul(k["varyant"])[0] == "B0":
            return MK.c4_denetle(k)  # B0: politika yok; M9 (val_olcek, args.yaml = varsayılan, eğitim listesi)
        return MK.kosum_denetle(k, kayit, b0, rol)
    return c4_tablo(_c4_kosumlar(rol), E, mek)


def _c4_on_kosul(rol="sef") -> dict:
    O.ek_f_dogrula()
    E = c4_esik_oku()
    if E is None:
        raise SystemExit(f"{O.C4_ESIK_YOLU} yok — önce P0 (c4-p0 kuyruğu) + `k4_karar.py --calisma c4 esikler`")
    if E["futility"]["karar"] in ("SEF_KARARI_GEREKLI", "DUR"):
        raise SystemExit(f"FUTILITY {E['futility']['karar']} (Ek F §4.2: val_olcek B0 ort "
                         f"{E['futility']['val_olcek_B0_ort']:.5f} ≥ 0.990) — Ç4 duraklar")
    if E.get("ek_f_sha256") != O.ek_f_dogrula():
        raise SystemExit("c4-esikler.json başka bir Ek F mühürüyle yazılmış (M1)")
    return E


def _c4_r_kosumu(tb_tum: list[dict]):
    """R = baseline_c4 s1 (rejim c4) — başlangıç sırasıyla ilk başarılı (M9 dahil) koşum."""
    import k4_mekanik_kapi as MK

    L = sorted([k for k in tb_tum if k["varyant"] == O.B0_C4_VARYANT and int(k["seed"]) == 1 and k["rejim"] == "c4"],
               key=lambda k: k["baslangic"])
    return hucre_durumu(L, MK.c4_denetle)


def cmd_c4_esikler(a) -> int:
    ek_sha = O.ek_f_dogrula()
    K = _c4_kosumlar("sef")
    h = _c4_r_kosumu(K)
    if h["durum"] != "TAMAM":
        print(f"R (baseline_c4 s1, rejim c4) tamamlanmadı: {h['durum']} {h.get('ihlal', '')}")
        return 3
    R = c4_r_karari(h["metrics"], h["run_id"])
    rk = {"zaman": O.simdi(), "ek_f_sha256": ek_sha, **R}
    if O.C4_R_YOLU.exists():
        eski = json.loads(O.C4_R_YOLU.read_text(encoding="utf-8"))
        if {k: v for k, v in eski.items() if k != "zaman"} != {k: v for k, v in rk.items() if k != "zaman"}:
            print(f"HATA: {O.C4_R_YOLU.name} farklı içerikle var (M1)")
            return 2
    else:
        O.atomik_json(O.C4_R_YOLU, rk)
    print(json.dumps(R, ensure_ascii=False, indent=1))
    if not R["E_gecti"]:
        print("R BEKLENTİ E İHLALİ → Ç4 kuyruğu DURUR (Ek F §7.2/§15); duman'dan c4-v2")
        return 4
    import k4_mekanik_kapi as MK

    if R["yeniden_kullanim"]:
        if not O.C4_P0_YOLU.exists():
            print(f"{O.C4_P0_YOLU} yok — önce P0 GPU değerlendirmesi (scripts/c4_p0_olcek.py)")
            return 3
        P0 = json.loads(O.C4_P0_YOLU.read_text(encoding="utf-8"))
        if P0.get("liste_sha256") != O.C4_VAL_OLCEK_LISTE_SHA256:
            print("P0 val_olcek liste sha256 data_manifest değerinden farklı")
            return 2
        M, kaynak = {}, {}
        for pol, tablo in (("B0", O.C4_C1_B0_RUNLAR), ("m04", O.C4_C1_M04_RUNLAR)):
            M[pol], kaynak[pol] = {}, {}
            for s, r in tablo.items():
                d = O.guvenli_oku_json(O.RUNS / r / ".done", "sef")
                pm = (P0["modeller"] or {}).get(r)
                pt = O.RUNS / r / "ul" / "train" / "weights" / "best.pt"
                if d.get("rc") != 0 or pm is None or pm.get("best_pt_sha256") != O.sha256_dosya(pt):
                    print(f"{r}: Ç1 run / P0 kaydı eksik ya da best.pt sha uyuşmuyor")
                    return 3
                m = dict(d["metrics"])
                m["val_olcek_mAP50_95"], m["val_olcek_mAP50"] = pm["val_olcek_mAP50_95"], pm["val_olcek_mAP50"]
                M[pol][s], kaynak[pol][s] = m, r
        p0k = {"dosya": O._p(O.C4_P0_YOLU.relative_to(O.WS)) if O.WS in O.C4_P0_YOLU.parents else O._p(O.C4_P0_YOLU),
               "sha256": O.sha256_dosya(O.C4_P0_YOLU)}
    else:
        tum = {}
        for k in K:
            key = c4_anahtar(k["varyant"])
            if key in ("B0", "m04") and k["rejim"] == "c4":
                tum.setdefault((key, int(k["seed"])), []).append(k)
        M, kaynak, eksik = {"B0": {}, "m04": {}}, {"B0": {}, "m04": {}}, []
        for pol in ("B0", "m04"):
            for s in O.C4_P0_SEEDLERI:
                hh = hucre_durumu(sorted(tum.get((pol, s), []), key=lambda x: x["baslangic"]),
                                  MK.c4_denetle if pol == "B0" else (lambda k: MK.kosum_denetle(
                                      k, json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8")), None, "sef")))
                if hh["durum"] != "TAMAM":
                    eksik.append(f"{pol}/s{s}: {hh['durum']}")
                    continue
                M[pol][s], kaynak[pol][s] = hh["metrics"], hh["run_id"]
        if eksik:
            print(f"R başarısız → Ç4 yeniden koşumları eksik: {eksik} (`k4_kuyruk_uret.py c4-r-yenile`)")
            return 5
        p0k = None
    try:
        sig = c4_sigma_betimsel()
    except Exception as e:  # betimsel; yoksa yazılmaz
        sig = {"hata": str(e)}
    E = c4_esikler_hesapla(M["B0"], M["m04"], kaynak, R, sef_karari=a.sef_karari, sigma_betimsel=sig, p0_kaynak=p0k)
    E["ek_f_sha256"] = ek_sha
    E["kod_sha256"] = O.sha256_dosya(Path(__file__))
    yol = O.C4_ESIK_YOLU
    if yol.exists():
        eski = json.loads(yol.read_text(encoding="utf-8"))
        cek = lambda x: {k: v for k, v in x.items() if k not in C4_ESIK_CEKIRDEK_DISI + ("sigma_delta_betimsel",)}  # noqa: E731
        if cek(eski) == cek(E):
            print(f"{yol.name} zaten var ve aynı → yeniden yazılmadı")
            E = eski
        elif eski["futility"]["karar"] == "SEF_KARARI_GEREKLI" and a.sef_karari and \
                {k: v for k, v in cek(eski).items() if k not in ("futility", "dilimler", "S_genis", "S_genis_ort",
                                                                  "S_genis_sd", "incele_olcek", "incele_esik")} == \
                {k: v for k, v in cek(E).items() if k not in ("futility", "dilimler", "S_genis", "S_genis_ort",
                                                               "S_genis_sd", "incele_olcek", "incele_esik")}:
            O.atomik_json(yol, E)  # yalnız şef futility kararı eklendi (K5)
        elif not a.zorla or any(r["kol"] not in ("B0", "m04") for r in c4_tablo(K, eski).values()):
            print(f"HATA: {yol.name} farklı içerikle var — üzerine yazılmaz (--zorla yalnız B0/m04 dışı Ç4 koşumu "
                  f"yokken)")
            return 2
        else:
            O.atomik_json(yol, E)
    else:
        O.atomik_json(yol, E)
    print(json.dumps({k: E[k] for k in ("dilimler", "koruma_alt", "genel_val_alt", "S_genis_ort", "incele_olcek",
                                        "incele_esik", "futility")}, ensure_ascii=False, indent=1))
    return 0 if E["futility"]["karar"] in ("DEVAM", "DEVAM_4_DILIM") else 4


def _c4_tarama_md(tar: dict, rol: str) -> str:
    L = [f"# K4 Ç4 tarama kararları (Ek F §6.2) · rol {rol} · {O.simdi()}", ""]
    for kol, X in tar.items():
        if rol == "ajan" and kol != "A3":
            continue
        L += [f"## {C4_KOL_ADI.get(kol, kol)}", "| politika | Δ̄_T | W ort | sonuç | neden |", "|---|---|---|---|---|"]
        for x in X:
            d = f"{x['delta_T']:+.5f}" if "delta_T" in x else "—"
            w = f"{x['W_ort']:+.5f}" if x.get("W_ort") is not None else "—"
            L.append(f"| {x['varyant']}{' (ortak)' if x.get('ortak') else ''} | {d} | {w} | {x['sonuc']} | "
                     f"{x['neden']} |")
        L.append("")
    return "\n".join(L)


def cmd_c4_istatistik(a, E: dict) -> int:
    O.okuma_izni(O.HARICI_DIZINI, "sef")
    O.okuma_izni(O.ONAY_DIZINI, "sef")
    tb = _c4_tablo(E, "sef")
    tar = c4_tarama(tb, E)
    dg = c4_dogrulama(tb, tar, E)
    if not O.C4_DONDURMA_YOLU.exists():
        print(f"{O.C4_DONDURMA_YOLU} yok — önce `k4_karar.py --calisma c4 dondur`")
        return 3
    dz = json.loads(O.C4_DONDURMA_YOLU.read_text(encoding="utf-8"))
    fr = c4_final(tb, tar, dg, E, kimlik=dz["kimlik"])
    if fr["finalistler"] != dz["finalistler"]:
        print(f"HATA: dondurma finalistleri {dz['finalistler']} ≠ yeniden hesap {fr['finalistler']} (M1)")
        return 2
    kayit = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8")) if O.POLITIKA_KAYDI.exists() else None
    m04_k = c4_politika_kimligi("m04")
    yan = {"calisma": "c4", "zaman": O.simdi(), "ek_f_sha256": E["ek_f_sha256"],
           "ikincil_I2": c4_ikincil_guvenilirlik(tar), "anytime": c4_anytime(tar),
           "final_betimsel": {k: {x: v.get(x) for x in ("roller", "S_genis_ort", "delta_final", "kuculme", "W_ort",
                                                        "koruma_final", "dilim_delta")}
                              for k, v in fr["politikalar"].items()},
           "politika_degerleri": {x["anahtar"]: c4_politika_ozeti(x["anahtar"], kayit)
                                  for L in tar.values() for x in L},
           "tarama_W": {x["varyant"]: {"W": x.get("W"), "W_ort": x.get("W_ort"), "dilim_delta": x.get("dilim_delta")}
                        for L in tar.values() for x in L}}
    if "A3s" in tar:
        a3 = [x["delta_T"] for x in tar.get("A3", []) if not x.get("ortak") and "delta_T" in x]
        a3s = [x["delta_T"] for x in tar["A3s"] if "delta_T" in x]
        if a3 and a3s:
            yan["ablasyon_A3s"] = {"betimsel_duzeltilmemis": True,
                                   "A3_gt_A3s": permutasyon_tek_yonlu(a3, a3s),
                                   "A3s_gt_A3": permutasyon_tek_yonlu(a3s, a3)}
    hp = O.HARICI_DIZINI / "harici_sonuclari.json"
    hp_varsa = hp.exists()
    if hp_varsa:
        import harici_degerlendir as HD

        md = HD.muhur_dogrula(O.HARICI_DIZINI)
        if not md["gecti"]:
            print(f"HARİCİ mühür bozuk: {md['bozuk']}")
            return 2
        HJ = json.loads(hp.read_text(encoding="utf-8"))
        kor = {k: (v.get("koruma_final") or {}) for k, v in fr["politikalar"].items()}
        H, Ha = c4_harici_tablosu(HJ, dz, 1920)
        bir = c4_birincil(H, dz["finalistler"], dz["kimlik"], kor, m04_k,
                          aile="birincil (Ek F §8.1/§11.1b): HARİCİ crpd_test imgsz 1920 mAP50-95, Holm α=0.05, iki yönlü")
        H50, _ = c4_harici_tablosu(HJ, dz, 1920, metrik="mAP50")
        bir["bilgilendiricilik"] = c4_bilgilendiricilik(H50)
        ikincil = {}
        H640, Ha640 = c4_harici_tablosu(HJ, dz, 640)
        try:
            r = c4_birincil(H640, dz["finalistler"], dz["kimlik"], kor, m04_k,
                            aile="İKİNCİL betimsel: crpd_test imgsz 640 (eğitim çözünürlüğü; kanıt değil)")
            ikincil["imgsz_640"] = {k: {x: v.get(x) for x in ("ort", "sd", "p", "p_holm", "atlandi")}
                                    for k, v in r["testler"].items()}
            ikincil["imgsz_640_ort"] = {k: st.mean(v.values()) for k, v in H640.items()}
        except ValueError as e:
            ikincil["imgsz_640"] = {"hata": str(e)}
        for imgsz, A_ in ((1920, Ha), (640, Ha640)):
            for alt, Hx in sorted(A_.items()):
                try:
                    r = c4_birincil(Hx, dz["finalistler"], dz["kimlik"], kor, m04_k,
                                    aile=f"betimsel alt küme {alt} @ {imgsz} (düzeltilmemiş)")
                    ikincil[f"{alt}@{imgsz}"] = {k: {x: v.get(x) for x in ("ort", "p", "atlandi")}
                                                 for k, v in r["testler"].items()}
                except ValueError as e:
                    ikincil[f"{alt}@{imgsz}"] = {"hata": str(e)}
        bir["ikincil_betimsel"] = ikincil
        bir["birincil_ort_1920"] = {k: st.mean(v.values()) for k, v in H.items()}
        if a.bootstrap:
            bir["bootstrap_onek_grubu"] = c4_bootstrap(dz, O.HARICI_DIZINI, dz["finalistler"], dz["kimlik"],
                                                       a.bootstrap, 1920)
        O.atomik_json(O.HARICI_DIZINI / "c4_istatistik.json", {"calisma": "c4", "zaman": O.simdi(),
                                                               "birincil_8_1": bir})
        yan["birincil"] = f"{O._p(O.HARICI_DIZINI / 'c4_istatistik.json')} (HARİCİ; yalnız şef)"
    else:
        yan["birincil"] = f"HARİCİ sonucu yok: {hp} (önce dondur + harici_degerlendir.py degerlendir --ac)"
    op = O.ONAY_DIZINI / "c4" / "onay_sonuclari.json"
    if op.exists():
        yan["ikincil_I1"] = c4_ikincil_onay(c4_onay_tablosu(json.loads(op.read_text(encoding="utf-8")), dz),
                                            dz["finalistler"], dz["kimlik"])
    else:
        yan["ikincil_I1"] = {"durum": f"onay sonucu yok: {op}"}
    O.atomik_json(O.SONUCLAR / "c4-istatistik.json", yan)
    print(f"yazıldı: {O._p(O.SONUCLAR / 'c4-istatistik.json')}" + (" + harici/c4_istatistik.json" if hp_varsa else ""))
    return 0 if hp_varsa else 3


def main_c4(argv=None) -> int:
    ap = argparse.ArgumentParser(description="k4_karar.py --calisma c4 (Ek F)")
    ap.add_argument("--calisma", default="c4", choices=["c4"])
    sp = ap.add_subparsers(dest="cmd", required=True)
    e = sp.add_parser("esikler", help="P0: R kararı + c4-esikler.json (Ek F §4.1, §7.2)")
    e.add_argument("--zorla", action="store_true")
    e.add_argument("--sef-karari", choices=["a", "b"], default=None, help="§4.2 futility doygunsa şef kararı (K5)")
    t = sp.add_parser("tarama")
    t.add_argument("--rol", default="sef", choices=["sef", "ajan"])
    for ad in ("dogrulama", "final", "anytime"):
        sp.add_parser(ad)
    m = sp.add_parser("maliyet")
    m.add_argument("--kuyruk", default="c4-tur1")
    d = sp.add_parser("dondur")
    d.add_argument("--ek-run", default="")
    i = sp.add_parser("istatistik")
    i.add_argument("--bootstrap", type=int, default=0, help="görüntü düzeyi bootstrap örnek sayısı (0 = yok)")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "esikler":
            return cmd_c4_esikler(a)
        rol = getattr(a, "rol", "sef")
        E = _c4_on_kosul(rol)
        if a.cmd == "maliyet":
            _yaz("k4-c4-maliyet", c4_maliyet(_c4_kosumlar("sef"), a.kuyruk))
            return 0
        if a.cmd == "istatistik":
            return cmd_c4_istatistik(a, E)
        tb = _c4_tablo(E, rol)
        tar = c4_tarama(tb, E)
        if a.cmd == "tarama":
            if rol == "ajan":
                tar = {"A3": tar.get("A3", [])}
            _yaz("k4-c4-tarama" if rol == "sef" else "k4-c4-tarama-ajan", tar, _c4_tarama_md(tar, rol))
            return 0
        if a.cmd == "anytime":
            _yaz("k4-c4-anytime", c4_anytime(tar))
            return 0
        dg = c4_dogrulama(tb, tar, E)
        if a.cmd == "dogrulama":
            _yaz("k4-c4-dogrulama", dg)
            return 0
        fr = c4_final(tb, tar, dg, E)
        if a.cmd == "final":
            _yaz("k4-c4-final", fr)
            return 0
        if a.cmd == "dondur":
            return cmd_c4_dondur(a, E, tb, tar, dg, fr)
    except O.EkFMuhurHatasi as e:
        print(f"Ç4 DUR: {e}")
        return 2
    print(f"bilinmeyen alt komut: {a.cmd}")
    return 2


def cmd_c4_dondur(a, E, tb, tar, dg, fr) -> int:
    """Ek F §6.4/§11.3(1): final modelleri (≤ 30) + best.pt sha256; onay için doğrulamaya girmiş adayların s1–s3
    modelleri. sonuclar/c4-dondurma.json BİR KEZ yazılır (farklı içerikle yeniden yazılmaz)."""
    if fr.get("durum") != "TAMAM":
        print(f"final tamamlanmadı: {fr.get('durum')} {fr.get('neden', '')} eksik {fr.get('eksik', [])[:6]}")
        return 3
    final_m = {}
    for key, x in fr["politikalar"].items():
        for s in O.C4_FINAL_SEEDLERI:
            r = x["run_id"][s]
            final_m[r] = {"anahtar": key, "roller": x["roller"], "seed": s,
                          "best_pt_sha256": O.sha256_dosya(O.RUNS / r / "ul" / "train" / "weights" / "best.pt")}
    onay_ek = {}
    for kol, r in dg.items():
        for k in r["kararlar"]:
            for s in (1, 2, 3):
                h = tb[k["anahtar"]]["seedler"].get(s) or {}
                if h.get("durum") == "TAMAM" and h["run_id"] not in final_m:
                    onay_ek[h["run_id"]] = {"anahtar": k["anahtar"], "kol": kol, "seed": s,
                                            "best_pt_sha256": O.sha256_dosya(O.RUNS / h["run_id"] / "ul" / "train" /
                                                                             "weights" / "best.pt")}
    for r in [x for x in a.ek_run.split(",") if x]:
        onay_ek.setdefault(r, {"anahtar": None, "kol": "ek", "seed": None,
                               "best_pt_sha256": O.sha256_dosya(O.RUNS / r / "ul" / "train" / "weights" / "best.pt")})
    kayit = {"etap": "c4", "calisma": "c4", "zaman": O.simdi(), "ek_f_sha256": E["ek_f_sha256"],
             "esik_cekirdek_sha256": c4_esik_cekirdek_sha(E), "finalistler": fr["finalistler"],
             "ayni_politika": fr["ayni_politika"], "kimlik": fr["kimlik"], "final_seedleri": list(O.C4_FINAL_SEEDLERI),
             "final_modeller": final_m, "onay_ek_modeller": onay_ek,
             "modeller": {r: {"best_pt_sha256": v["best_pt_sha256"]} for r, v in {**final_m, **onay_ek}.items()},
             "not": "HARİCİ yalnız final_modeller ile (§11.3); onay final + doğrulamaya girmiş adaylar (§6.5)"}
    yol = O.C4_DONDURMA_YOLU
    if yol.exists():
        eski = json.loads(yol.read_text(encoding="utf-8"))
        if eski.get("final_modeller") != final_m or eski.get("finalistler") != fr["finalistler"]:
            print(f"HATA: {yol.name} farklı içerikle var — dondurma değiştirilmez (M1)")
            return 2
        print(f"{yol.name} zaten var ve aynı")
        return 0
    _yaz("c4-dondurma", kayit)
    return 0


if __name__ == "__main__":
    sys.exit(main())
