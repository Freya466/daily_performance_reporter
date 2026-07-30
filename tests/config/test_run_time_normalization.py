import unittest

from src.config import normalize_run_time


class TestNormalizeRunTime(unittest.TestCase):
    """`schedule` rejects a non-zero-padded time, so distribution.yaml's
    run_time is normalized before either entry point uses it."""

    def test_pads_single_digit_hour(self):
        self.assertEqual(normalize_run_time("9:00"), "09:00")

    def test_leaves_padded_time_alone(self):
        self.assertEqual(normalize_run_time("08:00"), "08:00")

    def test_strips_surrounding_whitespace(self):
        self.assertEqual(normalize_run_time("  9:30 "), "09:30")

    def test_passes_through_unparseable_value(self):
        self.assertEqual(normalize_run_time("later"), "later")


if __name__ == "__main__":
    unittest.main()
