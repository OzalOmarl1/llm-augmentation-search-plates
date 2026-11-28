# -*- coding: utf-8 -*-
"""
k4_mekanik_kapi.py — K4 koşumlarının MEKANİK kapısı (protokol §11.6 + §10 denetimi). CPU, saniyeler.
(makale için sonradan eklendi — deney-gelistirici, K4b)

Her K4 koşumu için (P sınıfı, sonuc-tahlili §6):
  M1  rc = 0 (kosum.py damgası)                       M2  zorunlu metrikler var ve sonlu (NaN/Inf yok)
  M3  val_mAP50 ≥ 0.5 (§11.6)                         M4  politika dosyası kayıtlı sha256 ile aynı (ön-kayıttan sonra değişmedi)
  M5  {RUN_DIR}/ek_aug.json: politikada etkin grup varsa VAR ve "etkin" listesi politikanınkiyle AYNI;
      etkin grup yoksa --ek-aug verilmemiş ve ek_aug.json YOK
  M6  plasebo: val_mAP50_95 aynı seed'deki B0 koşumuyla bit-bit aynı değil (B0 dışı kollar)
  M7  §10: metrics.json'da test_/onay_ önekli anahtar yok; komutta onay_ / KILITLI_ / test_ dilimi yok
  M8  (YALNIZ d2k rejimi; Ç2, Ek C §1 — deney-gelistirici, 2026-10-10) {RUN_DIR}/alt_kume.json var, n = 2000,
      alt_kume_seed = 0 ve liste sha256'sı referansla (ilk B0 d2k koşumunun alt kümesi) AYNI → bütün kollar aynı 2k
      (Ç3 d2kb rejimi; Ek E §1 — deney-gelistirici, 2026-10-11) aynı denetim alt_kume_seed = 1 ve referans = ilk B0
      d2kb koşumu; EK OLARAK sha256 Ç2 (d2k) referansından FARKLI olmalı (Ç3 yeni veri, Ek E §0)
  M9  (YALNIZ Ç4: rejim c4 ya da c4_duman_* varyantı; Ek F §7.1/§7.3 — deney-gelistirici, 2026-10-12) 5 S_genis
      dilimi + val anahtarı var; harici_ anahtarı ve komutta HARİCİ yolu yok; args.yaml close_mosaic/flipud/bgr/
      cutmix/copy_paste = politika; stdout.log'da close_mosaic olayı epoch (epochs − close_mosaic)'ta; c4 eğitim
      listesi = proxy_train_s0 (sha 7016b7c1…5bb5), duman alt kümesi n=2000/tohum 0. Ç1–Ç3 koşumlarına UYGULANMAZ.

Kullanım:
  python scripts/k4_mekanik_kapi.py --kuyruk k4-tur1 [--run-dir {RUN_DIR}]   # kuyruk satırı olarak (son aşama)
  python scripts/k4_mekanik_kapi.py --run <run_id> [...]                     # tek koşum
Çıkış: 0 GEÇTİ · 2 İHLAL · 3 veri yok. Rapor: sonuclar/k4-mekanik-<kuyruk>.md; --run-dir verilirse
{RUN_DIR}/metrics.json = {"mekanik_kontrol": n, "mekanik_ihlal": m} (kosum.py rc=99 sözleşmesi).
"""
from __future__ import annotations

import argparse
import functools
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import k4_ortak as O  # noqa: E402

MAP50_KAPI = 0.5
DENETIM_DISI_VARYANTLAR = {"k4_mekanik_kapi", "c4_p0_olcek"}  # (Ç4) P0 GPU değerlendirme satırı eğitim değildir


def _politika_yolu(k: dict) -> Path | None:
    a = k.get("aug_json")
    if not a:
        return None
    p = Path(a)
    return p if p.is_absolute() else (O.WS / p)


