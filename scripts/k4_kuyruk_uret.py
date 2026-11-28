# -*- coding: utf-8 -*-
"""
k4_kuyruk_uret.py — K4 kuyruk dosyalarını ve ön-kayıtlı beklentilerini üretir. KUYRUĞU BAŞLATMAZ (şef başlatır).
(makale için sonradan eklendi — deney-gelistirici, K4b)

  python scripts/k4_kuyruk_uret.py b1-kaydet   # B1 politikalarının sha256'sı → SHA256SUMS + varyantlar/k4_politikalar.json
  python scripts/k4_kuyruk_uret.py duman       # kuyruk/k4-duman.jsonl + .beklenti.json
  python scripts/k4_kuyruk_uret.py tur1        # kuyruk/k4-tur1.jsonl + .beklenti.json (B2 m01 sürücüden)

Komut biçimi §6.1 (k4_ortak.ortak_komut = kuyruk/k3-baseline-v3.jsonl satır 1–3 + --aug-json/--ek-aug, --workers 4).
Satır JSON'u kuyruk.py `ekle` ile birebir aynı (k4_ortak.kuyruk_satiri). Mevcut kuyruk dosyası ÜZERİNE YAZILMAZ.

k4-duman (aşama 1 eğitim, aşama 2 mekanik kapı; proxy_s0'dan 2k×3, seed 1, workers 4):
  k4_duman_B0        B0 (maliyet referansı; k3 duman workers 8 ile koşulduğu için karşılaştırılamaz)
  k4_duman_hepsi8    uzay/2'nin 8 ek grubunun HEPSİ açık (p=0.5; kart dozları, gama/gürültü uzay varsayılanı) — maliyet
  k4_duman_B1_k00    B1 politika dosyası yolu
  k4_duman_B2_m01    B2 sürücüsü kum havuzu (varyantlar/B2_tune/_duman) — öner → koş → oku yolu
k4-tur1 (§6.3 tur 1 + Ek A2 B0 E1; kollar dönüşümlü): 14 eğitim satırı + mekanik kapı satırı.
  python scripts/k4_kuyruk_uret.py kosullu --tur 3|4 --mod A|B   # tur 3 H08 / tur 4 H09 (k4_karar h08|h09 sonrası)
  python scripts/k4_kuyruk_uret.py dogrulama --mod A|B [--ad k4-tur5]   # §4.2 doğrulama + B2 sürücü adımı
  python scripts/k4_kuyruk_uret.py e1 --mod A|B [--ad k4-e1]            # Ek A2: finalistler × s4, s5

ÇALIŞMA 2 (Ç2, Ek C — deney-gelistirici, 2026-10-10; hipotezler/K4-protokol-ek-C-calisma2.md). Rejim d2k
(proxy komutu + --fraction 2000 --alt-kume-seed 0, 30 epoch), Mod B SABİT, varyant adları <Ç1 adı>_d2k /
B2_tune_d2k_mNN / baseline_d2k. Ç1 kuyrukları, Ç1 B2 durumu ve Ç1 H08/H09 dosyaları bu komutlarla AÇILMAZ/DEĞİŞMEZ.
  python scripts/k4_kuyruk_uret.py d2k-p0                 # P0: B0 d2k s1–s5 → kuyruk/k4-d2k-p0.jsonl (+ beklenti)
  python scripts/k4_kuyruk_uret.py d2k-kaydet             # Ç2 ajan H01–H07 / B1 k00–k05 kayıtları (Ç1 dosyası, aynı sha)
  python scripts/k4_kuyruk_uret.py d2k-tur --tur 1|2|3|4  # Ç1 Mod B takvimi; B2 adımı sürücüden (varyantlar/B2_tune_d2k)
  python scripts/k4_kuyruk_uret.py d2k-dogrulama [--ad k4-d2k-dogrulama]   # ilk-2 × s3 (+ B2 sürücü adımı)
  python scripts/k4_kuyruk_uret.py d2k-e1 [--ad k4-d2k-e1]                 # finalistler × s4, s5
  --kuru: hiçbir dosya yazılmaz (B2 durumu ve politika kaydı geçici kopyada; satırlar ekrana basılır).

ÇALIŞMA 3 (Ç3, Ek E — deney-gelistirici, 2026-10-11; hipotezler/K4-protokol-ek-E-calisma3.md). Rejim d2kb (d2k +
--alt-kume-seed 1), Mod B sabit, varyant adları baseline_d2kb / A3_llm_jNN_d2kb / B1_rs_kNN_d2kb / B2_tune_d2kb_mNN.
  python scripts/k4_kuyruk_uret.py d2kb-p0                  # P0: B0 d2kb s1–s5 → kuyruk/k4-d2kb-p0.jsonl (+ beklenti)
  python scripts/k4_kuyruk_uret.py d2kb-kaydet              # B1 k06–k11 kayıtları (k06/k07 Ç1 dosyası; k08–k11 yeni)
  python scripts/k4_kuyruk_uret.py d2kb-tur --tur 1..6      # A3 j × s1,s2 + B1 k(05+j) × s1,s2 + B2 adımı × s1,s2
  python scripts/k4_kuyruk_uret.py d2kb-dogrulama [--ad k4-d2kb-dogrulama]   # ilk-2 × s3
  python scripts/k4_kuyruk_uret.py d2kb-e1 [--ad k4-d2kb-e1]                 # finalistler × s4, s5
  python scripts/k4_kuyruk_uret.py d2kb-yeniden --varyant V --seed S         # A3/B1 tek teknik arıza → bir kez
  d2kb-tur: A3 politikası (varyantlar/A3_llm/surucu_a3.py kaydet) yoksa gerçek yazım REDDEDİLİR (B2 isteği açılmadan);
  --kuru'da uyarıyla A3'süz plan gösterilir.

ÇALIŞMA 4 (Ç4, Ek F §7 — deney-gelistirici, 2026-10-12; hipotezler/K4-protokol-ek-F-calisma4.md). Rejim c4 = Ç1 proxy
(10k×30) + --eval-listeler'de val_olcek. Ek F mühürü (.sha256) yoksa gerçek yazım REDDEDİLİR; --kuru mühürsüz plan gösterir.
  python scripts/k4_kuyruk_uret.py c4-duman                 # D1: uzay/3 uç politikası 2k×3 (+ mekanik kapı, aşama 2)
  python scripts/k4_kuyruk_uret.py c4-p0                    # P0 GPU (c4_p0_olcek.py) + ön-uçuş R (baseline_c4 s1)
  python scripts/k4_kuyruk_uret.py c4-r-yenile              # YALNIZ R yeniden kullanımı başarısızsa: B0 s2–s5 + m04 s1–s5
  python scripts/k4_kuyruk_uret.py c4-tur --tur 1..6        # A3' j × s1,s2 + B2' adımı × s1,s2 (dönüşümlü)
  python scripts/k4_kuyruk_uret.py c4-soguk-tur --tur 1..6  # A3'-soğuk ablasyonu (§8.4; düşme D1)
  python scripts/k4_kuyruk_uret.py c4-dogrulama | c4-final  # ilk-2 × s3 | finalistler + B0 × s4–s13
  python scripts/k4_kuyruk_uret.py c4-yeniden --varyant V --seed S   # A3'/A3'-soğuk/B0/m04 tek teknik arıza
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
import k4_kartlar as KK  # noqa: E402

sys.path.insert(0, str(O.WS / "varyantlar" / "_ortak"))
sys.path.insert(0, str(O.WS / "varyantlar" / "B2_tune"))
import arama_uzayi as AU  # noqa: E402
import rastgele_arama as RA  # noqa: E402  (Ç3 B1 k08–k11; içe aktarmada stdout yeniden yapılandırır → modül başında)

B1_DIZINI = O.WS / "varyantlar" / "B1_rastgele"
B2_DIZINI = O.WS / "varyantlar" / "B2_tune"
DUMAN_DIZINI = O.WS / "varyantlar" / "_duman"


def _kayit():
    return KK.kayit_oku()


def b1_kaydet(kayit_yolu: Path = O.POLITIKA_KAYDI, dizin: Path = B1_DIZINI) -> dict:
    kayit = json.loads(kayit_yolu.read_text(encoding="utf-8")) if kayit_yolu.exists() else KK.kayit_oku()
    man = json.loads((dizin / "rastgele_arama.json").read_text(encoding="utf-8"))
    if man.get("uzay_surum") != O.V2 or man.get("n") != 8 or man.get("orneklem_seed") != 0:
        raise SystemExit(f"HATA: B1 manifest beklenen değil (uzay/2, n=8, seed 0): {man.get('uzay_surum')}")
    satir = []
    for p in man["politikalar"]:
        yol = dizin / p["dosya"]
        icerik = json.loads(yol.read_text(encoding="utf-8"))
        sha = O.sha256_dosya(yol)
        satir.append(f"{sha}  {yol.name}")
        kayit["politikalar"][p["varyant"]] = {
            "kol": "B1", "k": p["k"], "yol": O._p(yol.relative_to(O.WS)), "sha256": sha,
            "ek_aug_gerek": AU.ek_aug_etkin(icerik["_ek_aug"]), "beklenen_etkin": O.politika_beklenen_etkin(icerik),
            "ozet": p["ozet"], "uretim": man["olusturma"], "kaynak": "rastgele_arama.py --uzay arama_uzayi/2 --n 8 --seed 0"}
    (dizin / "SHA256SUMS").write_text("\n".join(satir) + "\n", encoding="utf-8")
    O.atomik_json(kayit_yolu, kayit)
    return {"n": len(satir)}


def _ajan_satiri(kart: str, seed: int, rejim="proxy", varyant=None) -> dict:
    K = KK.KARTLAR[kart]
    r = _kayit()["politikalar"][K["varyant"]]
    kom = O.ortak_komut(seed, aug_json=O.WS / r["yol"], ek_aug=r["ek_aug_gerek"], rejim=rejim)
    return O.kuyruk_satiri(varyant or K["varyant"], seed, kom, etiket=f"{kart} {K['aciklama']} — ajan kolu",
                           hipotez=kart, ebeveyn=O.B0_PROXY_RUNLAR[1], asama=2, zaman_siniri_dk=O.PROXY_ZAMAN_DK,
                           kural=O.PROXY_KURAL)


def _b1_satiri(k: int, seed: int) -> dict:
    v = f"B1_rs_k{k:02d}"
    r = _kayit()["politikalar"][v]
    kom = O.ortak_komut(seed, aug_json=O.WS / r["yol"], ek_aug=r["ek_aug_gerek"])
    return O.kuyruk_satiri(v, seed, kom, etiket=f"B1 rastgele politika k={k} (örneklem seed 0, uzay/2)", hipotez="B1",
                           ebeveyn=O.B0_PROXY_RUNLAR[1], asama=2, zaman_siniri_dk=O.PROXY_ZAMAN_DK, kural=O.PROXY_KURAL)


def _b0_satiri(seed: int) -> dict:
    return O.kuyruk_satiri(O.B0_PROXY_VARYANT, seed, O.ortak_komut(seed),
                           etiket=f"B0 E1 eşleştirilmiş referans s{seed} (K4-protokol Ek A2) — proxy 10k×30",
                           asama=2, zaman_siniri_dk=O.PROXY_ZAMAN_DK, kural=O.PROXY_KURAL)


def _yaz_kuyruk(ad: str, satirlar: list[dict], beklenti: dict, zorla: bool):
    kd = O.KUYRUK_DIZINI / f"{ad}.jsonl"
    bk = O.KUYRUK_DIZINI / f"{ad}.beklenti.json"
    if (kd.exists() or bk.exists()) and not zorla:
        raise SystemExit(f"HATA: {kd.name} / {bk.name} zaten var — üzerine yazılmaz (--zorla yalnız kuyruk hiç "
                         f"başlatılmadıysa)")
    if (O.RUNS / "kuyruklar" / f"{ad}.baslat.json").exists():
        raise SystemExit(f"HATA: {ad} kuyruğu daha önce başlatılmış — değiştirilemez (M1)")
    kd.unlink(missing_ok=True)
    n = O.kuyruk_dosyasina_ekle(kd, satirlar)
    O.atomik_json(bk, beklenti)
    return kd, n


def hepsi8_politikasi() -> dict:
    """8 ek grubun hepsi p=0.5: kart dozları (H01–H06 şiddet 3) + dikey 1.25 + gama/gürültü uzay varsayılanı."""
    kismi = {}
    for kart in ("H01", "H02", "H03", "H04", "H05", "H06"):
        kismi.update(KK.KARTLAR[kart]["kismi"])
    kismi.update({"dusuk_isik_gama_p": 0.5, "gurultu_p": 0.5})
    p = AU.tamamla(kismi, surum=O.V2)
    etkin = O.politika_beklenen_etkin(AU.politika_dosyasi(p, "", surum=O.V2))
    assert set(etkin) == set(AU.ZINCIR_SIRASI_2) and len(etkin) == 8, etkin
    return p


def cmd_duman(a):
    import surucu as S

    kayit = _kayit()
    DUMAN_DIZINI.mkdir(parents=True, exist_ok=True)
    b = KK.politika_dosyasi_yaz(DUMAN_DIZINI / "hepsi8_politika.json", hepsi8_politikasi(),
                                "K4 duman: uzay/2'nin 8 ek grubu açık (p=0.5) — maliyet ölçümü")
    kayit["politikalar"]["k4_duman_hepsi8"] = {"kol": "duman", **b, "uretim": O.simdi()}
    r1 = kayit["politikalar"]["B1_rs_k00"]
    kayit["politikalar"]["k4_duman_B1_k00"] = {**r1, "kol": "duman"}
    KK.kayit_yaz(kayit)
    dz = S.Durum(B2_DIZINI / "_duman", "k4_duman_B2_m", "duman")
    if not dz.var_mi():
        S.baslat(dz)
    else:
        dz.yukle()
    b2 = S.oner(dz, "k4-duman", O.POLITIKA_KAYDI, yalniz_seedler=(1,))
    satir = [
        O.kuyruk_satiri("k4_duman_B0", 1, O.ortak_komut(1, rejim="duman"),
                        etiket="K4 duman B0 (workers 4; maliyet referansı)", asama=1,
                        zaman_siniri_dk=O.DUMAN_ZAMAN_DK, kural=O.DUMAN_KURAL),
        O.kuyruk_satiri("k4_duman_hepsi8", 1, O.ortak_komut(1, aug_json=DUMAN_DIZINI / "hepsi8_politika.json",
                                                            ek_aug=True, rejim="duman"),
                        etiket="K4 duman: uzay/2 8 ek grup açık (p=0.5) — kod yolu + CPU maliyeti", asama=1,
                        zaman_siniri_dk=O.DUMAN_ZAMAN_DK, kural=O.DUMAN_KURAL),
        O.kuyruk_satiri("k4_duman_B1_k00", 1, O.ortak_komut(1, aug_json=O.WS / r1["yol"], ek_aug=r1["ek_aug_gerek"],
                                                            rejim="duman"),
                        etiket="K4 duman: B1 politika k00 dosya yolu", asama=1, zaman_siniri_dk=O.DUMAN_ZAMAN_DK,
                        kural=O.DUMAN_KURAL),
    ] + b2 + [O.mekanik_kapi_satiri("k4-duman", 2)]
    kd, n = _yaz_kuyruk("k4-duman", satir, O.beklenti_duman("k4-duman", 4), a.zorla)
    print(f"yazıldı → {kd} ({n} satır: 4 GPU duman + 1 mekanik kapı). Kuyruğu ŞEF başlatır (--kademeli).")
    return 0


def cmd_tur1(a):
    import surucu as S

    dz = S.Durum(B2_DIZINI, "B2_tune_m", "proxy")
    if not dz.var_mi():
        S.baslat(dz)
    else:
        dz.yukle()
    if dz.d["mutasyonlar"]:
        raise SystemExit("HATA: B2 durumunda zaten mutasyon var — tur1 yeniden üretilmez")
    b2 = {int(x["seed"]): x for x in S.oner(dz, "k4-tur1", O.POLITIKA_KAYDI)}
    if sorted(b2) != [1, 2]:
        raise SystemExit(f"HATA: B2 m01 için s1+s2 bekleniyordu, gelen {sorted(b2)}")
    # §6.3 tur 1, kollar dönüşümlü (ajan, B1, B2, ...): önce s1 taraması, sonra s2 ölçümü, en sonda B0 E1
    satir = [_ajan_satiri("H01", 1), _b1_satiri(0, 1), b2[1],
             _ajan_satiri("H02", 1), _b1_satiri(1, 1),
             _ajan_satiri("H03", 1), _b1_satiri(2, 1),
             _ajan_satiri("H01", 2), _b1_satiri(0, 2), b2[2],
             _ajan_satiri("H02", 2), _b1_satiri(1, 2),
             _b0_satiri(4), _b0_satiri(5),
             O.mekanik_kapi_satiri("k4-tur1", 3)]
    kd, n = _yaz_kuyruk("k4-tur1", satir, O.beklenti_proxy("k4-tur1", 14, "Tur 1 (§6.3) + B0 E1 s4/s5 (Ek A2)."),
                        a.zorla)
    print(f"yazıldı → {kd} ({n} satır: 14 GPU proxy + 1 mekanik kapı). B2 m02/m03 sürücüden, tur1 bitince "
          f"(varyantlar/B2_tune/README.md). Kuyruğu ŞEF başlatır (--kademeli).")
    return 0


# §6.3 tur 2 (şef, k4-tur1 sonrası; mod kararı k4_karar.py mod ile verildikten SONRA). Ajan ve B1 satırları
# takvimden (önek kuralı); B2 adımı sürücüden (bir kuyrukta en çok bir B2 adımı, README madde 6).
TUR2 = {
    "A": {"ajan": [("H04", 1), ("H05", 1), ("H06", 1)], "b1": [(3, 1), (4, 1), (5, 1)]},
    "B": {"ajan": [("H03", 2), ("H04", 1), ("H04", 2)], "b1": [(2, 2), (3, 1), (3, 2)]},
}


# Mod kararı B2 m02'nin s1+s2'sini bekler (§6.2: 6. ölçüm politikası). GPU boş kalmasın diye tur 2, iki modda da
# koşulacak satırların kesişimiyle başlar (k4-tur2a); kalan satırlar mod kararından sonra k4-tur2 olarak yazılır.
TUR2A = {"ajan": [("H04", 1)], "b1": [(3, 1)]}


def _mod_bagimsiz_mi():
    for kol in ("ajan", "b1"):
        if not set(TUR2A[kol]) <= (set(TUR2["A"][kol]) & set(TUR2["B"][kol])):
            raise SystemExit(f"HATA: TUR2A {kol} satırları iki modun kesişiminde değil")


def cmd_tur2(a):
    import surucu as S

    dz = S.Durum(B2_DIZINI, "B2_tune_m", "proxy")
    dz.yukle()
    tur2a = a.mod is None
    if tur2a:
        _mod_bagimsiz_mi()
        if dz.d.get("mod") is not None:
            raise SystemExit("HATA: mod zaten verilmiş — k4-tur2a yerine `tur2 --mod` kullanın")
    elif dz.d.get("mod") != a.mod:
        raise SystemExit(f"HATA: B2 sürücü modu {dz.d.get('mod')!r} ≠ {a.mod!r} — önce `surucu.py oku` + `mod --mod`")
    ad = "k4-tur2a" if tur2a else "k4-tur2"
    b2 = S.oner(dz, ad, O.POLITIKA_KAYDI)
    plan = TUR2A if tur2a else {k: [x for x in v if x not in TUR2A[k]] for k, v in TUR2[a.mod].items()}
    ajan = [_ajan_satiri(k, s) for k, s in plan["ajan"]]
    b1 = [_b1_satiri(k, s) for k, s in plan["b1"]]
    satir = []
    for i in range(max(len(ajan), len(b1), len(b2))):  # kollar dönüşümlü (ajan, B1, B2, ...)
        satir += [x[i] for x in (ajan, b1, b2) if i < len(x)]
    n_gpu = len(satir)
    satir.append(O.mekanik_kapi_satiri(ad, 3))
    kd, n = _yaz_kuyruk(ad, satir,
                        O.beklenti_proxy(ad, n_gpu, f"Tur 2 (§6.3, Mod {a.mod or 'A∩B (mod kararı öncesi)'}); B2 adımı sürücüden."), a.zorla)
    print(f"yazıldı → {kd} ({n} satır: {n_gpu} GPU proxy + 1 mekanik kapı; Mod {a.mod}). B2: "
          f"{', '.join(x['varyant'] + '/s' + str(x['seed']) for x in b2)}. Kuyruğu ŞEF başlatır (--kademeli).")
    return 0


# §6.3 tur 3 (H08) / tur 4 (H09) — koşullu kartlar (şef, 2026-10-09; tur 2 ile aynı düzen). Politika ÖNCE
# `k4_karar.py h08|h09 --mod X` ile kural-tanımlı üretilir (varyantlar/<dizin>/secim.json + politika.json); burada
# politika kaydına alınır (mekanik kapı M4 sha256 sınar) ve modun TARAMA seed'leriyle yazılır. B1 takvimdeki sıradaki
# politika; B2 adımı sürücüden. Kart koşulmuyorsa (secim.politika = None) slot yedeğe geçer (§6.2) — ajan satırı yok.
KOSULLU = {3: {"kart": "H08", "dizin": "H08_doz", "b1_k": 4, "ebeveyn_anahtar": "E"},
           4: {"kart": "H09", "dizin": "H09_birlesim", "b1_k": 5, "ebeveyn_anahtar": "R1"}}


def _ilk_basarili_run(varyant: str, seed: int) -> str | None:
    for rd in sorted(O.RUNS.glob(f"*_{varyant}_s{seed}")):
        if (rd / "metrics.json").exists():
            return rd.name
    return None


def _kosullu_ajan(tur: int, mod: str, seedler) -> list[dict]:
    T = KOSULLU[tur]
    dizin = O.WS / "varyantlar" / T["dizin"]
    sec_yol = dizin / "secim.json"
    if not sec_yol.exists():
        raise SystemExit(f"HATA: {sec_yol} yok — önce `k4_karar.py {T['kart'].lower()} --mod {mod}`")
    sec = json.loads(sec_yol.read_text(encoding="utf-8"))
    if sec.get("mod") != mod:
        raise SystemExit(f"HATA: secim.json modu {sec.get('mod')!r} ≠ {mod!r}")
    if sec.get("politika") is None:
        print(f"{T['kart']} koşulmuyor ({sec['secim'].get('neden')}) → ajan slotu yedeğe (§6.2)")
        return []
    v = sec["varyant"]
    yol = dizin / "politika.json"
    icerik = json.loads(yol.read_text(encoding="utf-8"))
    if icerik["_politika"] != sec["politika"]:
        raise SystemExit("HATA: politika.json ≠ secim.json politikası")
    sha = O.sha256_dosya(yol)
    kayit = _kayit()
    r = kayit["politikalar"].get(v)
    if r is None:
        kayit["politikalar"][v] = {
            "kol": "ajan", "kart": T["kart"], "yol": O._p(yol.relative_to(O.WS)), "sha256": sha,
            "ek_aug_gerek": AU.ek_aug_etkin(icerik["_ek_aug"]), "beklenen_etkin": O.politika_beklenen_etkin(icerik),
            "ozet": AU.politika_ozeti(icerik["_politika"]), "denetim": sec.get("denetim"), "secim": sec["secim"],
            "uretim": sec.get("zaman"), "kaynak": f"k4_karar.py {T['kart'].lower()} --mod {mod}"}
        KK.kayit_yaz(kayit)
        r = kayit["politikalar"][v]
    elif r["sha256"] != sha:
        raise SystemExit(f"HATA: {v} politika sha256 kayıttakinden farklı — ön-kayıtlı dosya değiştirilmez")
    e = sec["secim"][T["ebeveyn_anahtar"]]
    e_var = KK.KARTLAR[e]["varyant"] if e in KK.KARTLAR else None
    ebeveyn = (_ilk_basarili_run(e_var, 1) if e_var else None) or O.B0_PROXY_RUNLAR[1]
    satir = []
    for s in seedler:
        kom = O.ortak_komut(s, aug_json=yol, ek_aug=r["ek_aug_gerek"])
        satir.append(O.kuyruk_satiri(v, s, kom, etiket=f"{T['kart']} {r['ozet']} — ajan kolu (tur {tur}, kural çıktısı)",
                                     hipotez=T["kart"], ebeveyn=ebeveyn, asama=2, zaman_siniri_dk=O.PROXY_ZAMAN_DK,
                                     kural=O.PROXY_KURAL))
    return satir


def cmd_kosullu(a):
    import surucu as S

    dz = S.Durum(B2_DIZINI, "B2_tune_m", "proxy")
    dz.yukle()
    if dz.d.get("mod") != a.mod:
        raise SystemExit(f"HATA: B2 sürücü modu {dz.d.get('mod')!r} ≠ {a.mod!r}")
    seedler = O.TARAMA_SEEDLERI[a.mod]
    ad = f"k4-tur{a.tur}"
    ajan = _kosullu_ajan(a.tur, a.mod, seedler)
    b1 = [_b1_satiri(KOSULLU[a.tur]["b1_k"], s) for s in seedler]
    b2 = S.oner(dz, ad, O.POLITIKA_KAYDI)
    satir = []
    for i in range(max(len(ajan), len(b1), len(b2))):  # kollar dönüşümlü (ajan, B1, B2, ...)
        satir += [x[i] for x in (ajan, b1, b2) if i < len(x)]
    n_gpu = len(satir)
    satir.append(O.mekanik_kapi_satiri(ad, 3))
    kd, n = _yaz_kuyruk(ad, satir, O.beklenti_proxy(ad, n_gpu, f"Tur {a.tur} (§6.3, Mod {a.mod}); "
                                                     f"{KOSULLU[a.tur]['kart']} kural çıktısı; B2 adımı sürücüden."), a.zorla)
    print(f"yazıldı → {kd} ({n} satır: {n_gpu} GPU proxy + 1 mekanik kapı; Mod {a.mod}). Ajan: "
          f"{', '.join(x['varyant'] + '/s' + x['seed'] for x in ajan) or 'yok (yedek)'}. B2: "
          f"{', '.join(x['varyant'] + '/s' + str(x['seed']) for x in b2)}. Kuyruğu ŞEF başlatır (--kademeli).")
    return 0


# §6.3 tur 5 (doğrulama, §4.2) + Ek A2 E1 (şef, 2026-10-09). Satırlar politika kaydındaki dosyadan yazılır (seçim
# yok: hangi varyantın doğrulanacağı `k4_karar.py tarama`, hangi finalistin E1'e gireceği `k4_karar.py dogrulama`
# belirler). B2 araması bitmediyse (Mod B'de 6 mutasyon) sıradaki adım sürücüden aynı kuyruğa eklenir; B2'nin
# doğrulaması ancak araması bittikten sonra yazılır (ilk-2 değişebilir).
def _kayit_satiri(varyant: str, seed: int, etiket: str, rejim: str = "proxy") -> dict:
    import k4_karar as KR

    r = _kayit()["politikalar"][varyant]
    kol, pid = KR.kol_bul(varyant)
    if kol not in ("ajan", "B1", "B2"):
        raise SystemExit(f"HATA: {varyant} kolu çözülemedi")
    kom = O.ortak_komut(seed, aug_json=O.WS / r["yol"], ek_aug=r["ek_aug_gerek"], rejim=rejim)
    if rejim == "tam":
        return O.kuyruk_satiri(varyant, seed, kom, etiket=f"{etiket} — {kol} kolu {varyant} TAM s{seed}",
                               hipotez=pid if kol == "ajan" else kol, ebeveyn=O.B0_TAM_RUNLAR[1], asama=2,
                               zaman_siniri_dk=O.TAM_ZAMAN_DK, kural=O.TAM_KURAL)
    eb = _ilk_basarili_run(varyant, 1) or O.B0_PROXY_RUNLAR[1]
    return O.kuyruk_satiri(varyant, seed, kom, etiket=f"{etiket} — {kol} kolu {varyant} s{seed}",
                           hipotez=pid if kol == "ajan" else kol, ebeveyn=eb, asama=2, zaman_siniri_dk=O.PROXY_ZAMAN_DK,
                           kural=O.PROXY_KURAL)


def _karar_tablosu():
    import k4_karar as KR

    return KR._tablo("sef")


def _b2_bitti_mi(dz) -> bool:
    import surucu as S

    return (len(dz.d["mutasyonlar"]) >= S.MAKS_MUTASYON[dz.d.get("mod")]
            and all(m.get("uygunluk") is not None for m in dz.d["mutasyonlar"]))


def cmd_dogrulama(a):
    import k4_karar as KR
    import surucu as S

    dz = S.Durum(B2_DIZINI, "B2_tune_m", "proxy")
    dz.yukle()
    if dz.d.get("mod") != a.mod:
        raise SystemExit(f"HATA: B2 sürücü modu {dz.d.get('mod')!r} ≠ {a.mod!r}")
    tb = _karar_tablosu()
    tar = KR.tarama_karari(tb, a.mod)
    F = O.DOGRULAMA_SEEDLERI[a.mod]
    b2_bitti = _b2_bitti_mi(dz)
    kollar = {}
    for kol, L in tar.items():
        if any(x["karar"] == "BEKLİYOR" for x in L):
            print(f"{kol}: taramada BEKLİYOR satır var → doğrulaması bu kuyruğa yazılmaz")
            continue
        if kol == "B2" and not b2_bitti:
            print("B2: arama bitmedi → doğrulama sonra (ilk-2 değişebilir)")
            continue
        kollar[kol] = [x["varyant"] for x in L if x.get("sonuc") == "DOĞRULAMAYA"]
    satir_kol = {}
    for kol, vs in kollar.items():
        for v in vs:
            for s in F:
                if tb[v]["seedler"].get(s, {}).get("durum") == "TAMAM":
                    continue
                satir_kol.setdefault(kol, []).append(_kayit_satiri(v, s, f"Doğrulama §4.2 (Mod {a.mod})"))
    b2 = [] if b2_bitti else S.oner(dz, a.ad, O.POLITIKA_KAYDI)
    ajan, b1, b2d = satir_kol.get("ajan", []), satir_kol.get("B1", []), satir_kol.get("B2", []) + b2
    satir = []
    for i in range(max(len(ajan), len(b1), len(b2d), 0)):
        satir += [x[i] for x in (ajan, b1, b2d) if i < len(x)]
    if not satir:
        raise SystemExit("HATA: yazılacak satır yok")
    n_gpu = len(satir)
    satir.append(O.mekanik_kapi_satiri(a.ad, 3))
    kd, n = _yaz_kuyruk(a.ad, satir, O.beklenti_proxy(a.ad, n_gpu, f"Tur 5 doğrulama (§4.2, Mod {a.mod}) + B2 sürücü adımı."),
                        a.zorla)
    print(f"yazıldı → {kd} ({n} satır: {n_gpu} GPU proxy + 1 mekanik kapı). "
          + ", ".join(x["varyant"] + "/s" + str(x["seed"]) for x in satir[:-1]))
    return 0


def cmd_e1(a):
    """Ek A2: kol finalistleri (ajan, B1, B2; B0 değilse) × s4, s5. B0 s4/s5 tur 1'de koşuldu."""
    import k4_karar as KR

    tb = _karar_tablosu()
    tar = KR.tarama_karari(tb, a.mod)
    dg = KR.dogrulama_karari(tb, tar, a.mod)
    satir_kol = {}
    for kol in ("ajan", "B1", "B2"):
        f = (dg.get(kol) or {}).get("finalist", "B0" if kol not in dg else None)
        if f is None:
            raise SystemExit(f"HATA: {kol} finalisti belli değil (doğrulama BEKLİYOR)")
        if f == "B0":
            print(f"{kol}: finalist B0 → E1 satırı yok (B0 s4/s5 mevcut)")
            continue
        for s in (4, 5):
            if tb[f]["seedler"].get(s, {}).get("durum") == "TAMAM":
                continue
            satir_kol.setdefault(kol, []).append(_kayit_satiri(f, s, "E1 (Ek A2) kol finalisti"))
    L = [satir_kol.get(k, []) for k in ("ajan", "B1", "B2")]
    satir = []
    for i in range(max(map(len, L))):
        satir += [x[i] for x in L if i < len(x)]
    if not satir:
        raise SystemExit("HATA: yazılacak satır yok")
    n_gpu = len(satir)
    satir.append(O.mekanik_kapi_satiri(a.ad, 3))
    kd, n = _yaz_kuyruk(a.ad, satir, O.beklenti_proxy(a.ad, n_gpu, "E1 (Ek A2): kol finalistleri × s4, s5."), a.zorla)
    print(f"yazıldı → {kd} ({n} satır). " + ", ".join(x["varyant"] + "/s" + str(x["seed"]) for x in satir[:-1]))
    return 0


