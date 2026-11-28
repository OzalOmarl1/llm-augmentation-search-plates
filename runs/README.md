# runs/

One folder per run, named `<date>-<time>_<policy>_s<seed>`. Each holds `config.json` (exact command, seed, policy, parent run, stamps), `metrics.json` (final and per-slice metrics), `.done` and, for training runs, the Ultralytics `args.yaml` and `results.csv` (per-epoch curves). Model weights and per-image predictions are not included. The Windows user name is masked as `KULLANICI`.