def kosum_denetle(k: dict, kayit: dict | None = None, b0_degerleri: dict | None = None, rol: str = "sef",
                  alt_kume_ref: str | None = None, alt_kume_ref_d2k: str | None = None) -> list[str]:
    """Tek koşum kaydı (k4_ortak.kosum_oku) → ihlal listesi (boş = geçti). kayit: varyantlar/k4_politikalar.json.
    b0_degerleri: {(rejim, seed): val_mAP50_95} plasebo denetimi için. alt_kume_ref: koşumun rejimine ait alt küme
    sha256'sı (d2k → ilk B0 d2k; d2kb → ilk B0 d2kb) (M8). alt_kume_ref_d2k: YALNIZ d2kb'de, Ç2 alt kümesi (farklı olmalı)."""
    ihlal = []
    if k.get("rejim") == "d2k":
        ihlal += d2k_alt_kume_denetle(k, alt_kume_ref)
    elif k.get("rejim") == "d2kb":  # (Ç3, Ek E §1)
        ihlal += d2kb_alt_kume_denetle(k, alt_kume_ref, alt_kume_ref_d2k)
    elif c4_kosumu_mu(k):  # (Ç4, Ek F §7.3 — deney-gelistirici, 2026-10-12) M9
        ihlal += c4_denetle(k)
    ok, neden = O.basarili_mi(k)
    if not ok:
        ihlal.append(f"M1/M2 teknik: {neden}")
    m = k.get("metrics") or {}
    if O.sonlu(m.get("val_mAP50")) and m["val_mAP50"] < MAP50_KAPI:
        ihlal.append(f"M3 val_mAP50={m['val_mAP50']:.4f} < {MAP50_KAPI}")
    sizinti = [x for x in m if x.lower().startswith(("test_", "onay_"))]
    if sizinti:
        ihlal.append(f"M7 metrics.json'da yasak anahtar: {sizinti}")
    el = O._arg(k.get("komut") or [], "--eval-listeler") or ""
    if "onay_" in el.lower() or "kilitli_" in el.lower() or any(
            p.split("=", 1)[0].lower().startswith("test") for p in el.split(",") if p):
        ihlal.append(f"M7 --eval-listeler onay/test dilimi içeriyor: {el}")
    pyol = _politika_yolu(k)
    rd = Path(k["rd"])
    ekj = rd / "ek_aug.json"
    if pyol is None:
        if k.get("ek_aug"):
            ihlal.append("M5 --ek-aug verilmiş ama --aug-json yok")
        if ekj.exists():
            ihlal.append("M5 politika yok ama ek_aug.json var")
    else:
        if not pyol.exists():
            ihlal.append(f"M4 politika dosyası yok: {pyol}")
        else:
            pol = json.loads(pyol.read_text(encoding="utf-8"))
            sha = O.sha256_dosya(pyol)
            if kayit is not None:
                r = (kayit.get("politikalar") or {}).get(k["varyant"]) or (kayit.get("politikalar") or {}).get(
                    _kayit_anahtari(k["varyant"]))
                if r is None:
                    ihlal.append(f"M4 varyant {k['varyant']} politika kaydında yok")
                elif r["sha256"] != sha:
                    ihlal.append(f"M4 politika sha256 kayıttakinden farklı ({sha[:12]}… ≠ {r['sha256'][:12]}…)")
            beklenen = O.politika_beklenen_etkin(pol)
            if beklenen:
                if not k.get("ek_aug"):
                    ihlal.append(f"M5 politikada etkin grup {beklenen} var ama --ek-aug verilmemiş")
                if not ekj.exists():
                    ihlal.append("M5 ek_aug.json yok (eklenti çağrılmadı)")
                else:
                    kayitlar = json.loads(ekj.read_text(encoding="utf-8"))
                    par = [x for x in kayitlar if x.get("tur") == "ek_aug_param"]
                    don = [x for x in kayitlar if x.get("tur") == "donusum"]
                    if not par:
                        ihlal.append("M5 ek_aug.json'da ek_aug_param kaydı yok")
                    elif par[-1].get("etkin") != beklenen:
                        ihlal.append(f"M5 etkin {par[-1].get('etkin')} ≠ politika {beklenen}")
                    if not don:
                        ihlal.append("M5 ek_aug.json'da dönüşüm eklenme kaydı yok (zincire girmedi)")
            else:
                if k.get("ek_aug") and ekj.exists():
                    kayitlar = json.loads(ekj.read_text(encoding="utf-8"))
                    par = [x for x in kayitlar if x.get("tur") == "ek_aug_param"]
                    if par and par[-1].get("etkin"):
                        ihlal.append(f"M5 politika etkin grup içermiyor ama kayıt {par[-1].get('etkin')}")
    if b0_degerleri is not None and not b0_mu(k["varyant"]) and O.sonlu(m.get("val_mAP50_95")):
        for b0 in b0_degerleri.get((k["rejim"], k["seed"]), ()):
            if abs(b0 - m["val_mAP50_95"]) < 1e-12:
                ihlal.append(f"M6 plasebo: val_mAP50_95 aynı seed'deki B0 ile bit-bit aynı ({b0})")
                break
    return ihlal


