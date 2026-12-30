import csv
from pathlib import Path
import sqlite3
import numpy as np

from .routes import distances

ROOT = Path(__file__).resolve().parents[1]
POLE = "NP_START"


def load(data=ROOT / "data"):
    """Read locations in matrix order. Never modify the notebook database."""
    db = data / "santamap.db"
    if db.exists():
        con = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)
        try:
            rows = con.execute(
                "SELECT cca3,name,latitude,longitude FROM locations ORDER BY id"
            ).fetchall()
        finally:
            con.close()
        source = "SQLite"
    else:
        path = data / "countries_clean.csv"
        demo = not path.exists()
        with (ROOT / "data" / "demo.csv" if demo else path).open(
            encoding="utf-8-sig"
        ) as f:
            rows = [
                (r["cca3"], r["name"], float(r["latitude"]), float(r["longitude"]))
                for r in csv.DictReader(f)
            ]
        source = "Demo" if demo else "CSV"
    if len(rows) == 195:
        rows.insert(0, (POLE, "North Pole", 90, 0))
    elif rows and rows[0][1] == "North Pole":
        rows[0] = (POLE, *rows[0][1:])
    ids = {row[0]: i for i, row in enumerate(rows)}
    if len(ids) != 196 or len(rows) != 196 or ids.get(POLE) != 0:
        raise ValueError(
            "Expected 195 unique country codes and an optional North Pole first row."
        )
    matrix = distances(rows)
    if source != "Demo" and (data / "distance_matrix.npy").exists():
        saved = np.load(data / "distance_matrix.npy", allow_pickle=False)
        if saved.shape == matrix.shape and np.allclose(matrix, saved, atol=1e-5):
            matrix = saved
            source += " + NPY"
    return rows, ids, matrix, source
