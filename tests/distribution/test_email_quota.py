import json
import os
import tempfile
import time
import unittest
from datetime import date, timedelta
from unittest import mock

from src.distribution.email_quota import DailyEmailQuota, QuotaExceededError


class TestDailyEmailQuota(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.state_path = os.path.join(self.tmpdir.name, "email_quota.json")

    def _quota(self, max_per_day=100):
        return DailyEmailQuota(max_per_day, state_path=self.state_path)

    def test_starts_empty_when_no_state_file(self):
        q = self._quota()
        self.assertEqual(q.used_today(), 0)
        self.assertEqual(q.remaining(), 100)

    def test_consume_accumulates(self):
        q = self._quota()
        self.assertEqual(q.consume(3), 3)
        self.assertEqual(q.consume(2), 5)
        self.assertEqual(q.used_today(), 5)
        self.assertEqual(q.remaining(), 95)

    def test_check_passes_within_allowance(self):
        q = self._quota()
        q.consume(98)
        q.check(2)  # exactly fills the quota, must not raise

    def test_check_raises_when_batch_exceeds_remaining(self):
        q = self._quota()
        q.consume(99)
        with self.assertRaises(QuotaExceededError):
            q.check(2)

    def test_batch_is_rejected_whole_not_partially(self):
        # 99 used, 1 left, batch of 3 -> refuse entirely rather than send 1.
        q = self._quota()
        q.consume(99)
        with self.assertRaises(QuotaExceededError):
            q.check(3)
        self.assertEqual(q.used_today(), 99)

    def test_counter_resets_on_new_day(self):
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        with open(self.state_path, "w", encoding="utf-8") as f:
            json.dump({"date": yesterday, "count": 100}, f)
        q = self._quota()
        self.assertEqual(q.used_today(), 0)
        self.assertEqual(q.remaining(), 100)

    def test_same_day_count_persists_across_instances(self):
        self._quota().consume(7)
        self.assertEqual(self._quota().used_today(), 7)

    def test_corrupt_state_file_does_not_crash(self):
        with open(self.state_path, "w", encoding="utf-8") as f:
            f.write("{not valid json")
        self.assertEqual(self._quota().used_today(), 0)

    def test_remaining_never_negative(self):
        q = self._quota(max_per_day=5)
        q.consume(9)
        self.assertEqual(q.remaining(), 0)


class TestQuotaLocking(unittest.TestCase):
    """The scheduler thread and a dashboard-triggered run can consume at the
    same time; neither may lose the other's increment."""

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.state_path = os.path.join(self.tmpdir.name, "email_quota.json")

    def test_concurrent_consumes_do_not_lose_counts(self):
        import threading

        barrier = threading.Barrier(8)
        errors = []

        def worker():
            try:
                barrier.wait()  # maximise contention
                DailyEmailQuota(1000, state_path=self.state_path).consume(1)
            except Exception as exc:  # pragma: no cover - surfaced via assert
                errors.append(exc)

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)

        self.assertEqual(errors, [])
        self.assertEqual(DailyEmailQuota(1000, state_path=self.state_path).used_today(), 8)

    def test_lock_file_is_released_after_consume(self):
        q = DailyEmailQuota(100, state_path=self.state_path)
        q.consume(1)
        self.assertFalse(os.path.exists(q.lock_path))

    def test_lock_released_even_if_save_fails(self):
        q = DailyEmailQuota(100, state_path=self.state_path)
        with mock.patch.object(q, "_save", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                q.consume(1)
        self.assertFalse(os.path.exists(q.lock_path))

    def test_stale_lock_is_broken(self):
        q = DailyEmailQuota(100, state_path=self.state_path)
        os.makedirs(os.path.dirname(q.lock_path), exist_ok=True)
        open(q.lock_path, "w").close()
        stale = time.time() - 3600
        os.utime(q.lock_path, (stale, stale))
        self.assertEqual(q.consume(1), 1)

    def test_no_temp_file_left_behind(self):
        q = DailyEmailQuota(100, state_path=self.state_path)
        q.consume(1)
        self.assertFalse(os.path.exists(self.state_path + ".tmp"))

    def test_overshoot_from_concurrent_run_is_warned_not_silent(self):
        q = DailyEmailQuota(2, state_path=self.state_path)
        q.consume(2)
        with mock.patch("builtins.print") as printed:
            q.consume(1)
        lines = [c.args[0] for c in printed.call_args_list if c.args]
        self.assertTrue(any("quota overshot" in ln for ln in lines), lines)


if __name__ == "__main__":
    unittest.main()