def d2k_alt_kume_denetle(k: dict, ref: str | None) -> list[str]:
    """M8 (Ç2, Ek C §1): d2k koşumu proxy_train_s0'dan seed-0'lı AYNI 2000 görüntüyle mi eğitildi."""
    p = Path(k["rd"]) / "alt_kume.json"
    if not p.exists():
        return ["M8 d2k: alt_kume.json yok (--fraction uygulanmadı?)"]
    a = O.guvenli_oku_json(p, "sef")
    out = []
    if int(a.get("n", -1)) != 2000 or int(a.get("alt_kume_seed", -1)) != 0:
        out.append(f"M8 d2k: alt küme n={a.get('n')} seed={a.get('alt_kume_seed')} (beklenen 2000/0)")
    if ref is not None and a.get("sha256") != ref:
        out.append(f"M8 d2k: alt küme sha256 {str(a.get('sha256'))[:12]}… ≠ referans {ref[:12]}… (kollar farklı veri)")
    return out


def d2k_alt_kume_ref(runs=O.RUNS, rol="sef") -> str | None:
    """M8 referansı: başlangıç sırasıyla ilk başarılı B0 d2k koşumunun alt_kume.json sha256'sı (yoksa None)."""
    for k in O.kosumlari_tara(runs, rol, lambda k: k["varyant"] == O.B0_D2K_VARYANT and k["rejim"] == "d2k"):
        p = Path(k["rd"]) / "alt_kume.json"
        if O.basarili_mi(k)[0] and p.exists():
            return O.guvenli_oku_json(p, rol).get("sha256")
    return None


def d2kb_alt_kume_denetle(k: dict, ref: str | None, ref_d2k: str | None) -> list[str]:
    """M8 (Ç3, Ek E §1): d2kb koşumu proxy_train_s0'dan seed-1'li AYNI 2000 görüntüyle mi eğitildi ve bu alt küme
    Ç2'ninkinden (seed 0) FARKLI mı. ref_d2k None ise (Ç2 koşumu yok) yalnız fark denetimi atlanır."""
    p = Path(k["rd"]) / "alt_kume.json"
    if not p.exists():
        return ["M8 d2kb: alt_kume.json yok (--fraction uygulanmadı?)"]
    a = O.guvenli_oku_json(p, "sef")
    out = []
    if int(a.get("n", -1)) != 2000 or int(a.get("alt_kume_seed", -1)) != O.D2KB_ALT_KUME_SEED:
        out.append(f"M8 d2kb: alt küme n={a.get('n')} seed={a.get('alt_kume_seed')} (beklenen 2000/"
                   f"{O.D2KB_ALT_KUME_SEED})")
    if ref is not None and a.get("sha256") != ref:
        out.append(f"M8 d2kb: alt küme sha256 {str(a.get('sha256'))[:12]}… ≠ referans {ref[:12]}… (kollar farklı veri)")
    if ref_d2k is not None and a.get("sha256") == ref_d2k:
        out.append(f"M8 d2kb: alt küme sha256 Ç2 (d2k) alt kümesiyle AYNI ({ref_d2k[:12]}…) — Ek E §0 yeni veri ihlali")
    return out


