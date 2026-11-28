# -*- coding: utf-8 -*-
"""
duyarlilik_tekrar_cikarilmis.py — Ç1 protokolünde duyurulan DUYARLILIK ANALİZİ: CCPD2019 resmî testinde, eğitim
bölümüyle bayt-özdeş (sha1) 1 271 test girdisi (1 238 tekil eğitim JPEG'i) ÇIKARILARAK K5 birincil ailesinin yeniden
hesabı. (makale için sonradan eklendi — 2026-11-28)

YALNIZ CPU, YALNIZ KAYITLI TAHMİNLER: model yüklenmez, çıkarım/eğitim yapılmaz. Mevcut hiçbir dosya (kilit, mühür,
sonuç) DEĞİŞTİRİLMEZ; yalnız sonuclar/test/duyarlilik_tekrar_cikarilmis.json yazılır. Mühürler başta ve sonda
doğrulanır.

Yöntem (K5 ile aynı hesap yolu)
  * Yer gerçeği: model.val'in kullandığı Ultralytics labels.cache (data/yolo/test, data/yolo/ccpd2020_test) — dosya
    adından türetilmiş köşe zarfı, YOLO xywhn; yerel piksele (720×1160) çevrilir.
  * Tahminler: sonuclar/test/<run>/preds_<küme>.json.gz (model.val save_json; NMS sonrası, conf ≥ 0.001, görüntü içi
    sıra = NMS güven sırası; bbox 3, skor 5 ondalığa yuvarlı, yerel piksel).
  * Görüntü başına tp matrisi: Ultralytics box_iou + BaseValidator.match_predictions mantığı (10 IoU eşiği
    torch.linspace(0.5, 0.95, 10)); vektörel uygulama her modelde örneklem üzerinde Ultralytics'in kendi
    match_predictions fonksiyonuyla birebir karşılaştırılır (uyuşmazlık sayısı kaydedilir).
  * Metrikler: k5_ortak.alt_kume_metrikleri (taze DetMetrics.update_stats + process = ap_per_class) — K5'in alt küme
    yolu ile AYNI fonksiyon. "hepsi" + 6 alt küme (dosya adı öneki).
  * İstatistik: k5_ortak.aile_analizi / betimsel_cift_analizi (eşleştirilmiş t, df 4, Holm; k4_karar ile aynı).
    Tekrar-çıkarılmış ailede CCPD2019 test hepsi değerleri yeniden hesaplananlarla, CCPD2020 test değerleri K5'in
    mühürlü değerleriyle (CCPD2020'nin CCPD2019 eğitimiyle örtüşmesi yok) kullanılır; 8 test tek Holm ailesi.
  * Ç4 (betimsel): A3' j06 / π0 (B2 m04) / B0, seed 4–13, CCPD2019 test; eşleştirilmiş t düzeltilmemiş.

Kullanım:  python scripts/duyarlilik_tekrar_cikarilmis.py [--orneklem 5000]
"""
from __future__ import annotations

import argparse
import copy
import gzip
import json
import ntpath
import sys
import time
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI))
import k4_ortak as O  # noqa: E402
import k5_ortak as K  # noqa: E402

WS = O.WS
TEST = O.SONUCLAR / "test"
C4 = TEST / "c4"
SIZINTI = WS / "data" / "splits" / "ccpd_sizinti_train_test_bayt_ozdes.json"
KUME_2019, KUME_2020 = "ccpd2019_test", "ccpd2020_test"
ETIKET_CACHE = {KUME_2019: WS / "data" / "yolo" / "test" / "labels.cache",
                KUME_2020: WS / "data" / "yolo" / "ccpd2020_test" / "labels.cache"}
LISTE = {KUME_2019: WS / "data" / "yolo" / "lists" / "test.txt",
         KUME_2020: WS / "data" / "yolo" / "lists" / "ccpd2020_test.txt"}
CIKTI = TEST / "duyarlilik_tekrar_cikarilmis.json"
ALT = ("ccpd_blur", "ccpd_challenge", "ccpd_db", "ccpd_fn", "ccpd_rotate", "ccpd_tilt")
NAMES = {0: "plate"}
EPS = 1e-7  # ultralytics.utils.metrics.box_iou


