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

## The problem in real images

### Test conditions of CCPD2019

![Real CCPD2019 test images of the six difficulty subsets and CCPD-Weather](figures/ccpd_conditions.jpg)

*Real images from the official CCPD2019 test subsets (Blur, DB, FN, Rotate, Tilt) and from CCPD-Weather. Training and validation images come only from CCPD-Base, so these conditions are rare during training. The search arms tried to close this gap with augmentation: blur, low-light, haze and resolution-loss degradations, and changes to scale, mosaic, rotation and shear. The agent's largest loss on the locked test was on FN (far and near plates, first two images of the bottom row), a condition that no development slice covered.*

### Two labels for the same plate

![Filename box versus annotated plate corners in CCPD-Base training images](figures/label_box_vs_corners.jpg)

*CCPD-Base training images. Red: the bounding box encoded in the filename. Green: the envelope of the four annotated plate corners (yellow). The two disagree (median IoU 0.838 over the 100,000 training images), and in cases like these the filename box cuts off a plate edge. In all official test subsets the two boxes coincide, so we train and validate on the corner envelope (paper, Section 4.2 and Table 3).*

### Where the remaining errors are

![The lowest-IoU validation images of the baseline](figures/low_iou_tail.jpg)

*Lowest-IoU validation images of the baseline (Online Resource 1, Fig. S1). Green: corner envelope (the label); yellow, dashed: annotated corners; magenta: predicted box. (a, b) Annotation error: the corners lie outside the visible plate, while the predicted box fits it. (c, d) Model error on strongly tilted plates: the predicted box is too tall. Only 40 of 11,035 validation images (0.36%) fall below IoU 0.85.*

## Main result: every pre-registered primary test

Table 7 of the paper. Effect: mean difference (first minus second model) in the primary metric: $S_{\mathrm{conf}}$ for confirmation; mAP@0.5:0.95 on the CCPD2019 and CCPD2020 test sets; mAP@0.5:0.95 at input size 1920 on the external CRPD test set.

| Study | Stage | Comparison (first vs second) | *n* | Effect | 95% CI | Holm *p* | Global | Met |
|---|---|---|---:|---:|---|---:|---:|:---:|
| S1 | confirmation | card agent (= B0) vs B2 m04 | 5 | −0.0011 | [−0.0045, +0.0024] | 0.509 | 1.000 | no |
| | confirmation | card agent vs B0; vs B1 | | | *skipped (same model on both sides)* | | | |
| S2 | confirmation | card agent (= B0) vs B2 m02 | 5 | −0.0019 | [−0.0036, −0.0002] | 0.038 | 0.345 | no ᵃ |
| | confirmation | card agent vs B0; vs B1 | | | *skipped (same model on both sides)* | | | |
| S3 | confirmation | A3 j06 vs B0 (H3_A) | 5 | +0.0030 | [+0.0007, +0.0054] | 0.048 | 0.263 | **yes** |
| | confirmation | A3 j06 vs B2 m04 (H3_B) | 5 | +0.0026 | [+0.0016, +0.0035] | 0.0045 | 0.022 | **yes** |
| | confirmation | A3 j06 vs B1 (= B0) (H3_C) | 5 | +0.0030 | [+0.0007, +0.0054] | 0.048 | 0.263 | **yes** ᵇ |
| S1 | locked test, CCPD2019 | B2 m04 vs B0 | 5 | +0.0082 | [+0.0041, +0.0123] | 0.036 | 0.067 | **yes** |
| | locked test, CCPD2020 | B2 m04 vs B0 | 5 | −0.0002 | [−0.0162, +0.0158] | 0.981 | 1.000 | no |
| S2 | locked test, CCPD2019 | B2 m02 vs B0 | 5 | +0.0053 | [−0.0026, +0.0131] | 0.549 | 0.961 | no |
| | locked test, CCPD2020 | B2 m02 vs B0 | 5 | +0.0239 | [+0.0080, +0.0397] | 0.084 | 0.168 | no |
| S3 | locked test, CCPD2019 | A3 j06 vs B0 | 5 | −0.0067 | [−0.0142, +0.0009] | 0.356 | 0.569 | no |
| | locked test, CCPD2020 | A3 j06 vs B0 | 5 | −0.0068 | [−0.0316, +0.0180] | 0.981 | 1.000 | no |
| | locked test, CCPD2019 | A3 j06 vs B2 m04 | 5 | −0.0116 | [−0.0170, −0.0063] | 0.031 | 0.053 | **yes** |
| | locked test, CCPD2020 | A3 j06 vs B2 m04 | 5 | −0.0208 | [−0.0562, +0.0147] | 0.549 | 0.961 | no |
| S4 | external test (CRPD) | A3′ j06 vs π₀ (H4_A) | 10 | 0.0000 | [−0.0053, +0.0054] | 0.990 | 1.000 | no |
| | external test (CRPD) | A3′ j06 vs B0 (H4_B) | 10 | −0.0029 | [−0.0071, +0.0013] | 0.309 | 0.961 | no |

B0: Ultralytics default augmentation; B1: random search; B2: Ultralytics genetic tuner; A3 / A3′: feedback LLM agent of S3 / S4; π₀: shared starting policy of S4 (the S1 tuner finalist m04). 95% CI: *t* interval with the degrees of freedom of the test (S1 confirmation: pooled variance, df 10; otherwise paired, df 4 or 9). Holm *p*: correction within each pre-registered family (confirmation per study, the eight locked-test comparisons together, the two S4 tests together). Global: one Holm correction over all 15 tests (sensitivity analysis, not pre-registered). Met: Holm *p* < 0.05 and, in the confirmation families of S1–S3 and the external family of S4, |effect| at least the margin (0.0021 and 0.0037). ᵃ *p* < 0.05 but below the margin. ᵇ Repeats H3_A because B1 had no finalist.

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

CCPD2019 and CCPD2020: <https://github.com/detectRecog/CCPD>. CRPD: <https://github.com/yxgong0/CRPD>. Apart from the CCPD2019 example images in [`figures/`](figures/) (MIT licence of CCPD), no dataset image is redistributed here; the scripts download and convert the official releases.

## Licence

Code (`scripts/`, `tools/`): MIT License (see [`LICENSE`](LICENSE)). All other files: Creative Commons Attribution 4.0 International (CC BY 4.0).

## Citation

The paper is under review. Citation details will be added here after publication.
