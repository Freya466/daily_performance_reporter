# fetches raw data from the data source
# passes data into normalizer

from abc import ABC, abstractmethod


class DataSourceInterface(ABC):
    @abstractmethod
    def fetch_raw_data(self) -> dict:
        pass


class DataSource(DataSourceInterface):
    """Mock data source. Kept for local dev/testing without live scraper access."""

    def fetch_raw_data(self) -> dict:
        # Simulate querying a production database or API.
        # Shape mirrors docs/report_spec.md: sections of product rows.
        # "Quant L/S Combined" is left empty to exercise the empty-section path.
        return {
            "report_date": "2026-07-15",
            "sections": {
                "NAV": [
                    {
                        "product_name": "Alpha Fund",
                        "product_strategy": "Macro",
                        "strategy_structure": "Fund",
                        "nav_date": "2026-07-15",
                        "one_day_return": "0.4%",
                        "five_day_return": "1.2%",
                        "twenty_day_return": "3.1%",
                        "ytd_return": "8.7%",
                        "max_drawdown": "-2.5%",
                        "annual_return": "10.9%",
                    },
                ],
                "Quant L/S Event Driven": [
                    {
                        "product_name": "Beta Fund",
                        "product_strategy": "Relative Value",
                        "strategy_structure": "Fund",
                        "nav_date": "2026-07-15",
                        "one_day_return": None,
                        "five_day_return": "0.8%",
                        "twenty_day_return": "2.0%",
                        "ytd_return": "5.4%",
                        "max_drawdown": "-1.8%",
                        "annual_return": "6.6%",
                    },
                ],
                "Quant L/S Long Short": [
                    {
                        "product_name": "Gamma Fund",
                        "product_strategy": "Event Driven",
                        "strategy_structure": "Managed Account",
                        "nav_date": "2026-07-15",
                        "one_day_return": "-0.1%",
                        "five_day_return": "0.5%",
                        "twenty_day_return": "1.4%",
                        "ytd_return": "4.2%",
                        "max_drawdown": "-3.0%",
                        "annual_return": "5.1%",
                    },
                ],
                "Quant L/S Combined": [
                    {
                        "product_name": "Delta Fund",
                        "product_strategy": "Long Short",
                        "strategy_structure": "Fund",
                        "nav_date": "2026-07-15",
                        "one_day_return": "0.2%",
                        "five_day_return": "0.9%",
                        "twenty_day_return": "2.7%",
                        "ytd_return": "6.3%",
                        "max_drawdown": "-2.1%",
                        "annual_return": "7.8%",
                    },
                ],
            },
        }
