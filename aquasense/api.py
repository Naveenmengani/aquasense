import json
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from .schema import validate_sample
from .inference import probability
from . import store

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
DB = os.environ.get("AQUA_DB", str(ROOT / "data/runs.sqlite3"))
app = FastAPI(title="AquaSense API", version="2.0.0",
              description="Educational model estimates. Cannot certify drinking-water safety.")

def model():
    return json.loads((WEB / "model.json").read_text())["model"]

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.get("/config.js")
def config():
    return Response("window.AQUA_SERVER = true;", media_type="application/javascript",
                    headers={"Cache-Control": "no-store"})

@app.post("/api/predict")
def predict(values: dict):
    try:
        cleaned = validate_sample(values)
        selected = model()
        p = probability(cleaned, selected)
        return {**store.save(DB, cleaned, p), "threshold": selected["threshold"],
                "prediction": int(p >= selected["threshold"])}
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

@app.get("/api/runs")
def runs():
    return store.history(DB)

# API routes take precedence over the static dashboard.
app.mount("/", StaticFiles(directory=WEB, html=True), name="dashboard")
