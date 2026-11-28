# scripts/

All experiment code of the study (Python). Comments and identifiers are in Turkish; see the naming glossary in the main README.

| Group | Main files |
|---|---|
| Data | `veri_indir.py`, `veri_indir_ccpd2020.py`, `veri_indir_crpd.py` (download and integrity checks); `ccpd_to_yolo.py`, `crpd_to_yolo.py` (conversion with corner-envelope labels, slices, purification) |
| Training | `rakip_kos.py` (wrapper around Ultralytics 8.4.174; refuses any test-set path), `ek_aug_yardim.py` (extra degradations) |
| Search and decisions | `k4_ortak.py` (shared definitions), `k4_kartlar.py` (card agent), `k4_kuyruk_uret.py` (queue generation), `k4_mekanik_kapi.py` (mechanical gate), `k4_karar.py` (screening/validation decisions) |
| Sealed evaluations | `onay_degerlendir.py` (confirmation), `k5_test_degerlendir.py`, `k5_ortak.py` (locked test), `harici_kilit.py`, `harici_degerlendir.py` (external test), `c4_test_degerlendir.py` (S4 on CCPD tests) |
| Analyses | `c4_mekanizma.py` (mechanism decomposition), `duyarlilik_eslestirme.py` (seed-pairing sensitivity), `duyarlilik_tekrar_cikarilmis.py` (sensitivity without train-test duplicates), `ccpd_resmi_dogruluk.py` (official IoU>0.7 criterion), `capraz_calisma_ozet.py` |
| Tests | `testler/` (unit tests and diagnostics; `test_k5.py`, `test_c4.py` run without a GPU) |

Run `python tools/restore_layout.py` once before using the scripts (see the main README).
