# -*- coding: utf-8 -*-
"""
surucu_a3.py — Çalışma 3 A3 kolu (geri beslemeli LLM ajanı) sürücüsü. (makale için sonradan eklendi —
deney-gelistirici, 2026-10-11). Tek kaynak: hipotezler/K4-protokol-ek-E-calisma3.md §0, §3.2 (sha256 10b44acd…).

A3 bir LLM alt-ajanıdır (claude-opus-5-5); öneriyi ŞEF DEĞİL alt-ajan üretir. Bu sürücü modeli ÇAĞIRMAZ: istemi
sabit şablondan üretir ve denetler, alt-ajanın yanıtını saklar/doğrular, politikayı yazar ve kaydeder, A3 koşumlarının
sonuçlarını kendi durumuna işler. Şef alt-ajana YALNIZ istem dosyasının içeriğini verir (araçsız çağrı) ve yanıtı
olduğu gibi bir dosyaya kaydeder.

Alt komutlar:
  istem --tur j                  → turlar/j0N_istem.md (+ .sha256). Önkoşul: d2kb-esikler.json (futility DEVAM) ve
                                   önceki 1..j−1 turların A3 sonuçları KESİN (oku ile işlenmiş). İstem bilgi sızıntısı
                                   denetiminden geçmezse YAZILMAZ (rc 2, DUR) ve turlar/j0N_istem_IHLAL.json yazılır.
  kaydet --tur j --yanit F [--arac-kaydi F.json] [--model claude-opus-5-5]
                                 → yanıt turlar/j0N_yanit.md (2. deneme j0N_yanit_2.md) + sha256; araç-çağrısı kaydı
                                   turlar/j0N_arac.json (BOŞ olmalı). Tek ```json bloğu ayrıştırılır, 27 anahtar
                                   (arama_uzayi/2) zorunlu; sürekli boyutta aralık dışı → en yakın sınıra KIRPILIR,
                                   ayrık boyutta izinli olmayan değer → en yakın izinli değere izdüşer (ikisi de kayda
                                   geçer). Geçersiz → rc 2 (şef aynı istemle BİR kez yeniden sorar).
  kaydet --tur j --b0-yedek      → YALNIZ iki geçersiz denemeden sonra: B0 (varsayılan) politikası yazılır ve kaydedilir.
                                   Politika: varyantlar/A3_llm/politika_j0N.json (+ .sha256), kayıt
                                   varyantlar/k4_politikalar.json["A3_llm_j0N_d2kb"] (mekanik kapı M4).
  oku                            → tamamlanan A3 koşumlarının dev metrikleri (yalnız kendi varyantları; diğer kolların
                                   sonuç dosyaları AÇILMAZ) → durum.json; Δ̄_T + koruma (d2kb-esikler.json).
  durum                          → tablo.

BİLGİ AKIŞI (Ek E §0): istem yalnız (a)–(e) içerir. YASAKLI_GENEL desenleri (Ç1/Ç2 adları ve sonuçları, rakip kol
adları/politikaları, onay, test, kilit, protokol ekleri, politika kimlikleri …) istemin şablon + üretilmiş kısımlarında
aranır. ÇALIŞMA 4 (Ç4, Ek F §5.1/§5.4/§8.4 — deney-gelistirici, 2026-10-12): `surucu_a3.py --calisma c4|c4_soguk istem|kaydet|
oku|durum` — şablon istem_c4.md (sha sabitli), arama_uzayi/3 (32 anahtar), S_genis + Ek F §3 korumaları
(c4-esikler.json), (f) başlangıç politikası (c4: Ç1 m04 + s1–s2 metrikleri; c4_soguk: B0), genişletilmiş yasaklı
dizgiler (YASAKLI_C4_*). `istem --tur 1 --kuru` = D2 (P0 öncesi yer tutuculu istem, varyantlar/A3_llm/c4_kuru/).
Ç3 davranışı (--calisma varsayılanı d2kb) DEĞİŞMEDİ.

İSTİSNA (belgeli): (c) hata analizi bloğu sonuclar/hata-analizi.md'nin BAYT-BAYT kopyasıdır; dosya sha256'sı
HATA_ANALIZI_SHA256 ile sabitlidir ve dosya ilk K4 koşumundan ÖNCE yazıldı (mtime 2026-10-08 07:49:16; ilk K4 koşumu
20261008-163801_k4_duman_B0_s1). Metinde 'test' (test listelerine dokunulmadığı beyanı, test alt kümesi önerisi),
'onay' (dokunulmamış onay seti ÖNERİSİ), 'kart', 'ajan', 'B1/B2', 'K4/K5' kelimeleri meşru olarak geçer — bunlar Ç1
öncesi tasarım metnidir, hiçbir sonuç taşımaz. Bu blokta yalnız YASAKLI_HATA_ANALIZI (sonuç sızıntısı desenleri) aranır
ve izinli eşleşmelerin sayısı denetim kaydına yazılır.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BURASI = Path(__file__).resolve().parent
WS = BURASI.parents[1]
sys.path.insert(0, str(WS / "scripts"))
sys.path.insert(0, str(WS / "varyantlar" / "_ortak"))
import k4_ortak as O  # noqa: E402
import arama_uzayi as AU  # noqa: E402

ROL = "ajan"   # §10 bilgi akışı: onay/test yolları reddedilir (k4_ortak.okuma_izni)
V2 = O.V2
DENEME_SINIRI = 2   # Ek E §0: geçersiz → aynı istemle bir kez yeniden; sonra B0
HATA_ANALIZI_SHA256 = "bc1ca53df08ff7208ddfdb08c4bd04db55846ca6611cd5766515dd476a72dd64"
SABLON_SON = "/ŞABLON -->"

# Genel kısım (şablon + üretilmiş tablolar) — büyük/küçük harf duyarsız
YASAKLI_GENEL = (
    ("calisma_adi", r"d2k"), ("calisma_no", r"(?-i:Ç\s*[123])\b|çalışma\s*[123]\b|calisma"),
    ("b2_varyant", r"B2_tune"), ("b1_varyant", r"B1_rs|B1_rastgele|rastgele_arama"), ("kol_adi", r"\bB[12]\b|\bA3\b"),
    ("rakip", r"rakip|\bkol(lar|ları|u|un)?\b|tuner|_mutate|genetik"),
    ("onay", r"onay"), ("test", r"test"), ("kilit", r"kilit"), ("s_onay", r"S_onay"),
    ("ajan_kart", r"\bkart|hipotez"), ("politika_kimligi", r"\bH0\d\b|\bH[23]_|\bm0\d\b|\bk(0\d|1[01])\b|\bj0\d\b"),
    ("protokol", r"\bEk\s+[A-E]\b|\bK[45][a-z]?\b|protokol|ön-kayıt|futility"),
    ("dosya_yolu", r"sonuclar/|varyantlar/|runs/|kuyruk/|baseline_"),
)
# Hata analizi bloğu (istisna) — yalnız SONUÇ sızıntısı desenleri
YASAKLI_HATA_ANALIZI = (
    ("calisma_adi", r"d2k"), ("calisma_no", r"(?-i:Ç\s*[123])\b|çalışma\s*[123]\b"),
    ("b2_varyant", r"B2_tune"), ("b1_varyant", r"B1_rs|B1_rastgele"), ("s_onay", r"S_onay|onay_sonuc"),
    ("kilit", r"KILIT"), ("politika_kimligi", r"\bH0\d\b|\bH[23]_|\bm0\d\b|\bj0\d\b"),
)
# Hata analizi bloğunda MEŞRU geçen, sayısı kayda yazılan kelimeler (istisnanın kapsamı)
HATA_ANALIZI_IZINLI = (("test", r"test"), ("onay", r"onay"), ("kart", r"\bkart"), ("ajan", r"ajan"),
                       ("B1_B2", r"\bB[12]\b"), ("K4_K5", r"\bK[45][a-z]?\b"))


class A3Hatasi(RuntimeError):
    pass


# ───────────── yollar (O.A3_DIZINI çağrı anında okunur → testler yamalayabilir) ─────────────
def _turlar() -> Path:
    return O.A3_DIZINI / "turlar"


def _durum_yolu() -> Path:
    return O.A3_DIZINI / "durum.json"


def _rel(p: Path) -> str:
    p = Path(p)
    return O._p(p.relative_to(O.WS)) if O.WS in p.resolve().parents else O._p(p)


def _sha_yaz(p: Path) -> str:
    sha = O.sha256_dosya(p)
    p.with_name(p.name + ".sha256").write_text(f"{sha}  {p.name}\n", encoding="utf-8")
    return sha


def durum_oku() -> dict:
    p = _durum_yolu()
    if p.exists():
        d = O.guvenli_oku_json(p, ROL)
        if d.get("calisma") != "d2kb" or d.get("ek_e_sha256") != O.EK_E_SHA256:
            raise A3Hatasi(f"{p}: başka çalışmaya ait durum")
        return d
    return {"_aciklama": "A3 (geri beslemeli LLM ajanı) sürücü durumu — varyantlar/A3_llm/surucu_a3.py (Ek E §3.2). "
                         "Elle düzenleme.",
            "calisma": "d2kb", "ek_e_sha256": O.EK_E_SHA256, "model": O.A3_MODEL, "olusturma": O.simdi(),
            "sablon_sha256": None, "esik_cekirdek_sha256": None, "turlar": {}, "gunluk": []}


def durum_yaz(d: dict):
    O.atomik_json(_durum_yolu(), d)


def _esik_cekirdek_sha(E: dict) -> str:
    return O.sha256_metin(json.dumps({k: v for k, v in E.items() if k not in ("zaman", "kod_sha256")},
                                     ensure_ascii=False, sort_keys=True))


def esik_oku() -> dict:
    import k4_karar as KR

    KR.ek_e_dogrula()
    E = KR.d2kb_esik_oku()
    if E is None:
        raise A3Hatasi(f"{O.D2KB_ESIK_YOLU} yok — önce P0 + `k4_karar.py --calisma d2kb esikler`")
    if E["futility"]["karar"] != "DEVAM":
        raise A3Hatasi(f"futility {E['futility']['karar']} (Ek E §2) — Ç3 durdu, A3 istemi üretilmez")
    return E


def _esik_sabit_mi(d: dict, E: dict):
    sha = _esik_cekirdek_sha(E)
    if d.get("esik_cekirdek_sha256") is None:
        d["esik_cekirdek_sha256"] = sha
    elif d["esik_cekirdek_sha256"] != sha:
        raise A3Hatasi("d2kb-esikler.json A3 durumu kurulduktan sonra DEĞİŞTİ — sürücü durdu (M1)")


# ───────────── şablon ve istem bileşenleri ─────────────
def sablon_oku() -> tuple[str, str]:
    """→ (gövde, sha256). Gövde = şablon başlık yorumundan SONRAKİ metin. Şablon sha256 sabitli değere eşit olmalı."""
    ham = O.A3_SABLON.read_bytes()
    sha = O.sha256_dosya(O.A3_SABLON)
    if SABLON_SHA256_SABIT is not None and sha != SABLON_SHA256_SABIT:
        raise A3Hatasi(f"istem şablonu değişmiş ({sha[:12]}… ≠ {SABLON_SHA256_SABIT[:12]}…) — Ek E §3.2 sabit şablon (M1)")
    metin = ham.decode("utf-8")
    i = metin.find(SABLON_SON)
    if i < 0:
        raise A3Hatasi("şablonda başlık sonu işareti yok")
    return metin[i + len(SABLON_SON):].lstrip("\n"), sha


def hata_analizi_oku() -> str:
    sha = O.sha256_dosya(O.HATA_ANALIZI)
    if sha != HATA_ANALIZI_SHA256:
        raise A3Hatasi(f"sonuclar/hata-analizi.md değişmiş ({sha[:12]}…) — Ç1 öncesi metin olduğu doğrulanamaz (DUR)")
    return O.guvenli_oku_metin(O.HATA_ANALIZI, ROL)


def _sayi(v, ondalik=None) -> str:
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, int):
        return str(v)
    if ondalik is not None:
        return f"{v:.{ondalik}f}"
    return f"{v:g}"


def uzay_tablosu_md() -> str:
    """arama_uzayi/2'nin 27 boyutu: ad, tür, aralık, varsayılan, hedef, açıklama (arama_uzayi.py = README kaynağı)."""
    L = ["| boyut | tür | aralık | varsayılan | hedef | açıklama |", "|---|---|---|---|---|---|"]
    for b in AU.tanim(V2).uzay:
        if b.tur == "ayrik":
            d = b.degerler()
            aralik = "{" + f"{d[0]}, {d[1]}, …, {d[-1]}" + "}"
            tur = f"ayrık (adım {b.adim})"
        else:
            aralik = f"[{b.alt:g}, {b.ust:g}]"
            tur = "sürekli"
        hedef = "ultralytics" if b.hedef == "aug_json" else f"ek bozulum ({b.grup})"
        L.append(f"| `{b.ad}` | {tur} | {aralik} | {b.varsayilan:g} | {hedef} | {b.aciklama} |")
    return "\n".join(L)


