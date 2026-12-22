"""Evaluate a separately sourced, fully measured CSV without retraining.

Review provenance, units, sampling independence and label definitions first.
The overlap checks cannot prove independence or detect every transformed copy.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from aquasense.schema import KEYS, validate_sample
from aquasense.selection import metrics
from aquasense.train import DIGEST
from .frozen import MODEL_DIGEST, frozen_model, score


def fingerprint(row):
    return tuple(round(float(row[k]), 6) if row[k].strip() else None for k in KEYS)


def evaluate(path, source, original=Path("data/water_potability.csv")):
    if not source.strip():
        raise ValueError("Describe the independent source and label protocol")
    model = frozen_model()
    if hashlib.sha256(original.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("The original dataset must match the v2 release")
    with original.open(encoding="utf-8-sig", newline="") as f:
        known = {fingerprint(row) for row in csv.DictReader(f)}
    ids, seen, x, y = set(), set(), [], []
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        if sorted(rows.fieldnames or []) != sorted(["sample_id", *KEYS, "Potability"]):
            raise ValueError("Expected sample_id, nine named features and Potability")
        for index, row in enumerate(rows, 2):
            if None in row or None in row.values():
                raise ValueError(f"Incomplete or extra cells at row {index}")
            key = row["sample_id"].strip()
            if not key or key in ids or row["Potability"] not in {"0", "1"}:
                raise ValueError(f"Missing or repeated sample ID, or invalid label at row {index}")
            values = validate_sample({k: row[k] for k in KEYS})
            signature = fingerprint(row)
            if signature in seen or signature in known:
                raise ValueError(f"Duplicate measurements or overlap with v2 at row {index}")
            seen.add(signature)
            ids.add(key)
            x.append([values[k] for k in KEYS])
            y.append(int(row["Potability"]))
    if set(y) != {0, 1}:
        raise ValueError("Require both classes to evaluate errors")
    result = metrics(np.array(y), score(x, model), model["threshold"])
    (tn, fp), (fn, tp) = result["confusion"]
    result.update(n=len(y), source=source, model_sha256=MODEL_DIGEST,
                  dataset_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                  majority_accuracy=max(tn + fp, tp + fn) / len(y),
                  balanced_accuracy=(tn / (tn + fp) + tp / (tp + fn)) / 2)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--source", required=True, help="Source and label protocol")
    parser.add_argument("--original", type=Path, default=Path("data/water_potability.csv"))
    args = parser.parse_args()
    print(json.dumps(evaluate(args.csv, args.source, args.original), indent=2))
