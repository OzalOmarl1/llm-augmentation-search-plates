"""Termal bekçi — laptopu uzun GPU/CPU koşumlarında korur (kullanıcı yetkisi 2026-10-12).

Her ARALIK sn'de CPU (ACPI _TZ.TZ00, PDH) ve GPU (nvidia-smi) sıcaklığını, AC/pil durumunu ölçer;
CSV'ye yazar ve olayları stdout'a basar (Monitor için tek satır, anahtar kelimeyle başlar).

Kademeler (eşikler i5-12500H TjMax 100 °C ve RTX 4050 Laptop ~87 °C throttle'a göre):
  1 DURAKLAT : CPU >= 92 veya GPU >= 85, 60 sn boyunca → kosum.py'nin ALT süreçleri (eğitim +
               dataloader işçileri) askıya alınır; kosum.py'nin kendisi askıya alınmaz (kalp atışı sürer).
               CPU <= 80 ve GPU <= 75 olunca ya da en fazla 120 sn sonra devam (kosum --kural sabit_sn=600
               bunu "takılma" saymasın diye kısa tutulur).
  2 KRİTİK   : 30 dk içinde >= 3 duraklatma → TERMAL-KRİTİK olayı (şef karar verir: fan Max, workers azalt, kuyruğu durdur).
  3 ACİL     : CPU >= 98 veya GPU >= 92, 30 sn boyunca (duraklatma sırasında bile) → eğitim alt süreçleri
               öldürülür (koşum başarısız damgalanır, sonra yeniden koşulur) → TERMAL-ACİL.
  PİL        : AC çekilirse eğitim askıya alınır; 8 dk içinde AC gelmezse alt süreçler öldürülür.
  GÜÇ AYARI  : 5 dk'da bir PERFBOOSTMODE(AC)=0 ve Windows güç modu katmanı = Dengeli denetlenir; bozulmuşsa
               geri yazılır → GUC-AYAR-DUZELTILDI.

Askıya alma hesaplamayı değiştirmez (sonuçlar aynı); yalnız duvar saati uzar. Her duraklatma CSV'de görünür.

Kullanım:  python scripts/termal_bekci.py [--aralik 10] [--log sonuclar/termal/termal_log.csv]
           python scripts/termal_bekci.py --tek   (bir ölçüm yazar ve çıkar)
"""
import argparse, csv, ctypes, os, subprocess, sys, time, winreg
from collections import deque
from datetime import datetime
from pathlib import Path

import psutil

KOK = Path(__file__).resolve().parents[1]
CPU_DURAKLAT, GPU_DURAKLAT = 92.0, 85.0
CPU_DEVAM, GPU_DEVAM = 80.0, 75.0
CPU_ACIL, GPU_ACIL = 98.0, 92.0
DURAKLAT_SURE_SN, ACIL_SURE_SN = 60, 30
MAKS_DURAKLAMA_SN = 120
KRITIK_PENCERE_SN, KRITIK_SAYI = 1800, 3
PIL_OLDUR_SN = 480
GUC_DENETIM_SN = 300
DENGELI_OVERLAY = "00000000-0000-0000-0000-000000000000"
ASKIDA = []  # şu an askıdaki süreçler; bekçi hata verse de çıkarken mutlaka sürdürülür

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def simdi():
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def olay(s):
    print(f"{s} [{simdi()}]", flush=True)


# ---------- CPU sıcaklığı: PDH (dil bağımsız İngilizce sayaç adı) ----------
class _PdhDeger(ctypes.Structure):
    _fields_ = [("CStatus", ctypes.c_ulong), ("doubleValue", ctypes.c_double)]


class CpuSicaklik:
    YOL = r"\Thermal Zone Information(\_TZ.TZ00)\High Precision Temperature"

    def __init__(self):
        self.pdh = ctypes.WinDLL("pdh.dll")
        self.sorgu, self.sayac = ctypes.c_void_p(), ctypes.c_void_p()
        if self.pdh.PdhOpenQueryW(None, None, ctypes.byref(self.sorgu)) != 0:
            raise OSError("PdhOpenQuery")
        if self.pdh.PdhAddEnglishCounterW(self.sorgu, self.YOL, None, ctypes.byref(self.sayac)) != 0:
            raise OSError("PdhAddEnglishCounter")

    def oku(self):
        if self.pdh.PdhCollectQueryData(self.sorgu) != 0:
            return None
        d = _PdhDeger()
        PDH_FMT_DOUBLE = 0x00000200
        if self.pdh.PdhGetFormattedCounterValue(self.sayac, PDH_FMT_DOUBLE, None, ctypes.byref(d)) != 0:
            return None
        return round(d.doubleValue / 10.0 - 273.15, 1)  # onda-Kelvin → °C