def anahtar_listesi() -> str:
    return ", ".join(f"`{b.ad}`" for b in AU.tanim(V2).uzay)


def esikler_md(E: dict) -> str:
    L = ["| korunan metrik (s1–s2 ortalaması) | alt sınır |", "|---|---|"]
    for k, v in E["koruma_alt"].items():
        L.append(f"| {k.replace('_mAP50_95', '')} mAP50-95 | ≥ {v:.5f} |")
    for k in O.MAP50_ANAHTARLARI:
        L.append(f"| {k.replace('_mAP50', '')} mAP50 | ≥ {float(E['map50_alt'][k]):.5f} |")
    return "\n".join(L)


def dilim_tablosu_md(M: dict[int, dict], b0: dict[int, dict] | None = None) -> str:
    """M: {seed: metrics}. b0 verilirse S_bh satırının altına Δ satırı eklenir."""
    S = sorted(M)
    L = [f"| dilim | " + " | ".join(f"mAP50-95 s{s}" for s in S) + " | " + " | ".join(f"mAP50 s{s}" for s in S) + " |",
         "|---|" + "---|" * (2 * len(S))]
    for d in O.DILIMLER:
        L.append(f"| {d} | " + " | ".join(f"{float(M[s][f'{d}_mAP50_95']):.5f}" for s in S) + " | "
                 + " | ".join(f"{float(M[s][f'{d}_mAP50']):.5f}" for s in S) + " |")
    L.append("| **S_bh** | " + " | ".join(f"{O.s_bh(M[s]):.5f}" for s in S) + " | " + " | ".join("" for _ in S) + " |")
    if b0 is not None:
        L.append("| **Δ = S_bh − S_bh(B0)** | " + " | ".join(f"{O.s_bh(M[s]) - O.s_bh(b0[s]):+.5f}" for s in S) + " | "
                 + " | ".join("" for _ in S) + " |")
    return "\n".join(L)


def b0_metrikleri(E: dict) -> dict[int, dict]:
    """B0 d2kb s1, s2 metrikleri (eşik dosyasındaki run id'lerden; S_bh eşik dosyasıyla aynı olmalı)."""
    out = {}
    for s in O.TARAMA_SEEDLERI[O.D2KB_MOD]:
        rid = E["b0_runlar"][str(s)]
        m = (O.guvenli_oku_json(O.RUNS / rid / ".done", ROL).get("metrics") or {})
        if abs(O.s_bh(m) - float(E["S_bh"][str(s)])) > 1e-12:
            raise A3Hatasi(f"B0 d2kb s{s} ({rid}) S_bh eşik dosyasıyla uyuşmuyor")
        out[s] = {k: float(m[k]) for k in O.ZORUNLU_METRIKLER}
    return out


def degerlendir(t: dict, E: dict) -> dict | None:
    """Turun s1/s2 sonuçları → Δ(s), Δ̄_T, koruma (k4_karar ile aynı kural ve eşikler). Kesin değilse None."""
    import k4_karar as KR

    S = O.TARAMA_SEEDLERI[O.D2KB_MOD]
    sn = {s: (t.get("sonuclar") or {}).get(str(s)) or {} for s in S}
    dur = {s: sn[s].get("durum") for s in S}
    if any(d == "MEKANIK" for d in dur.values()):
        return {"durum": "MEKANIK", "aday": False}
    if any(d == "OLDU_TEKNIK" for d in dur.values()):
        return {"durum": "OLDU_TEKNIK", "aday": False}
    if not all(d == "TAMAM" for d in dur.values()):
        return None
    C = KR.Calisma.d2kb(E)
    M = [sn[s]["metrics"] for s in S]
    dl = [O.s_bh(sn[s]["metrics"]) - float(E["S_bh"][str(s)]) for s in S]
    dT = KR.sifir_kirp(sum(dl) / len(dl))
    kor = KR.koruma(M, C)
    return {"durum": "TAMAM", "deltalar": dl, "delta_T": dT, "koruma": kor, "aday": bool(dT > 0 and kor["gecti"])}


def gecmis_md(d: dict, j: int, E: dict) -> str:
    if j == 1:
        return "Henüz önceki tur yok (bu ilk tur)."
    b0 = b0_metrikleri(E)
    L = []
    for i in range(1, j):
        t = d["turlar"][str(i)]
        pol = t["politika"]
        L += [f"### Tur {i}", ""]
        if pol.get("b0_yedek"):
            L.append("- Bu turda geçerli yanıt alınamadı (iki deneme) → B0 politikası değerlendirildi.")
        L.append("- Değerlendirilen politika:")
        L.append("```json\n" + json.dumps(pol["politika"], ensure_ascii=False) + "\n```")
        if pol.get("kirpmalar"):
            L.append("- Önerindeki şu değerler izinli kümeye çekildi: " + "; ".join(
                f"`{k['boyut']}` {_sayi(k['onerilen'])} → {_sayi(k['uygulanan'])}" for k in pol["kirpmalar"]))
        g = t.get("degerlendirme") or {}
        if g.get("durum") == "OLDU_TEKNIK":
            L.append("- Sonuç: eğitim iki kez teknik arızayla tamamlanamadı; metrik yok (elendi).")
        elif g.get("durum") == "TAMAM":
            M = {s: t["sonuclar"][str(s)]["metrics"] for s in O.TARAMA_SEEDLERI[O.D2KB_MOD]}
            L += ["", dilim_tablosu_md(M, b0), ""]
            L.append(f"- Δ̄_T = {g['delta_T']:+.5f}")
            kor = g["koruma"]
            L.append("- Koruma: " + ("GEÇTİ" if kor["gecti"] else "İHLAL — " + "; ".join(kor["ihlal"])))
            L.append("- Durum: " + ("aday (Δ̄_T > 0 ve korumalar geçti)" if g["aday"] else
                                    "elendi (" + ("Δ̄_T ≤ 0" if g["delta_T"] <= 0 else "koruma ihlali") + ")"))
        else:
            raise A3Hatasi(f"tur {i} sonucu kesin değil — istem üretilemez")
        L.append("")
    return "\n".join(L).rstrip()


def yasakli_tara(metin: str, desenler) -> list[dict]:
    out = []
    for ad, rx in desenler:
        for m in re.finditer(rx, metin, flags=re.IGNORECASE):
            bas = max(0, m.start() - 40)
            out.append({"desen": ad, "eslesme": m.group(0), "konum": m.start(),
                        "baglam": metin[bas:m.end() + 40].replace("\n", " ")})
    return out


def istem_olustur(d: dict, j: int, E: dict) -> tuple[str, dict]:
    """→ (istem metni, denetim kaydı). Genel kısım ve hata analizi bloğu AYRI desen listeleriyle taranır; ihlal varsa
    denetim['gecti'] = False (metin yine döner, yazılmaz)."""
    govde, sablon_sha = sablon_oku()
    ha = hata_analizi_oku()
    parcalar = {"TUR": str(j), "TUR_TOPLAM": str(O.D2KB_TUR_SAYISI), "UZAY_TABLOSU": uzay_tablosu_md(),
                "ESIKLER": esikler_md(E), "B0_METRIKLER": dilim_tablosu_md(b0_metrikleri(E)),
                "GECMIS": gecmis_md(d, j, E), "ANAHTARLAR": anahtar_listesi()}
    if govde.count("{{HATA_ANALIZI}}") != 1:
        raise A3Hatasi("şablonda tam bir {{HATA_ANALIZI}} yer tutucusu olmalı")
    on, son = govde.split("{{HATA_ANALIZI}}")

    def doldur(x: str) -> str:
        for k, v in parcalar.items():
            x = x.replace("{{" + k + "}}", v)
        kalan = re.findall(r"\{\{[A-Z_0-9]+\}\}", x)
        if kalan:
            raise A3Hatasi(f"doldurulmamış yer tutucu: {kalan}")
        return x
    on, son = doldur(on), doldur(son)
    ha_blok = ha.rstrip("\n")
    metin = on + ha_blok + son
    genel_ihlal = yasakli_tara(on + "\n" + son, YASAKLI_GENEL)
    ha_ihlal = yasakli_tara(ha_blok, YASAKLI_HATA_ANALIZI)
    izinli = {ad: len(re.findall(rx, ha_blok, flags=re.IGNORECASE)) for ad, rx in HATA_ANALIZI_IZINLI}
    denetim = {"gecti": not genel_ihlal and not ha_ihlal, "genel_ihlal": genel_ihlal, "hata_analizi_ihlal": ha_ihlal,
               "hata_analizi_istisnasi": {
                   "kaynak": _rel(O.HATA_ANALIZI), "sha256": HATA_ANALIZI_SHA256, "bayt_bayt_ayni": ha_blok == ha.rstrip("\n"),
                   "izinli_eslesme_sayilari": izinli,
                   "gerekce": "K3.5 hata analizi Ç1'den önce yazıldı (mtime 2026-10-08 07:49 < ilk K4 koşumu "
                              "2026-10-08 16:38); 'test/onay/kart/ajan/B1/B2/K4/K5' tasarım metninde meşru geçer, "
                              "sonuç taşımaz (Ek E §3.2(c))."},
               "sablon_sha256": sablon_sha, "desen_sayisi": {"genel": len(YASAKLI_GENEL),
                                                             "hata_analizi": len(YASAKLI_HATA_ANALIZI)}}
    return metin, denetim


