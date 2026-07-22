import unittest
from unittest.mock import patch

from src.data.data_source import DataSource
from src.data.normalizer import DataNormalizer

REPORT_CONFIG = {"section_ordering": ["事件驱动", "指数增强", "混合策略"]}


class TestDataNormalizerNestedGrouping(unittest.TestCase):
    def setUp(self):
        patcher = patch("src.data.normalizer.get_report_config", return_value=REPORT_CONFIG)
        self.addCleanup(patcher.stop)
        patcher.start()
        self.result = DataNormalizer().normalize(DataSource().fetch_raw_data())

    def test_section_order_configured_then_pinyin_extras(self):
        self.assertEqual(
            list(self.result["sections"].keys()),
            ["事件驱动", "指数增强", "混合策略", "另类策略", "债券策略"],
        )

    def test_empty_configured_section_has_no_structure_clusters(self):
        self.assertEqual(self.result["sections"]["混合策略"], {})

    def test_structure_clusters_pinyin_ordered_with_uncategorized_trailing(self):
        structures = self.result["sections"]["事件驱动"]
        self.assertEqual(list(structures.keys()), ["打板", "强势股", "未分类"])

    def test_rows_within_structure_cluster_ordered_by_nav_date_ascending(self):
        daban_rows = self.result["sections"]["事件驱动"]["打板"]
        self.assertEqual(
            [row["product_name"] for row in daban_rows],
            ["Gamma Fund", "Beta Fund"],
        )
        self.assertEqual([row["nav_date"] for row in daban_rows], ["2026-07-01", "2026-07-14"])

    def test_duplicate_product_name_deduped_before_clustering(self):
        daban_rows = self.result["sections"]["事件驱动"]["打板"]
        gamma_rows = [row for row in daban_rows if row["product_name"] == "Gamma Fund"]
        self.assertEqual(len(gamma_rows), 1)
        self.assertEqual(gamma_rows[0]["nav_date"], "2026-07-01")

    def test_missing_structure_falls_back_to_uncategorized_cluster(self):
        uncategorized_rows = self.result["sections"]["事件驱动"]["未分类"]
        self.assertEqual([row["product_name"] for row in uncategorized_rows], ["Delta Fund"])

    def test_single_row_structure_cluster(self):
        structures = self.result["sections"]["指数增强"]
        self.assertEqual(list(structures.keys()), ["衍生品复合策略"])
        self.assertEqual(
            [row["product_name"] for row in structures["衍生品复合策略"]],
            ["Epsilon Fund"],
        )

    def test_auto_appended_sections_each_get_their_own_structure_clusters(self):
        self.assertEqual(
            [row["product_name"] for row in self.result["sections"]["另类策略"]["打板"]],
            ["Zeta Fund"],
        )
        self.assertEqual(
            [row["product_name"] for row in self.result["sections"]["债券策略"]["打板"]],
            ["Eta Fund"],
        )


if __name__ == "__main__":
    unittest.main()
