"""Small fixtures exercise the pipeline and never enter the published results."""
from io import StringIO
import json
import csv
from pathlib import Path
import numpy as np
import pytest

from aquasense.schema import KEYS
from benchmarks.france import read_labels, measurements, summarize
from benchmarks.frozen import frozen_model, score
from benchmarks import potability


def test_compliance_and_duplicates():
    labels, counts = read_labels(StringIO(
        "referenceprel,dateprel,plvcomplet,plvconformitebacterio,plvconformitechimique\n"
        "a,2025-02-01,O,C,C\nb,2025-02-01,O,N,C\nc,2025-03-01,O,S,C\n"
        "d,2024-12-31,O,C,C\ne,2025-02-01,O,N,N\ne,2025-02-01,O,C,C\n"))
    assert labels == {"a": 1, "b": 0}
    assert counts["repeated_references_removed"] == 1


def test_units_censoring_and_replicates():
    found = measurements(StringIO(
        "referenceprel,cdparametresiseeaux,cdparametre,cdunitereference,rssigne,rsana\n"
        "a,TH,1345,28,,18\na,TH,1345,28,,20\na,TH,1345,162,,1\n"
        "a,SO4,1338,162,<,0\na,CL2TOT,1399,165,,1\na,PH,1302,264,,15\n"
        "b,PH,1302,264,,7\n"), {"a": 1})
    assert found == {"a": {"Hardness": 190}}


def test_agreement_accounts_for_imbalance():
    results = summarize([0, 1, 1, 1], [1, 1, 1, 1])
    assert results["agreement"] == results["always_compliant"] == .75
    assert results["balanced_agreement"] == .5
    assert "agreement" not in summarize([1], [1])


def test_batched_scores():
    m = frozen_model()
    samples = json.loads(Path("web/model.json").read_text())["samples"]
    x = [[s["values"][k] if s["values"][k] is not None else m["median"][i]
          for i, k in enumerate(KEYS)] for s in samples]
    np.testing.assert_allclose(score(x, m), [s["probability"] for s in samples], atol=1e-9, rtol=0)


def test_strict_external_csv(tmp_path, monkeypatch):
    source = tmp_path / "reference.csv"
    csv_path = tmp_path / "records.csv"
    def write(path, values):
        with path.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["sample_id", *KEYS, "Potability"])
            for i, ph in enumerate(values):
                writer.writerow([i, ph, 200, 20000, 7, 330, 420, 14, 66, 4, i % 2])
    write(source, [6.2])
    monkeypatch.setattr(potability, "DIGEST", potability.hashlib.sha256(source.read_bytes()).hexdigest())
    for values in ([6.2, 7], [7, 7], [7, ""], [7]):
        write(csv_path, values)
        with pytest.raises(ValueError):
            potability.evaluate(csv_path, "test fixture", source)
    write(csv_path, [6.8, 7])
    assert potability.evaluate(csv_path, "test fixture", source)["n"] == 2


def test_published_aggregates():
    from benchmarks.france import DIGEST, SOURCE
    from benchmarks.frozen import MODEL_DIGEST
    report = json.loads(Path("web/external.json").read_text())
    assert report["model_sha256"] == MODEL_DIGEST
    assert (report["source"], report["archive_sha256"]) == (SOURCE, DIGEST)
    assert report["threshold"] == frozen_model()["threshold"]
    for group in ("TTP", "UDI"):
        cohort = report[group]
        main = cohort["primary"]
        assert main["n"] <= cohort["eligible_labels"] <= cohort["records"]
        np.testing.assert_array_equal(np.array(cohort["five_measured"]["confusion"])
                                      + cohort["six_measured"]["confusion"], main["confusion"])
        for row in [main, cohort["five_measured"], cohort["six_measured"]]:
            (tn, fp), (fn, tp) = row["confusion"]
            assert row["n"] == tn + fp + fn + tp
            assert row["agreement"] == pytest.approx((tn + tp) / row["n"])
            assert row["always_compliant"] == pytest.approx((tp + fn) / row["n"])
            assert row["balanced_agreement"] == pytest.approx((tn / (tn + fp) + tp / (tp + fn)) / 2)