def cmd_tam(a):
    """§4.3(3) + Ek A3: ajan finalisti × s1–s3 (B0 ise koşulmaz) ve rakip finalistleri (B1, B2; B0 değilse) × s1 TAM
    rejim (100k×30). Finalistler sonuclar/k4-dondurma-proxy.json'dan (onaydan önce dondurulmuş) okunur."""
    dz = json.loads((O.SONUCLAR / "k4-dondurma-proxy.json").read_text(encoding="utf-8"))
    f = dz["finalistler"]
    satir = []
    if f.get("ajan") not in (None, "B0"):
        satir += [_kayit_satiri(f["ajan"], s, "§6.4 ajan finalisti", rejim="tam") for s in (1, 2, 3)]
    else:
        print("ajan finalisti B0 → ajan tam rejimi koşulmaz (§4.3(3))")
    for kol in ("B1", "B2"):
        if f.get(kol) not in (None, "B0"):
            satir.append(_kayit_satiri(f[kol], 1, "Ek A3 rakip finalisti (betimsel)", rejim="tam"))
    if not satir:
        raise SystemExit("HATA: yazılacak satır yok")
    beklenti = {
        "_aciklama": (f"ÖN-KAYIT ({a.ad}; K4 TAM rejim, §4.3/§6.4 + Ek A3). Kuyruk başlatılmadan önce yazıldı "
                      f"({O.simdi()}); sonra DEĞİŞTİRİLMEZ (M1). Mekanik kurallar; bilimsel karar k4_karar/onay."),
        "metrik": "val_mAP50_95", "yon": "max",
        "asama": {"2": {"aciklama": "TAM 100k×30 (full_s0.yaml) — mekanik: rc, NaN, val_mAP50 ≥ 0.97",
                        "kurallar": [{"tur": "sonlu"}, {"tur": "min_kosum", "n": len(satir)},
                                     {"tur": "ikincil_aralik", "metrik": "val_mAP50", "alt": 0.97, "ust": 1.0,
                                      "kaynak": "k3-baseline-v4 aşama 3 ile aynı (literatür 0.980–0.993, tol 0.010)"}]}},
    }
    kd, n = _yaz_kuyruk(a.ad, satir, beklenti, a.zorla)
    print(f"yazıldı → {kd} ({n} satır). " + ", ".join(x["varyant"] + "/s" + str(x["seed"]) for x in satir))
    return 0


