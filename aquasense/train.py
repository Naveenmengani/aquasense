"""Train on a stratified split and export portable inference and evaluation data."""
import argparse
import json
from pathlib import Path
from urllib.request import urlretrieve
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from .schema import KEYS, feature_metadata

ROOT = Path(__file__).resolve().parents[1]
URL = "https://raw.githubusercontent.com/alisaqi/WaterQualityDataset/main/water_potability.csv"

def pack_tree(tree):
    t = tree.tree_
    return {"left": t.children_left.tolist(), "right": t.children_right.tolist(),
            "feature": t.feature.tolist(), "threshold": t.threshold.tolist(),
            "prob": [(v[0][1] / max(sum(v[0]), 1)) if len(v[0]) > 1 else float(tree.classes_[0] == 1)
                     for v in t.value]}

def export_model(pipeline, name):
    imputer = pipeline.steps[0][1]
    model = pipeline.steps[-1][1]
    result = {"name": name, "median": imputer.statistics_.tolist()}
    if name == "Logistic regression":
        scaler = pipeline.steps[1][1]
        result.update(kind="logistic", mean=scaler.mean_.tolist(), scale=scaler.scale_.tolist(),
                      coef=model.coef_[0].tolist(), intercept=float(model.intercept_[0]))
    elif name == "Random forest":
        result.update(kind="trees", trees=[pack_tree(t) for t in model.estimators_])
    else:
        result.update(kind="trees", trees=[pack_tree(model)])
    return result

def train(data_path, output):
    if not data_path.exists():
        data_path.parent.mkdir(parents=True, exist_ok=True)
        urlretrieve(URL, data_path)
    df = pd.read_csv(data_path)
    if set(KEYS + ["Potability"]) - set(df.columns):
        raise ValueError("Dataset columns do not match the expected schema")
    x, y = df[KEYS], df["Potability"].astype(int)
    if set(y.unique()) != {0, 1}:
        raise ValueError("Expected binary Potability labels")
    train_i, test_i = train_test_split(np.arange(len(df)), test_size=.2, random_state=42, stratify=y)
    fit_i, val_i = train_test_split(train_i, test_size=.25, random_state=42, stratify=y.iloc[train_i])
    candidates = {
        "Logistic regression": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                                               LogisticRegression(max_iter=2000, random_state=42)),
        "Decision tree": make_pipeline(SimpleImputer(strategy="median"),
                                        DecisionTreeClassifier(max_depth=5, min_samples_leaf=12, random_state=42)),
        "Random forest": make_pipeline(SimpleImputer(strategy="median"),
                                        RandomForestClassifier(n_estimators=48, max_depth=6, min_samples_leaf=5,
                                                               random_state=42, n_jobs=1)),
    }
    scores = []
    for name, model in candidates.items():
        model.fit(x.iloc[fit_i], y.iloc[fit_i])
        pred = model.predict(x.iloc[val_i])
        scores.append({"name": name, "validation_f1": float(f1_score(y.iloc[val_i], pred)),
                       "validation_accuracy": float(accuracy_score(y.iloc[val_i], pred))})
    winner = max(scores, key=lambda s: s["validation_f1"])["name"]
    model = candidates[winner].fit(x.iloc[train_i], y.iloc[train_i])
    pred, prob = model.predict(x.iloc[test_i]), model.predict_proba(x.iloc[test_i])[:, 1]
    metrics = {"accuracy": float(accuracy_score(y.iloc[test_i], pred)),
               "f1": float(f1_score(y.iloc[test_i], pred)), "auc": float(roc_auc_score(y.iloc[test_i], prob)),
               "confusion": confusion_matrix(y.iloc[test_i], pred, labels=[0,1]).tolist(),
               "test_count": len(test_i)}
    samples = []
    for i, p in zip(test_i[:40], prob[:40]):
        vals = {k: (None if pd.isna(v) else float(v)) for k,v in x.iloc[i].items()}
        samples.append({"id": f"OBS-{i+1:04d}", "values": vals, "label": int(y.iloc[i]), "probability": float(p)})
    stats = {"rows": len(df), "positive": int(y.sum()), "missing": int(x.isna().sum().sum()),
             "features": len(KEYS), "train": len(fit_i), "validation": len(val_i), "test": len(test_i)}
    payload = {"features": feature_metadata(), "model": export_model(model, winner), "metrics": metrics,
               "comparison": scores, "stats": stats, "samples": samples,
               "source": URL, "seed": 42}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False))
    print(json.dumps({"winner": winner, "metrics": metrics, "stats": stats}, indent=2))
    return payload

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT / "data/water_potability.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "web/model.json")
    args = parser.parse_args()
    train(args.data, args.output)