def gpu_oku():
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu,utilization.gpu,power.draw",
                            "--format=csv,noheader,nounits"], capture_output=True, text=True, encoding="oem", errors="replace", timeout=15)
        t, u, p = [x.strip() for x in r.stdout.strip().split(",")[:3]]
        return float(t), float(u), (float(p) if p not in ("[N/A]", "N/A") else None)
    except Exception:
        return None, None, None


def ac_takili():
    b = psutil.sensors_battery()
    return True if b is None else bool(b.power_plugged), (b.percent if b else None)


# ---------- eğitim süreçleri ----------
def egitim_surecleri():
    """kosum.py sarmalayıcılarının alt süreçleri (eğitim + dataloader işçileri). Sarmalayıcının kendisi hariç."""
    # venv python.exe Windows'ta başlatıcıdır: kosum.py iki kez görünür (başlatıcı + gerçek yorumlayıcı) ve
    # başlatıcının çocuğu gerçek kosum.py olur. Komut satırında kosum.py geçen her süreç hariç tutulur.
    cocuklar = {}
    for p in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            cl = " ".join(p.info["cmdline"] or [])
            if "kosum.py" in cl and "python" in (p.info["name"] or "").lower():
                for c in p.children(recursive=True):
                    try:
                        if "kosum.py" not in " ".join(c.cmdline()):
                            cocuklar[c.pid] = c
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return list(cocuklar.values())


def hepsine(islem, surecler):
    n = 0
    for c in surecler:
        try:
            getattr(c, islem)(); n += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return n


