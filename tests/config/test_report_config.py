import unittest

from src.config import get_report_config


class TestReportConfigColumns(unittest.TestCase):
    def test_strategy_structure_not_in_visible_columns(self):
        self.assertNotIn("strategy_structure", get_report_config()["visible_columns"])

    def test_strategy_structure_not_in_column_ordering(self):
        self.assertNotIn("strategy_structure", get_report_config()["column_ordering"])

    def test_product_name_is_first_column(self):
        cfg = get_report_config()
        self.assertEqual(cfg["column_ordering"][0], "product_name")
        self.assertEqual(cfg["visible_columns"][0], "product_name")

    def test_version_bumped_to_3_0(self):
        self.assertEqual(get_report_config()["version"], "3.0")


if __name__ == "__main__":
    unittest.main()
