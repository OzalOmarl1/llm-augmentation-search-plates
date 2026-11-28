# LLM Agents versus Classical Augmentation Policy Search for License Plate Detection

[![Code licence: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)
[![Records licence: CC BY 4.0](https://img.shields.io/badge/records-CC%20BY%204.0-lightgrey.svg)](#licence)
[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](env/README.md)
[![Ultralytics 8.4.174](https://img.shields.io/badge/ultralytics-8.4.174-orange.svg)](baseline/README.md)

Code, pre-registrations and complete experiment records of the paper

> **LLM Agents versus Classical Augmentation Policy Search for License Plate Detection: Four Pre-Registered, Budget-Matched Studies with Locked and External Tests**
> Ozal Omarli, Ufuk Asil — Faculty of Engineering, OSTIM Technical University, Ankara, Türkiye

![Gains of the two S4 finalists over the Ultralytics default](figures/fig1_gains.png)

*Fig. 1 of the paper. Gains of the two S4 finalists over the Ultralytics default B0 in mAP@0.5:0.95 (paired mean differences over seeds 4–13, 95% confidence intervals); right: mean scores B0 → agent / tuner policy. Only the agent bar at input size 1920 belongs to a pre-registered primary test; all other bars are descriptive.*

## The study in brief

Do large language model (LLM) agents search data-augmentation policies better than classical tools? We compared LLM agents, random search and the Ultralytics genetic tuner for YOLOv8n on CCPD2019 in four internally pre-registered studies (S1–S4) with a shared search space, a common starting policy, matched seeds and an equal evaluation budget.

- **Data audit.** The filename box of CCPD-Base disagrees with the annotated plate corners (median IoU 0.838), and validation and test share 1,177 byte-identical images. We use the corner envelope as the label and remove these images from every selection list.
- **Confirmation can be wrong in sign.** The S3 feedback agent beat the default and the tuner on its pre-registered confirmation test, but fell 0.0116 mAP@0.5:0.95 behind the tuner on the locked CCPD2019 test (Holm *p* = 0.031). A tuner policy improved the default by 0.0082 (Holm *p* = 0.036).
- **Shared start, external test.** When both search arms started from that tuner policy (S4), the agent's finalist did not differ significantly from it (0.0000, Holm *p* = 0.990) or from the default (−0.0029, Holm *p* = 0.309) on the external CRPD test at input size 1920. At input size 640, both policies were 0.032 above the default (descriptive).
- **Full reporting.** All 15 pre-registered primary tests are reported in the paper; none on locked or external data favoured an agent.

### Stages of a study (S1–S3)

![Stages of a study](figures/study_flow.png)

Blue: selection stages on validation-derived slices. Green: evaluations applied once after selection. Red: the locked test, opened once after S1–S3. No result is fed back into selection. S4 replaced confirmation with ten fresh seeds and an external test set (CRPD).

## Repository layout

| Folder | Contents |
|---|---|
| [`scripts/`](scripts/) | All experiment code: data download and conversion, leakage audit, the training wrapper around Ultralytics 8.4.174, search drivers, decision rules, sealed evaluations, statistics, mechanism and sensitivity analyses; unit tests in `scripts/testler/` |
| [`tools/`](tools/) | Run wrapper and queue runner used to launch every run, plus two helpers for readers: `restore_layout.py` and `verify_preregistration.py` |
| [`preregistration/`](preregistration/) | The study protocols with their annexes, hypothesis cards and their SHA-256 fingerprints |
| [`policies/`](policies/) | Every policy proposed by every search arm, the LLM agents' prompts and raw responses, and the tuner states |
| [`queues/`](queues/) | Every run queue as executed and its expectation file, written before the queue started |
| [`runs/`](runs/) | Per-run records: exact command, seed, policy, metrics and training curves (no weights or predictions) |
| [`results/`](results/) | Decisions, frozen model lists, guard thresholds, statistics, sealed confirmation, locked-test and external-test evaluations |
| [`data/`](data/) | Our split definitions and the data manifest (no images) |
| [`baseline/`](baseline/) | The pinned Ultralytics installation and its default augmentation configuration |
| [`env/`](env/) | Locked Python environment and setup instructions |
| [`figures/`](figures/) | Figures used in this README |

Each folder has its own short README.

## Verify the pre-registration

The protocols and hypothesis cards were hashed before the runs they govern, and the paper prints these hashes (for example, the S4 protocol `262780a7…8b8c`). To check every fingerprint in the repository:

```bash
python tools/verify_preregistration.py
```

Git is configured (`.gitattributes`) to keep every file byte-identical after cloning, so the hashes stay valid on every operating system.

## Installation

Tested with Python 3.11 on Windows 11 with an NVIDIA RTX 4050 Laptop GPU (6 GB) and CUDA 12.8.

```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r env/requirements.lock --index-url https://download.pytorch.org/whl/cu128 --extra-index-url https://pypi.org/simple
```

## Reproducing the experiments

The study was run in a workspace with Turkish folder names, and the scripts and run records still use them. Run this once after cloning; it creates the original folder names as links to the English folders, without copying or changing any file:

```bash
python tools/restore_layout.py
```

Then, for example:

```bash
python -I scripts/testler/test_k5.py -v          # unit tests, no GPU needed
python scripts/veri_indir.py --ac                # download CCPD2019 from the official repository
python scripts/ccpd_to_yolo.py --help            # convert to YOLO format with corner-envelope labels
python scripts/rakip_kos.py --data <data.yaml> --seed 1 --run-dir runs/example --epochs 30 --imgsz 640 --batch 16
```

Every run of the paper is listed with its exact command, seed and policy in its queue file in `queues/` (queue runner: `tools/kuyruk.py`); absolute paths in these records refer to the original workspace.

## Experiment evidence

| Item | Where |
|---|---|
| Pre-registrations and their hashes | `preregistration/` (timeline: Supplementary Section S10 of the paper) |
| Every run (command, seed, policy) | `queues/*.jsonl`, `runs/*/config.json` |
| Baseline replication | `results/replikasyon.md`, `baseline/` |
| Error analysis of the baseline | `results/hata-analizi.md` |
| Screening, validation and frozen finalists | `results/k4-*tarama*`, `results/k4-*dogrulama*.json`, `results/k4-*dondurma*.json`, `results/c4-dondurma.json` |
| Statistics (≥ 3 seeds) | `results/k4-istatistik.json` (S1), `results/k4-d2k-istatistik.json` (S2), `results/k4-d2kb-istatistik.json` (S3), `results/c4-istatistik.json` (S4), `results/test/k5_istatistik.json` (locked test), `results/harici/c4_istatistik.json` (external test) |
| Sensitivity analyses | `results/duyarlilik-eslestirme.json` (seed pairing), `results/test/duyarlilik_tekrar_cikarilmis.json` (without train–test duplicates) |
| Mechanism decomposition (S4) | `results/c4-mekanizma.json` |
| Failed attempts and expectation checks | `results/k4-*tarama.md`, `results/beklenti-*.md`, `results/beklenti-ihlali-k3.md` |

## Naming glossary

File names and JSON keys are in Turkish because the study was run in Turkish. The most frequent terms:

| Term | Meaning | Term | Meaning |
|---|---|---|---|
| `k4`, `Ç1` | Study S1 (10k proxy regime) | `tarama` | screening |
| `k4-d2k` | Study S2 (2k regime, subset seed 0) | `dogrulama` | validation |
| `k4-d2kb` | Study S3 (2k regime, subset seed 1) | `onay` | confirmation |
| `c4` | Study S4 | `final` | final seeds |
| `k5` | locked test (CCPD2019/2020) | `harici` | external test (CRPD) |
| `tur` | search turn | `p0` | B0 calibration |
| `e1` | extra seeds 4–5 of the finalists | `duman` | smoke run |
| `beklenti` | expectation written before a queue | `mekanik` | mechanical gate check |
| `dondurma` | frozen model list | `esikler` | guard thresholds |
| `istatistik` | statistics | `MUHUR`, `KILIT` | seal, lock |
| `varyant`, `politika` | policy | `istem`, `yanit`, `gerekce` | prompt, response, rationale |
| `B1_rastgele` | random search | `B2_tune` | genetic tuner |
| `A3_llm` | LLM feedback agent | `H01`–`H09` | hypothesis cards of the card agent |
| `dilim` | development slice | `sizinti` | leakage audit |
| `teshis` | diagnosis | `hata-analizi` | error analysis |
| `kosum` | run | `kuyruk` | queue |
| `asama` | stage | `ebeveyn` | parent run |

## Data

CCPD2019 and CCPD2020: <https://github.com/detectRecog/CCPD>. CRPD: <https://github.com/yxgong0/CRPD>. No dataset image is redistributed here; the scripts download and convert the official releases.

## Licence

Code (`scripts/`, `tools/`): MIT License (see [`LICENSE`](LICENSE)). All other files: Creative Commons Attribution 4.0 International (CC BY 4.0).

## Citation

The paper is under review. Citation details will be added here after publication.
