import unittest, json
from pathlib import Path

r = json.loads(Path("report.json").read_text())


class Report(unittest.TestCase):
    def test_grain(self):
        keys = ["scenario", "rule"]
        self.assertEqual(len(r), len({tuple(x[k] for k in keys) for x in r}))

    def test_reconciliation(self):
        self.assertTrue(
            len(r) == 30
            and all(bool(x["blocked"]) == (x["scenario"] != "Baseline") for x in r)
            and sum(x["failures"] > 0 for x in r) == 5
        )

    def test_complete(self):
        self.assertTrue(all(v is not None for row in r for v in row.values()))
