# -*- coding: utf-8 -*-
"""
rastgele_arama.py — B1 (rastgele arama, eşit bütçe) sürücüsü. KOŞTURMAZ; yalnız dosya üretir.

  python varyantlar/_ortak/rastgele_arama.py --n 8 --seed 0 --cikti varyantlar/B1_rastgele \
      [--kuyruk turB1] [--egitim-seed 0] [--proxy-yaml {PROXY_YAML}] \
      [--proxy-args "--epochs 15 --fraction 10000 --eval-listeler ..."] [--zaman-siniri-dk 60] [--kural '{...}'] \
      [--uzay arama_uzayi/1|arama_uzayi/2]   (varsayılan arama_uzayi/1 → eski çıktı bit-bit aynı)

Üretilenler (<cikti>/):
  politika_<k>.json    rakip_kos.py --aug-json'a DOĞRUDAN verilir: ultralytics-yerel anahtarlar + `_ek_aug`
                       (ek_aug_bozulum.py okur) + `_politika` (tam düz politika) + `_surum` + `_aciklama`
  komutlar.txt         her politika için bir `kuyruk.py ekle` satırı (bash; şef/yürütücü yer tutucuları
                       doldurup kuyruğa yazar). {RUN_DIR} kosum.py tarafından doldurulur; {PROXY_YAML} doldurulmalı.
  komutlar.json        aynı satırlar argv listesi olarak (programatik kullanım)
  rastgele_arama.json  manifest: argümanlar, örnekleme seed'i, uzay sürümü + sha256, politika özetleri

Örnekleme: random.Random(seed) ile arama_uzayi.rastgele_politika(r, surum=--uzay) ardışık n kez (bağımsız-uniform;
seed'le deterministik). --uzay arama_uzayi/2: 27 boyutun hepsi (uzay/1'in 21'i + alt_ornek/sis/dikey_olcek) örneklenir;
politika dosyası `_surum` ve `_ek_aug._surum` taşır, ek_aug_bozulum.py uzay/2 zincirini kurar. Eğitim seed'i (--egitim-seed) bütün politikalarda AYNI ve B0/B2/ajan proxy koşumlarıyla aynı
olmalıdır (tek değişken = politika).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import shlex
import sys
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BURASI = Path(__file__).resolve().parent
WS = BURASI.parents[1]
sys.path.insert(0, str(BURASI))

import arama_uzayi as AU  # noqa: E402

PY = WS / "env" / ".venv" / "Scripts" / "python.exe"
RAKIP_KOS = WS / "scripts" / "rakip_kos.py"
EK_AUG_MODUL = BURASI / "ek_aug_bozulum.py"
KUYRUK = WS.parents[1] / ".claude" / "skills" / "konudan-makale" / "scripts" / "kuyruk.py"


def _p(x: Path) -> str:
    return x.as_posix()


def politikalar_uret(n: int, seed: int, surum: str | None = None) -> list[dict]:
    r = random.Random(seed)
    return [AU.rastgele_politika(r, surum) for _ in range(n)]


def komut_argv(pol_yolu: Path, etkin_ek: bool, egitim_seed: int, proxy_yaml: str, proxy_args: list[str]) -> list[str]:
    k = [_p(PY), _p(RAKIP_KOS), "--data", proxy_yaml, "--seed", str(egitim_seed), "--run-dir", "{RUN_DIR}",
         "--aug-json", _p(pol_yolu)]
    if etkin_ek:
        k += ["--ek-aug", _p(EK_AUG_MODUL)]
    return k + proxy_args


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, required=True, help="proxy değerlendirme sayısı (= ajan bütçesi)")
    ap.add_argument("--seed", type=int, required=True, help="POLİTİKA örnekleme seed'i")
    ap.add_argument("--cikti", required=True, help="çıktı dizini (ör. varyantlar/B1_rastgele)")
    ap.add_argument("--kuyruk", default="turB1", help="kuyruk adı (kuyruk.py ekle <ad>)")
    ap.add_argument("--varyant-onek", default="B1_rs", help="varyant adı öneki → <onek>_k<NN>")
    ap.add_argument("--egitim-seed", type=int, default=0, help="eğitim seed'i (B0 proxy ile AYNI)")
    ap.add_argument("--proxy-yaml", default="{PROXY_YAML}", help="proxy data.yaml (vars. yer tutucu)")
    ap.add_argument("--proxy-args", default="", help="rakip_kos.py'ye ek proxy argümanları (tek dizge)")
    ap.add_argument("--asama", type=int, default=3)
    ap.add_argument("--hipotez", default="B1")
    ap.add_argument("--ebeveyn", default=None, help="B0 proxy run_id (varsa)")
    ap.add_argument("--zaman-siniri-dk", type=float, default=None)
    ap.add_argument("--kural", default=None, help="kosum.py erken durdurma kuralı JSON")
    ap.add_argument("--gpu-zorunlu", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--uzay", default=AU.SURUM, choices=list(AU.SURUMLER),
                    help="arama uzayı sürümü (vars. arama_uzayi/1; B1/B2/ajan AYNI sürümü kullanmalı)")
    a = ap.parse_args(argv)
    if a.n < 1:
        raise SystemExit("HATA: --n >= 1")

    cikti = Path(a.cikti)
    cikti = cikti if cikti.is_absolute() else (WS / cikti)
    cikti = cikti.resolve()
    cikti.mkdir(parents=True, exist_ok=True)
    proxy_args = shlex.split(a.proxy_args) if a.proxy_args else []
    for yasak in ("--aug-json", "--ek-aug", "--seed", "--data", "--run-dir"):
        if yasak in proxy_args:
            raise SystemExit(f"HATA: --proxy-args içinde {yasak} olamaz (sürücü yazar)")

    pols = politikalar_uret(a.n, a.seed, a.uzay)
    w = len(str(a.n - 1)) if a.n > 1 else 1
    w = max(w, 2)
    satirlar, argvler, ozet = [], [], []
    for k, pol in enumerate(pols):
        ad = f"{a.varyant_onek}_k{k:0{w}d}"
        pol_yolu = cikti / f"politika_{k:0{w}d}.json"
        icerik = AU.politika_dosyasi(pol, aciklama=f"B1 rastgele arama seed={a.seed} k={k}", surum=a.uzay)
        pol_yolu.write_text(json.dumps(icerik, ensure_ascii=False, indent=2), encoding="utf-8")
        etkin = AU.ek_aug_etkin(icerik["_ek_aug"])
        kom = komut_argv(pol_yolu, etkin, a.egitim_seed, a.proxy_yaml, proxy_args)
        ekle = [_p(PY), _p(KUYRUK), "--kok", _p(WS), "ekle", a.kuyruk, "--asama", str(a.asama),
                "--varyant", ad, "--seed", str(a.egitim_seed), "--hipotez", a.hipotez,
                "--etiket", f"B1 rastgele politika k={k} (orneklem seed={a.seed})"]
        if a.ebeveyn:
            ekle += ["--ebeveyn", a.ebeveyn]
        if a.gpu_zorunlu:
            ekle.append("--gpu-zorunlu")
        if a.zaman_siniri_dk is not None:
            ekle += ["--zaman-siniri-dk", f"{a.zaman_siniri_dk:g}"]
        if a.kural:
            ekle += ["--kural", a.kural]
        tam = ekle + ["--"] + kom
        argvler.append(tam)
        satirlar.append(" ".join(shlex.quote(x) for x in tam))
        ozet.append({"k": k, "varyant": ad, "dosya": pol_yolu.name, "ek_aug_etkin": etkin,
                     "ozet": AU.politika_ozeti(pol)})

    bas = ["# B1 rastgele arama — kuyruk.py ekle satırları (bash). KOŞTURULMADI.",
           f"# üretim {datetime.now().isoformat(timespec='seconds')} · n={a.n} · orneklem seed={a.seed} · "
           f"egitim seed={a.egitim_seed} · uzay {a.uzay}",
           "# {RUN_DIR}: kosum.py doldurur. {PROXY_YAML}: proxy data.yaml mutlak yolu ile DEĞİŞTİRİLMELİ "
           "(ya da --proxy-yaml ile yeniden üret)."]
    (cikti / "komutlar.txt").write_text("\n".join(bas + satirlar) + "\n", encoding="utf-8")
    (cikti / "komutlar.json").write_text(json.dumps(argvler, ensure_ascii=False, indent=1), encoding="utf-8")
    uzay_sha = hashlib.sha256((BURASI / "arama_uzayi.py").read_bytes()).hexdigest()
    man = {"olusturma": datetime.now().isoformat(timespec="seconds"), "kol": "B1 rastgele arama",
           "n": a.n, "orneklem_seed": a.seed, "egitim_seed": a.egitim_seed, "uzay_surum": a.uzay,
           "arama_uzayi_sha256": uzay_sha, "proxy_yaml": a.proxy_yaml, "proxy_args": proxy_args,
           "kuyruk": a.kuyruk, "asama": a.asama, "politikalar": ozet}
    (cikti / "rastgele_arama.json").write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[rastgele_arama] {a.n} politika → {cikti} (komutlar.txt, komutlar.json, rastgele_arama.json)")
    if "{PROXY_YAML}" in a.proxy_yaml:
        print("[rastgele_arama] UYARI: {PROXY_YAML} yer tutucusu doldurulmadı — kuyruğa yazmadan önce değiştir.")
    return man


if __name__ == "__main__":
    main()
