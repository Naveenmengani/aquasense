"""Tune on development folds, then evaluate the frozen model on the original split."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlretrieve

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.svm import SVC

from .inference import probability
from .schema import KEYS, feature_metadata
from .selection import CLIP, FOLDS, MIN_RECALL, SEED, metrics, select, sigmoid

ROOT = Path(__file__).resolve().parents[1]
URL = "https://raw.githubusercontent.com/alisaqi/WaterQualityDataset/046c5057c21441cd96666179a9ce132bc034fb6b/water_potability.csv"
DIGEST = "904004bde729bfe3d2e195f46343bceead09e32a0eb95bb8184e7e20e029b2bf"


def load_data(path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        urlretrieve(URL, path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Dataset changed. Verify the source before comparing release metrics.")
    frame = pd.read_csv(path)
    x, y = frame[KEYS].to_numpy(), frame["Potability"].to_numpy()
    if set(np.unique(y)) != {0, 1} or np.isinf(x).any():
        raise ValueError("Expected binary labels and finite or missing measurements.")
    return x, y


def export_model(pipeline, threshold):
    imputer, scaler, transform, svm = [s for _, s in pipeline.steps]
    if not isinstance(svm, SVC):
        raise ValueError("The winner needs a different portable scorer. Keep the existing release.")
    return dict(name="RBF SVM", kind="rbf", threshold=threshold, clip=CLIP,
                median=imputer.statistics_.tolist(), mean=scaler.mean_.tolist(),
                scale=scaler.scale_.tolist(), weights=transform.kw_args["weights"],
                gamma=svm.gamma, C=svm.C, intercept=float(svm.intercept_[0]),
                vectors=svm.support_vectors_.round(8).tolist(), coef=svm.dual_coef_[0].tolist())


def evaluate(y, scores, threshold):
    return dict(**metrics(y, scores, threshold), auc=float(roc_auc_score(y, scores)),
                test_count=len(y))


def train(data_path, output):
    x, y = load_data(data_path)
    dev, test = train_test_split(np.arange(len(y)), test_size=.2, stratify=y, random_state=SEED)
    pipeline, comparison = select(x[dev], y[dev])
    threshold = comparison[0]["threshold"]
    pipeline.fit(x[dev], y[dev])
    model = export_model(pipeline, threshold)

    # Check the model that actually ships, including rounding and imputed examples.
    reference = sigmoid(pipeline.decision_function(x[test]))
    filled = pipeline.steps[0][1].transform(x[test])
    scores = np.array([probability(dict(zip(KEYS, row)), model) for row in filled])
    np.testing.assert_allclose(scores, reference, atol=1e-6, rtol=0)
    np.testing.assert_array_equal(scores >= threshold, reference >= threshold)
    result = evaluate(y[test], scores, threshold)

    # Reproduce the published v1 model on precisely the same rows.
    original = make_pipeline(SimpleImputer(strategy="median"), RandomForestClassifier(
        n_estimators=48, max_depth=6, min_samples_leaf=5, random_state=SEED, n_jobs=1))
    original.fit(x[dev], y[dev])
    baseline = evaluate(y[test], original.predict_proba(x[test])[:, 1], .5)
    samples = []
    for i, score in zip(test[:40], scores[:40]):
        values = {k: None if np.isnan(v) else float(v) for k, v in zip(KEYS, x[i])}
        samples.append(dict(id=f"OBS-{i+1:04d}", values=values, label=int(y[i]), probability=float(score)))
    stats = dict(rows=len(y), positive=int(y.sum()), missing=int(np.isnan(x).sum()),
                 features=len(KEYS), development=len(dev), folds=FOLDS, test=len(test))
    payload = dict(features=feature_metadata(), model=model, metrics=result, baseline=baseline,
                   comparison=comparison, stats=stats, samples=samples, source=URL, seed=SEED,
                   min_recall=MIN_RECALL, sha256=DIGEST)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    print(json.dumps(dict(winner=comparison[0], metrics=result, baseline=baseline, stats=stats), indent=2))
    return payload


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT / "data/water_potability.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "web/model.json")
    args = parser.parse_args()
    train(args.data, args.output)
