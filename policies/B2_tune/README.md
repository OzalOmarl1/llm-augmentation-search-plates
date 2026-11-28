# varyantlar/B2_tune — B2 genetik arama sürücüsü (geri beslemeli)

*(makale için sonradan eklendi — deney-gelistirici, K4b, 2026-10-08)* · Protokol: `hipotezler/K4-protokol.md` §6.2, §7.2, §10.

| Dosya | Ne |
|---|---|
| `surucu.py` | sürücü (alt komutlar `baslat`, `oner`, `oku`, `mod`, `durum`) |
| `durum.json` | sürücü durumu: B0 satırı, mutasyonlar, istekler, sonuçlar, uygunluk, **RNG durumu** (elle düzenleme) |
| `tune/tune_results.ndjson` | ultralytics `Tuner`'ın kendi geçmiş biçimi; `Tuner._mutate` bunu okur |
| `politika_mNN.json` (+`.sha256`) | her mutasyonun politika dosyası (`tune_politika_dosyasi`, uzay/2); `varyantlar/k4_politikalar.json`'a da kaydedilir |
| `_duman/` | duman kum havuzu (rejim duman, varyant öneki `k4_duman_B2_m`); asıl durumu ETKİLEMEZ |
| `test_surucu.py` | CPU testleri (sahte sonuçlarla birkaç geri besleme adımı) |

## Ne yapar
- **Operatör:** kurulu ultralytics 8.4.174 `Tuner._mutate(n=9, sigma=0.2)` çağrılır. Ultralytics kaynağı değişmez.
  Tuner nesnesi `object.__new__` ile kurulur, çünkü `__init__` model yükler ve `runs/` altına dizin açar.
- **Uzay:** `tune_uzayi('arama_uzayi/2', ek_aug_dahil=True)`, 32 anahtar. Geçmişin 1. satırı B0 s1'dir
  (`tune_varsayilan`, uygunluk 0.96313).
- **Uygunluk:** (S_bh(B0,1) + Δ̄_T) × 1[§3 korumaları].
  - Mod kararından önce ve Mod A'da Δ̄_T = Δ(v,1). Mod B'de Δ̄_T = ½[Δ(v,1) + Δ(v,2)].
  - B0 değerleri §1 sabitleridir.
- **Tohum:** `np.random.default_rng` tek bir tohum-0 `Generator`'a sarılır. Generator durumu her adımda
  `durum.json`'a yazılır, böylece çağrılar ayrı süreçlerde olsa da akış kesintisiz ve tekrarlanabilir.
  Her çağrıda yeniden tohum 0 vermek her adımda aynı maske ve gürültü vektörünü üretirdi; bu, GA'yı yozlaştırır.
- **Geri besleme zorunlu:** önceki bütün mutasyonların uygunluğu bilinmeden yeni mutasyon önerilmez
  (`SÜRÜCÜ: geri besleme bekleniyor`, rc=2).
- **Ölçüm (§6.2):** m01 ve m02 her zaman s1 + s2 ile istenir. Diğer mutasyonlar Mod A'da yalnız s1, Mod B'de s1 + s2 ile.
  Mod B'ye geçilince eksik s2'ler (ör. m03 s2) yeni mutasyondan önce istenir.
- **Teknik arıza (§4.1(c)):**
  - rc≠0 ya da NaN olursa aynı politika aynı seed'le bir kez yeniden istenir.
  - İkinci arızada uygunluk 0 olur.
  - Mekanik kapı ihlali olursa sürücü durur; şef inceler.
- **Bütçe:** en çok 8 mutasyon (Mod A) ya da 6 mutasyon (Mod B). Kol N'i B0 dahil 9 ya da 7'dir.
- **Bilgi akışı (§10):**
  - Sürücü yalnız kendi varyantlarının sonuçlarını okur. Diğer kolların `.done` ve `metrics` dosyalarını açmaz;
    süzmeyi `config.json` üzerinden yapar.
  - Onay ve test yolları `k4_ortak.okuma_izni(rol='B2')` ile reddedilir.
  - Mod bilgisi olarak yalnız şefin kararı (A/B) verilir.

