# -*- coding: utf-8 -*-
"""
k4_kartlar.py — Ajan kolu kart politikaları (H01–H07) + koşullu kartların (H08/H09) KURAL-TANIMLI üreticileri.
(makale için sonradan eklendi — deney-gelistirici, K4b)

Kaynak: hipotezler/H01.md … H09.md "Uygulama notu" ve protokol §0 M2 (tek değişken, uzay/2 netleştirmesi):
  fark(varsayilan_politika('arama_uzayi/2'), kart, etkin=True) → bütün boyutlar AYNI gruba ait, uzunluk 1 ya da 2.
H09 bunun açık istisnasıdır (iki grup).

  python scripts/k4_kartlar.py uret     # varyantlar/H0x_*/politika.json + .sha256 + varyantlar/k4_politikalar.json
  python scripts/k4_kartlar.py denetle  # kayıtlı dosyaların sha256'sı ve M2 denetimi (değişiklik yok mu)

H08/H09 dosyaları ŞİMDİ ÜRETİLMEZ; tarama sonuçlarından sonra k4_karar.py `h08` / `h09` alt komutları
`h08_politika` / `h09_politika` fonksiyonlarını çağırır.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI))
import k4_ortak as O  # noqa: E402

sys.path.insert(0, str(O.WS / "varyantlar" / "_ortak"))
import arama_uzayi as AU  # noqa: E402

V2 = O.V2

# kart → (dizin, varyant adı, kısmi politika, beklenen fark listesi, grup, açıklama, İNCELE eşikleri)
# İNCELE eşikleri kartların "Literatürde görülmemiş kadar iyi eşiği" satırlarından: S_bh ve (varsa) dilim eşiği.
KARTLAR: dict[str, dict] = {
    "H01": dict(dizin="H01_alt_ornek", varyant="H01_altornek", kismi={"alt_ornek_buyut_p": 0.5, "alt_ornek_oran": 0.4},
                fark=["alt_ornek_buyut_p", "alt_ornek_oran"], grup="alt_ornek_buyut",
                aciklama="H01 alt_ornek p=0.5 oran=0.4", incele={"S_bh": 0.0136, "val_blur_mAP50_95": 0.0240}),
    "H02": dict(dizin="H02_motion", varyant="H02_motion", kismi={"motion_blur_p": 0.5, "motion_blur_k_max": 23},
                fark=["motion_blur_p", "motion_blur_k_max"], grup="motion_blur",
                aciklama="H02 motion p=0.5 k=23", incele={"S_bh": 0.0094, "val_blur_mAP50_95": 0.0171}),
    "H03": dict(dizin="H03_dikey", varyant="H03_dikey", kismi={"dikey_olcek_p": 0.5},
                fark=["dikey_olcek_p"], grup="dikey_olcek",
                aciklama="H03 dikey_olcek p=0.5 oran_max=1.25", incele={"S_bh": 0.0094}),
    "H04": dict(dizin="H04_sis", varyant="H04_sis", kismi={"sis_p": 0.5, "sis_yogunluk_max": 0.714},
                fark=["sis_p", "sis_yogunluk_max"], grup="sis",
                aciklama="H04 sis p=0.5 y=0.714", incele={"S_bh": 0.0094, "weather_dev_mAP50_95": 0.0075}),
    "H05": dict(dizin="H05_gauss", varyant="H05_gauss", kismi={"gauss_blur_p": 0.5, "gauss_blur_sigma_max": 3.0},
                fark=["gauss_blur_p", "gauss_blur_sigma_max"], grup="gauss_blur",
                aciklama="H05 gauss p=0.5 sigma=3", incele={"S_bh": 0.0094, "val_blur_mAP50_95": 0.0171}),
    "H06": dict(dizin="H06_jpeg", varyant="H06_jpeg", kismi={"jpeg_p": 0.5, "jpeg_kalite_alt": 15},
                fark=["jpeg_p", "jpeg_kalite_alt"], grup="jpeg",
                aciklama="H06 jpeg p=0.5 q=15", incele={"S_bh": 0.0094, "val_blur_mAP50_95": 0.0171}),
    "H07": dict(dizin="H07_scale", varyant="H07_scale09", kismi={"scale": 0.9},
                fark=["scale"], grup="scale",
                aciklama="H07 scale 0.9 (yedek)", incele={"S_bh": 0.0094, "val_blur_mAP50_95": 0.0069}),
}
TEK_GRUP_KARTLARI = tuple(KARTLAR)  # H01–H07

# H08 tablosu (H08.md "Seçim kuralı" 3): kart → (şiddet boyutu, H08 değeri); None = uygun değil
H08_TABLO: dict[str, tuple[str, float] | None] = {
    "H01": ("alt_ornek_oran", 0.25), "H02": ("motion_blur_k_max", 25), "H03": ("dikey_olcek_oran_max", 1.5),
    "H04": ("sis_yogunluk_max", 0.75), "H05": None, "H06": None, "H07": ("scale", 0.95),
}
H08_ADAY_KUMESI = {"A": ("H01", "H02", "H03", "H04", "H05", "H06"), "B": ("H01", "H02", "H03", "H04")}


def kart_no(kart: str) -> int:
    return int(kart[1:3])


def grup_boyutlari(grup: str, surum: str = V2) -> list[str]:
    """Bir grubun boyutları (uzay sırasıyla). Ultralytics-yerel anahtarlar kendi başına bir 'grup'tur."""
    T = AU.tanim(surum)
    if grup in T.ek_gruplar:
        return [b.ad for b in T.uzay if b.hedef == "ek_aug" and b.grup == grup]
    if grup in T.boyutlar and T.boyutlar[grup].hedef == "aug_json":
        return [grup]
    raise ValueError(f"bilinmeyen grup: {grup}")


def boyut_grubu(ad: str, surum: str = V2) -> str:
    b = AU.tanim(surum).boyutlar[ad]
    return b.grup if b.hedef == "ek_aug" else b.ad


def m2_denetle(politika: dict, beklenen: list[str] | None = None, surum: str = V2) -> dict:
    """§0 M2: fark(B0, kart, etkin=True) tek gruba ait ve uzunluğu 1 ya da 2. beklenen verilirse listeye eşit."""
    f = AU.fark(AU.varsayilan_politika(surum), politika, etkin=True)
    gruplar = sorted({boyut_grubu(x, surum) for x in f})
    ok = len(gruplar) == 1 and len(f) in (1, 2) and (beklenen is None or f == beklenen)
    return {"fark": f, "gruplar": gruplar, "gecti": bool(ok)}


def kart_politikasi(kart: str) -> dict:
    K = KARTLAR[kart]
    p = AU.tamamla(dict(K["kismi"]), surum=V2)
    d = m2_denetle(p, K["fark"])
    if not d["gecti"]:
        raise AssertionError(f"{kart} M2 denetimi KALDI: {d}")
    return p


def politika_dosyasi_yaz(yol: Path, politika: dict, aciklama: str) -> dict:
    icerik = AU.politika_dosyasi(politika, aciklama, surum=V2)
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(icerik, ensure_ascii=False, indent=2), encoding="utf-8")
    sha = O.sha256_dosya(yol)
    yol.with_name(yol.name + ".sha256").write_text(f"{sha}  {yol.name}\n", encoding="utf-8")
    return {"yol": O._p(yol.relative_to(O.WS)) if O.WS in yol.resolve().parents else O._p(yol), "sha256": sha,
            "ek_aug_gerek": AU.ek_aug_etkin(icerik["_ek_aug"]), "beklenen_etkin": O.politika_beklenen_etkin(icerik),
            "ozet": AU.politika_ozeti(politika)}


# ───────────── H08 / H09 (koşullu, kural-tanımlı) ─────────────
def h08_secim(adaylar: dict[str, float], mod: str, h07_kosuldu: bool = False) -> dict:
    """H08.md seçim kuralı. adaylar: {kart: Δ̄_T} — YALNIZ §4.1'e göre ADAY sınıfındaki kartlar (k4_karar verir).
    Aday kümesi: Mod A H01–H06, Mod B H01–H04 (+H07 yedek olarak koşulduysa); tabloda 'uygun' olanlar.
    E = Δ̄_T en büyük; eşitlikte küçük kart numarası. Boş küme → None (slot yedeğe geçer)."""
    kume = list(H08_ADAY_KUMESI[mod]) + (["H07"] if h07_kosuldu else [])
    tablo = []
    for k in kume:
        uygun = H08_TABLO.get(k) is not None
        tablo.append({"kart": k, "aday": k in adaylar, "delta_T": adaylar.get(k), "uygun": uygun})
    uygunlar = [(k, adaylar[k]) for k in kume if k in adaylar and H08_TABLO.get(k) is not None]
    if not uygunlar:
        return {"E": None, "tablo": tablo, "neden": "uygun ADAY yok → H08 koşulmaz, slot yedeğe (§6.2)"}
    E = sorted(uygunlar, key=lambda kv: (-kv[1], kart_no(kv[0])))[0][0]
    boyut, deger = H08_TABLO[E]
    return {"E": E, "boyut": boyut, "deger": deger, "tablo": tablo}


def h08_politika(E: str, E_politika: dict) -> tuple[dict, dict]:
    """E'nin şiddet boyutunu tablo değerine çıkarır. Denetim: fark(E, H08, etkin=True) == [şiddet boyutu]."""
    boyut, deger = H08_TABLO[E]
    p = dict(AU.dogrula(E_politika, V2))
    p[boyut] = deger
    p = AU.dogrula(p, V2)
    f = AU.fark(E_politika, p, etkin=True)
    if f != [boyut]:
        raise AssertionError(f"H08 denetimi: fark(E,H08)={f}, beklenen [{boyut}]")
    return p, {"fark_E_H08": f, "fark_B0_H08": AU.fark(AU.varsayilan_politika(V2), p, etkin=True)}


