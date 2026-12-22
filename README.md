# AquaSense

**Water quality modelling and analytics workspace**

Explore labelled water measurements, compare classification models and run individual or batch predictions through a responsive dashboard.

[Live browser dashboard](https://naveenmengani.github.io/aquasense/) · [Learning guide](docs/LEARNING-GUIDE.md) · [Automated checks](https://github.com/Naveenmengani/aquasense/actions/workflows/check.yml)

![AquaSense dashboard mark](web/mark.svg)

## Features

- Overview with held-out prediction scores, accuracy and dataset statistics
- Nine-input prediction lab with validation and saved run history
- CSV batch analysis with a downloadable template and result export
- Release comparison, precision, recall, F1, ROC AUC and confusion matrix
- Label-filtered dataset explorer
- FastAPI endpoints and SQLite persistence in the local full-stack version
- Responsive dashboard, Docker container and GitHub Actions checks

## Evaluation

AquaSense v2 uses a radial basis function support vector machine (RBF SVM). Both releases used the same **656 held-out records** from the public dataset. These results measure performance on one split. They have no independent external validation.

| Test metric | v1 Random Forest | v2 RBF SVM |
| --- | ---: | ---: |
| Accuracy | 64.2% | **64.9%** |
| Correct predictions | 421 | 426 |
| Positive recall | 12.1% | 41.0% |
| Precision | 75.6% | 57.1% |
| F1 | 0.209 | 0.477 |
| ROC AUC | 0.649 | 0.697 |
| False positives | 10 | 79 |
| False negatives | 225 | 151 |

The model found 105 of 256 samples labelled potable, up from 31. It also classified 79 of 400 negative examples as positive. The net gain was five correct predictions. The score is uncalibrated and cannot certify drinking-water safety.

### Selection protocol

1. Verify the dataset checksum. Preserve the original stratified test split with seed 42.
2. Use five stratified folds within the remaining 2,620 rows. Learn medians and scaling from each fitting fold and cap standardized inputs at ±3.
3. Compare 26 configurations across logistic regression, polynomial features, random forests including class weighting, gradient boosting and RBF SVMs. Search cutoffs from 0.20 through 0.70. Maximize pooled validation accuracy subject to at least 45% positive recall. This development constraint was chosen to address the low recall in v1. F1 and ROC AUC break ties.
4. Refit the selected SVM with C = 6, gamma = 0.2 and a cutoff of 0.42. Conductivity, organic carbon, trihalomethanes and turbidity use a scale factor of 0.2 after standardization. All nine inputs contribute.
5. Compare the portable scorer against scikit-learn on every test row and reproduce the original forest for comparison.

The winner reached 70.2% accuracy and 50.8% positive recall during selection. Those numbers are optimistic estimates because they guided tuning. Held-out recall fell below the development target. For a stronger estimate, evaluate a frozen model on independently collected samples.

## External stress test

The frozen model was compared with French laboratory compliance flags on 42,840 treatment and transport records and 308 distribution records. Agreement was 55.6% and 44.5%, respectively. Each sample had five or six matching measurements. The remaining inputs used development medians. The outcome differs from potability, so these figures are separate from the original test accuracy.

The prediction lab now flags inputs beyond the model’s clipping limits. Batch CSV exports identify the affected columns. [Read the source, error counts, limitations and reproduction steps](docs/EXTERNAL-EVALUATION.md).

## Run locally

Install Python 3.12 and use a terminal in the project folder.

```bash
python -m venv .venv
```

Activate the environment on Windows PowerShell with `.venv\Scripts\Activate.ps1` or on macOS/Linux with `source .venv/bin/activate`.

```bash
python -m pip install -r requirements.txt
python -m uvicorn aquasense.api:app --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). API documentation is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). The server saves runs in `data/runs.sqlite3`.

## Train and verify

```bash
python -m aquasense.train
python -m pytest -q
node --check web/app.js
node tests/check_scores.cjs
```

Training downloads a pinned revision of the source CSV if missing. The checksum protects the comparison from changes in row order or content. Use `--data path/to/file.csv` to provide the dataset and `--output path/to/model.json` to write elsewhere. Retraining replaces the exported model and metrics. Update the evaluation figures above after a new run.

## Docker

```bash
docker compose up --build
```

Open the same local address. The named volume preserves API runs across restarts. The service has no login and is intended for local development.

## Architecture

```mermaid
flowchart TD
  UI[Responsive dashboard] --> Model[Portable model JSON]
  UI --> API[FastAPI local server]
  API --> Model
  API --> DB[(SQLite)]
  Train[Training and evaluation] --> Model
  CSV[Public dataset] --> Train
```

GitHub Pages serves the dashboard and portable model. Predictions and history run in the browser there. The local server supports the API and database. No live sensors are connected.

## Project structure

```text
aquasense/     Python schema, training, inference, API and storage
web/           Dashboard, portable model and styles
tests/         Automated validation and API tests
docs/          Code walkthrough and practice exercises
data/          Downloaded training CSV and local database
```

## Data

Source CSV from [WaterQualityDataset](https://github.com/alisaqi/WaterQualityDataset/blob/main/water_potability.csv), also distributed through the [Water Potability dataset page](https://www.kaggle.com/datasets/adityakadiwal/water-potability). The raw CSV is downloaded on demand and is not committed. Consult the source for its terms before redistribution. The exported JSON includes 40 held-out examples and 1,775 transformed support vectors. Treat it as public data. Keep private measurements out of this training pipeline.

Read the [learning guide](docs/LEARNING-GUIDE.md) for the code, tools and exercises.