def _onceki_kesin(d: dict, j: int):
    for i in range(1, j):
        t = d["turlar"].get(str(i))
        if not t or not t.get("politika"):
            raise A3Hatasi(f"tur {i} politikası yok — turlar sırayla (önce `istem --tur {i}` → `kaydet --tur {i}`)")
        for s in O.TARAMA_SEEDLERI[O.D2KB_MOD]:
            sd = (t.get("sonuclar") or {}).get(str(s)) or {}
            if sd.get("durum") == "MEKANIK":
                raise A3Hatasi(f"tur {i} s{s} mekanik kapı ihlali {sd.get('ihlal')} — şef incelemeden A3 ilerlemez (DUR)")
            if sd.get("durum") == "ARIZA":
                raise A3Hatasi(f"tur {i} s{s} tek teknik arıza — önce `k4_kuyruk_uret.py d2kb-yeniden --varyant "
                               f"{t['varyant']} --seed {s}` (bir kez), bitince `surucu_a3.py oku`")
            if sd.get("durum") not in ("TAMAM", "OLDU_TEKNIK"):
                raise A3Hatasi(f"tur {i} s{s} sonucu yok (durum {sd.get('durum')}) — koşumlar bitince `surucu_a3.py oku` "
                               f"(geri besleme zorunlu)")


def istem(j: int) -> dict:
    if not 1 <= j <= O.D2KB_TUR_SAYISI:
        raise A3Hatasi(f"tur 1..{O.D2KB_TUR_SAYISI}")
    E = esik_oku()
    d = durum_oku()
    _esik_sabit_mi(d, E)
    _onceki_kesin(d, j)
    t = d["turlar"].get(str(j))
    if t and t.get("politika"):
        raise A3Hatasi(f"tur {j} politikası zaten kayıtlı — istem yeniden üretilmez")
    metin, den = istem_olustur(d, j, E)
    if d.get("sablon_sha256") is None:
        d["sablon_sha256"] = den["sablon_sha256"]
    elif d["sablon_sha256"] != den["sablon_sha256"]:
        raise A3Hatasi("şablon sha256 önceki turlardan farklı (M1)")
    td = _turlar()
    td.mkdir(parents=True, exist_ok=True)
    yol = td / f"j{j:02d}_istem.md"
    if not den["gecti"]:
        O.atomik_json(td / f"j{j:02d}_istem_IHLAL.json", {"zaman": O.simdi(), "tur": j, "denetim": den})
        raise A3Hatasi(f"BİLGİ SIZINTISI DENETİMİ KALDI (tur {j}): {len(den['genel_ihlal'])} genel + "
                       f"{len(den['hata_analizi_ihlal'])} hata-analizi eşleşmesi → istem YAZILMADI, DUR "
                       f"({_rel(td / f'j{j:02d}_istem_IHLAL.json')})")
    if yol.exists():
        if yol.read_text(encoding="utf-8") != metin:
            raise A3Hatasi(f"{yol.name} farklı içerikle zaten var — istem değiştirilmez (M1)")
        sha = O.sha256_dosya(yol)
    else:
        yol.write_text(metin, encoding="utf-8")
        sha = _sha_yaz(yol)
    if t is None:
        t = {"j": j, "varyant": O.a3_varyant(j), "istem": _rel(yol), "istem_sha256": sha, "istem_zaman": O.simdi(),
             "sablon_sha256": den["sablon_sha256"], "hata_analizi_sha256": HATA_ANALIZI_SHA256, "denetim": den,
             "denemeler": [], "politika": None, "sonuclar": {}, "degerlendirme": None}
        d["turlar"][str(j)] = t
        d["gunluk"].append(f"{O.simdi()} istem tur {j}: {_rel(yol)} sha256 {sha[:12]}…")
    elif t["istem_sha256"] != sha:
        raise A3Hatasi("istem sha256 durumdakinden farklı (M1)")
    durum_yaz(d)
    return {"istem": _rel(yol), "sha256": sha, "karakter": len(metin), "denetim_gecti": True,
            "izinli_hata_analizi_eslesmeleri": den["hata_analizi_istisnasi"]["izinli_eslesme_sayilari"]}


# ───────────── yanıt ayrıştırma (saf; test edilir) ─────────────
_JSON_BLOK = re.compile(r"```json[ \t]*\r?\n(.*?)```", re.DOTALL | re.IGNORECASE)


def yanit_ayristir(metin: str) -> dict:
    """→ {"gecerli": bool, "hatalar": [...], "politika": dict|None, "kirpmalar": [...], "yok_sayilan": [...]}.
    Kural (Ek E §0): tek ```json bloğu; nesne; '_' önekli anahtarlar yok sayılır (kayda geçer); arama_uzayi/2'nin 27
    anahtarının hepsi ve yalnız onlar; değerler sonlu sayı (bool değil). Sürekli: aralık dışı → en yakın sınır.
    Ayrık: izinli olmayan değer → en yakın izinli değer (eşitlikte küçük; B2 izdüşümüyle aynı, AU._izdusum)."""
    out = {"gecerli": False, "hatalar": [], "politika": None, "kirpmalar": [], "yok_sayilan": []}
    bloklar = _JSON_BLOK.findall(metin)
    if len(bloklar) != 1:
        out["hatalar"].append(f"tam bir ```json bloğu bekleniyordu, {len(bloklar)} bulundu")
        return out
    try:
        obj = json.loads(bloklar[0])
    except json.JSONDecodeError as e:
        out["hatalar"].append(f"JSON ayrıştırılamadı: {e}")
        return out
    if not isinstance(obj, dict):
        out["hatalar"].append(f"JSON nesne değil: {type(obj).__name__}")
        return out
    out["yok_sayilan"] = sorted(k for k in obj if str(k).startswith("_"))
    obj = {k: v for k, v in obj.items() if not str(k).startswith("_")}
    T = AU.tanim(V2)
    eksik = sorted(set(T.boyutlar) - set(obj))
    fazla = sorted(set(obj) - set(T.boyutlar))
    if eksik:
        out["hatalar"].append(f"eksik anahtar(lar): {eksik}")
    if fazla:
        out["hatalar"].append(f"bilinmeyen anahtar(lar): {fazla}")
    p = {}
    for b in T.uzay:
        if b.ad not in obj:
            continue
        v = obj[b.ad]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            out["hatalar"].append(f"{b.ad}: sonlu sayı değil ({v!r})")
            continue
        if b.tur == "ayrik":
            if float(v) == int(v) and int(v) in b.degerler():
                p[b.ad] = int(v)
            else:
                u = AU._izdusum(b, v)
                out["kirpmalar"].append({"boyut": b.ad, "onerilen": v, "uygulanan": u,
                                         "tur": "aralik_disi" if (v < b.alt or v > b.ust) else "izgara_disi"})
                p[b.ad] = u
        else:
            u = min(max(float(v), float(b.alt)), float(b.ust))
            if u != float(v):
                out["kirpmalar"].append({"boyut": b.ad, "onerilen": v, "uygulanan": u, "tur": "aralik_disi"})
            p[b.ad] = u
    if out["hatalar"]:
        return out
    out["politika"] = AU.dogrula(p, V2)
    out["gecerli"] = True
    return out


# ───────────── kaydet ─────────────
def _politika_yaz_ve_kaydet(d: dict, t: dict, j: int, p: dict, kirpmalar: list, b0_yedek: bool, kaynak: dict) -> dict:
    yol = O.A3_DIZINI / f"politika_j{j:02d}.json"
    if yol.exists():
        raise A3Hatasi(f"{yol} zaten var — üzerine yazılmaz (M1)")
    acik = (f"A3 geri beslemeli LLM ajanı tur {j} ({d['model']}; Ek E §3.2)"
            + (" — B0 YEDEK (iki geçersiz yanıt)" if b0_yedek else ""))
    icerik = AU.politika_dosyasi(p, aciklama=acik, surum=V2)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(icerik, ensure_ascii=False, indent=2), encoding="utf-8")
    sha = _sha_yaz(yol)
    v = t["varyant"]
    kayit = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8")) if O.POLITIKA_KAYDI.exists() else {"politikalar": {}}
    if v in kayit.setdefault("politikalar", {}):
        raise A3Hatasi(f"{v} politika kaydında zaten var (M1)")
    kayit["politikalar"][v] = {
        "kol": "A3", "j": j, "yol": _rel(yol), "sha256": sha, "ek_aug_gerek": AU.ek_aug_etkin(icerik["_ek_aug"]),
        "beklenen_etkin": O.politika_beklenen_etkin(icerik), "ozet": AU.politika_ozeti(p), "uretim": O.simdi(),
        "calisma": "d2kb", "model": d["model"], "istem_sha256": t["istem_sha256"], "kirpmalar": kirpmalar,
        "b0_yedek": b0_yedek, **kaynak,
        "kaynak": "varyantlar/A3_llm/surucu_a3.py kaydet (Ek E §3.2; öneri alt-ajandan, şef değiştirmedi)"}
    O.atomik_json(O.POLITIKA_KAYDI, kayit)
    t["politika"] = {"yol": _rel(yol), "sha256": sha, "politika": p, "kirpmalar": kirpmalar, "b0_yedek": b0_yedek,
                     "ozet": AU.politika_ozeti(p), "zaman": O.simdi(), **kaynak}
    return t["politika"]


