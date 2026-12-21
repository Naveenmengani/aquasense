"""Check a fresh training run against the committed results before publishing."""
import json
import sys
from pathlib import Path

import numpy as np

published = json.loads(Path("web/model.json").read_text())
fresh = json.loads(Path(sys.argv[1]).read_text())
for key in ("sha256", "stats"):
    assert published[key] == fresh[key], key
assert published["comparison"][0]["name"] == fresh["comparison"][0]["name"]
for key in ("metrics", "baseline"):
    assert published[key]["confusion"] == fresh[key]["confusion"], key
    for metric in ("accuracy", "threshold", "precision", "recall", "f1", "auc"):
        np.testing.assert_allclose(published[key][metric], fresh[key][metric], atol=1e-6)
print("Fresh training reproduced the selected configuration and test metrics.")