# ───────────── Çalışma 2 (D2k) — Ek C (Ç2, Ek C — deney-gelistirici, 2026-10-10) ─────────────
# Ç1 Mod B takvimi (§6.3) + Ek C §3: ajan H01–H04 → H08 → H09; B1 k00–k05; B2 sürücüden (her turda en çok bir adım).
D2K_TUR = {1: {"ajan": ("H01", "H02"), "b1": (0, 1)}, 2: {"ajan": ("H03", "H04"), "b1": (2, 3)},
           3: {"ajan": ("H08",), "b1": (4,)}, 4: {"ajan": ("H09",), "b1": (5,)}}
D2K_YEDEK = ("H05", "H06", "H07")  # §6.2 Mod B: koşullu kart koşulamazsa slot H05 → H06 → H07
D2K_KOSULLU = {3: ("H08", "D2K_H08_DIZINI", "E"), 4: ("H09", "D2K_H09_DIZINI", "R1")}


def _d2k_on_kosul(esik_gerekli: bool = True) -> dict | None:
    """Ek C sha256 değişmedi; (gerekliyse) d2k-esikler.json var ve futility DEVAM."""
    import k4_karar as KR

    KR.ek_c_dogrula()
    if not esik_gerekli:
        return None
    E = KR.d2k_esik_oku()
    if E is None:
        raise SystemExit(f"HATA: {O.D2K_ESIK_YOLU} yok — önce P0 (d2k-p0 kuyruğu) + `k4_karar.py --calisma d2k esikler`")
    if E["futility"]["karar"] != "DEVAM":
        raise SystemExit(f"FUTILITY {E['futility']['karar']} (Ek C §2: B0 D2k S_bh ort {E['futility']['S_bh_ort']:.5f} "
                         f"> {E['futility']['esik']}) — Ç2 P0'dan sonra durdu, kuyruk yazılmaz")
    return E


def _kuyruk_yazilabilir(ad: str, zorla: bool):
    """_yaz_kuyruk'un ön koşulları SÜRÜCÜ ÇAĞRILMADAN önce (yazılamayacak kuyruk için B2 isteği açılmasın)."""
    kd, bk = O.KUYRUK_DIZINI / f"{ad}.jsonl", O.KUYRUK_DIZINI / f"{ad}.beklenti.json"
    if (kd.exists() or bk.exists()) and not zorla:
        raise SystemExit(f"HATA: {kd.name} / {bk.name} zaten var — üzerine yazılmaz (M1)")
    if (O.RUNS / "kuyruklar" / f"{ad}.baslat.json").exists():
        raise SystemExit(f"HATA: {ad} kuyruğu daha önce başlatılmış — değiştirilemez (M1)")


def d2k_kaydet(kayit_yolu: Path | None = None) -> dict:
    """Ek C §3: Ç2 ajan (H01–H07; H05–H07 Mod B yedekleri) ve B1 (k00–k05) varyantları Ç1 politika dosyalarını AYNI
    sha256 ile gösteren YENİ kayıtlardır (mekanik kapı M4). Ç1 dosyası değişmişse DUR. Var olan kayıt değişmez."""
    kayit_yolu = Path(kayit_yolu or O.POLITIKA_KAYDI)
    kayit = json.loads(kayit_yolu.read_text(encoding="utf-8"))
    P = kayit["politikalar"]
    kaynak = [KK.KARTLAR[k]["varyant"] for k in O.D2K_AJAN_KARTLARI] + [f"B1_rs_k{k:02d}" for k in O.D2K_B1_K]
    eklenen = []
    for v1 in kaynak:
        r1 = P[v1]
        sha = O.sha256_dosya(O.WS / r1["yol"])
        if sha != r1["sha256"]:
            raise SystemExit(f"HATA: Ç1 politika dosyası değişmiş: {v1} {r1['yol']} — Ç2 aynı dosyayı kullanamaz (M1)")
        v2 = O.d2k_varyant(v1)
        if v2 in P:
            if P[v2]["sha256"] != sha or P[v2]["yol"] != r1["yol"]:
                raise SystemExit(f"HATA: {v2} kaydı Ç1 dosyasından farklı")
            continue
        P[v2] = {**r1, "calisma": "d2k", "c1_varyant": v1, "uretim_d2k": O.simdi(),
                 "kaynak_d2k": "Ek C §3: Ç1 politika dosyası, sha256 değişmez (k4_kuyruk_uret.py d2k-kaydet)"}
        eklenen.append(v2)
    if eklenen:
        O.atomik_json(kayit_yolu, kayit)
    return {"eklenen": eklenen, "kayitli": len(kaynak)}


def _b2_d2k_durum():
    import surucu as S

    return S.Durum(O.B2_D2K_DIZINI, O.B2_D2K_ONEK, "d2k")


def _d2k_kayit_satiri(varyant: str, seed: int, etiket: str, E: dict) -> dict:
    import k4_karar as KR

    if not O.d2k_adi_mi(varyant):
        raise SystemExit(f"HATA: {varyant} Ç2 adı değil")
    r = _kayit()["politikalar"][varyant]
    kol, pid = KR.kol_bul(varyant)
    if kol not in ("ajan", "B1", "B2"):
        raise SystemExit(f"HATA: {varyant} kolu çözülemedi")
    kom = O.ortak_komut(seed, aug_json=O.WS / r["yol"], ek_aug=r["ek_aug_gerek"], rejim="d2k")
    eb = _ilk_basarili_run(varyant, 1) or E["b0_runlar"]["1"]
    return O.kuyruk_satiri(varyant, seed, kom, etiket=f"{etiket} — {kol} kolu {varyant} s{seed} (Ç2 D2k)",
                           hipotez=pid if kol == "ajan" else kol, ebeveyn=eb, asama=2, zaman_siniri_dk=O.D2K_ZAMAN_DK,
                           kural=O.D2K_KURAL)


def _d2k_kullanilan_ajan() -> set:
    """Ç2 kuyruklarına (kuyruk/k4-d2k-*.jsonl) yazılmış ajan kartları (yedek sırası için)."""
    import k4_karar as KR

    out = set()
    for f in sorted(O.KUYRUK_DIZINI.glob("k4-d2k-*.jsonl")):
        for x in f.read_text(encoding="utf-8").splitlines():
            if x.strip() and not x.startswith("#"):
                kol, pid = KR.kol_bul(json.loads(x)["varyant"])
                if kol == "ajan":
                    out.add(pid)
    return out