def kaydet(j: int, yanit: Path | None = None, arac_kaydi: Path | None = None, model: str = O.A3_MODEL,
           b0_yedek: bool = False) -> dict:
    esik_oku()
    d = durum_oku()
    t = d["turlar"].get(str(j))
    if not t:
        raise A3Hatasi(f"tur {j} istemi yok — önce `istem --tur {j}`")
    if t.get("politika"):
        raise A3Hatasi(f"tur {j} politikası zaten kayıtlı")
    if O.sha256_dosya(O.WS / t["istem"]) != t["istem_sha256"]:
        raise A3Hatasi(f"tur {j} istem dosyası değişmiş (M1)")
    if model != d["model"]:
        raise A3Hatasi(f"model {model} ≠ ön-kayıtlı {d['model']} (Ek E §3.2)")
    gecersiz = [x for x in t["denemeler"] if not x["gecerli"]]
    if b0_yedek:
        if len(gecersiz) < DENEME_SINIRI:
            raise A3Hatasi(f"--b0-yedek yalnız {DENEME_SINIRI} geçersiz denemeden sonra (şu an {len(gecersiz)})")
        pol = _politika_yaz_ve_kaydet(d, t, j, AU.varsayilan_politika(V2), [], True,
                                      {"yanit_sha256": None, "deneme": None})
        d["gunluk"].append(f"{O.simdi()} kaydet tur {j}: B0 YEDEK (iki geçersiz yanıt) → {pol['yol']}")
        durum_yaz(d)
        return {"tur": j, "gecerli": True, "b0_yedek": True, "politika": pol["yol"], "sha256": pol["sha256"]}
    if yanit is None:
        raise A3Hatasi("--yanit ya da --b0-yedek gerekli")
    n = len(t["denemeler"]) + 1
    if n > DENEME_SINIRI:
        raise A3Hatasi(f"tur {j}: {DENEME_SINIRI} deneme yapıldı → `kaydet --tur {j} --b0-yedek`")
    td = _turlar()
    td.mkdir(parents=True, exist_ok=True)
    ek = "" if n == 1 else f"_{n}"
    hy = td / f"j{j:02d}_yanit{ek}.md"
    if hy.exists():
        raise A3Hatasi(f"{hy} zaten var (M1)")
    shutil.copyfile(yanit, hy)
    yanit_sha = _sha_yaz(hy)
    arac = json.loads(Path(arac_kaydi).read_text(encoding="utf-8")) if arac_kaydi else []
    if not isinstance(arac, list):
        raise A3Hatasi("araç-çağrısı kaydı JSON liste olmalı")
    ay = td / f"j{j:02d}_arac{ek}.json"
    O.atomik_json(ay, {"model": model, "arac_cagrilari": arac,
                       "beyan": "şef: alt-ajan araçsız çağrıldı (Ek E §0)" if not arac_kaydi else "şef kaydı"})
    arac_sha = _sha_yaz(ay)
    r = yanit_ayristir(hy.read_text(encoding="utf-8"))
    if arac:
        r = {**r, "gecerli": False, "hatalar": r["hatalar"] + [f"araç-çağrısı kaydı BOŞ değil ({len(arac)} çağrı)"]}
    deneme = {"n": n, "zaman": O.simdi(), "yanit": _rel(hy), "yanit_sha256": yanit_sha, "arac": _rel(ay),
              "arac_sha256": arac_sha, "gecerli": r["gecerli"], "hatalar": r["hatalar"], "kirpmalar": r["kirpmalar"],
              "yok_sayilan": r["yok_sayilan"], "model": model}
    t["denemeler"].append(deneme)
    if not r["gecerli"]:
        d["gunluk"].append(f"{O.simdi()} kaydet tur {j} deneme {n}: GEÇERSİZ — {r['hatalar']}")
        durum_yaz(d)
        sonraki = (f"aynı istemle ({t['istem']}) BİR kez yeniden sor → `kaydet --tur {j} --yanit <yeni dosya>`"
                   if n < DENEME_SINIRI else f"ikinci geçersiz yanıt → `kaydet --tur {j} --b0-yedek`")
        raise A3Hatasi(f"tur {j} deneme {n} GEÇERSİZ: {'; '.join(r['hatalar'])} — {sonraki}")
    pol = _politika_yaz_ve_kaydet(d, t, j, r["politika"], r["kirpmalar"], False,
                                  {"yanit_sha256": yanit_sha, "deneme": n})
    d["gunluk"].append(f"{O.simdi()} kaydet tur {j} deneme {n}: geçerli → {pol['yol']} ({len(r['kirpmalar'])} kırpma)")
    durum_yaz(d)
    return {"tur": j, "gecerli": True, "deneme": n, "politika": pol["yol"], "sha256": pol["sha256"],
            "kirpmalar": r["kirpmalar"], "yok_sayilan": r["yok_sayilan"], "ozet": pol["ozet"]}


# ───────────── oku ─────────────
def oku() -> list[str]:
    """Kendi koşumlarını okur (config.json'a bakıp süzer; diğer kolların .done'ı açılmaz). B2 sürücüsü oku ile aynı
    hücre mantığı: İLK başarılı deneme; tek arıza → ARIZA; iki arıza → OLDU_TEKNIK; mekanik ihlal → MEKANIK."""
    import k4_mekanik_kapi as MK

    E = esik_oku()
    d = durum_oku()
    _esik_sabit_mi(d, E)
    adlar = {t["varyant"]: t for t in d["turlar"].values() if t.get("politika")}
    K = O.kosumlari_tara(O.RUNS, ROL, cfg_suzgec=lambda c: c.get("varyant") in adlar)
    K = [k for k in K if k["rejim"] == "d2kb"]
    refb = MK.alt_kume_refleri("d2kb", O.RUNS, "sef")
    kayit = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8")) if O.POLITIKA_KAYDI.exists() else None
    olaylar = []
    for v, t in adlar.items():
        for s in O.TARAMA_SEEDLERI[O.D2KB_MOD]:
            den = [k for k in K if k["varyant"] == v and k["seed"] == s and k["bitti"]]
            ariza, sonuc = 0, None
            for k in den:
                ok, neden = O.basarili_mi(k)
                if not ok:
                    ariza += 1
                    if ariza >= 2:
                        sonuc = {"durum": "OLDU_TEKNIK", "ariza": ariza, "run_id": k["run_id"], "neden": neden}
                        break
                    continue
                ihlal = MK.kosum_denetle(k, kayit, None, ROL, **refb)
                if ihlal:
                    sonuc = {"durum": "MEKANIK", "ariza": ariza, "run_id": k["run_id"], "ihlal": ihlal}
                else:
                    mm = {x: float(k["metrics"][x]) for x in O.ZORUNLU_METRIKLER}
                    sonuc = {"durum": "TAMAM", "ariza": ariza, "run_id": k["run_id"], "metrics": mm, "S_bh": O.s_bh(mm)}
                break
            if sonuc is None and ariza:
                sonuc = {"durum": "ARIZA", "ariza": ariza, "run_id": den[-1]["run_id"]}
            if sonuc is None:
                continue
            if (t.get("sonuclar") or {}).get(str(s)) != sonuc:
                t.setdefault("sonuclar", {})[str(s)] = sonuc
                olaylar.append(f"{v}/s{s}: {sonuc['durum']}" + (f" S_bh={sonuc['S_bh']:.5f}" if "S_bh" in sonuc else ""))
        t["degerlendirme"] = degerlendir(t, E)
    if olaylar:
        d["gunluk"].append(f"{O.simdi()} oku: " + "; ".join(olaylar))
    durum_yaz(d)
    return olaylar


def tablo(d: dict) -> str:
    L = [f"A3 sürücü · {d['model']} · Ek E §3.2 · tur {len([t for t in d['turlar'].values() if t.get('politika')])}"
         f"/{O.D2KB_TUR_SAYISI} politika",
         f"{'j':>2} {'varyant':<18} {'s1':>9} {'s2':>9} {'Δ̄_T':>9}  koruma / durum"]
    for k in sorted(d["turlar"], key=int):
        t = d["turlar"][k]
        h = []
        for s in (1, 2):
            sd = (t.get("sonuclar") or {}).get(str(s)) or {}
            h.append(f"{sd['S_bh']:.5f}" if "S_bh" in sd else (sd.get("durum") or "-"))
        g = t.get("degerlendirme") or {}
        dT = f"{g['delta_T']:+.5f}" if "delta_T" in g else "?"
        drm = ("istem var, politika yok" if not t.get("politika") else
               g.get("durum") if g.get("durum") != "TAMAM" else
               ("GEÇTİ" if g["koruma"]["gecti"] else "İHLAL") + (" · aday" if g["aday"] else " · elendi"))
        if t.get("politika", {}) and t["politika"].get("b0_yedek"):
            drm += " · B0 YEDEK"
        L.append(f"{int(k):>2} {t['varyant']:<18} {h[0]:>9} {h[1]:>9} {dT:>9}  {drm}")
    return "\n".join(L)


# ═════════════ Çalışma 4: A3' ve A3'-soğuk (Ek F §5.1, §5.4, §8.4, §9 — deney-gelistirici, 2026-10-12) ═════════════
# Ç3 fonksiyonları DEĞİŞMEDİ; aşağıdakiler yalnız `--calisma c4|c4_soguk` ile çağrılır. Fark: şablon istem_c4.md,
# arama_uzayi/3 (32 anahtar; B2' ile AYNI sözlük AU.ortak_uzay_sozlugu), sinyal S_genis + Ek F §3 korumaları
# (sonuclar/c4-esikler.json), (f) başlangıç politikası (A3': Ç1 m04 + Ç4 s1–s2 dev metrikleri; A3'-soğuk: B0),
# genişletilmiş yasaklı-dizgi listesi (test, fn, challenge, CCPD2020, HARİCİ/CRPD, onay, K5, rakip kol sonuçları,
# Ç1–Ç3 kimlikleri). Kayıtlar: varyantlar/A3_llm/c4[_soguk]/ (durum, politika_jNN.json) ve turlar_c4[_soguk]/
# (istem/yanıt/araç kaydı, sha256). Kuru (D2) istem: varyantlar/A3_llm/c4_kuru/ (yer tutuculu; sayaca girmez).
C4_MODLAR = {"c4": {"soguk": False, "dizin": "c4", "turlar": "turlar_c4", "ad": "A3'"},
             "c4_soguk": {"soguk": True, "dizin": "c4_soguk", "turlar": "turlar_c4_soguk", "ad": "A3'-soğuk"}}
P0_YER_TUTUCU = "⟨P0 SONRASI DOLDURULUR: {ne}⟩"
ACIKLAMA_C4 = {"scale": "ölçek ±kazanç (uzak/yakın plaka boyutu oynatma)"}   # Ç3 tablosundaki alt-küme adı çıkarıldı

