"""Portable inference shared in structure with the browser implementation."""
import math
from .schema import KEYS, validate_sample

def probability(values, model):
    values = validate_sample(values)
    x = [values[k] for k in KEYS]
    if model["kind"] == "logistic":
        z = model["intercept"] + sum(c * ((v-m)/s) for c,v,m,s in
            zip(model["coef"], x, model["mean"], model["scale"]))
        return 1 / (1 + math.exp(-max(-700, min(700, z))))
    results = []
    for tree in model["trees"]:
        node = 0
        while tree["left"][node] != -1:
            f = tree["feature"][node]
            node = tree["left"][node] if x[f] <= tree["threshold"][node] else tree["right"][node]
        results.append(tree["prob"][node])
    return sum(results) / len(results)