def _d2k_kosullu_ajan(tur: int, seedler, E: dict) -> list[dict]:
    """Tur 3 (H08) / tur 4 (H09): politika ÖNCE `k4_karar.py --calisma d2k h08|h09` ile Ç2 tarama sonuçlarından
    üretilir (varyantlar/H08_doz_d2k|H09_birlesim_d2k). Kart koşulmuyorsa slot sıradaki yedeğe (H05 → H06 → H07)."""
    kart, dizin_ad, eb_anahtar = D2K_KOSULLU[tur]
    dizin = getattr(O, dizin_ad)
    sec_yol = dizin / "secim.json"
    if not sec_yol.exists():
        raise SystemExit(f"HATA: {sec_yol} yok — önce `k4_karar.py --calisma d2k {kart.lower()}`")
    sec = json.loads(sec_yol.read_text(encoding="utf-8"))
    if sec.get("calisma") != "d2k" or sec.get("mod") != O.D2K_MOD:
        raise SystemExit(f"HATA: {sec_yol} Ç2/Mod B kural çıktısı değil")
    if sec.get("politika") is None:
        kullanilan = _d2k_kullanilan_ajan()
        yedek = next((k for k in D2K_YEDEK if k not in kullanilan), None)
        if yedek is None:
            print(f"{kart} koşulmuyor ve yedek kalmadı → ajan slotu boş (§6.2)")
            return []
        print(f"{kart} koşulmuyor ({sec['secim'].get('neden')}) → slot yedek {yedek} (§6.2 Mod B)")
        v = O.d2k_varyant(KK.KARTLAR[yedek]["varyant"])
        return [_d2k_kayit_satiri(v, s, f"Tur {tur} yedek kart {yedek} ({kart} koşulmadı, §6.2)", E) for s in seedler]
    v = sec["varyant"]
    if not O.d2k_adi_mi(v):
        raise SystemExit(f"HATA: kural çıktısı varyant adı Ç2 değil: {v}")
    yol = dizin / "politika.json"
    icerik = json.loads(yol.read_text(encoding="utf-8"))
    if icerik["_politika"] != sec["politika"]:
        raise SystemExit("HATA: politika.json ≠ secim.json politikası")
    sha = O.sha256_dosya(yol)
    kayit = _kayit()
    r = kayit["politikalar"].get(v)
    if r is None:
        kayit["politikalar"][v] = {
            "kol": "ajan", "kart": kart, "yol": O._p(yol.relative_to(O.WS)) if O.WS in yol.resolve().parents
            else O._p(yol), "sha256": sha, "ek_aug_gerek": AU.ek_aug_etkin(icerik["_ek_aug"]),
            "beklenen_etkin": O.politika_beklenen_etkin(icerik), "ozet": AU.politika_ozeti(icerik["_politika"]),
            "denetim": sec.get("denetim"), "secim": sec["secim"], "uretim": sec.get("zaman"), "calisma": "d2k",
            "kaynak": f"k4_karar.py --calisma d2k {kart.lower()}"}
        KK.kayit_yaz(kayit)
        r = kayit["politikalar"][v]
    elif r["sha256"] != sha:
        raise SystemExit(f"HATA: {v} politika sha256 kayıttakinden farklı — ön-kayıtlı dosya değiştirilmez")
    e = sec["secim"][eb_anahtar]
    if e in KK.KARTLAR:
        e_var = O.d2k_varyant(KK.KARTLAR[e]["varyant"])
    elif e == "H08":
        e_var = json.loads((O.D2K_H08_DIZINI / "secim.json").read_text(encoding="utf-8")).get("varyant")
    else:
        e_var = None
    ebeveyn = (_ilk_basarili_run(e_var, 1) if e_var else None) or E["b0_runlar"]["1"]
    return [O.kuyruk_satiri(v, s, O.ortak_komut(s, aug_json=yol, ek_aug=r["ek_aug_gerek"], rejim="d2k"),
                            etiket=f"{kart} {r['ozet']} — ajan kolu (Ç2 D2k tur {tur}, kural çıktısı)", hipotez=kart,
                            ebeveyn=ebeveyn, asama=2, zaman_siniri_dk=O.D2K_ZAMAN_DK, kural=O.D2K_KURAL)
            for s in seedler]


def _donusumlu(*kollar) -> list[dict]:
    satir = []
    for i in range(max([len(x) for x in kollar] + [0])):  # kollar dönüşümlü (ajan, B1, B2, ...)
        satir += [x[i] for x in kollar if i < len(x)]
    return satir


def cmd_d2k_p0(a):
    _d2k_on_kosul(esik_gerekli=False)
    satir = [O.kuyruk_satiri(O.B0_D2K_VARYANT, s, O.ortak_komut(s, rejim="d2k"),
                             etiket=f"Ç2 P0 B0 D2k s{s} (Ek C §2; seçimsiz kalibrasyon) — proxy_s0'dan 2k (alt küme "
                                    f"seed 0) × 30", asama=2, zaman_siniri_dk=O.D2K_ZAMAN_DK, kural=O.D2K_KURAL)
             for s in O.D2K_P0_SEEDLERI]
    satir.append(O.mekanik_kapi_satiri(a.ad, 3))
    bek = O.beklenti_d2k(a.ad, len(O.D2K_P0_SEEDLERI), "P0: B0 D2k s1–s5 (Ek C §2). Ardından `k4_karar.py --calisma "
                                                        "d2k esikler` (korumalar + futility).")
    if a.kuru:
        return _kuru_bas(a.ad, satir, bek)
    kd, n = _yaz_kuyruk(a.ad, satir, bek, a.zorla)
    print(f"yazıldı → {kd} ({n} satır: 5 GPU d2k + 1 mekanik kapı). Kuyruğu ŞEF başlatır (--kademeli).")
    return 0


def cmd_d2k_kaydet(a):
    _d2k_on_kosul(esik_gerekli=False)
    print(d2k_kaydet())
    return 0


def cmd_d2k_tur(a):
    import surucu as S

    E = _d2k_on_kosul()
    ad = a.ad or f"k4-d2k-tur{a.tur}"
    _kuyruk_yazilabilir(ad, a.zorla or a.kuru)
    d2k_kaydet()
    T = D2K_TUR[a.tur]
    seedler = O.TARAMA_SEEDLERI[O.D2K_MOD]
    dz = _b2_d2k_durum()
    if a.tur == 1:
        if not dz.var_mi():
            S.baslat(dz)
        else:
            dz.yukle()
        if dz.d["mutasyonlar"]:
            raise SystemExit("HATA: B2 d2k durumunda zaten mutasyon var — tur 1 yeniden üretilmez")
    else:
        dz.yukle()
    if dz.d.get("mod") != O.D2K_MOD:
        raise SystemExit(f"HATA: B2 d2k sürücü modu {dz.d.get('mod')!r} ≠ {O.D2K_MOD}")
    if a.tur in (1, 2):
        ajan = [_d2k_kayit_satiri(O.d2k_varyant(KK.KARTLAR[k]["varyant"]), s, f"Tur {a.tur} (Ek C §3, Mod B)", E)
                for s in seedler for k in T["ajan"]]
    else:
        ajan = _d2k_kosullu_ajan(a.tur, seedler, E)
    b1 = [_d2k_kayit_satiri(O.d2k_varyant(f"B1_rs_k{k:02d}"), s, f"Tur {a.tur} B1 rastgele politika k={k} (Ek C §3)", E)
          for s in seedler for k in T["b1"]]
    b2 = S.oner(dz, ad, O.POLITIKA_KAYDI)
    satir = _donusumlu(ajan, b1, b2)
    n_gpu = len(satir)
    satir.append(O.mekanik_kapi_satiri(ad, 3))
    bek = O.beklenti_d2k(ad, n_gpu, f"Ç2 tur {a.tur} (Ç1 Mod B takvimi, Ek C §3); B2 adımı sürücüden.")
    if a.kuru:
        return _kuru_bas(ad, satir, bek)
    kd, n = _yaz_kuyruk(ad, satir, bek, a.zorla)
    print(f"yazıldı → {kd} ({n} satır: {n_gpu} GPU d2k + 1 mekanik kapı). "
          + ", ".join(x["varyant"] + "/s" + str(x["seed"]) for x in satir[:-1]) + ". Kuyruğu ŞEF başlatır.")
    return 0


def cmd_d2k_dogrulama(a):
    """Ç1 §4.2 mantığı, Ç2 bağlamı: tarama DOĞRULAMAYA varyantları × s3; kolda BEKLİYOR varsa o kol atlanır; B2 araması
    bitmediyse B2 doğrulaması ertelenir ve sürücüden sıradaki adım aynı kuyruğa eklenir."""
    import k4_karar as KR
    import surucu as S

    E = _d2k_on_kosul()
    _kuyruk_yazilabilir(a.ad, a.zorla or a.kuru)
    C = KR.Calisma.d2k(E)
    dz = _b2_d2k_durum()
    dz.yukle()
    tb = KR._tablo("sef", "d2k")
    KR.d2k_b0_uyum(tb, E)
    tar = KR.tarama_karari(tb, O.D2K_MOD, C=C)
    F = O.DOGRULAMA_SEEDLERI[O.D2K_MOD]
    b2_bitti = _b2_bitti_mi(dz)
    kollar = {}
    for kol, L in tar.items():
        if any(x["karar"] in ("BEKLİYOR", "İNCELE-MEKANİK") for x in L):
            print(f"{kol}: taramada BEKLİYOR/İNCELE-MEKANİK satır var → doğrulaması bu kuyruğa yazılmaz")
            continue
        if kol == "B2" and not b2_bitti:
            print("B2: arama bitmedi → doğrulama sonra (ilk-2 değişebilir)")
            continue
        kollar[kol] = [x["varyant"] for x in L if x.get("sonuc") == "DOĞRULAMAYA"]
    satir_kol = {}
    for kol, vs in kollar.items():
        for v in vs:
            for s in F:
                if tb[v]["seedler"].get(s, {}).get("durum") == "TAMAM":
                    continue
                satir_kol.setdefault(kol, []).append(_d2k_kayit_satiri(v, s, "Doğrulama §4.2 (Ç2, Mod B)", E))
    b2 = [] if b2_bitti else S.oner(dz, a.ad, O.POLITIKA_KAYDI)
    satir = _donusumlu(satir_kol.get("ajan", []), satir_kol.get("B1", []), satir_kol.get("B2", []) + b2)
    if not satir:
        raise SystemExit("HATA: yazılacak satır yok")
    n_gpu = len(satir)
    satir.append(O.mekanik_kapi_satiri(a.ad, 3))
    bek = O.beklenti_d2k(a.ad, n_gpu, "Ç2 doğrulama (§4.2, Mod B; Ek C §3) + B2 sürücü adımı.")
    if a.kuru:
        return _kuru_bas(a.ad, satir, bek)
    kd, n = _yaz_kuyruk(a.ad, satir, bek, a.zorla)
    print(f"yazıldı → {kd} ({n} satır: {n_gpu} GPU d2k + 1 mekanik kapı). "
          + ", ".join(x["varyant"] + "/s" + str(x["seed"]) for x in satir[:-1]))
    return 0


def cmd_d2k_e1(a):
    """Ek C §3 + Ek A2: kol finalistleri (ajan, B1, B2; B0 değilse) × s4, s5. B0 d2k s4/s5 P0'da koşuldu."""
    import k4_karar as KR

    E = _d2k_on_kosul()
    _kuyruk_yazilabilir(a.ad, a.zorla or a.kuru)
    C = KR.Calisma.d2k(E)
    tb = KR._tablo("sef", "d2k")
    KR.d2k_b0_uyum(tb, E)
    tar = KR.tarama_karari(tb, O.D2K_MOD, C=C)
    dg = KR.dogrulama_karari(tb, tar, O.D2K_MOD, C)
    satir_kol = {}
    for kol in ("ajan", "B1", "B2"):
        f = (dg.get(kol) or {}).get("finalist", "B0" if kol not in dg else None)
        if f is None:
            raise SystemExit(f"HATA: {kol} finalisti belli değil (doğrulama BEKLİYOR)")
        if f == "B0":
            print(f"{kol}: finalist B0 → E1 satırı yok (B0 d2k s4/s5 P0'da)")
            continue
        for s in (4, 5):
            if tb[f]["seedler"].get(s, {}).get("durum") == "TAMAM":
                continue
            satir_kol.setdefault(kol, []).append(_d2k_kayit_satiri(f, s, "E1 (Ek C §3 / Ek A2) kol finalisti", E))
    satir = _donusumlu(*[satir_kol.get(k, []) for k in ("ajan", "B1", "B2")])
    if not satir:
        raise SystemExit("HATA: yazılacak satır yok")
    n_gpu = len(satir)
    satir.append(O.mekanik_kapi_satiri(a.ad, 3))
    bek = O.beklenti_d2k(a.ad, n_gpu, "Ç2 E1 (Ek C §3 / Ek A2): kol finalistleri × s4, s5.")
    if a.kuru:
        return _kuru_bas(a.ad, satir, bek)
    kd, n = _yaz_kuyruk(a.ad, satir, bek, a.zorla)
    print(f"yazıldı → {kd} ({n} satır). " + ", ".join(x["varyant"] + "/s" + str(x["seed"]) for x in satir[:-1]))
    return 0


# ───────────── Çalışma 3 (D2k-b) — Ek E (Ç3, Ek E — deney-gelistirici, 2026-10-11) ─────────────
# Tur j = 1..6 (Ek E §3): A3 politikası j × {s1, s2} + B1 k(05+j) × {s1, s2} + B2 mutasyonu (sürücüden) × {s1, s2};
# kollar dönüşümlü (A3, B1, B2). A3 politikası ÖNCE varyantlar/A3_llm/surucu_a3.py istem → alt-ajan → kaydet ile
# üretilir (şef seçmez, değiştirmez). Ç1/Ç2 komutları ve dosyaları bu bölümde AÇILMAZ (yalnız Ç1 B1 dosyaları okunur).
B1_C1_MANIFEST_N = 8          # Ç1 B1: rastgele_arama.py --n 8 --seed 0 --uzay arama_uzayi/2
B1_D2KB_N = 12                # Ç3: aynı RNG akışının 12 örneği → k00–k07 (Ç1, birebir) + k08–k11 (yeni)


def _d2kb_on_kosul(esik_gerekli: bool = True) -> dict | None:
    """Ek E sha256 değişmedi; (gerekliyse) d2kb-esikler.json var ve futility DEVAM."""
    import k4_karar as KR

    KR.ek_e_dogrula()
    if not esik_gerekli:
        return None
    E = KR.d2kb_esik_oku()
    if E is None:
        raise SystemExit(f"HATA: {O.D2KB_ESIK_YOLU} yok — önce P0 (d2kb-p0 kuyruğu) + `k4_karar.py --calisma d2kb "
                         f"esikler`")
    if E["futility"]["karar"] != "DEVAM":
        raise SystemExit(f"FUTILITY {E['futility']['karar']} (Ek E §2: B0 D2k-b S_bh ort {E['futility']['S_bh_ort']:.5f} "
                         f"> {E['futility']['esik']}) — Ç3 P0'dan sonra durdu, kuyruk yazılmaz")
    return E


