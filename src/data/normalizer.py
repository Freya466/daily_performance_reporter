# normalizes raw data into a consistent format for reporting
#
# Groups the flat product list into sections by product_strategy (configured
# order from report.yaml first, any unrecognized values auto-appended after,
# pinyin-sorted among themselves), then within each section clusters rows by
# strategy_structure (pinyin-alphabetical, missing/blank trailing as a
# "未分类" cluster) and orders each cluster by nav_date ascending. See
# docs/report_spec.md "Row Ordering".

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
    # Fallback bucket for rows with a missing/blank product_strategy (or,
    # nested one level down, a missing/blank strategy_structure) - kept
    # visible as its own auto-appended group rather than silently dropped.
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
            name: self._cluster_by_structure(rows)
            for name, rows in ordered_sections.items()
        }

        return {
            "report_date": raw_data.get("report_date"),
            "sections": sections,
        }

    def _cluster_by_structure(self, rows: list) -> dict:
        """Dedup a section's rows by product_name, then split into
        strategy_structure clusters (pinyin-ordered, "未分类" trailing),
        each internally sorted by nav_date ascending."""
        deduped = self._dedup_by_product_name(rows)

        structure_groups = defaultdict(list)
        for row in deduped:
            key = row.get("strategy_structure") or self._UNCATEGORIZED_LABEL
            structure_groups[key].append(row)

        ordered_structure_names = sorted(
            (name for name in structure_groups if name != self._UNCATEGORIZED_LABEL),
            key=lambda k: lazy_pinyin(k),
        )
        if self._UNCATEGORIZED_LABEL in structure_groups:
            ordered_structure_names.append(self._UNCATEGORIZED_LABEL)

        return {
            name: sorted(structure_groups[name], key=self._nav_date_key)
            for name in ordered_structure_names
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
    def _nav_date_key(row: dict):
        nav_date = row.get("nav_date")
        return (1, "") if not nav_date else (0, nav_date)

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
