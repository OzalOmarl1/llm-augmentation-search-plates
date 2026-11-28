# -*- coding: utf-8 -*-
"""
harici_kilit.py — HARİCİ (CRPD) kilidinin ortak çağrı noktası (Ek F §11.2). (makale için sonradan eklendi —
deney-gelistirici, 2026-10-12)

Birincil kilit rakip_kos.py'dedir: `rakip_kos.harici_nedeni` (notlar/c4-harici-test-kilit-onerisi.md diff'i, şef
talimatıyla 2026-10-12'de uygulandı; --test-kilidi-ac HARİCİ'yi AÇMAZ). Bu modül onu SARAR ve isteğe bağlı PARAMETRİK
bir katman ekler (veri yolu sabit kodlanmaz): JSON {"kokler": [yol, ...], "adlar": [ad, ...]} — `kokler` altındaki her
yol (WS'ye göreli ya da mutlak; 8.3 kısa/uzun biçim fark etmez) ve `adlar` ile başlayan her yol bileşeni REDDEDİLİR.
Tanım kaynağı: argüman `tanim` → ortam değişkeni HARICI_KILIT_JSON → data/splits/harici_kilit.json (yoksa boş).
Sabit kurallar: dilim adı / yol bileşeni 'harici' ya da 'kilitli_harici' ile başlıyorsa RED.
Kullananlar: k4_mekanik_kapi.py M9 (Ç4 koşum komutlarında HARİCİ yolu yok), harici_degerlendir.py kuru (D3) denetimi.
HARİCİ'ye model YALNIZ `scripts/harici_degerlendir.py degerlendir --ac` ile, dondurmadan sonra, BİR KEZ uygulanır.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

WS = Path(__file__).resolve().parents[1]
VARSAYILAN_TANIM = WS / "data" / "splits" / "harici_kilit.json"
_SON_BILESEN = 4
IMG_UZANTI = {"bmp", "dng", "jpeg", "jpg", "mpo", "png", "tif", "tiff", "webp"}


def tanim_oku(yol=None) -> dict:
    """Kilit tanımı: argüman → HARICI_KILIT_JSON → data/splits/harici_kilit.json → boş."""
    if isinstance(yol, dict):
        d = dict(yol)
    else:
        p = Path(yol) if yol else (Path(os.environ["HARICI_KILIT_JSON"]) if os.environ.get("HARICI_KILIT_JSON")
                                   else VARSAYILAN_TANIM)
        d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    d.setdefault("kokler", [])
    d.setdefault("adlar", [])
    return d


def _kanonik(p) -> str:
    """Karşılaştırma için tek biçim: var olan yol → realpath (Windows 8.3 kısa adı uzun ada açılır); yoksa abspath.
    Küçük harf, '/' ayraç."""
    q = Path(p)
    if not q.is_absolute():
        q = WS / q
    try:
        s = os.path.realpath(q) if q.exists() else os.path.abspath(q)
    except OSError:
        s = os.path.abspath(q)
    return s.replace("\\", "/").rstrip("/").lower()


def _kokler(tanim: dict) -> list[str]:
    return [_kanonik(k) for k in tanim.get("kokler", [])]


def _yol_harici_mi(s: str, tanim: dict, kokler: list[str]) -> str | None:
    s = str(s).strip()
    if not s:
        return None
    parcalar = [x for x in s.replace("\\", "/").lower().split("/") if x and x != "."][-_SON_BILESEN:]
    adlar = [a.lower() for a in tanim.get("adlar", [])]
    for x in parcalar:
        kok = x.rsplit(".", 1)[0]
        if x.startswith("harici") or x.startswith("kilitli_harici"):
            return f"'{x}' bileşeni (harici*): {s}"
        for a in adlar:
            if x.startswith(a) or kok.startswith(a) or x.startswith("kilitli_" + a):
                return f"'{x}' bileşeni HARİCİ adı '{a}' ile başlıyor: {s}"
    if kokler:
        k = _kanonik(s)
        for r in kokler:
            if k == r or k.startswith(r + "/"):
                return f"HARİCİ kökü altında ({r}): {s}"
    return None


def _liste_satirlari(p: Path, n: int | None = None) -> list[str]:
    if p.is_dir():
        out = []
        for q in p.rglob("*.*"):
            if q.suffix[1:].lower() in IMG_UZANTI:
                out.append(str(q))
                if n and len(out) >= n:
                    break
        return out
    if p.is_file() and p.suffix.lower() == ".txt":
        return p.read_text(encoding="utf-8", errors="replace").splitlines()
    return []


def harici_nedeni(ad: str, kaynak, tanim=None, _derinlik: int = 0) -> str | None:
    """HARİCİ kilidi nedeni (yoksa None). ad: dilim adı ('' olabilir); kaynak: yol ya da yol listesi (yaml/txt/dizin)."""
    if _derinlik == 0:  # birincil kilit: rakip_kos.harici_nedeni (CRPD desenleri; bayraktan bağımsız)
        import rakip_kos as RK

        L = [] if kaynak is None else (kaynak if isinstance(kaynak, list) else [kaynak])
        L = [Path(str(x)) if Path(str(x)).is_absolute() else WS / str(x) for x in L]
        n = RK.harici_nedeni(ad, L or None)
        if n:
            return f"rakip_kos HARİCİ kilidi: {n}"
    T = tanim_oku(tanim)
    kokler = _kokler(T)
    if ad and (ad.lower().startswith("harici") or ad.lower().startswith("kilitli_harici")
               or any(ad.lower().startswith(a.lower()) for a in T["adlar"])):
        return f"dilim adı '{ad}'"
    if kaynak is None:
        return None
    for k in (kaynak if isinstance(kaynak, list) else [kaynak]):
        n = _yol_harici_mi(str(k), T, kokler)
        if n:
            return n
        p = Path(str(k))
        if not p.is_absolute():
            p = WS / p
        if p.suffix.lower() in {".yaml", ".yml"} and p.is_file() and _derinlik < 3:
            import yaml

            d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            kok = d.get("path")
            kokp = (Path(kok) if kok and Path(kok).is_absolute() else (p.parent / kok if kok else p.parent))
            for alan in ("val", "train", "test"):
                if alan in d and d[alan]:
                    hedef = d[alan] if isinstance(d[alan], list) else [d[alan]]
                    hedef = [str(h) if Path(str(h)).is_absolute() else str(kokp / str(h)) for h in hedef]
                    n = harici_nedeni("", hedef, T, _derinlik + 1)
                    if n:
                        return f"{p.name} → {alan}: {n}"
            continue
        for satir in _liste_satirlari(p, n=500 if p.is_dir() else None):
            n = _yol_harici_mi(satir, T, kokler)
            if n:
                return f"{p.name} içeriği: {n}"
    return None


def rakip_kos_kancasi(data=None, val_liste=None, eval_listeler=None, tanim=None) -> None:
    """rakip_kos argümanları için tek çağrı (şef birleştirmesi için hazır): HARİCİ kaynağı varsa SystemExit."""
    for ad, yol in (("--data", data), ("--val-liste", val_liste)):
        if yol:
            n = harici_nedeni("", yol, tanim)
            if n:
                raise SystemExit(f"HATA (HARİCİ kilidi): {ad} HARİCİ kaynağına işaret ediyor — {n}. Eğitim/val asla "
                                 f"HARİCİ olamaz (Ek F §11).")
    for parca in str(eval_listeler or "").split(","):
        parca = parca.strip()
        if not parca:
            continue
        ad, _, yol = parca.partition("=")
        n = harici_nedeni(ad.strip(), yol.strip() or None, tanim)
        if n:
            raise SystemExit(f"HATA (HARİCİ kilidi): '{ad}' ({yol}) HARİCİ dilimi — {n}. HARİCİ yalnız "
                             f"harici_degerlendir.py degerlendir --ac ile (Ek F §11.3).")