# ---------- güç ayarı ----------
def guc_denetle_duzelt():
    duzeltilen = []
    try:
        r = subprocess.run("powercfg /qh SCHEME_CURRENT SUB_PROCESSOR PERFBOOSTMODE", shell=True,
                           capture_output=True, text=True, encoding="oem", errors="replace", timeout=20)
        ac = [l for l in r.stdout.splitlines() if "Current AC" in l]
        if ac and not ac[0].strip().endswith("0x00000000"):
            subprocess.run("powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PERFBOOSTMODE 0", shell=True, timeout=20)
            subprocess.run("powercfg /setactive SCHEME_CURRENT", shell=True, timeout=20)
            duzeltilen.append("turbo")
    except Exception as e:
        duzeltilen.append(f"turbo-okunamadi:{e}")
    try:
        k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Power\User\PowerSchemes")
        ov, _ = winreg.QueryValueEx(k, "ActiveOverlayAcPowerScheme")
        if ov.lower() != DENGELI_OVERLAY:
            subprocess.run(f"powercfg /overlaysetactive {DENGELI_OVERLAY}", shell=True, timeout=20)
            duzeltilen.append(f"overlay({ov})")
    except Exception as e:
        duzeltilen.append(f"overlay-okunamadi:{e}")
    return duzeltilen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--aralik", type=float, default=10)
    ap.add_argument("--log", default=str(KOK / "sonuclar" / "termal" / "termal_log.csv"))
    ap.add_argument("--tek", action="store_true")
    ap.add_argument("--sinama", action="store_true", help="mekanizma sınaması: eşik 0 °C, kısa süreler, 40 sn sonra çık")
    a = ap.parse_args()
    global CPU_DURAKLAT, CPU_DEVAM, DURAKLAT_SURE_SN, MAKS_DURAKLAMA_SN, GUC_DENETIM_SN
    if a.sinama:
        CPU_DURAKLAT, CPU_DEVAM, DURAKLAT_SURE_SN, MAKS_DURAKLAMA_SN, GUC_DENETIM_SN = 0.0, -1.0, 5, 15, 10**9
        bitis = time.time() + 40

    logp = Path(a.log); logp.parent.mkdir(parents=True, exist_ok=True)
    yeni = not logp.exists()
    f = open(logp, "a", newline="", encoding="utf-8"); w = csv.writer(f)
    if yeni:
        w.writerow(["zaman", "cpu_c", "gpu_c", "gpu_kullanim", "gpu_w", "ac", "pil", "egitim_surec", "durum"])
    try:
        cpu = CpuSicaklik()
    except OSError as e:
        olay(f"TERMAL-HATA CPU sayacı açılamadı ({e}); yalnız GPU izlenecek")
        cpu = None

    durum = "NORMAL"          # NORMAL | DURAKLATILDI | PIL
    sicak_bas = acil_bas = duraklama_bas = pil_bas = None
    duraklamalar = deque()
    son_guc = 0.0
    olay(f"TERMAL-BEKCI-BASLADI pid={os.getpid()} aralik={a.aralik}s log={logp}")

    while True:
        t = time.time()
        c = cpu.oku() if cpu else None
        g, gu, gw = gpu_oku()
        ac, pil = ac_takili()
        egit = egitim_surecleri()
        w.writerow([simdi(), c, g, gu, gw, int(ac), pil, len(egit), durum]); f.flush()
        if a.tek:
            print(f"cpu={c} gpu={g} kullanim={gu} guc={gw} ac={ac} pil={pil} egitim_surec={len(egit)}")
            return

        cpu_s = c is not None and c >= CPU_DURAKLAT
        gpu_s = g is not None and g >= GPU_DURAKLAT
        cpu_a = c is not None and c >= CPU_ACIL
        gpu_a = g is not None and g >= GPU_ACIL

        # Kademe 3: ACİL
        acil_bas = (acil_bas or t) if (cpu_a or gpu_a) else None
        if acil_bas and t - acil_bas >= ACIL_SURE_SN and egit:
            n = hepsine("resume", egit); n = hepsine("kill", egitim_surecleri())
            olay(f"TERMAL-ACIL cpu={c} gpu={g} {ACIL_SURE_SN}s boyunca acil eşik üstü → {n} eğitim süreci öldürüldü; koşum yeniden koşulmalı")
            ASKIDA.clear(); durum, acil_bas, sicak_bas = "NORMAL", None, None

        # PİL
        if not ac and durum != "PIL" and egit:
            ASKIDA[:] = egit; hepsine("suspend", ASKIDA); durum, pil_bas = "PIL", t
            olay(f"TERMAL-PIL AC çekildi (pil %{pil}) → eğitim askıya alındı; {PIL_OLDUR_SN}s içinde AC gelmezse öldürülecek")
        elif durum == "PIL":
            if ac:
                hepsine("resume", ASKIDA); ASKIDA.clear(); durum = "NORMAL"
                olay(f"TERMAL-DEVAM AC geri geldi → eğitim sürdürüldü")
            elif t - pil_bas >= PIL_OLDUR_SN:
                hepsine("resume", ASKIDA); n = hepsine("kill", egitim_surecleri())
                ASKIDA.clear(); durum = "NORMAL"
                olay(f"TERMAL-ACIL AC {PIL_OLDUR_SN}s gelmedi → {n} eğitim süreci öldürüldü")

        # Kademe 1: DURAKLAT / DEVAM
        if durum == "NORMAL":
            sicak_bas = (sicak_bas or t) if (cpu_s or gpu_s) else None
            if sicak_bas and t - sicak_bas >= DURAKLAT_SURE_SN and egit:
                ASKIDA[:] = egit; n = hepsine("suspend", ASKIDA)
                durum, duraklama_bas, sicak_bas = "DURAKLATILDI", t, None
                duraklamalar.append(t)
                while duraklamalar and t - duraklamalar[0] > KRITIK_PENCERE_SN:
                    duraklamalar.popleft()
                olay(f"TERMAL-DURAKLAT cpu={c} gpu={g} → {n} eğitim süreci askıya alındı (en fazla {MAKS_DURAKLAMA_SN}s)")
                if len(duraklamalar) >= KRITIK_SAYI:
                    olay(f"TERMAL-KRITIK son {KRITIK_PENCERE_SN // 60} dk'da {len(duraklamalar)} duraklatma → şef müdahalesi gerekli")
        elif durum == "DURAKLATILDI":
            serin = (c is None or c <= CPU_DEVAM) and (g is None or g <= GPU_DEVAM)
            if serin or t - duraklama_bas >= MAKS_DURAKLAMA_SN:
                hepsine("resume", ASKIDA)
                olay(f"TERMAL-DEVAM cpu={c} gpu={g} {int(t - duraklama_bas)}s sonra eğitim sürdürüldü" + ("" if serin else " (süre sınırı; hâlâ sıcak)"))
                ASKIDA.clear(); durum = "NORMAL"

        # Güç ayarı
        if t - son_guc >= GUC_DENETIM_SN:
            son_guc = t
            d = guc_denetle_duzelt()
            if d:
                olay(f"GUC-AYAR-DUZELTILDI {','.join(d)}")

        if a.sinama and time.time() > bitis:
            hepsine("resume", ASKIDA)
            olay("TERMAL-SINAMA-BITTI")
            return
        time.sleep(max(1.0, a.aralik - (time.time() - t)))


if __name__ == "__main__":
    # Gözetmen: bekçi hata verirse askıdaki eğitimi sürdürür, olayı bildirir ve 5 sn sonra yeniden başlar.
    # Hiçbir durumda eğitim süreçleri donuk bırakılmaz.
    while True:
        try:
            main()
            break
        except KeyboardInterrupt:
            break
        except Exception as e:
            olay(f"TERMAL-HATA {type(e).__name__}: {e} → askıdakiler sürdürülüyor, bekçi yeniden başlıyor")
            hepsine("resume", ASKIDA); ASKIDA.clear()
            if "--tek" in sys.argv or "--sinama" in sys.argv:
                raise
            time.sleep(5)
        finally:
            hepsine("resume", ASKIDA)
