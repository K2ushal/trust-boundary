import unittest, json, random
from lab import ROOT, configure, experiment, inspect, independent, rollout


class Verification(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "directory.json").read_text())

    def test_random_directories(self):
        for seed in range(100):
            rng = random.Random(seed)
            d = self.data
            for user in d["staff"].values():
                user["groups"] = rng.sample(list(d["parents"]), rng.randrange(4))
                user["active"] = rng.choice([True, False])
            for g in d["parents"]:
                d["parents"][g] = rng.sample(list(d["parents"]), rng.randrange(4))
            for expiry in [True, False]:
                self.assertEqual(
                    independent(d, expiry),
                    {
                        k: (v["expected"], v["observed"])
                        for k, v in inspect(d, expiry).items()
                    },
                    seed,
                )

    def test_frozen_contract(self):
        self.assertEqual(
            sum(o["sql_verified"] for o in experiment(self.data)["rollout"]), 288
        )

    def test_partial(self):
        self.assertEqual(len(rollout(self.data, [])[0]["remaining"]), 4)

    def test_unsupported_change(self):
        with self.assertRaises(ValueError):
            configure(self.data, [{"identity": "Ben", "type": "grant"}])

    def test_idempotent(self):
        plan = json.loads((ROOT / "changes.json").read_text())
        once, _ = configure(self.data, plan)
        self.assertEqual(configure(once, plan)[0], once)

    def test_sqlite_runtime(self):
        from enforcement import run

        outcomes = run()
        self.assertEqual(len(outcomes), 192)
        self.assertTrue(all(row[-1] == row[-2] for row in outcomes))
        self.assertEqual(sum(r[-1] != r[-3] for r in outcomes if r[0] == 0), 3)
        self.assertFalse(any(r[-1] for r in outcomes if r[1] == "Sam"))
