"""Compare frozen AquaSense scores to recorded compliance on French treated water.

This is a partial-input transfer stress test, not external potability validation.
Only aggregate counts leave the analysis. See docs/EXTERNAL-EVALUATION.md.
"""
import csv
import hashlib
import io
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from urllib.request import urlretrieve
from zipfile import ZipFile

import numpy as np

from aquasense.schema import FEATURES, KEYS
from .frozen import MODEL_DIGEST, frozen_model, score

SOURCE = "https://www.data.gouv.fr/api/1/datasets/r/49a07550-3963-4389-827c-789758720341"
DIGEST = "54f02930ca6801514390ac758c52293084393e24931fe1bddffd05bac54eaeae"
# SISE code -> (Sandre parameter, Sandre unit, AquaSense key, conversion)
MAPPING = {
    "PH": ("1302", "264", "ph", 1),
    "TH": ("1345", "28", "Hardness", 10),
    "SO4": ("1338", "162", "Sulfate", 1),
    "CDT25": ("1303", "147", "Conductivity", 1),
    "COT": ("1841", "163", "Organic_carbon", 1),
    "THM4": ("2036", "133", "Trihalomethanes", 1),
}
REQUIRED = {"ph", "Hardness", "Sulfate", "Conductivity", "Organic_carbon"}
BOUNDS = {f.key: (f.low, f.high) for f in FEATURES}


def archive():
    path = Path("data/eaurob-2025.zip")
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        urlretrieve(SOURCE, path)
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != DIGEST:
            raise ValueError("Archive changed. Review the new revision before comparing results.")
    return ZipFile(path)


def read_labels(stream):
    labels, repeated = {}, set()
    counts = Counter()
    for row in csv.DictReader(stream):
        counts["records"] += 1
        key = row["referenceprel"].strip()
        flags = (row["plvconformitebacterio"], row["plvconformitechimique"])
        if not key or not row["dateprel"].startswith("2025") or row["plvcomplet"] != "O":
            continue
        if not set(flags) <= {"C", "N"}:
            continue
        if key in labels:
            repeated.add(key)
        labels[key] = int(flags == ("C", "C"))
    for key in repeated:
        del labels[key]
    counts["repeated_references_removed"] = len(repeated)
    counts["eligible_labels"] = len(labels)
    return labels, counts


def measurements(stream, labels):
    samples = defaultdict(lambda: defaultdict(list))
    rows = csv.reader(stream)
    header = next(rows)
    ref, code, param, unit, sign, value = [header.index(k) for k in (
        "referenceprel", "cdparametresiseeaux", "cdparametre", "cdunitereference", "rssigne", "rsana")]
    for row in rows:
        spec = MAPPING.get(row[code])
        if not spec or row[sign].strip():
            continue
        key = row[ref].strip()
        if key not in labels:
            continue
        expected_param, expected_unit, feature, factor = spec
        if row[param] != expected_param or row[unit] != expected_unit:
            continue
        try:
            reading = float(row[value]) * factor
        except ValueError:
            continue
        low, high = BOUNDS[feature]
        if math.isfinite(reading) and low <= reading <= high:
            samples[key][feature].append(reading)
    return {key: {k: median(v) for k, v in features.items()} for key, features in samples.items()}


def summarize(actual, predicted):
    table = np.zeros((2, 2), dtype=int)
    np.add.at(table, (np.asarray(actual, dtype=int), np.asarray(predicted, dtype=int)), 1)
    (tn, fp), (fn, tp) = table.tolist()
    n = int(table.sum())
    result = {"n": n, "confusion": table.tolist()}
    if tn + fp and tp + fn:
        result.update(agreement=(tn + tp) / n, always_compliant=(tp + fn) / n,
                      balanced_agreement=(tn / (tn + fp) + tp / (tp + fn)) / 2,
                      noncompliant_detected=tn / (tn + fp))
    return result


def evaluate(z, group, model):
    with z.open(f"{group}_PLV_2025.txt") as f:
        labels, counts = read_labels(io.TextIOWrapper(f, encoding="utf-8-sig"))
    with z.open(f"{group}_RES_2025.txt") as f:
        observations = measurements(io.TextIOWrapper(f, encoding="utf-8-sig"), labels)
    keys = [k for k, obs in observations.items() if REQUIRED <= obs.keys()]
    report = dict(counts)
    report["available"] = {feature: sum(feature in obs for obs in observations.values())
                           for feature in KEYS}
    if not keys:
        report["primary"] = summarize([], [])
        return report
    x = np.array([[observations[k].get(col, m) for col, m in zip(KEYS, model["median"])] for k in keys])
    y = np.array([labels[k] for k in keys])
    has_thm = np.array(["Trihalomethanes" in observations[k] for k in keys])
    pred = score(x, model) >= model["threshold"]
    report["primary"] = summarize(y, pred)
    report["six_measured"] = summarize(y[has_thm], pred[has_thm])
    report["five_measured"] = summarize(y[~has_thm], pred[~has_thm])
    report["beyond_clip"] = {k: int(np.sum(np.abs(x[:, i] - model["mean"][i]) >
                                           model["clip"] * model["scale"][i]))
                             for i, k in enumerate(KEYS) if k in REQUIRED}
    return report


def main():
    model = frozen_model()
    report = dict(source=SOURCE, archive_sha256=DIGEST, model_sha256=MODEL_DIGEST,
                  threshold=model["threshold"], target="French compliance flags (proxy)")
    with archive() as z:
        for group in ("TTP", "UDI"):
            report[group] = evaluate(z, group, model)
            print(group, json.dumps(report[group], sort_keys=True), flush=True)
    output = Path("data/france-report.json")
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    reference = Path("web/external.json")
    if reference.exists() and json.loads(reference.read_text()) != report:
        raise ValueError("Reproduction differs from the published report")


if __name__ == "__main__":
    main()
