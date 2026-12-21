import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from aquasense.schema import FEATURES, validate_sample
from aquasense.inference import probability
from aquasense.api import app
from aquasense import store

DATA = json.loads((Path(__file__).resolve().parents[1] / "web/model.json").read_text())
VALUES = {f.key: f.default for f in FEATURES}

def test_input_validation():
    assert validate_sample(VALUES) == VALUES
    for bad in ({}, {**VALUES, "ph": -1}, {**VALUES, "ph": float("nan")}, {**VALUES, "extra": 2}):
        with pytest.raises(ValueError):
            validate_sample(bad)

def test_model_is_bounded():
    p = probability(VALUES, DATA["model"])
    assert 0 <= p <= 1

def test_evaluation_counts():
    m = DATA["metrics"]
    assert sum(sum(row) for row in m["confusion"]) == m["test_count"]
    assert DATA["stats"]["development"] + DATA["stats"]["test"] == DATA["stats"]["rows"]

def test_api_persistence(tmp_path, monkeypatch):
    import aquasense.api as api
    monkeypatch.setattr(api, "DB", str(tmp_path / "runs.sqlite3"))
    client = TestClient(app)
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.post("/api/predict", json={}).status_code == 422
    result = client.post("/api/predict", json=VALUES)
    assert result.status_code == 200
    assert client.get("/api/runs").json()[0]["id"] == result.json()["id"]
    assert "true" in client.get("/config.js").text

def test_store_order(tmp_path):
    path = tmp_path / "runs.sqlite3"
    first = store.save(path, VALUES, .4)
    second = store.save(path, VALUES, .6)
    assert [r["id"] for r in store.history(path)] == [second["id"], first["id"]]


def test_selection_and_metrics():
    from aquasense.selection import rank, MIN_RECALL
    rows = DATA["comparison"]
    assert len(rows) == 26
    assert all(row["recall"] >= MIN_RECALL for row in rows)
    assert rows == sorted(rows, key=rank, reverse=True)
    assert rows[0]["threshold"] == DATA["model"]["threshold"] == DATA["metrics"]["threshold"]
    for row in [DATA["metrics"], DATA["baseline"], *rows]:
        (tn, fp), (fn, tp) = row["confusion"]
        total = tn + fp + fn + tp
        assert total == DATA["stats"]["test" if "test_count" in row else "development"]
        assert row["accuracy"] == pytest.approx((tn + tp) / total)
        assert row["precision"] == pytest.approx(tp / (tp + fp))
        assert row["recall"] == pytest.approx(tp / (tp + fn))
        assert row["f1"] == pytest.approx(2 * tp / (2 * tp + fp + fn))


def test_portable_examples():
    model = DATA["model"]
    for sample in DATA["samples"]:
        values = dict(sample["values"])
        for i, feature in enumerate(FEATURES):
            if values[feature.key] is None:
                values[feature.key] = model["median"][i]
        assert probability(values, model) == pytest.approx(sample["probability"], abs=1e-10)


def test_api_threshold(tmp_path, monkeypatch):
    import aquasense.api as api
    monkeypatch.setattr(api, "DB", str(tmp_path / "runs.sqlite3"))
    monkeypatch.setattr(api, "probability", lambda *_: DATA["model"]["threshold"])
    result = TestClient(app).post("/api/predict", json=VALUES).json()
    assert result["prediction"] == 1
    assert result["threshold"] == result["probability"]
