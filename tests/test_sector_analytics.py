import csv
import math
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from sector_analytics import build


class TestSectorAnalytics(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.constituents = root / "constituents.csv"
        self.matrix = root / "distance_matrix.csv"
        self.output = root / "output"
        paths = patch.multiple(build, SRC=root, MATRIX=self.matrix, OUT=self.output)
        paths.start()
        self.addCleanup(paths.stop)

        self.write_csv(self.constituents, [
            ["Symbol", "GICS Sector"],
            [" a ", "Financials"],
            ["brk.b", "Financials"],
            ["B", "Utilities"],
            ["UNUSED", "Industrials"],
        ])
        # The row order differs from the column order. X has no sector.
        self.write_csv(self.matrix, [
            ["", "A", "BRK-B", "B", "X"],
            ["B", 1, math.sqrt(2), 0, 1],
            ["A", 0, 1, 1, 2],
            ["X", 2, 1, 1, 0],
            ["BRK-B", 1, 0, math.sqrt(2), 1],
        ])

    @staticmethod
    def write_csv(path, rows):
        with path.open("w", encoding="utf-8", newline="") as file:
            csv.writer(file).writerows(rows)

    def run_build(self):
        with redirect_stdout(StringIO()):
            build.build()
        return sqlite3.connect(self.output / "market.sqlite")

    def test_normalizes_tickers_on_both_sides_of_join(self):
        self.assertEqual(build.key("  brk.b  "), "BRK-B")
        with closing(self.run_build()) as db:
            pair = db.execute(
                "SELECT ticker_a, ticker_b, pair_type FROM matched WHERE ticker_b = 'BRK-B' "
                "AND ticker_a = 'A'"
            ).fetchone()
        self.assertEqual(pair, ("A", "BRK-B", "Same sector"))

    def test_rejects_duplicate_sector_keys_after_normalization(self):
        with self.constituents.open("a", encoding="utf-8", newline="") as file:
            csv.writer(file).writerow([" BRK-B ", "Utilities"])
        with self.assertRaisesRegex(ValueError, "Duplicate sector key"):
            build.load()

    def test_rejects_duplicate_matrix_labels_after_normalization(self):
        with self.subTest("columns"):
            self.write_csv(self.matrix, [["", "brk.b", "BRK-B"]])
            with self.assertRaisesRegex(ValueError, "distinct"):
                build.load()
        with self.subTest("rows"):
            self.write_csv(self.matrix, [
                ["", "A", "B"],
                ["A", 0, 1],
                [" a ", 1, 0],
            ])
            with self.assertRaisesRegex(ValueError, "duplicate row"):
                build.load()

    def test_rejects_asymmetric_matrix(self):
        self.write_csv(self.matrix, [["", "A", "B"], ["A", 0, 1], ["B", 0.5, 0]])
        with self.assertRaisesRegex(ValueError, "asymmetric"):
            build.build()
        self.assertFalse(self.output.exists())

    def test_converts_distances_to_correlations_before_averaging(self):
        with closing(self.run_build()) as db:
            correlations = dict(db.execute("SELECT distance, correlation FROM labeled"))
            means = dict(db.execute("SELECT pair_type, AVG(correlation) FROM matched GROUP BY pair_type"))
        self.assertEqual(correlations[1], 0.5)
        self.assertAlmostEqual(correlations[math.sqrt(2)], 0.0)
        self.assertEqual(correlations[2], -1.0)
        self.assertAlmostEqual(means["Same sector"], 0.5)
        self.assertAlmostEqual(means["Different sectors"], 0.25)
        self.assertIn("Sector premium: 100.00%", (self.output / "checks.txt").read_text())

    def test_audits_unmatched_tickers_before_excluding_pairs(self):
        with closing(self.run_build()) as db:
            missing = db.execute(
                "SELECT COUNT(*) FROM labeled WHERE sector_a IS NULL OR sector_b IS NULL"
            ).fetchone()[0]
            self.assertEqual(missing, 3)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM matched").fetchone()[0], 3)
        with (self.output / "unmatched.csv").open(encoding="utf-8", newline="") as file:
            self.assertEqual(list(csv.DictReader(file)), [{"ticker": "X"}])

    def test_counts_unordered_pairs_once_and_exports_both_directions(self):
        with closing(self.run_build()) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM pairs").fetchone()[0], math.comb(4, 2))
        with (self.output / "Pairs.csv").open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows), 2 * math.comb(3, 2))
        self.assertEqual(len({row["PairID"] for row in rows}), math.comb(3, 2))
        for row in rows:
            self.assertNotEqual(row["Ticker"], row["Peer"])
            self.assertEqual(row["PairID"], "|".join(sorted([row["Ticker"], row["Peer"]])))
            self.assertIn({
                **row,
                "Ticker": row["Peer"],
                "Peer": row["Ticker"],
                "Sector": row["PeerSector"],
                "PeerSector": row["Sector"],
            }, rows)


if __name__ == "__main__":
    unittest.main()
