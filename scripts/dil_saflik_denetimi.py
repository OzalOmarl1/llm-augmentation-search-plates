# -*- coding: utf-8 -*-
"""dil_saflik_denetimi.py — makale dil saflığı denetimi (2026-10-19). Türkçe sürümde İngilizce sözcük, İngilizce
sürümde Türkçe karakter/sözcük arar. Yorumlar, matematik, kaynakça, \\cite/\\ref/\\label/\\url/\\texttt argümanları,
ortam/komut adları ve TikZ/pgfplots seçenekleri çıkarılır; şekillerde yalnız görünen metin (eksen etiketleri, başlıklar,
lejantlar, işaret etiketleri) denetlenir. İzin listesi: özel adlar, ürün/veri adları, yerleşik kısaltmalar.
Kullanım: env/.venv/Scripts/python.exe -I -X utf8 scripts/dil_saflik_denetimi.py <makaleturkce.tex> <sn-article.tex>
Çıkış: 0 temiz, 1 bulgu var."""
import re
import sys
from pathlib import Path

# "test", "model", "on" (on = 10), "final", "finalist" Türkçede de yerleşik sözcüklerdir; listeye alınmaz.
EN_SOZCUK = set("""the and of with for from in to is are was were by at as this that which not all each between
table figure notes note results method methods policy policies tuner seed seeds baseline guard guards screening
validation confirmation locked external post hoc agent agents search budget arm arms study studies tests set sets
mean effect effects score scores training train default slice slices plate plates proposal proposals subset subsets
blur weather tilt rotate challenge far near dark bright yes no skipped killed rank shared start only also but or
we our it its be been has have had than more less most one two three four five six seven eight nine first second
third last new same per over under after before into out up down while whereas because so if then when where how what
see appendix section data models image images evaluation evaluations run runs significant supported unsupported
criterion met better worse best worst prompt response turn turns gain gains loss losses value values""".split())
EN_KALIP = re.compile(r"^[a-z]{3,}(ing|tion|tions|ness|ment|ments|ly)$")
TR_SOZCUK = set("""ve ile için bir bu olarak değil tohum tohumlar politika politikalar kol kollar dilim dilimler
çalışma çalışmalar ajan ajanı testi kilitli harici onay ayarlayıcı varsayılan bulanık hava eğik zorlu yakın uzak
sonuç sonuçlar tablo şekil notlar yöntem bulgular tartışma ek ekler değerlendirme koruma korumalar etki etkiler""".split())
IZIN = set("""YOLOv8n YOLOv8s YOLOv8 YOLO YOLOX Ultralytics CCPD CCPD2019 CCPD2020 CRPD ImageNet COCO KITTI AutoAugment
RandAugment TrivialAugment MuSGD AdamW GPT mini Claude Code Opus Anthropic OPRO MLAgentBench Albumentations MixUp CutMix
Copy Paste JPEG GPU GPUs NVIDIA RTX Laptop GB GFLOP GFLOPs SHA Python Holm Bonferroni Welch Fisher Wilcoxon Spearman
Pearson Koschmieder Laplace Gauss Bayes TPE MIT UFPR ALPR LLM LLMs mAP IoU AP COCO JSON TR EN AutoDA LLM-AutoDA
Green Base NP Blur Challenge DB FN Rotate Tilt Weather dHash Rodrigues Laroca Michaelis Zoph Chen Lee Duru Temizel
Yu Zutty Bouthillier Bergstra Bischl Lindauer Musgrave Xiong Wang Liu Zhang Huang Gong Xu Cubuk Müller Hendrycks Buslaev
Jocher Ge Yang vd Omarlı Asıl Ozal Ufuk OSTİM Ostim Yenimahalle Ankara Türkiye px sd SS GA""".split())


def _sil_dengeli(s, komut):
    """\\komut{...} (dengeli parantezli) çağrılarını argümanıyla birlikte siler."""
    out, i = [], 0
    pat = re.compile(r"\\" + komut + r"\*?(\[[^\]]*\])?\{")
    while True:
        m = pat.search(s, i)
        if not m:
            out.append(s[i:])
            return "".join(out)
        out.append(s[i:m.start()])
        j, d = m.end(), 1
        while j < len(s) and d:
            d += {"{": 1, "}": -1}.get(s[j], 0)
            j += 1
        i = j


def _tikz_metni(blok):
    parcalar = []
    for anahtar in ("xlabel", "ylabel", "title"):
        parcalar += re.findall(anahtar + r"=\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}", blok)
    for anahtar in ("yticklabels", "xticklabels"):
        m = re.search(anahtar + r"=\{(.*?)\}\s*,\s*\n", blok, re.S) or re.search(anahtar + r"=\{(.*?)\},", blok, re.S)
        if m:
            parcalar.append(m.group(1))
    parcalar += re.findall(r"\\legend\{([^}]*)\}", blok)
    parcalar += re.findall(r"\\node\[[^\]]*\][^{]*\{(.*?)\};", blok)
    return "\n".join(parcalar)


def temizle(tex):
    tex = tex.split(r"\begin{document}", 1)[-1]
    tex = tex.split(r"\bibliography{", 1)[0]
    tex = re.sub(r"(?<!\\)%.*", "", tex)
    tex = re.sub(r"\\begin\{(tikzpicture)\}(.*?)\\end\{\1\}", lambda m: _tikz_metni(m.group(2)), tex, flags=re.S)
    tex = re.sub(r"\\begin\{(equation\*?|align\*?)\}.*?\\end\{\1\}", " ", tex, flags=re.S)
    tex = re.sub(r"\$[^$]*\$", " ", tex)
    for k in ("cite", "ref", "label", "url", "texttt", "email", "setlength", "setcounter", "usetikzlibrary",
              "renewcommand", "cmidrule", "begin", "end", "multirow", "includegraphics", "footnotesize", "pgfplotsset"):
        tex = _sil_dengeli(tex, k)
    tex = re.sub(r"\{@\{\}[^}]*@\{\}\}", " ", tex)  # tablo sütun tanımları
    tex = re.sub(r"\\[A-Za-z]+\*?", " ", tex)  # kalan komut adları
    return tex


def denetle(yol, dil):
    satirlar = temizle(Path(yol).read_text(encoding="utf-8")).splitlines()
    bulgular = []
    for no, s in enumerate(satirlar, 1):
        # kesme işaretinden sonraki ekler (S1'in, 640'ta) sözcük sayılmaz
        s = re.sub(r"['’][A-Za-zÇĞİÖŞÜçğıöşü]+", " ", s)
        for w in re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşüâîû]+", s):
            if w in IZIN or w.rstrip("s") in IZIN:
                continue
            lw = w.lower()
            if dil == "tr" and (lw in EN_SOZCUK or EN_KALIP.match(lw)) and not re.search(r"[çğıöşü]", lw):
                bulgular.append((no, w, s.strip()[:110]))
            if dil == "en" and (re.search(r"[çğıöşüÇĞİÖŞÜ]", w) or lw in TR_SOZCUK) and w not in IZIN:
                bulgular.append((no, w, s.strip()[:110]))
    return bulgular


def main():
    tr, en = sys.argv[1], sys.argv[2]
    toplam = 0
    for yol, dil in ((tr, "tr"), (en, "en")):
        b = denetle(yol, dil)
        toplam += len(b)
        print(f"== {Path(yol).name} ({dil}): {len(b)} bulgu")
        for no, w, s in b[:200]:
            print(f"  [{no}] {w!r}: {s}")
    return 1 if toplam else 0


if __name__ == "__main__":
    sys.exit(main())
