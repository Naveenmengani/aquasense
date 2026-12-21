"""Portable scoring shared in structure with web/score.js."""
import math
from .schema import KEYS, validate_sample


def probability(values, model):
    """Keep the API field name for compatibility. The score is uncalibrated."""
    values = validate_sample(values)
    bound = model["clip"]
    x = [max(-bound, min(bound, (values[key] - mean) / scale)) * weight
         for key, mean, scale, weight in zip(KEYS, model["mean"], model["scale"], model["weights"])]
    margin = model["intercept"]
    for vector, coef in zip(model["vectors"], model["coef"]):
        distance = sum((a - b) ** 2 for a, b in zip(x, vector))
        margin += coef * math.exp(-model["gamma"] * distance)
    return 1 / (1 + math.exp(-max(-700, min(700, margin))))