YASAKLI_C4_GENEL = YASAKLI_GENEL[:1] + (
    ("calisma_no", r"(?-i:Ç\s*[1-5])\b|çalışma\s*[1-5]\b|calisma|\bc4\b"),
    ("b2_varyant", r"B2_tune|B2'"), ("b1_varyant", r"B1_rs|B1_rastgele|rastgele_arama"),
    ("kol_adi", r"\bB[12]\b|\bA3\b|\bA3s\b|A3'"),
    ("rakip", r"rakip|\bkol(lar|ları|u|un)?\b|tuner|_mutate|genetik"),
    ("onay", r"onay"), ("test", r"test"), ("kilit", r"kilit"), ("s_onay", r"S_onay"),
    ("ajan_kart", r"\bkart|hipotez"),
    ("politika_kimligi", r"\bH0\d\b|\bH1[01]\b|\bH[234]_|\bm0\d\b|\bk(0\d|1[01])\b|\bj0\d\b"),
    ("protokol", r"\bEk\s+[A-F]\b|\bK[45][a-z]?\b|protokol|ön-kayıt|futility"),
    ("dosya_yolu", r"sonuclar/|varyantlar/|runs/|kuyruk/|baseline_"),
    ("fn", r"\bfn\b"), ("challenge", r"challenge"), ("ccpd2020", r"ccpd[\s_-]?2020|ccpd[\s_-]?green|\bgreen\b"),
    ("harici", r"[Hh][Aa][Rr][İIiı][Cc][İIiı]|harici|\bcrpd\b|crpd_"),
)
YASAKLI_C4_HATA_ANALIZI = YASAKLI_HATA_ANALIZI + (
    ("fn", r"\bfn\b"), ("challenge", r"challenge"), ("ccpd2020", r"ccpd[\s_-]?2020|ccpd[\s_-]?green"),
    ("harici", r"[Hh][Aa][Rr][İIiı][Cc][İIiı]|harici|\bcrpd\b|crpd_"), ("calisma4", r"(?-i:Ç\s*4)\b|\bc4\b"),
)


def _c4_mod(mod: str) -> dict:
    if mod not in C4_MODLAR:
        raise A3Hatasi(f"bilinmeyen Ç4 modu {mod}")
    M = dict(C4_MODLAR[mod])
    M["dizin_yolu"] = O.A3_DIZINI / M["dizin"]
    M["turlar_yolu"] = O.A3_DIZINI / M["turlar"]
    return M


def c4_varyant(j: int, mod: str) -> str:
    return O.a3c4_varyant(j, soguk=_c4_mod(mod)["soguk"])


def c4_durum_oku(mod: str) -> dict:
    M = _c4_mod(mod)
    p = M["dizin_yolu"] / "durum.json"
    if p.exists():
        d = O.guvenli_oku_json(p, ROL)
        if d.get("calisma") != mod:
            raise A3Hatasi(f"{p}: başka moda ait durum ({d.get('calisma')})")
        return d
    return {"_aciklama": f"{M['ad']} (Ç4 geri beslemeli LLM ajanı) sürücü durumu — surucu_a3.py --calisma {mod} "
                         f"(Ek F §5.1/§8.4). Elle düzenleme.",
            "calisma": mod, "ek_f_sha256": None, "model": O.A3_MODEL, "olusturma": O.simdi(), "sablon_sha256": None,
            "esik_cekirdek_sha256": None, "turlar": {}, "gunluk": []}


def c4_durum_yaz(d: dict, mod: str):
    O.atomik_json(_c4_mod(mod)["dizin_yolu"] / "durum.json", d)


def c4_esik_oku() -> dict:
    import k4_karar as KR

    try:
        sha = O.ek_f_dogrula()
    except O.EkFMuhurHatasi as e:
        raise A3Hatasi(str(e))
    E = KR.c4_esik_oku()
    if E is None:
        raise A3Hatasi(f"{O.C4_ESIK_YOLU} yok — önce P0 + `k4_karar.py --calisma c4 esikler`")
    if E.get("ek_f_sha256") != sha:
        raise A3Hatasi("c4-esikler.json başka bir Ek F mühürüyle yazılmış (M1)")
    if E["futility"]["karar"] not in ("DEVAM", "DEVAM_4_DILIM"):
        raise A3Hatasi(f"futility {E['futility']['karar']} (Ek F §4.2) — A3' istemi üretilmez")
    return E


def c4_sablon_oku() -> tuple[str, str]:
    ham = O.A3_C4_SABLON.read_bytes()
    sha = O.sha256_dosya(O.A3_C4_SABLON)
    if SABLON_C4_SHA256_SABIT is not None and sha != SABLON_C4_SHA256_SABIT:
        raise A3Hatasi(f"istem_c4.md değişmiş ({sha[:12]}… ≠ {SABLON_C4_SHA256_SABIT[:12]}…) — sabit şablon (M1)")
    metin = ham.decode("utf-8")
    i = metin.find(SABLON_SON)
    if i < 0:
        raise A3Hatasi("şablonda başlık sonu işareti yok")
    return metin[i + len(SABLON_SON):].lstrip("\n"), sha


def c4_uzay_tablosu_md() -> str:
    """arama_uzayi/3'ün 32 boyutu (aralıklar = AU.ortak_uzay_sozlugu = B2' Tuner.space)."""
    S3 = AU.SURUM_3
    ortak = AU.ortak_uzay_sozlugu(S3)
    L = ["| boyut | tür | aralık | varsayılan | hedef | açıklama |", "|---|---|---|---|---|---|"]
    for b in AU.tanim(S3).uzay:
        assert ortak[b.ad] == (float(b.alt), float(b.ust)), b.ad
        if b.tur == "ayrik":
            d = b.degerler()
            aralik = "{" + f"{d[0]}, {d[1]}, …, {d[-1]}" + "}"
            tur = f"ayrık (adım {b.adim})"
        else:
            aralik, tur = f"[{b.alt:g}, {b.ust:g}]", "sürekli"
        hedef = "ultralytics" if b.hedef == "aug_json" else f"ek bozulum ({b.grup})"
        L.append(f"| `{b.ad}` | {tur} | {aralik} | {b.varsayilan:g} | {hedef} | {ACIKLAMA_C4.get(b.ad, b.aciklama)} |")
    return "\n".join(L)


def c4_anahtar_listesi() -> str:
    return ", ".join(f"`{b.ad}`" for b in AU.tanim(AU.SURUM_3).uzay)


def c4_esikler_md(E: dict | None) -> str:
    L = ["| korunan metrik (s1–s2 ortalaması) | alt sınır |", "|---|---|"]
    if E is None:
        for d in O.C4_DILIMLER:
            L.append(f"| {d} mAP50-95 | ≥ {P0_YER_TUTUCU.format(ne=d + ' alt sınırı')} |")
        L.append(f"| val mAP50-95 | ≥ {P0_YER_TUTUCU.format(ne='genel val alt sınırı')} |")
    else:
        for k, v in E["koruma_alt"].items():
            L.append(f"| {k.replace('_mAP50_95', '')} mAP50-95 | ≥ {v:.5f} |")
        L.append(f"| val mAP50-95 | ≥ {E['genel_val_alt']:.5f} |")
    for k in O.C4_MAP50_ANAHTARLARI:
        L.append(f"| {k.replace('_mAP50', '')} mAP50 | ≥ {O.C4_MAP50_ALT:.3f} |")
    return "\n".join(L)


def c4_dilim_tablosu_md(M: dict[int, dict], b0: dict[int, dict] | None, dilimler) -> str:
    S = sorted(M)
    L = ["| dilim | " + " | ".join(f"mAP50-95 s{s}" for s in S) + " | " + " | ".join(f"mAP50 s{s}" for s in S) + " |",
         "|---|" + "---|" * (2 * len(S))]
    for d in ("val",) + tuple(O.C4_DILIMLER):
        L.append(f"| {d} | " + " | ".join(f"{float(M[s][f'{d}_mAP50_95']):.5f}" for s in S) + " | "
                 + " | ".join(f"{float(M[s][f'{d}_mAP50']):.5f}" for s in S) + " |")
    bos = " | ".join("" for _ in S)
    L.append("| **S_genis** | " + " | ".join(f"{O.s_genis(M[s], tuple(dilimler)):.5f}" for s in S) + f" | {bos} |")
    if b0 is not None:
        L.append("| **Δ = S_genis − S_genis(B0)** | " + " | ".join(
            f"{O.s_genis(M[s], tuple(dilimler)) - O.s_genis(b0[s], tuple(dilimler)):+.5f}" for s in S) + f" | {bos} |")
        L.append("| **en kötü dilim farkı (dilim − B0)** | " + " | ".join(
            f"{min(float(M[s][f'{d}_mAP50_95']) - float(b0[s][f'{d}_mAP50_95']) for d in dilimler):+.5f}"
            for s in S) + f" | {bos} |")
    return "\n".join(L)


def c4_b0_metrikleri(E: dict) -> dict[int, dict]:
    return {s: E["b0_metrikler"][str(s)] for s in O.C4_TARAMA_SEEDLERI}


def c4_m04_metrikleri(E: dict) -> dict[int, dict]:
    return {s: E["m04_metrikler"][str(s)] for s in O.C4_TARAMA_SEEDLERI}


def c4_baslangic_politikasi() -> dict:
    if O.sha256_dosya(O.M04_POLITIKA) != O.M04_SHA256:
        raise A3Hatasi(f"{O.M04_POLITIKA.name} sha256 ön-kayıttan farklı (şef kararı K2)")
    return AU.b2_dosyasindan_politika(json.loads(O.M04_POLITIKA.read_text(encoding="utf-8")))


def c4_degerlendir(t: dict, E: dict) -> dict | None:
    import k4_karar as KR

    S = O.C4_TARAMA_SEEDLERI
    sn = {s: (t.get("sonuclar") or {}).get(str(s)) or {} for s in S}
    dur = {s: sn[s].get("durum") for s in S}
    if any(d == "MEKANIK" for d in dur.values()):
        return {"durum": "MEKANIK", "aday": False}
    if any(d == "OLDU_TEKNIK" for d in dur.values()):
        return {"durum": "OLDU_TEKNIK", "aday": False}
    if not all(d == "TAMAM" for d in dur.values()):
        return None
    dil = tuple(E["dilimler"])
    M = [sn[s]["metrics"] for s in S]
    b0 = c4_b0_metrikleri(E)
    dl = [O.s_genis(sn[s]["metrics"], dil) - O.s_genis(b0[s], dil) for s in S]
    dT = KR.sifir_kirp(sum(dl) / len(dl))
    kor = KR.c4_koruma(M, E)
    return {"durum": "TAMAM", "deltalar": dl, "delta_T": dT, "koruma": kor, "aday": bool(dT > 0 and kor["gecti"])}


