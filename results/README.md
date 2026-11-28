# results/

Decision records and statistics of all studies. Study prefixes: `k4-` = S1, `k4-d2k-` = S2, `k4-d2kb-` = S3, `c4-` = S4.

| Files | Content |
|---|---|
| `replikasyon.md`, `hata-analizi.md` | Baseline replication; error analysis written before S1 |
| `*-esikler.json` | Guard thresholds |
| `k4-*tarama*`, `k4-*dogrulama*.json`, `*dondurma*.json` | Screening, validation and frozen finalists |
| `*-anytime.json`, `k4-*maliyet.json` | Anytime curves; budget accounting |
| `onay/` | Sealed confirmation evaluations |
| `k4-istatistik.json`, `k4-d2k-istatistik.json`, `k4-d2kb-istatistik.json`, `c4-istatistik.json` | Primary and secondary tests per study |
| `test/` | Locked test (CCPD2019/2020): lock, seal, results, statistics (`k5_istatistik.json`), S4 descriptive results (`c4/`), sensitivity without train-test duplicates |
| `harici/` | External test (CRPD): lock, seal, results, statistics |
| `c4-mekanizma.json`, `duyarlilik-eslestirme.json`, `ccpd-resmi-dogruluk.json` | Mechanism decomposition, seed-pairing sensitivity, official IoU>0.7 accuracy |
| `teshis/` | Diagnostics (label definition, high validation scores) |
| `beklenti-*.md`, `k4-mekanik-*.md` | Expectation checks and mechanical gate reports for every queue |
