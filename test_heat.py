import unittest
from datetime import date, timedelta

from heat import backtest_year, features_for, load_days


def fake_days(count=30):
    start = date(2024, 1, 1)
    return [
        {
            "date": start + timedelta(days=i),
            "max": 20.0 + i,
            "min": 10.0 + i,
            "mean": 15.0 + i,
        }
        for i in range(count)
    ]


class HeatTest(unittest.TestCase):
    def test_features_never_use_the_target_day(self):
        days = fake_days()
        before = features_for(days, 10)
        days[10]["max"] = 999.0
        days[11]["max"] = 999.0
        self.assertEqual(before, features_for(days, 10))

    def test_snapshot_is_complete_and_sorted(self):
        days = load_days()
        self.assertEqual(len(days), 2180)
        self.assertEqual(days[0]["date"], date(2021, 1, 1))
        self.assertEqual(days[-1]["date"], date(2026, 12, 20))
        gaps = [
            (b["date"] - a["date"]).days for a, b in zip(days, days[1:])
        ]
        self.assertTrue(all(gap == 1 for gap in gaps))

    def test_backtest_reports_all_methods(self):
        result = backtest_year(load_days(), 2026)
        self.assertEqual(result["days"], 354)
        for name in ("persistence", "seven_day_mean", "lag_ridge"):
            self.assertGreater(result[name], 0)


if __name__ == "__main__":
    unittest.main()