def c4_baslangic_md(E: dict | None, soguk: bool) -> str:
    if soguk:
        return ("Arama, yukarıdaki varsayılan politika **B0**'dan başlar; ayrıca bir başlangıç politikası verilmemiştir. "
                "B0'ın s1–s2 sonuçları (d) bölümündedir.")
    p = c4_baslangic_politikasi()
    L = ["Arama aşağıdaki **başlangıç politikası**ndan başlar. Bu politika aynı koşullarda (aynı eğitim verisi, aynı "
         "ayarlar, aynı tohumlar) değerlendirildi; sonuçları aşağıdadır. Onu olduğu gibi, değiştirerek ya da tamamen "
         "farklı bir yönde kullanabilirsin.", "", "```json", json.dumps(p, ensure_ascii=False), "```", ""]
    if E is None:
        L.append(P0_YER_TUTUCU.format(ne="başlangıç politikasının s1–s2 dilim metrikleri, Δ̄_T ve koruma sonucu"))
        return "\n".join(L)
    import k4_karar as KR

    M = c4_m04_metrikleri(E)
    b0 = c4_b0_metrikleri(E)
    L.append(c4_dilim_tablosu_md(M, b0, E["dilimler"]))
    dil = tuple(E["dilimler"])
    dT = KR.sifir_kirp(sum(O.s_genis(M[s], dil) - O.s_genis(b0[s], dil) for s in M) / len(M))
    kor = KR.c4_koruma(list(M.values()), E)
    L += ["", f"- Δ̄_T = {dT:+.5f}",
          "- Koruma: " + ("GEÇTİ" if kor["gecti"] else "İHLAL — " + "; ".join(kor["ihlal"]))]
    return "\n".join(L)


def c4_gecmis_md(d: dict, j: int, E: dict | None) -> str:
    if j == 1:
        return "Henüz önceki tur yok (bu ilk tur)."
    if E is None:
        return P0_YER_TUTUCU.format(ne="önceki turların sonuçları")
    b0 = c4_b0_metrikleri(E)
    L = []
    for i in range(1, j):
        t = d["turlar"][str(i)]
        pol = t["politika"]
        L += [f"### Tur {i}", ""]
        if pol.get("b0_yedek"):
            L.append("- Bu turda geçerli yanıt alınamadı (iki deneme) → B0 politikası değerlendirildi.")
        L.append("- Değerlendirilen politika:")
        L.append("```json\n" + json.dumps(pol["politika"], ensure_ascii=False) + "\n```")
        if pol.get("kirpmalar"):
            L.append("- Önerindeki şu değerler izinli kümeye çekildi: " + "; ".join(
                f"`{k['boyut']}` {_sayi(k['onerilen'])} → {_sayi(k['uygulanan'])}" for k in pol["kirpmalar"]))
        g = t.get("degerlendirme") or {}
        if g.get("durum") == "OLDU_TEKNIK":
            L.append("- Sonuç: eğitim iki kez teknik arızayla tamamlanamadı; metrik yok (elendi).")
        elif g.get("durum") == "TAMAM":
            M = {s: t["sonuclar"][str(s)]["metrics"] for s in O.C4_TARAMA_SEEDLERI}
            L += ["", c4_dilim_tablosu_md(M, b0, E["dilimler"]), "", f"- Δ̄_T = {g['delta_T']:+.5f}"]
            kor = g["koruma"]
            L.append("- Koruma: " + ("GEÇTİ" if kor["gecti"] else "İHLAL — " + "; ".join(kor["ihlal"])))
            L.append("- Durum: " + ("aday (Δ̄_T > 0 ve korumalar geçti)" if g["aday"] else
                                    "elendi (" + ("Δ̄_T ≤ 0" if g["delta_T"] <= 0 else "koruma ihlali") + ")"))
        else:
            raise A3Hatasi(f"tur {i} sonucu kesin değil — istem üretilemez")
        L.append("")
    return "\n".join(L).rstrip()


def c4_istem_olustur(d: dict, j: int, E: dict | None, mod: str) -> tuple[str, dict]:
    """→ (istem, denetim). E None → kuru (D2) istem: P0 değerleri yer tutucu. Genel kısım ve hata analizi bloğu AYRI
    desen listeleriyle taranır (yer tutucu metinleri de taranır)."""
    M = _c4_mod(mod)
    govde, sablon_sha = c4_sablon_oku()
    ha = hata_analizi_oku()
    koruma_ref = ("Dilim alt sınırları önceden sabitlendi: alt_d = ref_d − max(2·σ_d, 0.001); ref_d başlangıç "
                  "politikasının 5 eğitim tohumu ortalaması, σ_d B0 ile başlangıç politikasının tohum SD'lerinin "
                  "havuzu." if not M["soguk"] else
                  "Dilim alt sınırları önceden sabitlendi (5 eğitim tohumundan hesaplanmış referans değerler; "
                  "alt_d = ref_d − max(2·σ_d, 0.001)).")
    parcalar = {"TUR": str(j), "TUR_TOPLAM": str(O.C4_TUR_SAYISI), "UZAY_TABLOSU": c4_uzay_tablosu_md(),
                "ESIKLER": c4_esikler_md(E), "KORUMA_REF": koruma_ref,
                "B0_METRIKLER": (P0_YER_TUTUCU.format(ne="B0 s1–s2 dilim metrikleri (5 dilim + val)") if E is None
                                 else c4_dilim_tablosu_md(c4_b0_metrikleri(E), None, E["dilimler"])),
                "GECMIS": c4_gecmis_md(d, j, E), "BASLANGIC": c4_baslangic_md(E, M["soguk"]),
                "ANAHTARLAR": c4_anahtar_listesi()}
    if govde.count("{{HATA_ANALIZI}}") != 1:
        raise A3Hatasi("şablonda tam bir {{HATA_ANALIZI}} yer tutucusu olmalı")
    on, son = govde.split("{{HATA_ANALIZI}}")

    def doldur(x: str) -> str:
        for k, v in parcalar.items():
            x = x.replace("{{" + k + "}}", v)
        kalan = re.findall(r"\{\{[A-Z_0-9]+\}\}", x)
        if kalan:
            raise A3Hatasi(f"doldurulmamış yer tutucu: {kalan}")
        return x
    on, son = doldur(on), doldur(son)
    ha_blok = ha.rstrip("\n")
    metin = on + ha_blok + son
    genel = yasakli_tara(on + "\n" + son, YASAKLI_C4_GENEL)
    hai = yasakli_tara(ha_blok, YASAKLI_C4_HATA_ANALIZI)
    izinli = {ad: len(re.findall(rx, ha_blok, flags=re.IGNORECASE)) for ad, rx in HATA_ANALIZI_IZINLI}
    denetim = {"gecti": not genel and not hai, "genel_ihlal": genel, "hata_analizi_ihlal": hai,
               "hata_analizi_istisnasi": {"kaynak": _rel(O.HATA_ANALIZI), "sha256": HATA_ANALIZI_SHA256,
                                          "izinli_eslesme_sayilari": izinli,
                                          "gerekce": "K3.5 hata analizi Ç1'den önce yazıldı; Ek F §9 'görür'"},
               "sablon_sha256": sablon_sha, "mod": mod, "kuru": E is None, "yer_tutucu_sayisi": metin.count("⟨P0"),
               "desen_sayisi": {"genel": len(YASAKLI_C4_GENEL), "hata_analizi": len(YASAKLI_C4_HATA_ANALIZI)}}
    return metin, denetim


def c4_onceki_kesin(d: dict, j: int):
    for i in range(1, j):
        t = d["turlar"].get(str(i))
        if not t or not t.get("politika"):
            raise A3Hatasi(f"tur {i} politikası yok — turlar sırayla")
        for s in O.C4_TARAMA_SEEDLERI:
            sd = (t.get("sonuclar") or {}).get(str(s)) or {}
            if sd.get("durum") == "MEKANIK":
                raise A3Hatasi(f"tur {i} s{s} mekanik kapı ihlali {sd.get('ihlal')} — şef incelemeden ilerlenmez (DUR)")
            if sd.get("durum") == "ARIZA":
                raise A3Hatasi(f"tur {i} s{s} tek teknik arıza — önce `k4_kuyruk_uret.py c4-yeniden --varyant "
                               f"{t['varyant']} --seed {s}`, bitince `surucu_a3.py --calisma ... oku`")
            if sd.get("durum") not in ("TAMAM", "OLDU_TEKNIK"):
                raise A3Hatasi(f"tur {i} s{s} sonucu yok (durum {sd.get('durum')}) — geri besleme zorunlu")