def b1_d2kb_politikalari() -> list[dict]:
    """Ek E §3.3: Ç1 B1 RNG akışının devamı. rastgele_arama.politikalar_uret(12, Ç1 örneklem tohumu, uzay/2) — aynı
    random.Random(seed) ardışık örneklenir; ilk 8 örnek Ç1 dosyalarının `_politika`sıyla BİREBİR aynı olmalı (değilse
    akış farklıdır → DUR). Dönüş: 12 politika (k00..k11)."""
    man = json.loads((B1_DIZINI / "rastgele_arama.json").read_text(encoding="utf-8"))
    if man.get("uzay_surum") != O.V2 or man.get("n") != B1_C1_MANIFEST_N or man.get("orneklem_seed") != 0:
        raise SystemExit(f"HATA: Ç1 B1 manifesti beklenen değil (uzay/2, n=8, seed 0): {man.get('uzay_surum')}, "
                         f"{man.get('n')}, {man.get('orneklem_seed')}")
    pols = RA.politikalar_uret(B1_D2KB_N, man["orneklem_seed"], O.V2)
    for k in range(B1_C1_MANIFEST_N):
        c1 = json.loads((B1_DIZINI / f"politika_{k:02d}.json").read_text(encoding="utf-8"))["_politika"]
        if c1 != pols[k]:
            raise SystemExit(f"HATA: RNG akışı Ç1 B1 k{k:02d} dosyasını yeniden üretmiyor — 'aynı tohumdan devam' "
                             f"sağlanamıyor (DUR)")
    return pols


def d2kb_kaydet(kayit_yolu: Path | None = None) -> dict:
    """Ek E §3.3: B1 k06–k11. k06/k07 = Ç1 dosyaları (aynı sha256, yeni kayıt adı B1_rs_k0N_d2kb); k08–k11 = aynı
    akıştan yeni dosyalar varyantlar/B1_rastgele_d2kb/politika_NN.json (rastgele_arama.py --n 12 --seed 0 --uzay
    arama_uzayi/2 çıktısıyla bayt-bayt aynı içerik). Var olan kayıt/dosya DEĞİŞMEZ (farklıysa DUR)."""
    kayit_yolu = Path(kayit_yolu or O.POLITIKA_KAYDI)
    kayit = json.loads(kayit_yolu.read_text(encoding="utf-8"))
    P = kayit["politikalar"]
    pols = b1_d2kb_politikalari()
    dizin = O.B1_D2KB_DIZINI
    eklenen, satir_sha, ozet = [], [], []
    for k in O.D2KB_B1_K:
        v = O.b1_d2kb_varyant(k)
        if k < B1_C1_MANIFEST_N:
            v1 = f"B1_rs_k{k:02d}"
            r1 = P[v1]
            sha = O.sha256_dosya(O.WS / r1["yol"])
            if sha != r1["sha256"]:
                raise SystemExit(f"HATA: Ç1 politika dosyası değişmiş: {v1} {r1['yol']} — Ç3 aynı dosyayı kullanamaz (M1)")
            yeni = {**r1, "calisma": "d2kb", "c1_varyant": v1, "uretim_d2kb": O.simdi(),
                    "kaynak_d2kb": "Ek E §3.3: Ç1 B1 politika dosyası (rastgele_arama seed 0), sha256 değişmez "
                                   "(k4_kuyruk_uret.py d2kb-kaydet)"}
        else:
            yol = dizin / f"politika_{k:02d}.json"
            icerik = AU.politika_dosyasi(pols[k], aciklama=f"B1 rastgele arama seed=0 k={k}", surum=O.V2)
            metin = json.dumps(icerik, ensure_ascii=False, indent=2)
            if yol.exists():
                if json.loads(yol.read_text(encoding="utf-8")) != icerik:
                    raise SystemExit(f"HATA: {yol} farklı içerikle var — ön-kayıtlı dosya değiştirilmez (M1)")
            else:
                dizin.mkdir(parents=True, exist_ok=True)
                yol.write_text(metin, encoding="utf-8")
            sha = O.sha256_dosya(yol)
            satir_sha.append(f"{sha}  {yol.name}")
            rel = O._p(yol.relative_to(O.WS)) if O.WS in yol.resolve().parents else O._p(yol)
            yeni = {"kol": "B1", "k": k, "yol": rel, "sha256": sha, "ek_aug_gerek": AU.ek_aug_etkin(icerik["_ek_aug"]),
                    "beklenen_etkin": O.politika_beklenen_etkin(icerik), "ozet": AU.politika_ozeti(pols[k]),
                    "uretim": O.simdi(), "calisma": "d2kb",
                    "kaynak": f"rastgele_arama.politikalar_uret({B1_D2KB_N}, seed 0, arama_uzayi/2)[{k}] — Ç1 B1 RNG "
                              f"akışının devamı (Ek E §3.3; k00–k07 yeniden üretimi Ç1 dosyalarıyla birebir)"}
            ozet.append({"k": k, "varyant": v, "dosya": yol.name, "sha256": sha, "ek_aug_etkin": yeni["ek_aug_gerek"],
                         "ozet": yeni["ozet"]})
        if v in P:
            if P[v]["sha256"] != yeni["sha256"] or P[v]["yol"] != yeni["yol"]:
                raise SystemExit(f"HATA: {v} kaydı dosyadan farklı (M1)")
            continue
        P[v] = yeni
        eklenen.append(v)
    if satir_sha:
        sums = dizin / "SHA256SUMS"
        metin = "\n".join(satir_sha) + "\n"
        if not sums.exists():
            sums.write_text(metin, encoding="utf-8")
        elif sums.read_text(encoding="utf-8") != metin:
            raise SystemExit(f"HATA: {sums} dosyalarla uyuşmuyor")
        man = dizin / "rastgele_arama_d2kb.json"
        if not man.exists():
            O.atomik_json(man, {
                "olusturma": O.simdi(), "kol": "B1 rastgele arama — Ç3 (Ek E §3.3) devam politikaları",
                "orneklem_seed": 0, "uzay_surum": O.V2, "n_akis": B1_D2KB_N,
                "arama_uzayi_sha256": O.sha256_dosya(O.WS / "varyantlar" / "_ortak" / "arama_uzayi.py"),
                "akis": "random.Random(0) ile ardışık 12 örnek (rastgele_arama.politikalar_uret); k00–k07 = Ç1 "
                        "varyantlar/B1_rastgele (yeniden üretim birebir doğrulandı), k06/k07 Ç3'te Ç1 dosyasıyla, "
                        "k08–k11 bu dizinde. Şef seçmedi.",
                "politikalar": ozet})
    if eklenen:
        O.atomik_json(kayit_yolu, kayit)
    return {"eklenen": eklenen, "kayitli": len(O.D2KB_B1_K)}


def _b2_d2kb_durum():
    import surucu as S

    return S.Durum(O.B2_D2KB_DIZINI, O.B2_D2KB_ONEK, "d2kb")


def _d2kb_kayit_satiri(varyant: str, seed: int, etiket: str, E: dict) -> dict:
    import k4_karar as KR

    if not O.d2kb_adi_mi(varyant):
        raise SystemExit(f"HATA: {varyant} Ç3 adı değil")
    r = _kayit()["politikalar"].get(varyant)
    if r is None:
        raise SystemExit(f"HATA: {varyant} politika kaydında yok")
    if O.sha256_dosya(O.WS / r["yol"]) != r["sha256"]:
        raise SystemExit(f"HATA: {varyant} politika dosyası kayıttaki sha256'dan farklı (M4)")
    kol, pid = KR.kol_bul(varyant)
    if kol not in ("ajan", "B1", "B2"):
        raise SystemExit(f"HATA: {varyant} kolu çözülemedi")
    kom = O.ortak_komut(seed, aug_json=O.WS / r["yol"], ek_aug=r["ek_aug_gerek"], rejim="d2kb")
    eb = _ilk_basarili_run(varyant, 1) or E["b0_runlar"]["1"]
    kol_ad = "A3" if kol == "ajan" else kol
    return O.kuyruk_satiri(varyant, seed, kom, etiket=f"{etiket} — {kol_ad} kolu {varyant} s{seed} (Ç3 D2k-b)",
                           hipotez=kol_ad, ebeveyn=eb, asama=2, zaman_siniri_dk=O.D2KB_ZAMAN_DK, kural=O.D2KB_KURAL)


def _a3_kayitli_mi(j: int) -> bool:
    """A3 tur j politikası kayıtta ve dosyası kayıttaki sha256 ile aynı mı (surucu_a3.py kaydet yazar)."""
    r = _kayit()["politikalar"].get(O.a3_varyant(j))
    if r is None:
        return False
    if O.sha256_dosya(O.WS / r["yol"]) != r["sha256"]:
        raise SystemExit(f"HATA: {O.a3_varyant(j)} politika dosyası kayıttaki sha256'dan farklı (M4)")
    return True


def cmd_d2kb_p0(a):
    _d2kb_on_kosul(esik_gerekli=False)
    satir = [O.kuyruk_satiri(O.B0_D2KB_VARYANT, s, O.ortak_komut(s, rejim="d2kb"),
                             etiket=f"Ç3 P0 B0 D2k-b s{s} (Ek E §2; seçimsiz kalibrasyon) — proxy_s0'dan 2k (alt küme "
                                    f"seed {O.D2KB_ALT_KUME_SEED}) × 30", asama=2, zaman_siniri_dk=O.D2KB_ZAMAN_DK,
                             kural=O.D2KB_KURAL)
             for s in O.D2KB_P0_SEEDLERI]
    satir.append(O.mekanik_kapi_satiri(a.ad, 3))
    bek = O.beklenti_d2kb(a.ad, len(O.D2KB_P0_SEEDLERI), "P0: B0 D2k-b s1–s5 (Ek E §2). Ardından `k4_karar.py "
                                                          "--calisma d2kb esikler` (korumalar + futility).")
    if a.kuru:
        return _kuru_bas(a.ad, satir, bek, ("--alt-kume-seed",))
    kd, n = _yaz_kuyruk(a.ad, satir, bek, a.zorla)
    print(f"yazıldı → {kd} ({n} satır: 5 GPU d2kb + 1 mekanik kapı). Kuyruğu ŞEF başlatır (--kademeli).")
    return 0


def cmd_d2kb_kaydet(a):
    _d2kb_on_kosul(esik_gerekli=False)
    print(d2kb_kaydet())
    return 0


def cmd_d2kb_tur(a):
    import surucu as S

    E = _d2kb_on_kosul()
    j = a.tur
    ad = a.ad or f"k4-d2kb-tur{j}"
    _kuyruk_yazilabilir(ad, a.zorla or a.kuru)
    d2kb_kaydet()
    seedler = O.TARAMA_SEEDLERI[O.D2KB_MOD]
    v_a3 = O.a3_varyant(j)
    a3_var = _a3_kayitli_mi(j)
    if not a3_var:  # B2 isteği AÇILMADAN önce (yazılamayacak kuyruk için mutasyon harcanmasın)
        msg = (f"A3 tur {j} politikası yok ({v_a3}) — önce `varyantlar/A3_llm/surucu_a3.py istem --tur {j}` → alt-ajan "
               f"(claude-opus-5-5, araçsız) → `surucu_a3.py kaydet --tur {j} --yanit <dosya>`")
        if not a.kuru:
            raise SystemExit("HATA: " + msg)
        print("UYARI (kuru): " + msg + ". Plan A3 satırları OLMADAN gösteriliyor; gerçek yazım bu durumda REDDEDİLİR.")
    if j > 1 and not _a3_kayitli_mi(j - 1):
        raise SystemExit(f"HATA: A3 tur {j - 1} politikası yok — turlar sırayla (Ek E §3, sıralı geri besleme)")
    dz = _b2_d2kb_durum()
    if j == 1:
        if not dz.var_mi():
            S.baslat(dz)
        else:
            dz.yukle()
        if dz.d["mutasyonlar"]:
            raise SystemExit("HATA: B2 d2kb durumunda zaten mutasyon var — tur 1 yeniden üretilmez")
    else:
        dz.yukle()
    if dz.d.get("mod") != O.D2KB_MOD or int(dz.d.get("tohum", -1)) != 1:
        raise SystemExit(f"HATA: B2 d2kb sürücü modu/tohumu {dz.d.get('mod')!r}/{dz.d.get('tohum')!r} ≠ B/1")
    a3 = ([_d2kb_kayit_satiri(v_a3, s, f"Tur {j} A3 geri beslemeli LLM ajanı (Ek E §3.2)", E) for s in seedler]
          if a3_var else [])
    k = 5 + j
    b1 = [_d2kb_kayit_satiri(O.b1_d2kb_varyant(k), s, f"Tur {j} B1 rastgele politika k={k} (Ek E §3.3)", E)
          for s in seedler]
    b2 = S.oner(dz, ad, O.POLITIKA_KAYDI)
    satir = _donusumlu(a3, b1, b2)
    n_gpu = len(satir)
    satir.append(O.mekanik_kapi_satiri(ad, 3))
    bek = O.beklenti_d2kb(ad, n_gpu, f"Ç3 tur {j} (Ek E §3: A3 j{j:02d} + B1 k{k:02d} + B2 sürücü adımı, s1+s2, "
                                     f"kollar dönüşümlü).")
    if a.kuru:
        return _kuru_bas(ad, satir, bek, ("--alt-kume-seed",))
    kd, n = _yaz_kuyruk(ad, satir, bek, a.zorla)
    print(f"yazıldı → {kd} ({n} satır: {n_gpu} GPU d2kb + 1 mekanik kapı). "
          + ", ".join(x["varyant"] + "/s" + str(x["seed"]) for x in satir[:-1]) + ". Kuyruğu ŞEF başlatır.")
    return 0