## ORKESTRASYON — şef her B2 adımından sonra sürücüyü çağırır

Bütün komutlar WS kökünden ve `env/.venv/Scripts/python.exe -I` ile çalıştırılır. Kuyrukları her zaman `--kademeli`
ile başlatın: sürücü yeni kuyruk dosyasının sonuna mekanik kapı satırını (aşama 3) ekler.

```
SK=../../.claude/skills/konudan-makale/scripts
PY="env/.venv/Scripts/python.exe -I"
S="$PY varyantlar/B2_tune/surucu.py"
```

1. **Hazır (K4b yaptı):** `baslat` yapıldı. m01 önerildi; s1 ve s2 satırları `kuyruk/k4-tur1.jsonl` içinde
   (3. ve 10. satır).
2. **k4-tur1 bitince** (kuyruk damgası `runs/kuyruklar/k4-tur1.KUYRUK.done`):
   - `$S oku`: m01'in s1 ve s2 sonucu okunur, uygunluk (s1) hesaplanır.
   - `$S oner --kuyruk k4-b2-m02 --yaz`: m02, s1 + s2 olarak yazılır. Dosyalar `kuyruk/k4-b2-m02.jsonl` (+ mekanik
     satır) ve `.beklenti.json`.
   - Şef kuyruğu başlatır: `kuyruk.py kos k4-b2-m02 --kademeli` + `izle`.
3. **k4-b2-m02 bitince:**
   - `$S oku`
   - `$S oner --kuyruk k4-b2-m03 --yaz` (m03, s1) → şef başlatır.
4. **Mod kararı** (tur 1'in 6 ölçüm politikası tamamlanınca):
   - `$PY scripts/k4_karar.py mod` (şef).
   - Sonra `$S mod --mod A|B`. Sürücüye yalnız karar verilir; σ̂_Δ bileşenleri verilmez.
5. **Döngü** (her B2 adımı için):
   - `$S oku`
   - `$S oner --kuyruk k4-b2-mNN --yaz`
   - Şef kuyruğu başlatır.
   - Mod B'de ilk istek m03 s2 olur (eksik seed).
   - Bütçe dolunca `oner` rc=2 ile "bütçe doldu" der.
6. **Karıştırma (isteğe bağlı):** bir sonraki tur kuyruğu (ör. `k4-tur2`) BAŞLATILMADAN önce
   `$S oner --kuyruk k4-tur2 --yaz` çalıştırılabilir. Bu, B2'nin bir adımını o kuyruğa ekler (§6.3 "kollar
   dönüşümlü"). Bir kuyrukta en fazla BİR B2 adımı olabilir, çünkü sonraki adım bu adımın sonucuna bağlıdır.
7. **Teknik arıza:** `oku` arızayı kaydeder. Sonraki `oner` aynı satırı bir kez yeniden ister. İkinci arızada
   uygunluk 0 olur ve döngü devam eder.
8. **Durum:** `$S durum`. Bu tablo yalnız B2'nin kendi uygunluklarını gösterir; ajana aktarılmaz.

**Duman kum havuzu (k4-duman):** `k4-duman` kuyruğunun 4. satırı `k4_duman_B2_m01`'dir (s1). Duman bitince
geri besleme yolunu uçtan uca denemek için:
`$S --durum-dizini varyantlar/B2_tune/_duman --varyant-onek k4_duman_B2_m --rejim duman oku`
Asıl `durum.json` bundan etkilenmez.

## Beyan (makale, §7.2)
- B2'nin uzayında flipud, bgr, cutmix, copy_paste ve close_mosaic de vardır. Bunlar B1'de ve ajan kolunda varsayılanda
  sabittir.
- Ayrık ek boyutlar (motion k_max, jpeg kalite) Tuner'da sürekli mutasyona girer. Politika dosyasında en yakın izinli
  değere izdüşürülür. Tuner geçmişinde ham değer tutulur.
- Kalıcı tek Generator, ultralytics'in her çağrıda tohumsuz `default_rng()` almasının tohumlanmış karşılığıdır.
