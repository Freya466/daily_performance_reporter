# normalizes raw data into a consistent format for reporting

# replace with real and link with data_source
class DataNormalizer:
    def normalize(self, raw_data: dict) -> dict:
        # Business logic (currency conversion, return calculations, dedup, etc.)
        # belongs here once the real data source is wired in. For now the raw
        # data is already shaped per docs/report_spec.md, so pass it through.
        return {
            "report_date": raw_data["report_date"],
            "sections": raw_data["sections"],
        }