def c4_istem(j: int, mod: str, kuru: bool = False) -> dict:
    if not 1 <= j <= O.C4_TUR_SAYISI:
        raise A3Hatasi(f"tur 1..{O.C4_TUR_SAYISI}")
    M = _c4_mod(mod)
    if kuru:  # D2 (Ek F §7.1): GPU'suz, P0 öncesi; durum değişmez, turlar_c4'e yazılmaz
        E = None
        if O.C4_ESIK_YOLU.exists():
            try:
                E = c4_esik_oku()
            except A3Hatasi:
                E = None
        if j > 1:
            raise A3Hatasi("kuru istem yalnız tur 1 için (geri besleme yok)")
        metin, den = c4_istem_olustur(c4_durum_oku(mod) if E else {"turlar": {}}, j, E, mod)
        kd = O.A3_DIZINI / "c4_kuru"
        kd.mkdir(parents=True, exist_ok=True)
        yol = kd / f"{mod}_j{j:02d}_istem_KURU.md"
        yol.write_text(metin, encoding="utf-8")
        sha = _sha_yaz(yol)
        O.atomik_json(kd / f"{mod}_j{j:02d}_denetim_KURU.json", {"zaman": O.simdi(), "istem": _rel(yol),
                                                                 "istem_sha256": sha, "denetim": den})
        return {"istem": _rel(yol), "sha256": sha, "sablon_sha256": den["sablon_sha256"], "karakter": len(metin),
                "denetim_gecti": den["gecti"], "genel_ihlal": den["genel_ihlal"],
                "hata_analizi_ihlal": den["hata_analizi_ihlal"], "yer_tutucu_sayisi": den["yer_tutucu_sayisi"],
                "izinli_hata_analizi_eslesmeleri": den["hata_analizi_istisnasi"]["izinli_eslesme_sayilari"]}
    E = c4_esik_oku()
    d = c4_durum_oku(mod)
    sha_e = _esik_cekirdek_sha(E)
    if d.get("esik_cekirdek_sha256") is None:
        d["esik_cekirdek_sha256"], d["ek_f_sha256"] = sha_e, E["ek_f_sha256"]
    elif d["esik_cekirdek_sha256"] != sha_e:
        raise A3Hatasi("c4-esikler.json durum kurulduktan sonra DEĞİŞTİ — sürücü durdu (M1)")
    c4_onceki_kesin(d, j)
    t = d["turlar"].get(str(j))
    if t and t.get("politika"):
        raise A3Hatasi(f"tur {j} politikası zaten kayıtlı — istem yeniden üretilmez")
    metin, den = c4_istem_olustur(d, j, E, mod)
    if d.get("sablon_sha256") is None:
        d["sablon_sha256"] = den["sablon_sha256"]
    elif d["sablon_sha256"] != den["sablon_sha256"]:
        raise A3Hatasi("şablon sha256 önceki turlardan farklı (M1)")
    td = M["turlar_yolu"]
    td.mkdir(parents=True, exist_ok=True)
    yol = td / f"j{j:02d}_istem.md"
    if not den["gecti"]:
        O.atomik_json(td / f"j{j:02d}_istem_IHLAL.json", {"zaman": O.simdi(), "tur": j, "denetim": den})
        raise A3Hatasi(f"BİLGİ SIZINTISI DENETİMİ KALDI ({mod} tur {j}): {len(den['genel_ihlal'])} genel + "
                       f"{len(den['hata_analizi_ihlal'])} hata-analizi eşleşmesi → istem YAZILMADI, DUR")
    if yol.exists():
        if yol.read_text(encoding="utf-8") != metin:
            raise A3Hatasi(f"{yol.name} farklı içerikle zaten var — istem değiştirilmez (M1)")
        sha = O.sha256_dosya(yol)
    else:
        yol.write_text(metin, encoding="utf-8")
        sha = _sha_yaz(yol)
    if t is None:
        d["turlar"][str(j)] = {"j": j, "varyant": c4_varyant(j, mod), "istem": _rel(yol), "istem_sha256": sha,
                               "istem_zaman": O.simdi(), "sablon_sha256": den["sablon_sha256"],
                               "hata_analizi_sha256": HATA_ANALIZI_SHA256, "denetim": den, "denemeler": [],
                               "politika": None, "sonuclar": {}, "degerlendirme": None}
        d["gunluk"].append(f"{O.simdi()} istem tur {j}: {_rel(yol)} sha256 {sha[:12]}…")
    elif t["istem_sha256"] != sha:
        raise A3Hatasi("istem sha256 durumdakinden farklı (M1)")
    c4_durum_yaz(d, mod)
    return {"istem": _rel(yol), "sha256": sha, "karakter": len(metin), "denetim_gecti": True}


def yanit_ayristir_c4(metin: str) -> dict:
    """Ç3 yanit_ayristir kuralı, arama_uzayi/3 (32 anahtar): tek ```json bloğu; '_' önekliler yok sayılır; eksik/fazla →
    geçersiz; sürekli aralık dışı → en yakın sınır; ayrık (close_mosaic dahil) → en yakın izinli değer (eşitlikte küçük)."""
    out = {"gecerli": False, "hatalar": [], "politika": None, "kirpmalar": [], "yok_sayilan": []}
    bloklar = _JSON_BLOK.findall(metin)
    if len(bloklar) != 1:
        out["hatalar"].append(f"tam bir ```json bloğu bekleniyordu, {len(bloklar)} bulundu")
        return out
    try:
        obj = json.loads(bloklar[0])
    except json.JSONDecodeError as e:
        out["hatalar"].append(f"JSON ayrıştırılamadı: {e}")
        return out
    if not isinstance(obj, dict):
        out["hatalar"].append(f"JSON nesne değil: {type(obj).__name__}")
        return out
    out["yok_sayilan"] = sorted(k for k in obj if str(k).startswith("_"))
    obj = {k: v for k, v in obj.items() if not str(k).startswith("_")}
    T = AU.tanim(AU.SURUM_3)
    eksik, fazla = sorted(set(T.boyutlar) - set(obj)), sorted(set(obj) - set(T.boyutlar))
    if eksik:
        out["hatalar"].append(f"eksik anahtar(lar): {eksik}")
    if fazla:
        out["hatalar"].append(f"bilinmeyen anahtar(lar): {fazla}")
    p = {}
    for b in T.uzay:
        if b.ad not in obj:
            continue
        v = obj[b.ad]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            out["hatalar"].append(f"{b.ad}: sonlu sayı değil ({v!r})")
            continue
        if b.tur == "ayrik":
            if float(v) == int(v) and int(v) in b.degerler():
                p[b.ad] = int(v)
            else:
                u = AU._izdusum(b, v)
                out["kirpmalar"].append({"boyut": b.ad, "onerilen": v, "uygulanan": u,
                                         "tur": "aralik_disi" if (v < b.alt or v > b.ust) else "izgara_disi"})
                p[b.ad] = u
        else:
            u = min(max(float(v), float(b.alt)), float(b.ust))
            if u != float(v):
                out["kirpmalar"].append({"boyut": b.ad, "onerilen": v, "uygulanan": u, "tur": "aralik_disi"})
            p[b.ad] = u
    if out["hatalar"]:
        return out
    out["politika"] = AU.dogrula(p, AU.SURUM_3)
    out["gecerli"] = True
    return out


def _c4_politika_yaz(d, t, j, p, kirpmalar, b0_yedek, kaynak, mod) -> dict:
    M = _c4_mod(mod)
    yol = M["dizin_yolu"] / f"politika_j{j:02d}.json"
    if yol.exists():
        raise A3Hatasi(f"{yol} zaten var — üzerine yazılmaz (M1)")
    acik = (f"{M['ad']} geri beslemeli LLM ajanı tur {j} ({d['model']}; Ek F §5.1"
            + (", §8.4 sıcak başlangıçsız" if M["soguk"] else ", ortak m04 başlangıcı") + ")"
            + (" — B0 YEDEK (iki geçersiz yanıt)" if b0_yedek else ""))
    icerik = AU.politika_dosyasi(p, aciklama=acik, surum=AU.SURUM_3)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(icerik, ensure_ascii=False, indent=2), encoding="utf-8")
    sha = _sha_yaz(yol)
    v = t["varyant"]
    kayit = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8")) if O.POLITIKA_KAYDI.exists() else {"politikalar": {}}
    if v in kayit.setdefault("politikalar", {}):
        raise A3Hatasi(f"{v} politika kaydında zaten var (M1)")
    kayit["politikalar"][v] = {
        "kol": "A3s" if M["soguk"] else "A3", "j": j, "yol": _rel(yol), "sha256": sha,
        "ek_aug_gerek": AU.ek_aug_etkin(icerik["_ek_aug"]), "beklenen_etkin": O.politika_beklenen_etkin(icerik),
        "ozet": AU.politika_ozeti(p), "uretim": O.simdi(), "calisma": mod, "model": d["model"],
        "istem_sha256": t["istem_sha256"], "kirpmalar": kirpmalar, "b0_yedek": b0_yedek, **kaynak,
        "kaynak": f"varyantlar/A3_llm/surucu_a3.py --calisma {mod} kaydet (Ek F §5.1; öneri alt-ajandan, şef "
                  f"değiştirmedi)"}
    O.atomik_json(O.POLITIKA_KAYDI, kayit)
    t["politika"] = {"yol": _rel(yol), "sha256": sha, "politika": p, "kirpmalar": kirpmalar, "b0_yedek": b0_yedek,
                     "ozet": AU.politika_ozeti(p), "zaman": O.simdi(), **kaynak}
    return t["politika"]


def c4_kaydet(j: int, mod: str, yanit: Path | None = None, arac_kaydi: Path | None = None, model: str = O.A3_MODEL,
              b0_yedek: bool = False) -> dict:
    M = _c4_mod(mod)
    c4_esik_oku()
    d = c4_durum_oku(mod)
    t = d["turlar"].get(str(j))
    if not t:
        raise A3Hatasi(f"tur {j} istemi yok — önce `--calisma {mod} istem --tur {j}`")
    if t.get("politika"):
        raise A3Hatasi(f"tur {j} politikası zaten kayıtlı")
    if O.sha256_dosya(O.WS / t["istem"]) != t["istem_sha256"]:
        raise A3Hatasi(f"tur {j} istem dosyası değişmiş (M1)")
    if model != d["model"]:
        raise A3Hatasi(f"model {model} ≠ ön-kayıtlı {d['model']}")
    gecersiz = [x for x in t["denemeler"] if not x["gecerli"]]
    if b0_yedek:
        if len(gecersiz) < DENEME_SINIRI:
            raise A3Hatasi(f"--b0-yedek yalnız {DENEME_SINIRI} geçersiz denemeden sonra (şu an {len(gecersiz)})")
        pol = _c4_politika_yaz(d, t, j, AU.varsayilan_politika(AU.SURUM_3), [], True,
                               {"yanit_sha256": None, "deneme": None}, mod)
        d["gunluk"].append(f"{O.simdi()} kaydet tur {j}: B0 YEDEK → {pol['yol']}")
        c4_durum_yaz(d, mod)
        return {"tur": j, "gecerli": True, "b0_yedek": True, "politika": pol["yol"], "sha256": pol["sha256"]}
    if yanit is None:
        raise A3Hatasi("--yanit ya da --b0-yedek gerekli")
    n = len(t["denemeler"]) + 1
    if n > DENEME_SINIRI:
        raise A3Hatasi(f"tur {j}: {DENEME_SINIRI} deneme yapıldı → `kaydet --tur {j} --b0-yedek`")
    td = M["turlar_yolu"]
    td.mkdir(parents=True, exist_ok=True)
    ek = "" if n == 1 else f"_{n}"
    hy = td / f"j{j:02d}_yanit{ek}.md"
    if hy.exists():
        raise A3Hatasi(f"{hy} zaten var (M1)")
    shutil.copyfile(yanit, hy)
    yanit_sha = _sha_yaz(hy)
    arac = json.loads(Path(arac_kaydi).read_text(encoding="utf-8")) if arac_kaydi else []
    if not isinstance(arac, list):
        raise A3Hatasi("araç-çağrısı kaydı JSON liste olmalı")
    ay = td / f"j{j:02d}_arac{ek}.json"
    O.atomik_json(ay, {"model": model, "arac_cagrilari": arac,
                       "beyan": "şef: alt-ajan araçsız çağrıldı (Ek E §0)" if not arac_kaydi else "şef kaydı"})
    arac_sha = _sha_yaz(ay)
    r = yanit_ayristir_c4(hy.read_text(encoding="utf-8"))
    if arac:
        r = {**r, "gecerli": False, "hatalar": r["hatalar"] + [f"araç-çağrısı kaydı BOŞ değil ({len(arac)} çağrı)"]}
    t["denemeler"].append({"n": n, "zaman": O.simdi(), "yanit": _rel(hy), "yanit_sha256": yanit_sha, "arac": _rel(ay),
                           "arac_sha256": arac_sha, "gecerli": r["gecerli"], "hatalar": r["hatalar"],
                           "kirpmalar": r["kirpmalar"], "yok_sayilan": r["yok_sayilan"], "model": model})
    if not r["gecerli"]:
        d["gunluk"].append(f"{O.simdi()} kaydet tur {j} deneme {n}: GEÇERSİZ — {r['hatalar']}")
        c4_durum_yaz(d, mod)
        sonraki = (f"aynı istemle BİR kez yeniden sor → `kaydet --tur {j} --yanit <yeni dosya>`" if n < DENEME_SINIRI
                   else f"ikinci geçersiz yanıt → `kaydet --tur {j} --b0-yedek`")
        raise A3Hatasi(f"tur {j} deneme {n} GEÇERSİZ: {'; '.join(r['hatalar'])} — {sonraki}")
    pol = _c4_politika_yaz(d, t, j, r["politika"], r["kirpmalar"], False, {"yanit_sha256": yanit_sha, "deneme": n}, mod)
    d["gunluk"].append(f"{O.simdi()} kaydet tur {j} deneme {n}: geçerli → {pol['yol']} ({len(r['kirpmalar'])} kırpma)")
    c4_durum_yaz(d, mod)
    return {"tur": j, "gecerli": True, "deneme": n, "politika": pol["yol"], "sha256": pol["sha256"],
            "kirpmalar": r["kirpmalar"], "yok_sayilan": r["yok_sayilan"], "ozet": pol["ozet"]}


