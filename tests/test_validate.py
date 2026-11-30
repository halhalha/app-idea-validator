import csv
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from fake_apify import FakeApify  # noqa: E402

DEMAND = {"habit tracker": 88, "sourdough timer": 41, "zzz": None}
COMP = {"habit tracker": (86, 100, 14, "crowded"), "sourdough timer": (30, 55, 61, "room-for-newcomers"), "zzz": (None, None, None, "error")}


def fake_demand(inp):
    return [{"keyword": k, "demandScore": DEMAND[k], "reading": "high" if (DEMAND[k] or 0) > 60 else "medium",
             "error": None if DEMAND[k] is not None else "no signal"} for k in inp["keywords"]]


def fake_comp(inp):
    out = []
    for k in inp["keywords"]:
        c, i, g, r = COMP[k]
        out.append({"keyword": k, "country": inp["countries"][0], "competitionScore": c, "interestScore": i, "gapScore": g,
                    "reading": r, "error": "no apps" if c is None else None})
    return out


class ValidateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fake = FakeApify()
        cls.fake.results["halhalha~keyword-demand"] = fake_demand
        cls.fake.results["halhalha~app-keyword-competition"] = fake_comp

    @classmethod
    def tearDownClass(cls):
        cls.fake.close()

    def run_v(self, **env):
        tmp = Path(tempfile.mkdtemp())
        e = {**os.environ, "APIFY_API_BASE": self.fake.url, "GITHUB_OUTPUT": str(tmp / "out"), "GITHUB_STEP_SUMMARY": str(tmp / "sum"),
             "INPUT_CSV": str(tmp / "ideas.csv"), "INPUT_REPORT": str(tmp / "ideas.json"), "INPUT_TOKEN": "good", **env}
        p = subprocess.run([sys.executable, str(HERE / "validate.py")], env=e, capture_output=True, text=True, encoding="utf-8", timeout=60)
        read = lambda n: (tmp / n).read_text(encoding="utf-8") if (tmp / n).exists() else ""  # noqa: E731
        return p, read("out"), read("sum"), tmp

    def test_ranked_by_gap(self):
        p, out, summ, tmp = self.run_v(INPUT_IDEAS="habit tracker\nsourdough timer\nzzz\nhabit tracker", INPUT_COUNTRY="GB", INPUT_QUICK="true")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("best=sourdough timer", out)
        rows = list(csv.DictReader(open(tmp / "ideas.csv", encoding="utf-8")))
        self.assertEqual([r["keyword"] for r in rows], ["sourdough timer", "habit tracker", "zzz"])
        self.assertIn("| 1 | sourdough timer | 41 (medium) | 30 | 55 | **61** | room-for-newcomers |", summ)
        self.assertIn("Not fully checked: zzz", summ)
        calls = {c["actor"]: c["input"] for c in self.fake.calls[-2:]}
        self.assertEqual(calls["halhalha~keyword-demand"]["keywords"], ["habit tracker", "sourdough timer", "zzz"])
        self.assertFalse(calls["halhalha~keyword-demand"]["expandAlphabet"])
        self.assertEqual(calls["halhalha~app-keyword-competition"]["countries"], ["gb"])

    def test_empty_ideas(self):
        p, _, _, _ = self.run_v(INPUT_IDEAS="  \n# comment")
        self.assertEqual(p.returncode, 1)
        self.assertIn("ideas is empty", p.stdout)

    def test_all_failed(self):
        p, _, _, _ = self.run_v(INPUT_IDEAS="zzz")
        self.assertEqual(p.returncode, 1)
        self.assertIn("No idea could be checked", p.stdout)


if __name__ == "__main__":
    unittest.main()