def d2kb_alt_kume_ref(runs=O.RUNS, rol="sef") -> str | None:
    """M8 referansı (Ç3): başlangıç sırasıyla ilk başarılı B0 d2kb koşumunun alt_kume.json sha256'sı (yoksa None)."""
    for k in O.kosumlari_tara(runs, rol, lambda k: k["varyant"] == O.B0_D2KB_VARYANT and k["rejim"] == "d2kb"):
        p = Path(k["rd"]) / "alt_kume.json"
        if O.basarili_mi(k)[0] and p.exists():
            return O.guvenli_oku_json(p, rol).get("sha256")
    return None


# ───────────── M9 (Ç4, Ek F §7.1 D1 / §7.3 — deney-gelistirici, 2026-10-12) ─────────────
_KAPANIS_RE = "Closing dataloader mosaic"


def c4_kosumu_mu(k: dict) -> bool:
    return k.get("rejim") == "c4" or str(k.get("varyant", "")).startswith(O.C4_DUMAN_ONEK)


def kapanis_epoch(stdout: str) -> list[int]:
    """ultralytics günlüğünde 'Closing dataloader mosaic' olaylarının 0-tabanlı epoch'ları: olaydan sonraki ilk
    ilerleme satırı 'N/E' → N−1 (trainer.py: kapanış epoch'un başında, ilerleme çubuğundan önce)."""
    import re

    satir = stdout.replace("\r", "\n").splitlines()
    out = []
    for i, s in enumerate(satir):
        if _KAPANIS_RE in s:
            for t in satir[i + 1:i + 40]:
                m = re.search(r"(?:^|\s|\x1b\[K)\s*(\d+)/(\d+)\s+\S+G?\s", t)
                if m:
                    out.append(int(m.group(1)) - 1)
                    break
            else:
                out.append(-1)
    return out


def _politika_yerel(k: dict) -> dict:
    """Koşumun politika dosyasından uzay/3'e özgü 5 yerel anahtarın beklenen değeri (dosyada yoksa / politika yoksa
    ultralytics varsayılanı = default.yaml.snapshot)."""
    import yaml

    snap = yaml.safe_load((O.WS / "rakip" / "default.yaml.snapshot").read_text(encoding="utf-8"))
    bek = {x: snap[x] for x in ("flipud", "bgr", "cutmix", "copy_paste", "close_mosaic")}
    pyol = _politika_yolu(k)
    if pyol is not None and pyol.exists():
        pol = json.loads(pyol.read_text(encoding="utf-8"))
        bek.update({x: pol[x] for x in bek if x in pol})
    return bek


@functools.lru_cache(maxsize=256)
def _harici_komut_denetle(data, val_liste, eval_listeler) -> tuple:
    """Komuttaki --data / --val-liste / --eval-listeler için HARİCİ kilidi (harici_kilit → rakip_kos.harici_nedeni +
    parametrik katman). Aynı argüman üçlüsü bir süreçte bir kez taranır (liste içerikleri büyük)."""
    out = []
    try:
        import harici_kilit as HK
    except ImportError:
        return ("M9 harici_kilit modülü yok — HARİCİ yol denetimi yapılamadı",)
    for ad, deger in (("--data", data), ("--val-liste", val_liste)):
        if deger and HK.harici_nedeni("", deger):
            out.append(f"M9 {ad} HARİCİ kaynağı: {deger}")
    for parca in str(eval_listeler or "").split(","):
        if "=" in parca:
            ad, yol = parca.split("=", 1)
            n = HK.harici_nedeni(ad, yol)
            if n:
                out.append(f"M9 --eval-listeler HARİCİ dilimi: {n}")
    return tuple(out)


