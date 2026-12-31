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
        self.assertEqual(f.route, [0])
        f.handle("run")
        self.assertTrue(f.panel)
        selected = [f.ids[code] for code in ("IND", "LKA", "PAK", "CHN", "USA")]
        for country in selected:
            f.handle(("add", country))
        f.handle(("add", selected[0]))
        self.assertEqual(len(f.chosen), 5)
        self.assertCountEqual(f.route[1:-1], selected)
        self.assertEqual(f.route[0], 0)
        self.assertEqual(f.route[-1], 0)
        for k, start in enumerate(f.route[:-2]):
            self.assertEqual(f.matrix[start, f.route[k+1]],
                             min(f.matrix[start, j] for j in f.route[k+1:-1]))
        self.assertEqual(f.route, f.delivery_route(f.matrix, selected[::-1]))
        f.draw(0, 0)
        first = f.route[1]
        self.assertIn(("del", first), [action for _, action in f.buttons])
        f.handle(("del", first))
        self.assertNotIn(first, f.route)
        self.assertNotIn(first, f.chosen)
        f.handle("run")
        for _ in range(5):
            f.draw(10, 0)
        self.assertEqual(f.state, "Home")
        self.assertAlmostEqual(f.km, sum(f.matrix[i,j] for i,j in zip(f.route,f.route[1:])))
        f.handle("clear")
        self.assertEqual(f.route, [0])
        f.handle("all")
        self.assertEqual(len(f.route), 197)

    def test_local_indices(self):
        positions = np.array([0, 1, 20, 2, 3, 7, 5, 4, 10])
        matrix = np.abs(positions[:, None] - positions)
        self.assertEqual(f.delivery_route(matrix, [2, 8, 5]), [0, 5, 8, 2, 0])
        self.assertEqual(f.delivery_route(matrix, [8]), [0, 8, 0])
        self.assertEqual(f.delivery_route(matrix, []), [0])

    def test_tie_break(self):
        matrix = np.ones((5,5)) - np.eye(5)
        self.assertEqual(f.delivery_route(matrix, [4, 2]), [0, 2, 4, 0])