def kart_grubu(kart: str, h08_E: str | None = None) -> str:
    if kart == "H08":
        if h08_E is None:
            raise ValueError("H08'in grubu için E gerekir")
        return KARTLAR[h08_E]["grup"]
    return KARTLAR[kart]["grup"]


def h09_secim(adaylar: dict[str, float], h08_E: str | None = None) -> dict:
    """H09.md seçim kuralı. adaylar: {kart: Δ̄_T} (H01–H07 ve H08; yalnız ADAY sınıfı). Grup temsilcisi = grubun en
    büyük Δ̄_T'si (eşitlikte küçük numara); temsilciler sıralanır; R1, R2. <2 temsilci → None."""
    temsil: dict[str, tuple[str, float]] = {}
    for k, d in sorted(adaylar.items(), key=lambda kv: (-kv[1], kart_no(kv[0]))):
        g = kart_grubu(k, h08_E)
        if g not in temsil:
            temsil[g] = (k, d)
    sira = sorted(temsil.values(), key=lambda kd: (-kd[1], kart_no(kd[0])))
    tablo = [{"grup": kart_grubu(k, h08_E), "temsilci": k, "delta_T": d} for k, d in sira]
    if len(sira) < 2:
        return {"R1": None, "R2": None, "tablo": tablo, "neden": "ikiden az grup temsilcisi → H09 koşulmaz (§6.2)"}
    return {"R1": sira[0][0], "R2": sira[1][0], "tablo": tablo,
            "R1_grup": kart_grubu(sira[0][0], h08_E), "R2_grup": kart_grubu(sira[1][0], h08_E)}


