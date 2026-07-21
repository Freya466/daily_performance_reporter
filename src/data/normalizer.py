# normalizes raw data into a consistent format for reporting

# Columns whose values are percentages already (as scraped) - just need
# consistent 2-decimal-place formatting and a trailing "%".
PERCENT_COLUMNS = {
    "one_day_return",
    "five_day_return",
    "twenty_day_return",
    "ytd_return",
    "max_drawdown",
    "annual_return",
}


class DataNormalizer:
    def normalize(self, raw_data: dict) -> dict:
        sections = {
            name: self._normalize_rows(rows)
            for name, rows in raw_data["sections"].items()
        }
        return {
            "report_date": raw_data["report_date"],
            "sections": sections,
        }

    def _normalize_rows(self, rows: list) -> list:
        seen_products = set()
        normalized = []
        for row in rows:
            cleaned = {
                key: value.strip() if isinstance(value, str) else value
                for key, value in row.items()
            }
            for column in PERCENT_COLUMNS:
                if column in cleaned:
                    cleaned[column] = self._format_percent(cleaned[column])
            product_name = cleaned.get("product_name")
            if product_name in seen_products:
                continue
            seen_products.add(product_name)
            normalized.append(cleaned)
        return normalized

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
