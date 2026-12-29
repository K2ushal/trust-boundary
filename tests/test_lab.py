import json
import unittest
from lab import ROOT, closure, inspect, experiment


class DirectoryTests(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((ROOT / "directory.json").read_text())

    def test_shortest_path_in_cycle(self):
        paths = closure(["alumni", "studio"], self.d["parents"])
        self.assertEqual(paths["editors"], ["studio", "editors"])
        self.assertEqual(len(paths), 6)

    def test_deny_precedes_inheritance(self):
        self.assertFalse(inspect(self.d)["Kai", "approve"]["observed"])

    def test_inactive_dominates(self):
        self.assertFalse(
            any(v["observed"] for k, v in inspect(self.d).items() if k[0] == "Sam")
        )

    def test_expiry_exclusive(self):
        self.d["as_of"] = "2026-06-01"
        self.assertFalse(inspect(self.d)["Nia", "edit"]["observed"])
        self.d["as_of"] = "2026-05-31"
        self.assertTrue(inspect(self.d)["Nia", "edit"]["observed"])

    def test_role_is_independent(self):
        self.d["staff"]["Uma"]["role"] = "guest"
        r = inspect(self.d)["Uma", "edit"]
        self.assertTrue(r["observed"])
        self.assertFalse(r["expected"])

    def test_retest(self):
        rows = experiment(self.d)["rows"]
        self.assertEqual(len(rows), 36)
        self.assertEqual(
            sorted(r[0] for r in rows if r[0] != "Matches"),
            ["Conflict", "Excess", "Excess", "Missing"],
        )
        self.assertTrue(all(r[5] == "Matches" for r in rows))

    def test_retest_does_not_clear_unrelated_changes(self):
        self.d["grants"]["visitors"].append("release")
        self.assertTrue(any(r[5] != "Matches" for r in experiment(self.d)["rows"]))

    def test_control_combinations(self):
        table = experiment(self.d)["rollout"]
        self.assertEqual([len(r["remaining"]) for r in table], [4, 2, 3, 1, 3, 1, 2, 0])
