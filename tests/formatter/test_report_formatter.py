import re
import unittest
from unittest.mock import patch

from src.data.data_source import DataSource
from src.data.normalizer import DataNormalizer
from src.formatter.report_formatter import HTMLFormatter

REPORT_CONFIG = {
    "title": "Daily Performance Report",
    "version": "3.0",
    "section_ordering": ["事件驱动", "指数增强", "混合策略"],
    "visible_columns": [
        "product_name", "nav_date", "one_day_return", "five_day_return",
        "twenty_day_return", "ytd_return", "max_drawdown", "annualized_return",
    ],
    "column_ordering": [
        "product_name", "nav_date", "one_day_return", "five_day_return",
        "twenty_day_return", "ytd_return", "max_drawdown", "annualized_return",
    ],
    "placeholder_values": "-",
}


class TestHTMLFormatterNestedMiniTables(unittest.TestCase):
    def setUp(self):
        normalizer_patcher = patch("src.data.normalizer.get_report_config", return_value=REPORT_CONFIG)
        formatter_patcher = patch("src.formatter.report_formatter.get_report_config", return_value=REPORT_CONFIG)
        self.addCleanup(normalizer_patcher.stop)
        self.addCleanup(formatter_patcher.stop)
        normalizer_patcher.start()
        formatter_patcher.start()

        normalized = DataNormalizer().normalize(DataSource().fetch_raw_data())
        self.html = HTMLFormatter().generate(normalized).decode("utf-8")

    def test_no_strategy_structure_column_header(self):
        self.assertNotIn("Strategy Structure", self.html)

    def test_structure_titles_present_for_each_cluster(self):
        for label in ("打板", "强势股", "未分类", "衍生品复合策略"):
            self.assertIn(f'<div class="structure-title">{label}</div>', self.html)

    def test_section_title_still_present(self):
        self.assertIn('<div class="section-title">事件驱动</div>', self.html)

    def test_empty_section_still_shows_no_data_available(self):
        section_start = self.html.index('<div class="section-title">混合策略</div>')
        next_section_start = self.html.index('<div class="section-title">', section_start + 1)
        section_html = self.html[section_start:next_section_start]
        self.assertIn("No Data Available", section_html)

    def test_row_numbering_resets_per_mini_table(self):
        # 事件驱动 > 打板 has 2 rows (Gamma, Beta) and 强势股 has 1 row (Alpha);
        # each mini-table's first <td> must start back at 1.
        daban_start = self.html.index('<div class="structure-title">打板</div>')
        qiangshigu_start = self.html.index('<div class="structure-title">强势股</div>')
        daban_table = self.html[daban_start:qiangshigu_start]
        row_numbers = re.findall(r"<td>(\d+)</td>", daban_table)
        self.assertEqual(row_numbers[0], "1")

        weifenlei_start = self.html.index('<div class="structure-title">未分类</div>', qiangshigu_start)
        qiangshigu_table = self.html[qiangshigu_start:weifenlei_start]
        row_numbers = re.findall(r"<td>(\d+)</td>", qiangshigu_table)
        self.assertEqual(row_numbers[0], "1")


if __name__ == "__main__":
    unittest.main()