def h09_politika(R1_politika: dict, R2_politika: dict, R2_grup: str) -> tuple[dict, dict]:
    """H09 = R1 politikası + R2'nin grubu (R2'deki değerlerle). Denetimler: fark(R1,H09) ⊆ R2 grup boyutları ve boş
    değil; fark(B0,H09) iki gruba ait."""
    p = dict(AU.dogrula(R1_politika, V2))
    r2 = AU.dogrula(R2_politika, V2)
    gb = grup_boyutlari(R2_grup)
    for b in gb:
        p[b] = r2[b]
    p = AU.dogrula(p, V2)
    f1 = AU.fark(R1_politika, p, etkin=True)
    f0 = AU.fark(AU.varsayilan_politika(V2), p, etkin=True)
    g0 = sorted({boyut_grubu(x) for x in f0})
    if not f1 or not set(f1) <= set(gb):
        raise AssertionError(f"H09 denetimi: fark(R1,H09)={f1} R2 grubu {gb} içinde değil")
    if len(g0) != 2:
        raise AssertionError(f"H09 denetimi: fark(B0,H09) grupları {g0} (iki grup bekleniyordu)")
    return p, {"fark_R1_H09": f1, "fark_B0_H09": f0, "gruplar_B0_H09": g0}


# ───────────── CLI ─────────────
def kayit_oku() -> dict:
    if O.POLITIKA_KAYDI.exists():
        return json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8"))
    return {"_aciklama": "K4 politika kaydı (k4_kartlar.py / rastgele_arama / B2 sürücüsü). sha256 = ilk K4 koşumundan "
                         "önce kaydedilen dosya özeti; k4_mekanik_kapi.py koşum anında yeniden sınar.",
            "politikalar": {}}


