# queues/

Every run queue exactly as executed. `*.jsonl` lists one run per line (policy, seed, parent run, stage, stop rules and the exact command); `*.beklenti.json` is the expectation file written before the queue started and never changed afterwards. `BASLAT-*.ps1` are the launch scripts. Absolute paths refer to the original workspace.

Queue names: `k4-*` = S1, `k4-d2k-*` = S2, `k4-d2kb-*` = S3, `c4-*` = S4, `k5-*` = locked test; `tur` = search turn, `dogrulama` = validation, `e1` = extra seeds of the finalists, `p0` = B0 calibration, `duman` = smoke run.
