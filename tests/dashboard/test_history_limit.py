import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "dashboard"))

import app as dashboard_app  # noqa: E402


class TestRunHistoryLimit(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.archive = Path(self.tmpdir.name)

        self._original = dashboard_app.ARCHIVE_DIR
        dashboard_app.ARCHIVE_DIR = self.archive
        self.addCleanup(setattr, dashboard_app, "ARCHIVE_DIR", self._original)

        self.client = dashboard_app.app.test_client()

    def _make_runs(self, count, with_pdf=True):
        for i in range(count):
            ts = f"202607{10 + i:02d}_080000"
            (self.archive / f"executive_report_{ts}.html").write_bytes(b"<html></html>")
            if with_pdf:
                (self.archive / f"executive_report_{ts}.pdf").write_bytes(b"%PDF-1.4")

    def _history(self):
        return self.client.get("/api/history").get_json()["history"]

    def test_limit_constant_is_six(self):
        self.assertEqual(dashboard_app.HISTORY_LIMIT, 6)

    def test_returns_at_most_six_runs(self):
        self._make_runs(15)
        self.assertEqual(len(self._history()), 6)

    def test_returns_the_six_most_recent(self):
        self._make_runs(15)
        timestamps = [h["timestamp"] for h in self._history()]
        self.assertEqual(timestamps, sorted(timestamps, reverse=True))
        self.assertEqual(timestamps[0], "20260724_080000")  # newest of the 15

    def test_fewer_runs_than_limit_returns_all(self):
        self._make_runs(3)
        self.assertEqual(len(self._history()), 3)

    def test_no_runs_returns_empty(self):
        self.assertEqual(self._history(), [])

    def test_html_only_run_is_listed_with_null_pdf(self):
        # A run whose PDF conversion failed archives HTML alone; it must still
        # appear in the panel rather than vanish.
        self._make_runs(1, with_pdf=False)
        entry = self._history()[0]
        self.assertIsNotNone(entry["html"])
        self.assertIsNone(entry["pdf"])


if __name__ == "__main__":
    unittest.main()