def cmd_d2kb_dogrulama(a):
    """Ç1 §4.2 mantığı, Ç3 bağlamı: tarama DOĞRULAMAYA varyantları × s3; kolda BEKLİYOR/İNCELE-MEKANİK varsa o kol
    atlanır; B2'nin 6 mutasyonunun uygunluğu bilinmiyorsa B2 doğrulaması ertelenir (Ç3'te 6 mutasyonun hepsi tur
    1–6'da önerilir; burada yeni mutasyon istenmez)."""
    import k4_karar as KR

    E = _d2kb_on_kosul()
    _kuyruk_yazilabilir(a.ad, a.zorla or a.kuru)
    C = KR.Calisma.d2kb(E)
    dz = _b2_d2kb_durum()
    dz.yukle()
    tb = KR._tablo("sef", "d2kb")
    KR.d2kb_b0_uyum(tb, E)
    tar = KR.tarama_karari(tb, O.D2KB_MOD, C=C)
    F = O.DOGRULAMA_SEEDLERI[O.D2KB_MOD]
    b2_bitti = _b2_bitti_mi(dz)
    kollar = {}
    for kol, L in tar.items():
        if any(x["karar"] in ("BEKLİYOR", "İNCELE-MEKANİK") for x in L):
            print(f"{kol}: taramada BEKLİYOR/İNCELE-MEKANİK satır var → doğrulaması bu kuyruğa yazılmaz")
            continue
        if kol == "B2" and not b2_bitti:
            print("B2: 6 mutasyonun uygunluğu bilinmiyor → önce `surucu.py --calisma d2kb oku`; B2 doğrulaması sonra")
            continue
        kollar[kol] = [x["varyant"] for x in L if x.get("sonuc") == "DOĞRULAMAYA"]
    satir_kol = {}
    for kol, vs in kollar.items():
        for v in vs:
            for s in F:
                if tb[v]["seedler"].get(s, {}).get("durum") == "TAMAM":
                    continue
                satir_kol.setdefault(kol, []).append(_d2kb_kayit_satiri(v, s, "Doğrulama §4.2 (Ç3, Mod B)", E))
    satir = _donusumlu(satir_kol.get("ajan", []), satir_kol.get("B1", []), satir_kol.get("B2", []))
    if not satir:
        raise SystemExit("HATA: yazılacak satır yok")
    n_gpu = len(satir)
    satir.append(O.mekanik_kapi_satiri(a.ad, 3))
    bek = O.beklenti_d2kb(a.ad, n_gpu, "Ç3 doğrulama (§4.2, Mod B; Ek E §3): ilk-2 × s3.")
    if a.kuru:
        return _kuru_bas(a.ad, satir, bek, ("--alt-kume-seed",))
    kd, n = _yaz_kuyruk(a.ad, satir, bek, a.zorla)
    print(f"yazıldı → {kd} ({n} satır: {n_gpu} GPU d2kb + 1 mekanik kapı). "
          + ", ".join(x["varyant"] + "/s" + str(x["seed"]) for x in satir[:-1]))
    return 0


def cmd_d2kb_e1(a):
    """Ek E §2/§3 + Ek A2: kol finalistleri (A3, B1, B2; B0 değilse) × s4, s5. B0 d2kb s4/s5 P0'da koşuldu."""
    import k4_karar as KR

    E = _d2kb_on_kosul()
    _kuyruk_yazilabilir(a.ad, a.zorla or a.kuru)
    C = KR.Calisma.d2kb(E)
    tb = KR._tablo("sef", "d2kb")
    KR.d2kb_b0_uyum(tb, E)
    tar = KR.tarama_karari(tb, O.D2KB_MOD, C=C)
    dg = KR.dogrulama_karari(tb, tar, O.D2KB_MOD, C)
    satir_kol = {}
    for kol in ("ajan", "B1", "B2"):
        f = (dg.get(kol) or {}).get("finalist", "B0" if kol not in dg else None)
        if f is None:
            raise SystemExit(f"HATA: {kol} finalisti belli değil (doğrulama BEKLİYOR)")
        if f == "B0":
            print(f"{'A3' if kol == 'ajan' else kol}: finalist B0 → E1 satırı yok (B0 d2kb s4/s5 P0'da)")
            continue
        for s in (4, 5):
            if tb[f]["seedler"].get(s, {}).get("durum") == "TAMAM":
                continue
            satir_kol.setdefault(kol, []).append(_d2kb_kayit_satiri(f, s, "E1 (Ek E §2 / Ek A2) kol finalisti", E))
    satir = _donusumlu(*[satir_kol.get(k, []) for k in ("ajan", "B1", "B2")])
    if not satir:
        raise SystemExit("HATA: yazılacak satır yok")
    n_gpu = len(satir)
    satir.append(O.mekanik_kapi_satiri(a.ad, 3))
    bek = O.beklenti_d2kb(a.ad, n_gpu, "Ç3 E1 (Ek E §2 / Ek A2): kol finalistleri × s4, s5.")
    if a.kuru:
        return _kuru_bas(a.ad, satir, bek, ("--alt-kume-seed",))
    kd, n = _yaz_kuyruk(a.ad, satir, bek, a.zorla)
    print(f"yazıldı → {kd} ({n} satır). " + ", ".join(x["varyant"] + "/s" + str(x["seed"]) for x in satir[:-1]))
    return 0


def cmd_d2kb_yeniden(a):
    """Ek E §7 / Ç1 §4.1(c): A3 ya da B1 hücresinde TEK teknik arıza (ARIZA_1) → aynı politika aynı seed ile BİR kez
    yeniden (seed seçimi yok). B2 yeniden koşumu sürücüden gelir (surucu.py oner → bir sonraki tur kuyruğu)."""
    import k4_karar as KR

    E = _d2kb_on_kosul()
    kol, _ = KR.kol_bul(a.varyant)
    if kol not in ("ajan", "B1") or not O.d2kb_adi_mi(a.varyant):
        raise SystemExit(f"HATA: {a.varyant} Ç3 A3/B1 varyantı değil (B2 yeniden koşumu sürücüden)")
    ad = a.ad or f"k4-d2kb-yeniden-{a.varyant}-s{a.seed}"
    _kuyruk_yazilabilir(ad, a.zorla or a.kuru)
    tb = KR._tablo("sef", "d2kb")
    h = ((tb.get(a.varyant) or {}).get("seedler") or {}).get(a.seed) or {"durum": "EKSIK"}
    if h["durum"] != "ARIZA_1":
        raise SystemExit(f"HATA: {a.varyant}/s{a.seed} durumu {h['durum']} — yeniden koşum yalnız ARIZA_1 için (bir kez)")
    satir = [_d2kb_kayit_satiri(a.varyant, a.seed, "Yeniden koşum (1. teknik arıza, §4.1(c))", E),
             O.mekanik_kapi_satiri(ad, 3)]
    bek = O.beklenti_d2kb(ad, 1, f"Ç3 yeniden koşum {a.varyant}/s{a.seed} (tek teknik arıza, bir kez).")
    if a.kuru:
        return _kuru_bas(ad, satir, bek, ("--alt-kume-seed",))
    kd, n = _yaz_kuyruk(ad, satir, bek, a.zorla)
    print(f"yazıldı → {kd} ({n} satır). Kuyruğu ŞEF başlatır.")
    return 0


class _KuruOrtamD2kb:
    """--kuru (Ç3): politika kaydı, B2 d2kb durumu ve B1 d2kb dizini GEÇİCİ kopyaya yönlendirilir; çıkışta silinir.
    A3 dizini yalnız okunur. (Ç2 _KuruOrtam değişmedi.)"""

    def __enter__(self):
        import shutil
        import tempfile

        self.td = Path(tempfile.mkdtemp(prefix="k4_d2kb_kuru_"))
        self.eski = (O.POLITIKA_KAYDI, O.B2_D2KB_DIZINI, O.B1_D2KB_DIZINI)
        kopya = self.td / "k4_politikalar.json"
        shutil.copy(O.POLITIKA_KAYDI, kopya)
        b2, b1 = self.td / "B2_tune_d2kb", self.td / "B1_rastgele_d2kb"
        if O.B2_D2KB_DIZINI.exists():
            shutil.copytree(O.B2_D2KB_DIZINI, b2)
        # B1 k08–k11 dizini TAMSA gerçek yerinde kalır (d2kb_kaydet yalnız okur/doğrular; kayıttaki yol aynı kalsın);
        # eksikse geçici kopyaya yönlendirilir (kuru koşu gerçek dosya yazmasın).
        tam = O.B1_D2KB_DIZINI.exists() and all((O.B1_D2KB_DIZINI / f).exists() for f in
                                                 ["SHA256SUMS", "rastgele_arama_d2kb.json"]
                                                 + [f"politika_{k:02d}.json" for k in O.D2KB_B1_K if k >= 8])
        if not tam:
            if O.B1_D2KB_DIZINI.exists():
                shutil.copytree(O.B1_D2KB_DIZINI, b1)
        else:
            b1 = O.B1_D2KB_DIZINI
        O.POLITIKA_KAYDI, O.B2_D2KB_DIZINI, O.B1_D2KB_DIZINI = kopya, b2, b1
        return self

    def __exit__(self, *exc):
        import shutil

        O.POLITIKA_KAYDI, O.B2_D2KB_DIZINI, O.B1_D2KB_DIZINI = self.eski
        shutil.rmtree(self.td, ignore_errors=True)
        return False


def _kuru_bas(ad: str, satir: list[dict], bek: dict, ek_arglar: tuple = ()) -> int:
    print(f"KURU KOŞU — {ad}: {len(satir)} satır (YAZILMADI)")
    for x in satir:
        k = x["komut"]
        print(f"  {x['varyant']:<26} s{x['seed']} aşama {x['asama']} zs {x['zaman_siniri_dk']} · rejim "
              f"{O.rejim_bul(k) if x['varyant'] != 'k4_mekanik_kapi' else '-'} · --fraction {O._arg(k, '--fraction')} "
              f"--epochs {O._arg(k, '--epochs')} --workers {O._arg(k, '--workers')} · aug "
              f"{Path(O._arg(k, '--aug-json')).name if O._arg(k, '--aug-json') else '-'}"
              f"{' +ek_aug' if '--ek-aug' in k else ''}"
              + "".join(f" · {e} {O._arg(k, e)}" for e in ek_arglar))  # (Ç3) ör. --alt-kume-seed; Ç2 çıktısı aynı
    print(f"  beklenti aşamaları: {sorted(bek['asama'])}")
    return 0


class _KuruOrtam:
    """--kuru: politika kaydı ve B2 d2k durum dizini GEÇİCİ kopyaya yönlendirilir; çıkışta silinir (gerçek dosyalara
    hiçbir yazma olmaz). H08/H09 d2k dizinleri yalnız okunur."""

    def __enter__(self):
        import shutil
        import tempfile

        self.td = Path(tempfile.mkdtemp(prefix="k4_d2k_kuru_"))
        self.eski = (O.POLITIKA_KAYDI, O.B2_D2K_DIZINI)
        kopya = self.td / "k4_politikalar.json"
        shutil.copy(O.POLITIKA_KAYDI, kopya)
        b2 = self.td / "B2_tune_d2k"
        if O.B2_D2K_DIZINI.exists():
            shutil.copytree(O.B2_D2K_DIZINI, b2)
        O.POLITIKA_KAYDI, O.B2_D2K_DIZINI = kopya, b2
        return self

    def __exit__(self, *exc):
        import shutil

        O.POLITIKA_KAYDI, O.B2_D2K_DIZINI = self.eski
        shutil.rmtree(self.td, ignore_errors=True)
        return False


# ───────────── Çalışma 4 — Ek F §7 (Ç4, deney-gelistirici, 2026-10-12) ─────────────
# Rejim c4 (Ç1 proxy komutu + val_olcek değerlendirmesi). Kuyruklar: c4-duman (D1), c4-p0 (P0 GPU değerlendirmesi + R),
# c4-r-yenile (R başarısızsa B0 s2–s5 + m04 s1–s5), c4-tur1..6 (A3' j + B2' m × s1, s2; dönüşümlü), c4-soguk-tur1..6
# (A3'-soğuk; §8.4), c4-dogrulama (ilk-2 × s3), c4-final (finalistler + B0 × s4–s13), c4-yeniden (tek arıza). Ek F mühürü
# (.sha256) yoksa gerçek yazım REDDEDİLİR; --kuru mühürsüz de plan gösterir (dosya yazmaz).
C4_D1_VARYANT = O.C4_DUMAN_ONEK + "D1"
C4_P0_VARYANT = "c4_p0_olcek"


def c4_d1_politikasi() -> dict:
    """Ek F §7.1 D1: uzay/3 uç politikası — mosaic 1.0, close_mosaic 2, flipud 0.5, bgr 0.1, cutmix 0.2, copy_paste 0.1,
    ek_aug'un 8 grubunun hepsi p 0.5 (yoğunluklar uzay varsayılanı)."""
    S3 = AU.SURUM_3
    kismi = {"mosaic": 1.0, "close_mosaic": 2, "flipud": 0.5, "bgr": 0.1, "cutmix": 0.2, "copy_paste": 0.1}
    kismi.update({f"{g}_p": 0.5 for g in AU.tanim(S3).ek_gruplar})
    p = AU.tamamla({**kismi, "_surum": S3}, surum=S3)
    etkin = O.politika_beklenen_etkin(AU.politika_dosyasi(p, "", surum=S3))
    assert set(etkin) == set(AU.ZINCIR_SIRASI_2) and len(etkin) == 8, etkin
    return p


def _c4_on_kosul(esik_gerekli: bool = True, kuru: bool = False) -> dict | None:
    import k4_karar as KR

    try:
        O.ek_f_dogrula()
    except O.EkFMuhurHatasi as e:
        if not kuru:
            raise SystemExit(f"HATA: {e}")
        print(f"UYARI (kuru): {e}")
        return None
    if not esik_gerekli:
        return None
    try:
        return KR._c4_on_kosul("sef")
    except SystemExit:
        if kuru:
            print(f"UYARI (kuru): {O.C4_ESIK_YOLU.name} yok/DUR — eşik gerektiren satırlar gösterilmez")
            return None
        raise


