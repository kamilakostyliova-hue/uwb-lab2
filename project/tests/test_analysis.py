import contextlib
import csv
import io
import unittest
from pathlib import Path

from analyze import LocalTransport, run


class AnalysisTests(unittest.TestCase):
    def test_all_sample_cases(self):
        source = Path(__file__).resolve().parents[2] / "lab3/data/orders.csv"
        with source.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        with contextlib.redirect_stdout(io.StringIO()):
            results = run(rows, LocalTransport())
        self.assertEqual(len(results), 12)
        self.assertEqual(len({r["requestId"] for r in results}), 12)
        for group, rejected in (("standard", 1), ("limit", 3), ("retry", 0)):
            selected = [r for r in results if r["group"] == group]
            self.assertEqual(len(selected), 4)
            self.assertEqual(sum(r["decision"] == "REJECTED" for r in selected), rejected)