# ───────────── yer gerçeği ─────────────
def yer_gercegi(kume: str) -> dict:
    """labels.cache → {ad: xyxy (yerel piksel)}; liste ile birebir eşleşme denetlenir."""
    with open(ETIKET_CACHE[kume], "rb") as f:
        c = np.load(f, allow_pickle=True).item()
    liste = [ntpath.basename(x) for x in K.liste_satirlari(LISTE[kume])]
    gt, ncls = {}, {}
    for L in c["labels"]:
        ad = ntpath.basename(L["im_file"])
        h, w = L["shape"]
        b = np.asarray(L["bboxes"], dtype=np.float64).reshape(-1, 4)
        xyxy = np.stack([(b[:, 0] - b[:, 2] / 2) * w, (b[:, 1] - b[:, 3] / 2) * h,
                         (b[:, 0] + b[:, 2] / 2) * w, (b[:, 1] + b[:, 3] / 2) * h], 1)
        gt[ad] = {"xyxy": xyxy, "cls": np.asarray(L["cls"], dtype=np.float32).reshape(-1)}
        ncls[len(b)] = ncls.get(len(b), 0) + 1
    if len(liste) != len(set(liste)) or set(liste) != set(gt):
        raise SystemExit(f"{kume}: labels.cache ({len(gt)}) ile liste ({len(liste)}) eşleşmiyor — DUR")
    if set(ncls) != {1}:
        raise SystemExit(f"{kume}: görüntü başına kutu sayısı 1 değil: {ncls} — vektörel eşleştirme varsayımı bozuk")
    return {"liste": liste, "gt": gt, "cache_sha256": O.sha256_dosya(ETIKET_CACHE[kume]),
            "liste_sha256": O.sha256_dosya(LISTE[kume])}


# ───────────── görüntü başına istatistikler ─────────────
def iouv_listesi():
    import torch
    return torch.linspace(0.5, 0.95, 10).tolist()  # DetectionValidator.iouv ile aynı (float32 değerleri)


def kayitlar_uret(preds_yolu: Path, G: dict, iouv: list, orneklem: int, rng) -> tuple[list, dict]:
    """preds json.gz + yer gerçeği → görüntü başına {tp, conf, pred_cls, target_cls, target_img, im_name} (liste
    sırasıyla) + Ultralytics match_predictions denetimi."""
    with gzip.open(preds_yolu, "rt", encoding="utf-8") as f:
        P = json.load(f)
    liste, gt = G["liste"], G["gt"]
    idx = {ad: i for i, ad in enumerate(liste)}
    n = len(P)
    img = np.empty(n, dtype=np.int64)
    box = np.empty((n, 4), dtype=np.float64)
    conf = np.empty(n, dtype=np.float64)
    bilinmeyen = 0
    for j, p in enumerate(P):
        i = idx.get(p["file_name"])
        if i is None:
            bilinmeyen += 1
            i = -1
        img[j] = i
        x, y, w, h = p["bbox"]
        box[j] = (x, y, x + w, y + h)
        conf[j] = p["score"]
        if p["category_id"] != 1:
            raise SystemExit(f"{preds_yolu}: beklenmeyen category_id {p['category_id']}")
    if bilinmeyen:
        raise SystemExit(f"{preds_yolu}: listede olmayan {bilinmeyen} tahmin — DUR")
    gxy = np.stack([gt[liste[i]]["xyxy"][0] for i in range(len(liste))])  # (N_img, 4), her görüntüde 1 kutu
    g = gxy[img]
    iw = np.clip(np.minimum(box[:, 2], g[:, 2]) - np.maximum(box[:, 0], g[:, 0]), 0, None)
    ih = np.clip(np.minimum(box[:, 3], g[:, 3]) - np.maximum(box[:, 1], g[:, 1]), 0, None)
    inter = iw * ih
    iou = inter / ((box[:, 2] - box[:, 0]) * (box[:, 3] - box[:, 1]) + (g[:, 2] - g[:, 0]) * (g[:, 3] - g[:, 1])
                   - inter + EPS)
    tp = np.zeros((n, len(iouv)), dtype=bool)
    for t, esik in enumerate(iouv):  # match_predictions: tek etiket → eşiği geçen ilk (en yüksek güvenli) tespit
        m = np.nonzero(iou >= esik)[0]
        if m.size:
            _, ilk = np.unique(img[m], return_index=True)
            tp[m[ilk], t] = True
    # görüntülere böl (görüntü içi sıra korunur)
    sira = np.argsort(img, kind="stable")
    sinir = np.searchsorted(img[sira], np.arange(len(liste) + 1))
    kayit = []
    bos_tp = np.zeros((0, len(iouv)), dtype=bool)
    for i, ad in enumerate(liste):
        s = sira[sinir[i]:sinir[i + 1]]
        cls = gt[ad]["cls"]
        if s.size:
            kayit.append({"tp": tp[s], "conf": conf[s], "pred_cls": np.zeros(s.size, dtype=np.float32),
                          "target_cls": cls, "target_img": np.unique(cls), "im_name": ad})
        else:
            kayit.append({"tp": bos_tp, "conf": np.zeros(0), "pred_cls": np.zeros(0),
                          "target_cls": cls, "target_img": np.unique(cls), "im_name": ad})
    denetim = ultralytics_denetim(kayit, box, conf, img, sira, sinir, gxy, orneklem, rng)
    # kenara kırpılmış tahmin içeren görüntüler (scale_boxes clip; mühürlü değerlendirme kırpılmamış letterbox
    # kutularıyla eşleştirdi → bu görüntülerde IoU farklı olabilir; JSON'dan geri alınamaz)
    W, H = 720.0, 1160.0
    kenar = (box[:, 0] <= 1e-3) | (box[:, 1] <= 1e-3) | (box[:, 2] >= W - 1e-3) | (box[:, 3] >= H - 1e-3)
    kg = {}
    for i in np.unique(img[kenar]):
        a_ = K.onek_anahtari(liste[i])
        kg[a_] = kg.get(a_, 0) + 1
    return kayit, {"n_tahmin": n, "n_tahminli_goruntu": int(np.unique(img).size), **denetim,
                   "kenara_kirpilmis_tahminli_goruntu": kg}