def c4_denetle(k: dict) -> list[str]:
    """M9: (a) 5 S_genis dilimi (+ val) mAP50_95/mAP50 anahtarı var ve sonlu; (b) metrics.json'da harici_ anahtarı yok,
    komutta HARİCİ yolu yok (harici_kilit); (c) ul/train/args.yaml close_mosaic/flipud/bgr/cutmix/copy_paste =
    politika; (d) stdout.log'da close_mosaic olayı epoch (epochs − close_mosaic)'ta (close_mosaic 0 → olay yok);
    (e) eğitim listesi: c4 → proxy_train_s0 (sha 7016b7c1…5bb5); c4 duman → alt_kume.json n=2000, tohum 0."""
    import yaml

    out = []
    m = k.get("metrics") or {}
    rd = Path(k["rd"])
    if k.get("bitti") and k.get("rc") == 0:
        eksik = [f"{d}_{x}" for d in ("val",) + O.C4_DILIMLER for x in ("mAP50_95", "mAP50")
                 if not O.sonlu(m.get(f"{d}_{x}"))]
        if eksik:
            out.append(f"M9 dilim anahtarı yok/sonlu değil: {eksik}")
    har = [x for x in m if str(x).lower().startswith("harici_")]
    if har:
        out.append(f"M9 metrics.json'da harici_ anahtarı: {har}")
    komut = k.get("komut") or []
    out += list(_harici_komut_denetle(O._arg(komut, "--data"), O._arg(komut, "--val-liste"),
                                      O._arg(komut, "--eval-listeler")))
    if not (k.get("bitti") and k.get("rc") == 0):
        return out
    ay = rd / "ul" / "train" / "args.yaml"
    if not ay.exists():
        out.append("M9 ul/train/args.yaml yok")
        return out
    args = yaml.safe_load(ay.read_text(encoding="utf-8")) or {}
    bek = _politika_yerel(k)
    for x, v in bek.items():
        g = args.get(x)
        if g is None or (x == "close_mosaic" and int(g) != int(v)) or abs(float(g) - float(v)) > 1e-12:
            out.append(f"M9 args.yaml {x}={g!r} ≠ politika {v!r}")
    so = rd / "stdout.log"
    if not so.exists():
        out.append("M9 stdout.log yok — close_mosaic olayı doğrulanamadı")
    else:
        ep = int(args.get("epochs", 0))
        cm = int(bek["close_mosaic"])
        olay = kapanis_epoch(so.read_text(encoding="utf-8", errors="replace"))
        beklenen = [] if cm == 0 else [max(0, ep - cm)]
        if olay != beklenen:
            out.append(f"M9 close_mosaic olayı epoch {olay} ≠ beklenen {beklenen} (epochs {ep}, close_mosaic {cm})")
    if k.get("rejim") == "c4":
        dk = rd / "data_kos.yaml"
        if not dk.exists():
            out.append("M9 data_kos.yaml yok")
        else:
            tr = (yaml.safe_load(dk.read_text(encoding="utf-8")) or {}).get("train")
            tp = Path(str(tr)) if tr else None
            if tp is None or not tp.exists():
                out.append(f"M9 eğitim listesi yok: {tr}")
            elif O.sha256_dosya(tp) != O.PROXY_TRAIN_S0_SHA256:
                out.append(f"M9 eğitim listesi sha256 ≠ proxy_train_s0 ({O.PROXY_TRAIN_S0_SHA256[:8]}…)")
    else:
        p = rd / "alt_kume.json"
        a = O.guvenli_oku_json(p, "sef") if p.exists() else {}
        if int(a.get("n", -1)) != 2000 or int(a.get("alt_kume_seed", -1)) != 0:
            out.append(f"M9 duman alt küme n={a.get('n')} seed={a.get('alt_kume_seed')} (beklenen 2000/0)")
    return out


def alt_kume_refleri(rejim: str, runs=O.RUNS, rol="sef") -> dict:
    """kosum_denetle'ye verilecek M8 anahtar sözcükleri (rejime göre)."""
    if rejim == "d2k":
        return {"alt_kume_ref": d2k_alt_kume_ref(runs, rol)}
    if rejim == "d2kb":
        return {"alt_kume_ref": d2kb_alt_kume_ref(runs, rol), "alt_kume_ref_d2k": d2k_alt_kume_ref(runs, rol)}
    return {}


def _kayit_anahtari(varyant: str) -> str:
    """Duman varyantları (k4_duman_<v>) kayıtta asıl varyant adıyla tutulur."""
    return varyant[len("k4_duman_"):] if varyant.startswith("k4_duman_") else varyant


def b0_mu(varyant) -> bool:
    return str(varyant).startswith(("baseline", "k4_duman_B0"))