def kayit_yaz(kayit: dict):
    O.atomik_json(O.POLITIKA_KAYDI, kayit)


def cmd_uret(a):
    kayit = kayit_oku()
    for kart, K in KARTLAR.items():
        p = kart_politikasi(kart)
        yol = O.WS / "varyantlar" / K["dizin"] / "politika.json"
        if yol.exists() and not a.zorla:
            eski = json.loads(yol.read_text(encoding="utf-8"))
            if eski.get("_politika") != p:
                raise SystemExit(f"HATA: {yol} farklı içerikle zaten var (--zorla yok). Ön-kayıtlı dosya değiştirilmez.")
        bilgi = politika_dosyasi_yaz(yol, p, K["aciklama"])
        d = m2_denetle(p, K["fark"])
        kayit["politikalar"][K["varyant"]] = {"kol": "ajan", "kart": kart, **bilgi, "m2": d,
                                              "uretim": O.simdi()}
        print(f"{kart} {K['varyant']:<14} fark={d['fark']} grup={d['gruplar']} M2={'GEÇTİ' if d['gecti'] else 'KALDI'} "
              f"sha256={bilgi['sha256'][:12]}… etkin={bilgi['beklenen_etkin']}")
    kayit_yaz(kayit)
    print(f"kayıt → {O.POLITIKA_KAYDI}")
    return 0


def cmd_denetle(a):
    kayit = kayit_oku()
    hata = 0
    for v, r in sorted(kayit["politikalar"].items()):
        yol = O.WS / r["yol"]
        ok_sha = yol.exists() and O.sha256_dosya(yol) == r["sha256"]
        ek = ""
        if r.get("kol") == "ajan" and r["kart"] in KARTLAR:  # H08/H09 kural çıktısı: denetim secim.json'da
            d = m2_denetle(json.loads(yol.read_text(encoding="utf-8"))["_politika"], KARTLAR[r["kart"]]["fark"])
            ek = f" M2={'GEÇTİ' if d['gecti'] else 'KALDI'}"
            hata += 0 if d["gecti"] else 1
        hata += 0 if ok_sha else 1
        print(f"{v:<16} sha256 {'OK' if ok_sha else 'DEĞİŞTİ/YOK'}{ek}")
    return 0 if hata == 0 else 2


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    u = sp.add_parser("uret")
    u.add_argument("--zorla", action="store_true")
    sp.add_parser("denetle")
    a = ap.parse_args(argv)
    return {"uret": cmd_uret, "denetle": cmd_denetle}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