def _c4_satir(varyant: str, seed: int, etiket: str, aug=None, ek_aug=False, hipotez=None, ebeveyn=None,
              rejim="c4") -> dict:
    duman = rejim == "c4_duman"
    return O.kuyruk_satiri(varyant, seed, O.ortak_komut(seed, aug_json=aug, ek_aug=ek_aug, rejim=rejim),
                           etiket=etiket, hipotez=hipotez, ebeveyn=ebeveyn, asama=1 if duman else 2,
                           zaman_siniri_dk=O.DUMAN_ZAMAN_DK if duman else O.C4_ZAMAN_DK,
                           kural=O.DUMAN_KURAL if duman else O.C4_KURAL)


def _c4_kayit_satiri(varyant: str, seed: int, etiket: str, ebeveyn=None) -> dict:
    import k4_karar as KR

    kol, pid = KR.c4_kol_bul(varyant)
    if kol is None:
        raise SystemExit(f"HATA: {varyant} Ç4 adı değil")
    if kol == "B0":
        return _c4_satir(varyant, seed, f"{etiket} — B0 s{seed} (Ç4)", hipotez="B0", ebeveyn=ebeveyn)
    r = _kayit()["politikalar"].get(varyant)
    if r is None:
        raise SystemExit(f"HATA: {varyant} politika kaydında yok")
    if O.sha256_dosya(O.WS / r["yol"]) != r["sha256"]:
        raise SystemExit(f"HATA: {varyant} politika dosyası kayıttaki sha256'dan farklı (M4)")
    return _c4_satir(varyant, seed, f"{etiket} — {KR.C4_KOL_ADI.get(kol, kol)} {varyant} s{seed} (Ç4)",
                     aug=O.WS / r["yol"], ek_aug=r["ek_aug_gerek"], hipotez=KR.C4_KOL_ADI.get(kol, kol),
                     ebeveyn=ebeveyn)


def c4_m04_kaydet(kayit_yolu: Path | None = None) -> str:
    """m04 yeniden koşumları (B2_tune_m04_c4): Ç1 politika dosyası AYNEN (aynı sha256; K2) yeni kayıt adıyla."""
    kayit_yolu = Path(kayit_yolu or O.POLITIKA_KAYDI)
    kayit = json.loads(kayit_yolu.read_text(encoding="utf-8"))
    P = kayit["politikalar"]
    sha = O.sha256_dosya(O.M04_POLITIKA)
    if sha != O.M04_SHA256:
        raise SystemExit(f"HATA: {O.M04_POLITIKA} sha256 ön-kayıttan farklı (K2)")
    r1 = P["B2_tune_m04"]
    if r1["sha256"] != sha:
        raise SystemExit("HATA: Ç1 B2_tune_m04 kaydı dosyayla uyuşmuyor")
    v = O.M04_C4_VARYANT
    if v in P:
        if P[v]["sha256"] != sha:
            raise SystemExit(f"HATA: {v} kaydı farklı (M1)")
        return v
    P[v] = {**r1, "kol": "m04", "calisma": "c4", "c1_varyant": "B2_tune_m04", "uretim_c4": O.simdi(),
            "kaynak_c4": "Ek F §6.1/§7.2: ortak başlangıç m04 = Ç1 politika dosyası, sha256 değişmez"}
    O.atomik_json(kayit_yolu, kayit)
    return v


def _b2_c4_durum():
    import surucu as S

    return S.Durum(O.B2_C4_DIZINI, O.B2_C4_ONEK, "c4")


def _c4_a3_kayitli(j: int, soguk: bool = False) -> bool:
    v = O.a3c4_varyant(j, soguk)
    r = _kayit()["politikalar"].get(v)
    if r is None:
        return False
    if O.sha256_dosya(O.WS / r["yol"]) != r["sha256"]:
        raise SystemExit(f"HATA: {v} politika dosyası kayıttaki sha256'dan farklı (M4)")
    return True


def _c4_kuru_bas(ad: str, satir: list[dict], bek: dict) -> int:
    print(f"KURU KOŞU — {ad}: {len(satir)} satır (YAZILMADI)")
    for x in satir:
        k = x["komut"]
        el = str(O._arg(k, "--eval-listeler") or "")
        print(f"  {x['varyant']:<24} s{x['seed']} aşama {x['asama']} zs {x['zaman_siniri_dk']} gpu {x['gpu_zorunlu']} · "
              f"rejim {O.rejim_bul(k) if '--data' in k else '-'} · --epochs {O._arg(k, '--epochs')} --fraction "
              f"{O._arg(k, '--fraction')} --workers {O._arg(k, '--workers')} · val_olcek {'val_olcek=' in el} · aug "
              f"{Path(O._arg(k, '--aug-json')).name if O._arg(k, '--aug-json') else '-'}"
              f"{' +ek_aug' if '--ek-aug' in k else ''}")
    print(f"  beklenti aşamaları: {sorted(bek['asama'])}")
    return 0


def _c4_yaz(ad: str, satir: list[dict], bek: dict, a) -> int:
    if a.kuru:
        return _c4_kuru_bas(ad, satir, bek)
    kd, n = _yaz_kuyruk(ad, satir, bek, a.zorla)
    print(f"yazıldı → {kd} ({n} satır). " + ", ".join(f"{x['varyant']}/s{x['seed']}" for x in satir
                                                       if x["varyant"] != "k4_mekanik_kapi") + ". Kuyruğu ŞEF başlatır.")
    return 0


def cmd_c4_duman(a):
    _c4_on_kosul(esik_gerekli=False, kuru=a.kuru)
    ad = a.ad
    _kuyruk_yazilabilir(ad, a.zorla or a.kuru)
    p = c4_d1_politikasi()
    yol = DUMAN_DIZINI / "c4_d1_politika.json"
    if not a.kuru:
        icerik = AU.politika_dosyasi(p, "Ç4 duman D1 (Ek F §7.1): uzay/3 uç politikası", surum=AU.SURUM_3)
        if yol.exists() and json.loads(yol.read_text(encoding="utf-8")) != icerik:
            raise SystemExit(f"HATA: {yol} farklı içerikle var (M1)")
        if not yol.exists():
            yol.parent.mkdir(parents=True, exist_ok=True)
            yol.write_text(json.dumps(icerik, ensure_ascii=False, indent=2), encoding="utf-8")
        kayit = _kayit()
        sha = O.sha256_dosya(yol)
        r = kayit["politikalar"].get(C4_D1_VARYANT)
        if r is None:
            kayit["politikalar"][C4_D1_VARYANT] = {
                "kol": "c4_duman", "yol": O._p(yol.relative_to(O.WS)), "sha256": sha, "ek_aug_gerek": True,
                "beklenen_etkin": O.politika_beklenen_etkin(icerik), "ozet": AU.politika_ozeti(p), "uretim": O.simdi(),
                "calisma": "c4", "kaynak": "k4_kuyruk_uret.py c4-duman (Ek F §7.1 D1)"}
            KK.kayit_yaz(kayit)
        elif r["sha256"] != sha:
            raise SystemExit(f"HATA: {C4_D1_VARYANT} kaydı dosyadan farklı (M1)")
    satir = [_c4_satir(C4_D1_VARYANT, 1, "Ç4 duman D1 (Ek F §7.1): uzay/3 uç politikası 2k×3 + val_olcek",
                       aug=yol, ek_aug=True, rejim="c4_duman"),
             O.mekanik_kapi_satiri(ad, 2)]
    return _c4_yaz(ad, satir, O.beklenti_c4_duman(ad, 1), a)


def cmd_c4_p0(a):
    _c4_on_kosul(esik_gerekli=False, kuru=a.kuru)
    ad = a.ad
    _kuyruk_yazilabilir(ad, a.zorla or a.kuru)
    p0 = O.kuyruk_satiri(C4_P0_VARYANT, 0, [O._p(O.PY), O._p(O.WS / "scripts" / "c4_p0_olcek.py"), "--metrics-out",
                                            "{RUN_DIR}/metrics.json", "--progress-out", "{RUN_DIR}/progress.json"],
                         etiket="Ç4 P0 (Ek F §4.1): Ç1 B0 s1–s5 + m04 s1–s5 best.pt × val_olcek_s0 (eğitim yok; GPU)",
                         gpu_zorunlu=True, asama=2, zaman_siniri_dk=60.0, kural=None)
    r = _c4_satir(O.B0_C4_VARYANT, 1, "Ç4 ön-uçuş R (Ek F §7.2): B0 s1, Ç4 koşullarında (Ç1 komutu + val_olcek)",
                  hipotez="B0")
    satir = [p0, r, O.mekanik_kapi_satiri(ad, 3)]
    bek = O.beklenti_c4(ad, 1, "P0 (§4.1) + ön-uçuş R (§7.2). Ardından `k4_karar.py --calisma c4 esikler`.",
                        r_kurali=True)
    return _c4_yaz(ad, satir, bek, a)


def cmd_c4_r_yenile(a):
    _c4_on_kosul(esik_gerekli=False, kuru=a.kuru)
    ad = a.ad
    _kuyruk_yazilabilir(ad, a.zorla or a.kuru)
    if not O.C4_R_YOLU.exists():
        raise SystemExit(f"HATA: {O.C4_R_YOLU} yok — önce c4-p0 + `k4_karar.py --calisma c4 esikler` (R kararı)")
    R = json.loads(O.C4_R_YOLU.read_text(encoding="utf-8"))
    if not R.get("E_gecti") or R.get("yeniden_kullanim"):
        raise SystemExit(f"HATA: R kararı yeniden koşum gerektirmiyor (E_gecti {R.get('E_gecti')}, yeniden_kullanim "
                         f"{R.get('yeniden_kullanim')})")
    if not a.kuru:
        c4_m04_kaydet()
    b0 = [_c4_satir(O.B0_C4_VARYANT, s, f"Ç4 R başarısız → B0 s{s} yeniden (Ek F §7.2)", hipotez="B0")
          for s in (2, 3, 4, 5)]
    m04y = O.WS / _kayit()["politikalar"].get(O.M04_C4_VARYANT, _kayit()["politikalar"]["B2_tune_m04"])["yol"]
    m04 = [_c4_satir(O.M04_C4_VARYANT, s, f"Ç4 R başarısız → m04 s{s} yeniden (Ek F §7.2)", aug=m04y, ek_aug=True,
                     hipotez="m04") for s in (1, 2, 3, 4, 5)]
    satir = _donusumlu(m04, b0) + [O.mekanik_kapi_satiri(ad, 3)]
    return _c4_yaz(ad, satir, O.beklenti_c4(ad, 9, "R başarısız: B0 s2–s5 + m04 s1–s5 (§7.2, düşme D1)."), a)


def cmd_c4_tur(a):
    import surucu as S

    soguk = a.cmd == "c4-soguk-tur"
    E = _c4_on_kosul(kuru=a.kuru)
    j = a.tur
    ad = a.ad or (f"c4-soguk-tur{j}" if soguk else f"c4-tur{j}")
    _kuyruk_yazilabilir(ad, a.zorla or a.kuru)
    seedler = O.C4_TARAMA_SEEDLERI
    v = O.a3c4_varyant(j, soguk)
    var = _c4_a3_kayitli(j, soguk)
    mod = "c4_soguk" if soguk else "c4"
    if not var:
        msg = (f"{v} politikası yok — önce `surucu_a3.py --calisma {mod} istem --tur {j}` → alt-ajan "
               f"({O.A3_MODEL}, araçsız, taze) → `surucu_a3.py --calisma {mod} kaydet --tur {j} --yanit <dosya>`")
        if not a.kuru:
            raise SystemExit("HATA: " + msg)
        print("UYARI (kuru): " + msg + ". Plan bu satırlar OLMADAN gösteriliyor.")
    if j > 1 and not _c4_a3_kayitli(j - 1, soguk):
        raise SystemExit(f"HATA: tur {j - 1} politikası yok — turlar sırayla (sıralı geri besleme)")
    a3 = [_c4_kayit_satiri(v, s, f"Tur {j} {'A3’-soğuk' if soguk else 'A3’'} (Ek F §5.1)") for s in seedler] if var else []
    b2 = []
    if not soguk:
        if E is None:
            print("UYARI (kuru): eşik/mühür yok → B2' adımı gösterilmez (B2' sürücüsü c4-esikler.json ister)")
        else:
            dz = _b2_c4_durum()
            if j == 1:
                if not dz.var_mi():
                    S.baslat(dz)
                else:
                    dz.yukle()
                if dz.d["mutasyonlar"]:
                    raise SystemExit("HATA: B2' durumunda zaten mutasyon var — tur 1 yeniden üretilmez")
            else:
                dz.yukle()
            if (dz.d.get("mod"), int(dz.d.get("tohum", -1)), dz.d.get("surum")) != (O.C4_MOD, O.C4_TOHUM_B2, O.V3):
                raise SystemExit(f"HATA: B2' durumu mod/tohum/uzay {dz.d.get('mod')}/{dz.d.get('tohum')}/"
                                 f"{dz.d.get('surum')} ≠ B/2/uzay3")
            try:
                b2 = S.oner(dz, ad, O.POLITIKA_KAYDI)
            except S.SurucuHatasi as e:
                raise SystemExit(f"HATA (B2' sürücü): {e}")
    satir = _donusumlu(a3, b2)
    n_gpu = len(satir)
    satir.append(O.mekanik_kapi_satiri(ad, 3))
    bek = O.beklenti_c4(ad, n_gpu, f"Ç4 {'A3’-soğuk ablasyon ' if soguk else ''}tur {j} (Ek F §5.1/§7.3"
                                   f"{'' if soguk else '; A3’ j + B2’ adımı, s1+s2, kollar dönüşümlü'}).")
    return _c4_yaz(ad, satir, bek, a)


def _c4_tablo_tar():
    import k4_karar as KR

    E = KR._c4_on_kosul("sef")
    tb = KR._c4_tablo(E, "sef")
    tar = KR.c4_tarama(tb, E)
    return E, tb, tar, KR.c4_dogrulama(tb, tar, E)


