import os

os.environ["SDL_VIDEODRIVER"] = "dummy"
import sqlite3
import tempfile
import unittest
from pathlib import Path
import numpy as np
from source_code import flight as f
from source_code.database import load


class FlightTests(unittest.TestCase):
    def test_database(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            rows, ids, matrix, source = load(data)
            self.assertEqual(source, "Demo")
            db = sqlite3.connect(data / "santamap.db")
            try:
                db.execute(
                    "CREATE TABLE locations(id INTEGER PRIMARY KEY, cca3 TEXT,name TEXT,latitude REAL,longitude REAL)"
                )
                db.executemany(
                    "INSERT INTO locations VALUES(?,?,?,?,?)",
                    [(i, *row) for i, row in enumerate(rows)],
                )
                db.commit()
            finally:
                db.close()
            np.save(data / "distance_matrix.npy", matrix)
            self.assertEqual(load(data)[3], "SQLite + NPY")
            np.save(data / "distance_matrix.npy", matrix[::-1])
            self.assertEqual(load(data)[3], "SQLite")

    def test_animation(self):
        self.addCleanup(f.pg.quit)
        f.initialize()

        f.reset()
        assert sorted(f.route[:-1]) == list(range(196))
        assert f.route[0] == f.route[-1] == 0
        for k, i in enumerate(f.route[:-2]):
            assert f.matrix[i, f.route[k + 1]] == min(
                f.matrix[i, j] for j in f.route[k + 1 : -1]
            )
        f.handle("run")
        for _ in range(196):
            f.draw(10, 0)
        assert f.state == "Home"
        print(f.source, f.km)
        f.handle("menu")
        f.handle("select")
        f.query = "sri"
        assert f.ids["LKA"] in f.matches()
        for code in ("IND", "LKA", "PAK", "CHN"):
            f.handle(("add", f.ids[code]))
        f.handle(("up", 1))
        assert [f.rows[i][0] for i in f.route[1:-1]] == ["LKA", "IND", "PAK", "CHN"]
        f.draw(0, 0)
        f.handle("run")
        for i in range(300):
            f.draw(0.05, i * 0.05)
        assert f.state == "Home"
        print("Passed both modes")
