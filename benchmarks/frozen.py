"""Vectorized evaluation of the published model. No fitting or cutoff changes."""
from pathlib import Path
import hashlib
import json

import numpy as np

from aquasense.inference import probability
from aquasense.schema import KEYS

MODEL_DIGEST = "0f6b5283cead6f8298808a62cb4e6adfd541770e565ebd15ffdc64656acc38be"


def frozen_model():
    raw = Path("web/model.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != MODEL_DIGEST:
        raise ValueError("The model changed. Review the benchmark before running.")
    return json.loads(raw)["model"]


def score(x, model):
    """Compute squared distances in small blocks to bound memory."""
    x = np.asarray(x, dtype=float)
    if x.ndim != 2 or x.shape[1] != len(KEYS) or not np.isfinite(x).all():
        raise ValueError("Expected a complete matrix in schema order")
    scaled = np.clip((x - model["mean"]) / model["scale"], -model["clip"], model["clip"])
    scaled *= model["weights"]
    vectors = np.array(model["vectors"])
    norms = np.sum(vectors ** 2, axis=1)
    output = np.empty(len(x))
    for start in range(0, len(x), 512):
        block = scaled[start:start + 512]
        dist = np.sum(block**2, axis=1)[:, None] + norms - 2 * (block @ vectors.T)
        margin = np.exp(-model["gamma"] * dist) @ model["coef"] + model["intercept"]
        output[start:start + len(block)] = 1 / (1 + np.exp(-np.clip(margin, -700, 700)))
    for i in range(0, len(x), max(1, len(x) // 20)):
        value = probability(dict(zip(KEYS, x[i])), model)
        np.testing.assert_allclose(value, output[i], atol=1e-9, rtol=0)
    return output