def c4_oku(mod: str) -> list[str]:
    """Kendi koşumları (rejim c4, bu modun varyant adları); diğer kolların sonuç dosyaları AÇILMAZ."""
    import k4_mekanik_kapi as MK

    E = c4_esik_oku()
    d = c4_durum_oku(mod)
    if d.get("esik_cekirdek_sha256") not in (None, _esik_cekirdek_sha(E)):
        raise A3Hatasi("c4-esikler.json durum kurulduktan sonra DEĞİŞTİ (M1)")
    adlar = {t["varyant"]: t for t in d["turlar"].values() if t.get("politika")}
    K = [k for k in O.kosumlari_tara(O.RUNS, ROL, cfg_suzgec=lambda c: c.get("varyant") in adlar) if k["rejim"] == "c4"]
    kayit = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8")) if O.POLITIKA_KAYDI.exists() else None
    olaylar = []
    for v, t in adlar.items():
        for s in O.C4_TARAMA_SEEDLERI:
            den = [k for k in K if k["varyant"] == v and k["seed"] == s and k["bitti"]]
            ariza, sonuc = 0, None
            for k in den:
                ok, neden = O.basarili_mi(k)
                if not ok:
                    ariza += 1
                    if ariza >= 2:
                        sonuc = {"durum": "OLDU_TEKNIK", "ariza": ariza, "run_id": k["run_id"], "neden": neden}
                        break
                    continue
                ihlal = MK.kosum_denetle(k, kayit, None, ROL)
                if ihlal:
                    sonuc = {"durum": "MEKANIK", "ariza": ariza, "run_id": k["run_id"], "ihlal": ihlal}
                else:
                    mm = {x: float(k["metrics"][x]) for x in O.C4_ZORUNLU_METRIKLER}
                    sonuc = {"durum": "TAMAM", "ariza": ariza, "run_id": k["run_id"], "metrics": mm,
                             "S_genis": O.s_genis(mm, tuple(E["dilimler"]))}
                break
            if sonuc is None and ariza:
                sonuc = {"durum": "ARIZA", "ariza": ariza, "run_id": den[-1]["run_id"]}
            if sonuc is None:
                continue
            if (t.get("sonuclar") or {}).get(str(s)) != sonuc:
                t.setdefault("sonuclar", {})[str(s)] = sonuc
                olaylar.append(f"{v}/s{s}: {sonuc['durum']}" + (f" S_genis={sonuc['S_genis']:.5f}"
                                                                 if "S_genis" in sonuc else ""))
        t["degerlendirme"] = c4_degerlendir(t, E)
    if olaylar:
        d["gunluk"].append(f"{O.simdi()} oku: " + "; ".join(olaylar))
    c4_durum_yaz(d, mod)
    return olaylar


def c4_tablo(d: dict, mod: str) -> str:
    L = [f"{_c4_mod(mod)['ad']} sürücü · {d['model']} · Ek F · tur "
         f"{len([t for t in d['turlar'].values() if t.get('politika')])}/{O.C4_TUR_SAYISI} politika",
         f"{'j':>2} {'varyant':<20} {'s1':>9} {'s2':>9} {'Δ̄_T':>9}  koruma / durum"]
    for k in sorted(d["turlar"], key=int):
        t = d["turlar"][k]
        h = []
        for s in (1, 2):
            sd = (t.get("sonuclar") or {}).get(str(s)) or {}
            h.append(f"{sd['S_genis']:.5f}" if "S_genis" in sd else (sd.get("durum") or "-"))
        g = t.get("degerlendirme") or {}
        dT = f"{g['delta_T']:+.5f}" if "delta_T" in g else "?"
        drm = ("istem var, politika yok" if not t.get("politika") else g.get("durum") if g.get("durum") != "TAMAM"
               else ("GEÇTİ" if g["koruma"]["gecti"] else "İHLAL") + (" · aday" if g["aday"] else " · elendi"))
        L.append(f"{int(k):>2} {t['varyant']:<20} {h[0]:>9} {h[1]:>9} {dT:>9}  {drm}")
    return "\n".join(L)


def main_c4(a) -> int:
    mod = a.calisma
    try:
        if a.cmd == "istem":
            r = c4_istem(a.tur, mod, kuru=a.kuru)
            print(json.dumps(r, ensure_ascii=False, indent=1))
            if a.kuru:
                print("→ KURU (D2): yer tutuculu istem; sayaca girmez, alt-ajana VERİLMEZ.")
                return 0 if r["denetim_gecti"] else 2
            print(f"→ Şef: alt-ajana ({O.A3_MODEL}, ARAÇSIZ, TAZE) YALNIZ {r['istem']} içeriğini ver; yanıtı olduğu "
                  f"gibi bir dosyaya kaydet → `surucu_a3.py --calisma {mod} kaydet --tur {a.tur} --yanit <dosya>`")
            return 0
        if a.cmd == "kaydet":
            r = c4_kaydet(a.tur, mod, a.yanit, a.arac_kaydi, a.model, a.b0_yedek)
            print(json.dumps(r, ensure_ascii=False, indent=1))
            print(f"→ Şef: `k4_kuyruk_uret.py {'c4-tur' if mod == 'c4' else 'c4-soguk-tur'} --tur {a.tur}`")
            return 0
        if a.cmd == "oku":
            for o in c4_oku(mod):
                print("OKUNDU", o)
        print(c4_tablo(c4_durum_oku(mod), mod))
        return 0
    except A3Hatasi as e:
        print(f"A3 ({mod}): {e}")
        return 2


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--calisma", default="d2kb", choices=["d2kb", "c4", "c4_soguk"],
                    help="d2kb = Ç3 (varsayılan, davranış aynı) · c4 = Ç4 A3' (istem_c4.md, uzay/3, m04 başlangıcı) · "
                         "c4_soguk = Ç4 A3'-soğuk ablasyonu (Ek F §8.4)")
    sp = ap.add_subparsers(dest="cmd", required=True)
    x = sp.add_parser("istem")
    x.add_argument("--tur", type=int, required=True)
    x.add_argument("--kuru", action="store_true", help="(yalnız c4) D2: P0 öncesi yer tutuculu istem + yasaklı-dizgi "
                                                       "denetimi; durum/turlar değişmez")
    x = sp.add_parser("kaydet")
    x.add_argument("--tur", type=int, required=True)
    g = x.add_mutually_exclusive_group(required=True)
    g.add_argument("--yanit", type=Path)
    g.add_argument("--b0-yedek", action="store_true")
    x.add_argument("--arac-kaydi", type=Path, default=None, help="alt-ajan araç çağrıları (JSON liste; boş olmalı)")
    x.add_argument("--model", default=O.A3_MODEL)
    sp.add_parser("oku")
    sp.add_parser("durum")
    a = ap.parse_args(argv)
    if a.calisma in ("c4", "c4_soguk"):  # (Ç4, Ek F — deney-gelistirici, 2026-10-12)
        return main_c4(a)
    if getattr(a, "kuru", False):
        ap.error("--kuru yalnız --calisma c4|c4_soguk ile")
    try:
        if a.cmd == "istem":
            r = istem(a.tur)
            print(json.dumps(r, ensure_ascii=False, indent=1))
            print(f"→ Şef: alt-ajana ({O.A3_MODEL}, ARAÇSIZ) YALNIZ {r['istem']} içeriğini ver; yanıtı olduğu gibi bir "
                  f"dosyaya kaydet → `surucu_a3.py kaydet --tur {a.tur} --yanit <dosya>`")
            return 0
        if a.cmd == "kaydet":
            r = kaydet(a.tur, a.yanit, a.arac_kaydi, a.model, a.b0_yedek)
            print(json.dumps(r, ensure_ascii=False, indent=1))
            print(f"→ Şef: `k4_kuyruk_uret.py d2kb-tur --tur {a.tur}` (önce `surucu.py --calisma d2kb oku`)")
            return 0
        if a.cmd == "oku":
            for o in oku():
                print("OKUNDU", o)
        print(tablo(durum_oku()))
        return 0
    except A3Hatasi as e:
        print(f"A3: {e}")
        return 2


# Şablon sha256'sı (Ek E §3.2 sabit şablon; ilk Ç3 koşumundan ÖNCE sabitlendi). None → denetim kapalı (YALNIZ test).
SABLON_SHA256_SABIT = "bc26aa7a16f276e17c1d9c7029ecf5532557770c69936dd8ee191b6541194265"
# (Ç4) istem_c4.md sha256'sı (Ek F §5.4 / Ö3; ilk Ç4 koşumundan ÖNCE sabitlendi). None → denetim kapalı (YALNIZ test).
SABLON_C4_SHA256_SABIT = "ac2acc64e0be18f69b907dbcc7b4bde29f53e56f7046fa015b424cb243afb573"

if __name__ == "__main__":
    sys.exit(main())
