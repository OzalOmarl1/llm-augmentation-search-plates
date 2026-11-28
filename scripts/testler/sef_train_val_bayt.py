"""Şef denetimi: train ile val-türevi listeler arasında bayt-özdeş (sha1) görüntü sayısı."""
import os
import re

h = {}
for l in open("data/hash/ccpd_sha1.tsv", encoding="utf-8"):
    p, s = l.rstrip("\n").split("\t")
    h[p.split("/")[-1]] = s


def adlar(f):
    out = []
    for l in open(f, encoding="utf-8"):
        n = os.path.basename(l.strip().replace(os.sep, "/").replace("\\", "/"))
        out.append(re.sub(r"^ccpd_[a-z]+__", "", n))
    return out


def hashler(f):
    ns = adlar(f)
    return {h[n] for n in ns if n in h}, sum(n not in h for n in ns), len(ns)


tr, m, n = hashler("data/splits/ccpd_official/train.txt")
print("train n", n, "eslesmeyen", m)
for L in ["proxy_val_s0", "val5k_s0", "val_blur_s0", "val_tilt_s0", "val_db_s0", "weather_dev_s0"]:
    v, m, n = hashler(f"data/yolo/lists/{L}.txt")
    print(L, "n", n, "eslesmeyen", m, "train ile bayt-ozdes", len(v & tr))
pt, m, n = hashler("data/yolo/lists/proxy_train_s0.txt")
pv, _, _ = hashler("data/yolo/lists/proxy_val_s0.txt")
print("proxy_train n", n, "eslesmeyen", m, "proxy_val ile bayt-ozdes", len(pt & pv))

# --- train'i doğrudan hash'le (tsv train'i içermiyor) ---
import hashlib
from concurrent.futures import ThreadPoolExecutor

ham = "data/raw/CCPD2019/"
def sha1(rel):
    with open(ham + rel, "rb") as fh:
        return hashlib.sha1(fh.read()).hexdigest()
tr_rel = [l.strip() for l in open("data/splits/ccpd_official/train.txt", encoding="utf-8") if l.strip()]
with ThreadPoolExecutor(16) as ex:
    tr_h = list(ex.map(sha1, tr_rel))
trs = set(tr_h)
print("train hashlendi", len(tr_h), "tekil", len(trs))
pt_ad = set(adlar("data/yolo/lists/proxy_train_s0.txt"))
pts = {s for r, s in zip(tr_rel, tr_h) if r.split("/")[-1] in pt_ad}
print("proxy_train tekil hash", len(pts))
for L in ["proxy_val_s0", "val5k_s0", "val_sec_s0", "val_blur_s0", "val_tilt_s0", "val_db_s0", "weather_dev_s0"]:
    v, m, n = hashler(f"data/yolo/lists/{L}.txt")
    print(L, "n", n, "train ile bayt-ozdes", len(v & trs), "proxy_train ile", len(v & pts))
