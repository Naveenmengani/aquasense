import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

def connect(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, created TEXT NOT NULL, values_json TEXT NOT NULL, probability REAL NOT NULL)")
    return db

def save(path, values, probability):
    record = {"id": str(uuid4()), "created": datetime.now(timezone.utc).isoformat(),
              "values": values, "probability": probability}
    with connect(path) as db:
        db.execute("INSERT INTO runs VALUES (?, ?, ?, ?)",
                   (record["id"], record["created"], json.dumps(values), probability))
    return record

def history(path):
    with connect(path) as db:
        rows = db.execute("SELECT * FROM runs ORDER BY created DESC LIMIT 200").fetchall()
    return [{"id": r["id"], "created": r["created"], "values": json.loads(r["values_json"]),
             "probability": r["probability"]} for r in rows]