def cmd_c4_dogrulama(a):
    import surucu as S

    _c4_on_kosul(kuru=False)
    _kuyruk_yazilabilir(a.ad, a.zorla or a.kuru)
    E, tb, tar, dg = _c4_tablo_tar()
    dz = _b2_c4_durum().yukle()
    if not (len(dz.d["mutasyonlar"]) >= S.MAKS_MUTASYON["B"] and all(m.get("uygunluk") is not None
                                                                      for m in dz.d["mutasyonlar"])):
        raise SystemExit("HATA: B2' 6 mutasyonunun uygunluğu bilinmiyor — önce `surucu.py --calisma c4 oku`")
    satir_kol, gorulen = {}, set()
    for kol in ("A3", "B2"):
        L = tar.get(kol, [])
        sorun = [x["varyant"] for x in L if x["karar"] in ("BEKLİYOR", "İNCELE-MEKANİK")]
        if sorun or len([x for x in L if not x.get("ortak")]) < O.C4_TUR_SAYISI:
            raise SystemExit(f"HATA: {kol} taraması tamam değil ({sorun or 'politika sayısı < 6'})")
        for x in L:
            if x.get("sonuc") != "DOĞRULAMAYA" or x["anahtar"] in gorulen:
                continue
            gorulen.add(x["anahtar"])
            for s in O.C4_DOGRULAMA_SEEDLERI:
                if (tb[x["anahtar"]]["seedler"].get(s) or {}).get("durum") == "TAMAM":
                    continue
                satir_kol.setdefault(kol, []).append(_c4_kayit_satiri(x["varyant"], s, "Doğrulama s3 (Ek F §6.3)"))
    satir = _donusumlu(satir_kol.get("A3", []), satir_kol.get("B2", []))
    if not satir:
        raise SystemExit("HATA: yazılacak satır yok (doğrulama hücreleri tamam ya da aday yok) → `k4_karar.py "
                         "--calisma c4 dogrulama`")
    n = len(satir)
    satir.append(O.mekanik_kapi_satiri(a.ad, 3))
    return _c4_yaz(a.ad, satir, O.beklenti_c4(a.ad, n, "Ç4 doğrulama (§6.3): ilk-2 × s3."), a)


def cmd_c4_final(a):
    import k4_karar as KR

    _c4_on_kosul(kuru=False)
    _kuyruk_yazilabilir(a.ad, a.zorla or a.kuru)
    E, tb, tar, dg = _c4_tablo_tar()
    fr = KR.c4_final(tb, tar, dg, E)
    if fr.get("durum") == "BEKLİYOR":
        raise SystemExit(f"HATA: {fr['neden']}")
    if any(k == "m04" for k, _ in fr["eksik"]) and not a.kuru:
        c4_m04_kaydet()
    rol_sira = {}
    for key, x in fr["politikalar"].items():
        rol = "A3" if "A3" in x["roller"] else ("B2" if "B2" in x["roller"] else "B0")
        rol_sira.setdefault(rol, [])
        for s in x["eksik_seedler"]:
            if key == "B0":
                rol_sira[rol].append(_c4_satir(O.B0_C4_VARYANT, s, f"Final (Ek F §6.4) B0 s{s}", hipotez="B0"))
            elif key == "m04":
                r = _kayit()["politikalar"].get(O.M04_C4_VARYANT) or _kayit()["politikalar"]["B2_tune_m04"]
                rol_sira[rol].append(_c4_satir(O.M04_C4_VARYANT, s, f"Final (Ek F §6.4) {'/'.join(x['roller'])} "
                                                                    f"finalisti m04 s{s}", aug=O.WS / r["yol"],
                                               ek_aug=True, hipotez="m04"))
            else:
                rol_sira[rol].append(_c4_kayit_satiri(tb[key]["varyant"], s,
                                                      f"Final (Ek F §6.4) {'/'.join(x['roller'])} finalisti"))
    satir = _donusumlu(*[rol_sira.get(k, []) for k in ("A3", "B2", "B0")])
    if not satir:
        raise SystemExit("HATA: yazılacak satır yok (final hücreleri tamam) → `k4_karar.py --calisma c4 dondur`")
    n = len(satir)
    satir.append(O.mekanik_kapi_satiri(a.ad, 3))
    print(f"finalistler {fr['finalistler']} · aynı politika: {fr['ayni_politika']}")
    return _c4_yaz(a.ad, satir, O.beklenti_c4(a.ad, n, "Ç4 final (§6.4): finalistler + B0 × s4–s13 (taze seed)."), a)


def cmd_c4_yeniden(a):
    import k4_karar as KR

    _c4_on_kosul(kuru=False)
    kol, _ = KR.c4_kol_bul(a.varyant)
    if kol not in ("A3", "A3s", "B0", "m04"):
        raise SystemExit(f"HATA: {a.varyant} Ç4 A3'/A3'-soğuk/B0/m04 varyantı değil (B2' yeniden koşumu sürücüden)")
    ad = a.ad or f"c4-yeniden-{a.varyant}-s{a.seed}"
    _kuyruk_yazilabilir(ad, a.zorla or a.kuru)
    E, tb, tar, dg = _c4_tablo_tar()
    key = KR.c4_anahtar(a.varyant)
    h = ((tb.get(key) or {}).get("seedler") or {}).get(a.seed) or {"durum": "EKSIK"}
    if h["durum"] != "ARIZA_1":
        raise SystemExit(f"HATA: {a.varyant}/s{a.seed} durumu {h['durum']} — yeniden koşum yalnız ARIZA_1 için (bir kez)")
    if kol == "m04":
        r = _kayit()["politikalar"][O.M04_C4_VARYANT]
        x = _c4_satir(O.M04_C4_VARYANT, a.seed, "Yeniden koşum (1. teknik arıza, §6.2(c))", aug=O.WS / r["yol"],
                      ek_aug=True, hipotez="m04")
    else:
        x = _c4_kayit_satiri(a.varyant, a.seed, "Yeniden koşum (1. teknik arıza, §6.2(c))")
    return _c4_yaz(ad, [x, O.mekanik_kapi_satiri(ad, 3)], O.beklenti_c4(ad, 1, f"Ç4 yeniden {a.varyant}/s{a.seed}."), a)


class _KuruOrtamC4:
    """--kuru (Ç4): politika kaydı ve B2' durum dizini GEÇİCİ kopyaya yönlendirilir; çıkışta silinir."""

    def __enter__(self):
        import shutil
        import tempfile

        self.td = Path(tempfile.mkdtemp(prefix="k4_c4_kuru_"))
        self.eski = (O.POLITIKA_KAYDI, O.B2_C4_DIZINI)
        kopya = self.td / "k4_politikalar.json"
        shutil.copy(O.POLITIKA_KAYDI, kopya)
        b2 = self.td / "B2_tune_c4"
        if O.B2_C4_DIZINI.exists():
            shutil.copytree(O.B2_C4_DIZINI, b2)
        O.POLITIKA_KAYDI, O.B2_C4_DIZINI = kopya, b2
        return self

    def __exit__(self, *exc):
        import shutil

        O.POLITIKA_KAYDI, O.B2_C4_DIZINI = self.eski
        shutil.rmtree(self.td, ignore_errors=True)
        return False


C4_KOMUTLAR = {"c4-duman": cmd_c4_duman, "c4-p0": cmd_c4_p0, "c4-r-yenile": cmd_c4_r_yenile, "c4-tur": cmd_c4_tur,
               "c4-soguk-tur": cmd_c4_tur, "c4-dogrulama": cmd_c4_dogrulama, "c4-final": cmd_c4_final,
               "c4-yeniden": cmd_c4_yeniden}


def c4_ayristirici_ekle(sp):
    for ad, vars_ad in (("c4-duman", "c4-duman"), ("c4-p0", "c4-p0"), ("c4-r-yenile", "c4-r-yenile"),
                        ("c4-dogrulama", "c4-dogrulama"), ("c4-final", "c4-final")):
        x = sp.add_parser(ad)
        x.add_argument("--ad", default=vars_ad)
        x.add_argument("--zorla", action="store_true")
        x.add_argument("--kuru", action="store_true")
    for ad in ("c4-tur", "c4-soguk-tur"):
        x = sp.add_parser(ad, help="Ç4 tur 1–6 (A3' + B2' / A3'-soğuk; Ek F §5.1, §8.4)")
        x.add_argument("--tur", type=int, choices=list(range(1, O.C4_TUR_SAYISI + 1)), required=True)
        x.add_argument("--ad", default=None)
        x.add_argument("--zorla", action="store_true")
        x.add_argument("--kuru", action="store_true")
    x = sp.add_parser("c4-yeniden")
    x.add_argument("--varyant", required=True)
    x.add_argument("--seed", type=int, required=True)
    x.add_argument("--ad", default=None)
    x.add_argument("--zorla", action="store_true")
    x.add_argument("--kuru", action="store_true")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("b1-kaydet")
    for ad in ("duman", "tur1"):
        x = sp.add_parser(ad)
        x.add_argument("--zorla", action="store_true")
    x = sp.add_parser("tur2")
    x.add_argument("--mod", choices=["A", "B"], help="yoksa k4-tur2a (iki modun kesişimi, mod kararı öncesi)")
    x.add_argument("--zorla", action="store_true")
    x = sp.add_parser("kosullu", help="tur 3 (H08) / tur 4 (H09): k4_karar.py h08|h09 sonrası")
    x.add_argument("--tur", type=int, choices=[3, 4], required=True)
    x.add_argument("--mod", choices=["A", "B"], required=True)
    x.add_argument("--zorla", action="store_true")
    x = sp.add_parser("tam", help="§4.3(3)/§6.4 ajan finalisti × 3 + Ek A3 rakip finalistleri × 1, TAM rejim")
    x.add_argument("--ad", default="k4-tam")
    x.add_argument("--zorla", action="store_true")
    for ad, varsayilan in (("dogrulama", "k4-tur5"), ("e1", "k4-e1")):
        x = sp.add_parser(ad)
        x.add_argument("--mod", choices=["A", "B"], required=True)
        x.add_argument("--ad", default=varsayilan)
        x.add_argument("--zorla", action="store_true")
    # (Ç2, Ek C — deney-gelistirici, 2026-10-10)
    x = sp.add_parser("d2k-p0", help="Ek C §2 P0: B0 d2k s1–s5")
    x.add_argument("--ad", default="k4-d2k-p0")
    x.add_argument("--zorla", action="store_true")
    x.add_argument("--kuru", action="store_true")
    sp.add_parser("d2k-kaydet", help="Ç2 ajan/B1 politika kayıtları (Ç1 dosyaları, aynı sha256)")
    x = sp.add_parser("d2k-tur", help="Ç2 tur 1–4 (Ç1 Mod B takvimi; B2 sürücüden)")
    x.add_argument("--tur", type=int, choices=[1, 2, 3, 4], required=True)
    x.add_argument("--ad", default=None, help="vars. k4-d2k-tur<N>")
    x.add_argument("--zorla", action="store_true")
    x.add_argument("--kuru", action="store_true")
    for ad, varsayilan in (("d2k-dogrulama", "k4-d2k-dogrulama"), ("d2k-e1", "k4-d2k-e1")):
        x = sp.add_parser(ad)
        x.add_argument("--ad", default=varsayilan)
        x.add_argument("--zorla", action="store_true")
        x.add_argument("--kuru", action="store_true")
    # (Ç3, Ek E — deney-gelistirici, 2026-10-11)
    x = sp.add_parser("d2kb-p0", help="Ek E §2 P0: B0 d2kb s1–s5")
    x.add_argument("--ad", default="k4-d2kb-p0")
    x.add_argument("--zorla", action="store_true")
    x.add_argument("--kuru", action="store_true")
    sp.add_parser("d2kb-kaydet", help="Ç3 B1 k06–k11 politika kayıtları (Ek E §3.3)")
    x = sp.add_parser("d2kb-tur", help="Ç3 tur 1–6 (A3 + B1 + B2, Ek E §3)")
    x.add_argument("--tur", type=int, choices=list(range(1, O.D2KB_TUR_SAYISI + 1)), required=True)
    x.add_argument("--ad", default=None, help="vars. k4-d2kb-tur<N>")
    x.add_argument("--zorla", action="store_true")
    x.add_argument("--kuru", action="store_true")
    for ad, varsayilan in (("d2kb-dogrulama", "k4-d2kb-dogrulama"), ("d2kb-e1", "k4-d2kb-e1")):
        x = sp.add_parser(ad)
        x.add_argument("--ad", default=varsayilan)
        x.add_argument("--zorla", action="store_true")
        x.add_argument("--kuru", action="store_true")
    x = sp.add_parser("d2kb-yeniden", help="A3/B1 tek teknik arıza → aynı politika aynı seed bir kez (§4.1(c))")
    x.add_argument("--varyant", required=True)
    x.add_argument("--seed", type=int, required=True)
    x.add_argument("--ad", default=None)
    x.add_argument("--zorla", action="store_true")
    x.add_argument("--kuru", action="store_true")
    c4_ayristirici_ekle(sp)  # (Ç4, Ek F §7 — deney-gelistirici, 2026-10-12)
    a = ap.parse_args(argv)
    if a.cmd in C4_KOMUTLAR:
        if getattr(a, "kuru", False):
            with _KuruOrtamC4():
                return C4_KOMUTLAR[a.cmd](a)
        return C4_KOMUTLAR[a.cmd](a)
    d2kb = {"d2kb-p0": cmd_d2kb_p0, "d2kb-kaydet": cmd_d2kb_kaydet, "d2kb-tur": cmd_d2kb_tur,
            "d2kb-dogrulama": cmd_d2kb_dogrulama, "d2kb-e1": cmd_d2kb_e1, "d2kb-yeniden": cmd_d2kb_yeniden}
    if a.cmd in d2kb:
        if getattr(a, "kuru", False):
            with _KuruOrtamD2kb():
                return d2kb[a.cmd](a)
        return d2kb[a.cmd](a)
    d2k = {"d2k-p0": cmd_d2k_p0, "d2k-kaydet": cmd_d2k_kaydet, "d2k-tur": cmd_d2k_tur,
           "d2k-dogrulama": cmd_d2k_dogrulama, "d2k-e1": cmd_d2k_e1}
    if a.cmd in d2k:
        if getattr(a, "kuru", False):
            with _KuruOrtam():
                return d2k[a.cmd](a)
        return d2k[a.cmd](a)
    if a.cmd == "b1-kaydet":
        print(b1_kaydet())
        return 0
    return {"duman": cmd_duman, "tur1": cmd_tur1, "tur2": cmd_tur2, "kosullu": cmd_kosullu, "dogrulama": cmd_dogrulama, "e1": cmd_e1, "tam": cmd_tam}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