def b0_degerleri_topla(runs=O.RUNS, rol="sef") -> dict:
    """{(rejim, seed): [val_mAP50_95, ...]} — bütün başarılı B0 koşumları (plasebo karşılaştırması)."""
    out: dict = {}
    for k in O.kosumlari_tara(runs, rol, lambda k: b0_mu(k["varyant"])):
        ok, _ = O.basarili_mi(k)
        if ok:
            out.setdefault((k["rejim"], k["seed"]), []).append(float(k["metrics"]["val_mAP50_95"]))
    return out


def kuyruk_denetle(kuyruk: str, runs=O.RUNS, kayit=None, rol="sef") -> tuple[list[dict], dict]:
    kayit = kayit if kayit is not None else (json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8"))
                                              if O.POLITIKA_KAYDI.exists() else None)
    b0 = b0_degerleri_topla(runs, rol)
    K = O.kosumlari_tara(runs, rol, lambda k: k["kuyruk"] == kuyruk and k["varyant"] not in DENETIM_DISI_VARYANTLAR)
    ref = d2k_alt_kume_ref(runs, rol) if any(k["rejim"] == "d2k" for k in K) else None  # (Ç2, Ek C) M8
    refb = (alt_kume_refleri("d2kb", runs, rol) if any(k["rejim"] == "d2kb" for k in K) else {})  # (Ç3, Ek E) M8

    def _ref(k):
        return refb if k["rejim"] == "d2kb" else {"alt_kume_ref": ref}
    sonuc = [{"run_id": k["run_id"], "varyant": k["varyant"], "seed": k["seed"], "rejim": k["rejim"],
              "ihlal": kosum_denetle(k, kayit, b0, rol, **_ref(k))} for k in K]
    return sonuc, {"kontrol": len(sonuc), "ihlal": sum(1 for s in sonuc if s["ihlal"])}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--kuyruk")
    g.add_argument("--run")
    ap.add_argument("--run-dir", default=None, help="kuyruk satırı olarak koşulunca {RUN_DIR}")
    ap.add_argument("--runs", default=str(O.RUNS))
    a = ap.parse_args(argv)
    runs = Path(a.runs)
    if a.kuyruk:
        sonuc, ozet = kuyruk_denetle(a.kuyruk, runs)
        ad = a.kuyruk
    else:
        k = O.kosum_oku(runs / a.run)
        kayit = json.loads(O.POLITIKA_KAYDI.read_text(encoding="utf-8")) if O.POLITIKA_KAYDI.exists() else None
        sonuc = [{"run_id": k["run_id"], "varyant": k["varyant"], "seed": k["seed"], "rejim": k["rejim"],
                  "ihlal": kosum_denetle(k, kayit, b0_degerleri_topla(runs))}]
        ozet = {"kontrol": 1, "ihlal": int(bool(sonuc[0]["ihlal"]))}
        ad = a.run
    L = [f"# K4 mekanik kapı — `{ad}` → **{'İHLAL' if ozet['ihlal'] else ('GEÇTİ' if sonuc else 'VERİ YOK')}**",
         f"*{O.simdi()}* · {ozet['kontrol']} koşum · {ozet['ihlal']} ihlalli", "",
         "| run_id | varyant | seed | rejim | sonuç |", "|---|---|---|---|---|"]
    for s in sonuc:
        L.append(f"| {s['run_id']} | {s['varyant']} | {s['seed']} | {s['rejim']} | "
                 f"{'; '.join(s['ihlal']) if s['ihlal'] else 'OK'} |")
    md = "\n".join(L) + "\n"
    rapor = O.SONUCLAR / f"k4-mekanik-{ad}.md"
    rapor.parent.mkdir(parents=True, exist_ok=True)
    rapor.write_text(md, encoding="utf-8")
    print(md)
    if a.run_dir:
        O.atomik_json(Path(a.run_dir) / "metrics.json", {"mekanik_kontrol": ozet["kontrol"],
                                                         "mekanik_ihlal": ozet["ihlal"], "rapor": str(rapor)})
    if not sonuc:
        return 3
    return 2 if ozet["ihlal"] else 0


if __name__ == "__main__":
    sys.exit(main())
