# AquaSense

**Water quality modelling and analytics workspace**

Explore labelled water measurements, compare classification models and run individual or batch predictions through a responsive dashboard.

[Live browser dashboard](https://naveenmengani.github.io/aquasense/) · [Learning guide](docs/LEARNING-GUIDE.md) · [Automated checks](https://github.com/Naveenmengani/aquasense/actions/workflows/check.yml)

![AquaSense dashboard mark](web/mark.svg)

## Features

- Overview with held-out prediction scores, accuracy and dataset statistics
- Nine-input prediction lab with validation and saved run history
- CSV batch analysis with a downloadable template and result export
- Model comparison, F1, ROC AUC and confusion matrix
- Label-filtered dataset explorer
- FastAPI endpoints and SQLite persistence in the local full-stack version
- Responsive dashboard, Docker container and GitHub Actions checks

## Evaluation

The included model was selected by validation F1 on a stratified split with seed 42. The source contains 3,276 records and nine features. The selected Random Forest achieved **64.2% accuracy**, **0.209 F1** and **0.649 ROC AUC** on 656 held-out records. The confusion matrix contains 390 true negatives, 10 false positives, 225 false negatives and 31 true positives.

The positive-class recall is low. These results are unsuitable for certifying water safety. Obtain accredited laboratory testing and appropriate expert review for real decisions. The scores are uncalibrated model outputs.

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
```

Training downloads the source CSV if missing. Use `--data path/to/file.csv` to provide the dataset and `--output path/to/model.json` to write elsewhere. Retraining replaces the exported model and metrics. Update the evaluation figures above after a new run.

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

Source CSV from [WaterQualityDataset](https://github.com/alisaqi/WaterQualityDataset/blob/main/water_potability.csv), also distributed through the [Water Potability dataset page](https://www.kaggle.com/datasets/adityakadiwal/water-potability). The raw CSV is downloaded on demand and is not committed. Consult the source for its terms before redistribution. The exported JSON contains 40 held-out examples for exploration.

Read the [learning guide](docs/LEARNING-GUIDE.md) for the code, tools and exercises.
