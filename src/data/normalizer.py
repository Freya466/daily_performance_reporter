# normalizes raw data into a consistent format for reporting
#
# Groups the flat product list into sections by product_strategy (configured
# order from report.yaml first, any unrecognized values auto-appended after,
# pinyin-sorted among themselves), then within each section clusters rows by
# strategy_structure (pinyin-alphabetical) and orders each cluster by
# nav_date ascending. See docs/report_spec.md "Row Ordering".

from collections import defaultdict

from pypinyin import lazy_pinyin

from src.config import get_report_config

# Columns whose values are percentages already (as scraped) - just need
# consistent 2-decimal-place formatting and a trailing "%".
PERCENT_COLUMNS = {
    "one_day_return",
    "five_day_return",
    "twenty_day_return",
    "ytd_return",
    "max_drawdown",
    "annualized_return",
}


class DataNormalizer:
    # Fallback bucket for rows with a missing/blank product_strategy - kept
    # visible as its own auto-appended section rather than silently dropped.
    _UNCATEGORIZED_LABEL = "未分类"

    def normalize(self, raw_data: dict) -> dict:
        configured_sections = get_report_config()["section_ordering"]

        cleaned_rows = [self._clean_row(row) for row in raw_data.get("products", [])]

        grouped = defaultdict(list)
        for row in cleaned_rows:
            key = row.get("product_strategy") or self._UNCATEGORIZED_LABEL
            grouped[key].append(row)

        ordered_sections = {}
        for name in configured_sections:
            ordered_sections[name] = grouped.pop(name, [])
        for name in sorted(grouped.keys(), key=lambda k: lazy_pinyin(k)):
            ordered_sections[name] = grouped[name]

        sections = {
            name: sorted(self._dedup_by_product_name(rows), key=self._row_sort_key)
            for name, rows in ordered_sections.items()
        }

        return {
            "report_date": raw_data.get("report_date"),
            "sections": sections,
        }

    def _clean_row(self, row: dict) -> dict:
        cleaned = {
            key: value.strip() if isinstance(value, str) else value
            for key, value in row.items()
        }
        for column in PERCENT_COLUMNS:
            if column in cleaned:
                cleaned[column] = self._format_percent(cleaned[column])
        return cleaned

    @staticmethod
    def _dedup_by_product_name(rows: list) -> list:
        seen_products = set()
        deduped = []
        for row in rows:
            product_name = row.get("product_name")
            if product_name in seen_products:
                continue
            seen_products.add(product_name)
            deduped.append(row)
        return deduped

    @staticmethod
    def _row_sort_key(row: dict):
        structure = row.get("strategy_structure")
        structure_key = (1, ()) if not structure else (0, tuple(lazy_pinyin(structure)))

        nav_date = row.get("nav_date")
        nav_date_key = (1, "") if not nav_date else (0, nav_date)

        return structure_key + nav_date_key

    @staticmethod
    def _format_percent(value):
        if value is None:
            return value
        if isinstance(value, str):
            number_str = value.strip().rstrip("%").strip()
            if not number_str:
                return value
            try:
                number = float(number_str)
            except ValueError:
                return value
        elif isinstance(value, (int, float)):
            number = float(value)
        else:
            return value
        return f"{number:.2f}%"
