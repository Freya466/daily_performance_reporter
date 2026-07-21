# normalizes raw data into a consistent format for reporting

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
            product_name = cleaned.get("product_name")
            if product_name in seen_products:
                continue
            seen_products.add(product_name)
            normalized.append(cleaned)
        return normalized
