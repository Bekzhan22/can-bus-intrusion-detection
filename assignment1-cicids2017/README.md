# DLC Assignment 1: Part A, Leakage-Free Data Engineering & Split Audit (CIC-IDS2017)

Course: Deep Learning in Cybersecurity (Astana IT University, 2026–2027).
This repository contains **Part A**: data cleaning, a leakage audit, a leak-free 70/15/15 split and train-only preprocessing.

## Dataset
CIC-IDS2017 (Canadian Institute for Cybersecurity, University of New Brunswick), in the Kaggle **parquet "no-metadata"** release:
8 files such as `Benign-Monday-no-metadata.parquet`, `DoS-Wednesday-no-metadata.parquet`, … (2,313,810 flows).
The data is **not** included in this repository. Download it yourself and point `DATA_DIR` at the folder.
The notebook also reads the original `MachineLearningCVE` CSVs.

## How to run
```bash
pip install -r requirements.txt
jupyter notebook Assignment1_PartA_CICIDS2017.ipynb
```
1. Set `DATA_DIR` in the first code cell.
2. Optionally set `SAMPLE_FRAC` (for example 0.2) for a reproducible fixed-seed subsample on weak hardware.
3. Run all cells. The processed splits, imputer and scaler, and `feature_decisions.csv` are written to `artifacts_partA/` and reused in Parts B–D.

## Main results
| | |
|---|---|
| Flows / classes | 2,313,810 / 15 (BENIGN 85.5 %) |
| NaN / ±Inf | 0 / 0 (already cleaned in this release) |
| Constant / near-constant / duplicated columns | 8 / 4 / 13 |
| Duplicate rows / label conflicts | 114,808 / 309 |
| Retained features | 59 |
| Max single-feature AUC (leakage audit, Train rows) | 0.83 (`Fwd IAT Std`), with 5 features flagged |
| Split (Train / Val / Test) | 1,540,000 / 332,000 / 327,002, zero group overlap |
| Class shift (TVD train–val / train–test) | 0.016 / 0.020 |
| Attack share per split | 15.7 % / 14.5 % / 14.2 % |

## Generative-AI disclosure
Parts of the notebook code and its markdown explanations were drafted with the help of an AI assistant (Claude, Anthropic).
I ran the notebook on the dataset myself, checked every reported number, and I can explain every step during the defence.

## Parts B–D
Run after Part A, from the same folder (they read `artifacts_partA/splits.npz`):

| Notebook | Content | CPU time |
|---|---|---|
| `Assignment1_PartB_Baselines.ipynb` | Dummy, Logistic Regression, Decision Tree, Random Forest, HistGradientBoosting; Val-tuned threshold, Test metrics, per-class recall, feature importance | ~3–6 min |
| `Assignment1_PartC_MLP.ipynb` | PyTorch MLP (BatchNorm, Dropout, weighted BCE, early stopping), comparison with Part B | ~2–5 min |
| `Assignment1_PartD_Robustness.ipynb` | 5-seed mean ± std, class/feature shift, leave-one-attack-family-out, error analysis, operating points | ~8–12 min (`QUICK=True`: ~4 min) |

`Assignment1_Rubric_Extras.ipynb` adds the remaining rubric items (validation-tuned C / depth / learning rate, ms per 1,000 flows, residual MLP with cosine LR and lr/wd tuning, threshold sweep, 3-seed table with baselines, shift stress test, 3 error cases), ~5 min with `QUICK=True`.

`DEFENCE_CHEATSHEET.md` lists the key numbers and likely defence questions.

## Report
`Assignment1_Report_Bulgankhan.pdf` is the full report for Parts A–D.
`Assignment1_Report_Checks.ipynb` contains the extra checks used in it (single-feature audit, operating points, high-rate slice, 3 error cases). It was written and executed by an AI assistant on the saved Part A split.
