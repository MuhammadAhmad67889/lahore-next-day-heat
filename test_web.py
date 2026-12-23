import json
import unittest
from datetime import date

from web import application, monthly_errors, next_day_estimate, render_page
from heat import load_days


def call(path):
    captured = {}

    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = dict(headers)

    body = b"".join(application({"PATH_INFO": path}, start_response))
    return captured["status"], body.decode()


class WebTest(unittest.TestCase):
    def test_estimate_uses_day_after_snapshot(self):
        est = next_day_estimate()
        self.assertEqual(est["snapshot_end"], "2026-12-20")
        self.assertEqual(est["target_date"], "2026-12-21")
        self.assertEqual(est["persistence_c"], 18.5)

    def test_page_shows_model_beside_persistence(self):
        page = render_page(today=date(2026, 12, 23))
        self.assertIn("Lag model estimate", page)
        self.assertIn("Persistence (tomorrow = today)", page)
        self.assertIn("18.5&deg;C", page)

    def test_page_labels_stale_snapshot(self):
        page = render_page(today=date(2026, 12, 23))
        self.assertIn("not tomorrow", page)
        self.assertIn("not a live forecast", page)

    def test_monthly_errors_cover_2026(self):
        rows = monthly_errors(load_days(), 2026)
        self.assertEqual(len(rows), 12)
        self.assertTrue(all(row["persistence"] > 0 for row in rows))

    def test_health_and_api(self):
        status, body = call("/health")
        self.assertEqual(status, "200 OK")
        self.assertEqual(json.loads(body)["status"], "ok")
        status, body = call("/api/forecast")
        self.assertEqual(json.loads(body)["target_date"], "2026-12-21")
        status, _ = call("/nope")
        self.assertTrue(status.startswith("404"))


if __name__ == "__main__":
    unittest.main()