def ultralytics_denetim(kayit, box, conf, img, sira, sinir, gxy, orneklem, rng) -> dict:
    """Örneklem görüntülerde tp'yi Ultralytics'in kendi box_iou + match_predictions'ıyla yeniden üretir."""
    import torch
    from ultralytics.models.yolo.detect.val import DetectionValidator
    from ultralytics.utils.metrics import box_iou

    class _V:
        iouv = torch.linspace(0.5, 0.95, 10)

    adaylar = np.array([i for i in range(len(kayit)) if kayit[i]["tp"].shape[0] > 0])
    sec = rng.choice(adaylar, size=min(orneklem, adaylar.size), replace=False)
    uyusmaz_goruntu, uyusmaz_hucre = 0, 0
    for i in sec:
        s = sira[sinir[i]:sinir[i + 1]]
        pb = torch.tensor(box[s], dtype=torch.float32)
        gb = torch.tensor(gxy[i:i + 1], dtype=torch.float32)
        iou = box_iou(gb, pb)
        ref = DetectionValidator.match_predictions(_V(), torch.zeros(s.size), torch.zeros(1), iou).numpy()
        fark = int((ref != kayit[i]["tp"]).sum())
        if fark:
            uyusmaz_goruntu += 1
            uyusmaz_hucre += fark
    return {"ul_denetim_goruntu": int(sec.size), "ul_denetim_uyusmaz_goruntu": uyusmaz_goruntu,
            "ul_denetim_uyusmaz_hucre": uyusmaz_hucre}


def metrikler(kayit: list, cikar: set | None, alt_kumeler: bool) -> dict:
    ks = kayit if not cikar else [k for k in kayit if k["im_name"] not in cikar]
    out = {"hepsi": K.alt_kume_metrikleri(ks, lambda _n: "hepsi", NAMES)["hepsi"]}
    if alt_kumeler:
        out["alt_kumeler"] = K.alt_kume_metrikleri(ks, K.onek_anahtari, NAMES)
    return out


# ───────────── yardımcılar ─────────────
def mutlak_hata(yeni: dict, eski: dict) -> dict:
    return {m: abs(yeni[m] - eski[m]) for m in K.METRIKLER}


def ozet_test(v: dict) -> dict:
    xs = [r["x"] for r in v["seedler"]]
    ys = [r["y"] for r in v["seedler"]]
    return {"x": v.get("x"), "y": v.get("y"), "etki_ort": v["ort"], "sd": v["sd"], "t": v["t"], "df": v["df"],
            "p": v["p"], "p_holm": v.get("p_holm"), "anlamli_holm_005": v.get("anlamli_holm_005"),
            "x_ort": float(np.mean(xs)), "y_ort": float(np.mean(ys)), "seedler": v["seedler"]}


def sonuc_kopyasi(S: dict, yeni: dict, kume_2019_kaynak: str) -> dict:
    """S'nin (k5_sonuclari) kopyası; ccpd2019_test değerleri yeni[run][kaynak] ile değiştirilir (ccpd2020 aynen)."""
    S2 = copy.deepcopy(S)
    for run, A in S2["modeller"].items():
        Y = yeni[run][KUME_2019][kume_2019_kaynak]
        A["kumeler"][KUME_2019] = {**{m: Y["hepsi"][m] for m in K.METRIKLER}, "alt_kumeler": Y["alt_kumeler"]}
    return S2


def muhurler() -> dict:
    return {"k5": K.muhur_dogrula(TEST), "c4": K.muhur_dogrula(C4)}


# ───────────── ana akış ─────────────
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--orneklem", type=int, default=5000, help="model başına Ultralytics match_predictions denetimi")
    ap.add_argument("--cikti", default=str(CIKTI))
    a = ap.parse_args(argv)
    t0 = time.time()
    rng = np.random.default_rng(0)
    m0 = muhurler()
    if not (m0["k5"]["gecti"] and m0["c4"]["gecti"]):
        raise SystemExit(f"mühür bozuk (başlangıç): {m0}")

    S = json.loads((TEST / "k5_sonuclari.json").read_text(encoding="utf-8"))
    I = json.loads((TEST / "k5_istatistik.json").read_text(encoding="utf-8"))
    C = json.loads((C4 / "c4_test_sonuclari.json").read_text(encoding="utf-8"))

    # çıkarılacak girdiler
    D = json.loads(SIZINTI.read_text(encoding="utf-8"))
    cift = D["ciftler"]
    cikar = {x[0].replace("/", "__") for x in cift}
    G19 = yer_gercegi(KUME_2019)
    G20 = yer_gercegi(KUME_2020)
    if not cikar <= set(G19["liste"]):
        raise SystemExit("çıkarılacak girdilerin bir kısmı test listesinde yok — DUR")
    cikarilan = {}
    for alt in ALT:
        tum = [x for x in G19["liste"] if K.onek_anahtari(x) == alt]
        c_ = [x for x in cift if x[0].replace("/", "__").startswith(alt + "__")]
        cikarilan[alt] = {"n_once": len(tum), "cikarilan_girdi": len(c_),
                          "cikarilan_tekil_test_goruntu": len({x[0] for x in c_}),
                          "ilgili_tekil_egitim_goruntu": len({x[1] for x in c_}), "n_sonra": len(tum) - len(c_)}
    cikarilan["hepsi"] = {"n_once": len(G19["liste"]), "cikarilan_girdi": len(cift),
                          "cikarilan_tekil_test_goruntu": len(cikar),
                          "ilgili_tekil_egitim_goruntu": len({x[1] for x in cift}),
                          "n_sonra": len(G19["liste"]) - len(cikar)}
    print(json.dumps(cikarilan, ensure_ascii=False), flush=True)

    # değerlendirilecek modeller: K5 (39) + Ç4'te yeni değerlendirilenler (26)
    yollar = {}
    for run in S["modeller"]:
        yollar[run] = TEST / run
    for run, A in C["modeller"].items():
        if run not in yollar:
            if A.get("kaynak") != "c4_test":
                raise SystemExit(f"{run}: Ç4 kaydı K5'te yok ama kaynağı c4_test değil")
            yollar[run] = C4 / run
    iouv = iouv_listesi()
    yeni, denetim, girdi_sha = {}, {}, {}
    for k_, (run, d) in enumerate(sorted(yollar.items())):
        t1 = time.time()
        yeni[run], denetim[run] = {}, {}
        for kume, G in ((KUME_2019, G19), (KUME_2020, G20)):
            pp = d / f"preds_{kume}.json.gz"
            girdi_sha[O._p(pp)] = O.sha256_dosya(pp)
            kayit, dn = kayitlar_uret(pp, G, iouv, a.orneklem, rng)
            denetim[run][kume] = dn
            if kume == KUME_2019:
                yeni[run][kume] = {"tam": metrikler(kayit, None, True), "tekrar_cikarilmis": metrikler(kayit, cikar, True)}
            else:
                yeni[run][kume] = {"tam": metrikler(kayit, None, False)}
            del kayit
        print(f"[{k_ + 1}/{len(yollar)}] {run} {time.time() - t1:.1f}s "
              f"2019 tam={yeni[run][KUME_2019]['tam']['hepsi']['mAP50_95']:.6f} "
              f"uyusmaz={denetim[run][KUME_2019]['ul_denetim_uyusmaz_hucre']}", flush=True)

    # ── 1) yeniden üretim: mühürlü metriklerle fark ──
    def mühürlü(run, kume):
        if run in S["modeller"]:
            return S["modeller"][run]["kumeler"][kume]
        return C["modeller"][run]["kumeler"][kume]

    uretim = {"model": {}, "max_mutlak_hata": {}}
    mx = {}
    for run in yeni:
        uretim["model"][run] = {}
        for kume in (KUME_2019, KUME_2020):
            E = mühürlü(run, kume)
            h = {"hepsi": mutlak_hata(yeni[run][kume]["tam"]["hepsi"], E)}
            if kume == KUME_2019:
                h["alt_kumeler"] = {alt: mutlak_hata(yeni[run][kume]["tam"]["alt_kumeler"][alt], E["alt_kumeler"][alt])
                                    for alt in ALT}
                for alt in ALT:
                    n_e = E["alt_kumeler"][alt]["n_goruntu"]
                    if yeni[run][kume]["tam"]["alt_kumeler"][alt]["n_goruntu"] != n_e:
                        raise SystemExit(f"{run}/{alt}: görüntü sayısı uyuşmuyor")
            uretim["model"][run][kume] = h
            for m in K.METRIKLER:
                mx.setdefault(f"{kume}|hepsi|{m}", []).append(h["hepsi"][m])
                for alt in h.get("alt_kumeler", {}):
                    mx.setdefault(f"{kume}|alt_kume|{m}", []).append(h["alt_kumeler"][alt][m])
    uretim["max_mutlak_hata"] = {k: max(v) for k, v in mx.items()}
    uretim["ultralytics_tp_denetimi"] = {
        "goruntu": sum(d[k]["ul_denetim_goruntu"] for d in denetim.values() for k in d),
        "uyusmaz_goruntu": sum(d[k]["ul_denetim_uyusmaz_goruntu"] for d in denetim.values() for k in d),
        "uyusmaz_hucre": sum(d[k]["ul_denetim_uyusmaz_hucre"] for d in denetim.values() for k in d)}

    # ── birincil aile: mühürlü / yeniden hesaplanan tam / tekrar-çıkarılmış ──
    kumeler = [KUME_2019, KUME_2020]
    S_tam = copy.deepcopy(S)
    for run, A in S_tam["modeller"].items():
        for kume in kumeler:
            Y = yeni[run][kume]["tam"]
            A["kumeler"][kume] = {**{m: Y["hepsi"][m] for m in K.METRIKLER}, "alt_kumeler": Y.get("alt_kumeler", {})}
    S_tc = sonuc_kopyasi(S, yeni, "tekrar_cikarilmis")  # ccpd2020 = mühürlü değerler
    aileler = {}
    for ad, SS in (("tam_yeniden_hesap", S_tam), ("tekrar_cikarilmis", S_tc)):
        aileler[ad] = {m: K.aile_analizi(SS, "k5_ciftler", kumeler, m, f"K5 test ({m}) — {ad}")
                       for m in (K.BIRINCIL, K.IKINCIL)}
    muhurlu_aile = I["aile_birincil"]
    birincil_tablo = {}
    for test, v in muhurlu_aile["testler"].items():
        r = aileler["tam_yeniden_hesap"][K.BIRINCIL]["testler"][test]
        d_ = aileler["tekrar_cikarilmis"][K.BIRINCIL]["testler"][test]
        birincil_tablo[test] = {
            "muhurlu_k5": ozet_test(v), "tam_yeniden_hesap": ozet_test(r), "tekrar_cikarilmis": ozet_test(d_),
            "yeniden_uretim_fark": {k: abs(r[k] - v[k]) for k in ("ort", "t", "p", "p_holm")},
            "karar_muhurlu": v["anlamli_holm_005"], "karar_tekrar_cikarilmis": d_["anlamli_holm_005"],
            "karar_degisti": v["anlamli_holm_005"] != d_["anlamli_holm_005"]}

    # yeniden üretim kapısı: raporlanan yuvarlamada (etki/ortalama 4, p/Holm 3 ondalık) birebir mi?
    kapı = {}
    for test, v in birincil_tablo.items():
        a_, b_ = v["muhurlu_k5"], v["tam_yeniden_hesap"]
        kapı[test] = {"etki_4dp": round(a_["etki_ort"], 4) == round(b_["etki_ort"], 4),
                      "x_ort_4dp": round(a_["x_ort"], 4) == round(b_["x_ort"], 4),
                      "y_ort_4dp": round(a_["y_ort"], 4) == round(b_["y_ort"], 4),
                      "p_3dp": round(a_["p"], 3) == round(b_["p"], 3),
                      "p_holm_3dp": round(a_["p_holm"], 3) == round(b_["p_holm"], 3),
                      "karar": a_["anlamli_holm_005"] == b_["anlamli_holm_005"]}
    kapı_gecti = all(all(x.values()) for x in kapı.values())
    uretim["kapi"] = {
        "gecti": kapı_gecti, "testler": kapı,
        "neden_aday": "Kayıtlı preds JSON kutuları ultralytics scale_boxes ile görüntü sınırına KIRPILMIŞ (ve 3/5 "
                      "ondalığa yuvarlanmış); mühürlü değerlendirme eşleştirmeyi letterbox uzayında KIRPILMAMIŞ "
                      "kutularla yaptı. Görüntü kenarına değen plakalarda (çoğu ccpd_fn) IoU farklılaşır; kırpılmamış "
                      "kutu JSON'dan geri alınamaz. tp mantığı Ultralytics match_predictions ile örneklemde denetlendi "
                      "(bkz. ultralytics_tp_denetimi); kayıt sırası/eşit-güven bağları etkisi ~1e-5."}
    if not kapı_gecti:
        print("UYARI: yeniden üretim kapısı KALDI (raporlanan yuvarlamada birebir değil) — tekrar-çıkarılmış "
              "sonuçlar DOĞRULANMAMIŞ olarak işaretlenir", flush=True)

    # alt kümeler (betimsel, düzeltilmemiş)
    alt_tablo = {}
    for alt in ALT:
        alt_tablo[alt] = {}
        for m in (K.BIRINCIL, K.IKINCIL):
            alt_tablo[alt][m] = {
                "muhurlu_k5": {c: ozet_test(v) for c, v in
                               I["alt_kumeler_betimsel"][alt][m]["eslestirilmis_duzeltilmemis"].items()},
                "tam_yeniden_hesap": {c: ozet_test(v) for c, v in
                                      K.betimsel_cift_analizi(S_tam, "k5_ciftler", KUME_2019, m, alt).items()},
                "tekrar_cikarilmis": {c: ozet_test(v) for c, v in
                                      K.betimsel_cift_analizi(S_tc, "k5_ciftler", KUME_2019, m, alt).items()}}

    # ── Ç4 betimsel (seed 4–13) ──
    rol_run = {}
    for run, A in C["modeller"].items():
        rol = A["roller"][0]
        rol_run.setdefault(rol, {})[A["seed"]] = run
    seedler = sorted(rol_run["B0"])
    c4_ciftler = (("A3", "B0"), ("B2", "B0"), ("A3", "B2"))
    c4 = {"rol_varyant": {"A3": C["plan"]["finalistler"].get("A3"), "B2 (π0)": C["plan"]["finalistler"].get("B2"),
                          "B0": "baseline (s4–5 baseline_proxy K5'ten, s6–13 baseline_c4)"},
          "seedler": seedler, "testler": {}, "grup_ort": {}}
    for kaynak in ("muhurlu", "tam_yeniden_hesap", "tekrar_cikarilmis"):
        def deger(run, metrik, alt=None):
            if kaynak == "muhurlu":
                E = mühürlü(run, KUME_2019)
                return E[metrik] if alt is None else E["alt_kumeler"][alt][metrik]
            Y = yeni[run][KUME_2019]["tam" if kaynak == "tam_yeniden_hesap" else "tekrar_cikarilmis"]
            return Y["hepsi"][metrik] if alt is None else Y["alt_kumeler"][alt][metrik]

        c4["grup_ort"][kaynak] = {rol: float(np.mean([deger(rol_run[rol][s], K.BIRINCIL) for s in seedler]))
                                  for rol in ("A3", "B2", "B0")}
        for x, y in c4_ciftler:
            for alt in (None,) + ALT:
                satir = [{"seed": s, "x": deger(rol_run[x][s], K.BIRINCIL, alt),
                          "y": deger(rol_run[y][s], K.BIRINCIL, alt)} for s in seedler]
                for r_ in satir:
                    r_["delta"] = r_["x"] - r_["y"]
                t = K.eslestirilmis_t([r_["delta"] for r_ in satir])
                c4["testler"].setdefault(f"{x}_vs_{y}", {}).setdefault(alt or "hepsi", {})[kaynak] = ozet_test(
                    {**t, "seedler": satir, "x": x, "y": y})

    m1 = muhurler()
    out = {
        "zaman": O.simdi(), "sure_sn": round(time.time() - t0, 1),
        "betik": O._p(Path(__file__)), "betik_sha256": O.sha256_dosya(Path(__file__)),
        "on_kayit": "Ç1 protokolünde duyurulan duyarlılık analizi: CCPD2019 test, eğitimle bayt-özdeş girdiler "
                    "çıkarılarak. K5 birincil ailesi (8 test, Holm) aynı tanımla yeniden hesaplandı; CCPD2020 değerleri "
                    "mühürlü K5 değerleri. Alt kümeler ve Ç4 betimsel (düzeltilmemiş).",
        "yontem": "kayıtlı preds_*.json.gz + labels.cache yer gerçeği → görüntü başına tp (box_iou + match_predictions "
                  "mantığı, 10 IoU eşiği) → k5_ortak.alt_kume_metrikleri (DetMetrics.process) → k5_ortak.aile_analizi. "
                  "Yalnız CPU; model yüklenmedi.",
        "girdiler": {"sizinti_listesi": O._p(SIZINTI), "sizinti_sha256": O.sha256_dosya(SIZINTI),
                     "labels_cache_sha256": {KUME_2019: G19["cache_sha256"], KUME_2020: G20["cache_sha256"]},
                     "liste_sha256": {KUME_2019: G19["liste_sha256"], KUME_2020: G20["liste_sha256"]},
                     "preds_sha256": girdi_sha,
                     "k5_sonuclari_sha256": O.sha256_dosya(TEST / "k5_sonuclari.json"),
                     "k5_istatistik_sha256": O.sha256_dosya(TEST / "k5_istatistik.json"),
                     "c4_test_sonuclari_sha256": O.sha256_dosya(C4 / "c4_test_sonuclari.json")},
        "muhur_dogrulama": {"baslangic": m0, "bitis": m1},
        "cikarilan": cikarilan,
        "cikarilan_not": "Çıkarılan girdiler sizinti listesindeki her çiftin test tarafı (ccpd_<alt>/<ad>.jpg → "
                         "ccpd_<alt>__<ad>.jpg). ccpd_challenge'da örtüşme yok. CCPD2020 test değişmedi.",
        "yeniden_uretim": uretim,
        "durum": ("yeniden üretim kapısı GEÇTİ" if uretim["kapi"]["gecti"] else
                  "yeniden üretim kapısı KALDI: tekrar-çıkarılmış sonuçlar DOĞRULANMAMIŞTIR (yalnız aynı hesap yolu "
                  "içinde tam vs tekrar-çıkarılmış karşılaştırması anlamlıdır)"),
        "birincil_aile": {"tablo": birincil_tablo,
                          "tam_yeniden_hesap": aileler["tam_yeniden_hesap"][K.BIRINCIL],
                          "tekrar_cikarilmis": aileler["tekrar_cikarilmis"][K.BIRINCIL]},
        "ikincil_metrik_aile_mAP50": {"tam_yeniden_hesap": aileler["tam_yeniden_hesap"][K.IKINCIL],
                                      "tekrar_cikarilmis": aileler["tekrar_cikarilmis"][K.IKINCIL]},
        "alt_kumeler_betimsel": alt_tablo,
        "c4_betimsel": c4,
        "model_metrikleri": yeni,
        "tp_denetimi_model": denetim,
    }
    O.atomik_json(Path(a.cikti), out)
    print(f"yazıldı: {a.cikti} ({out['sure_sn']} s); mühürler bitişte: "
          f"k5={m1['k5']['gecti']} c4={m1['c4']['gecti']}")
    print(json.dumps(uretim["max_mutlak_hata"], indent=1))
    print(json.dumps(uretim["ultralytics_tp_denetimi"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
