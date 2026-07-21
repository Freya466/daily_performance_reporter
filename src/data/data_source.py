# fetches raw data from the data source
# passes data into normalizer

from abc import ABC, abstractmethod


class DataSourceInterface(ABC):
    @abstractmethod
    def fetch_raw_data(self) -> dict:
        pass


class DataSource(DataSourceInterface):
    """Mock data source. Kept for local dev/testing without live scraper access.

    Flat product list, per DataSourceInterface contract - DataNormalizer owns
    grouping by product_strategy and sorting. Fixtures below deliberately
    exercise: multiple strategy_structure clusters within one product_strategy
    (打板, 强势股), nav_dates out of chronological order (proves sorting
    actually reorders), a missing nav_date, a missing strategy_structure, a
    duplicate product_name (dedup check), an empty configured section
    (混合策略), and product_strategy values outside the 3 configured sections
    (auto-append path).
    """

    def fetch_raw_data(self) -> dict:
        return {
            "report_date": "2026-07-15",
            "products": [
                {
                    "product_name": "Alpha Fund",
                    "product_strategy": "事件驱动",
                    "strategy_structure": "强势股",
                    "nav_date": "2026-07-10",
                    "one_day_return": "0.4",
                    "five_day_return": "1.2",
                    "twenty_day_return": "3.1",
                    "ytd_return": "8.7",
                    "max_drawdown": "-2.5",
                    "annual_return": "10.9",
                },
                {
                    "product_name": "Beta Fund",
                    "product_strategy": "事件驱动",
                    "strategy_structure": "打板",
                    "nav_date": "2026-07-14",
                    "one_day_return": None,
                    "five_day_return": "0.8",
                    "twenty_day_return": "2.0",
                    "ytd_return": "5.4",
                    "max_drawdown": "-1.8",
                    "annual_return": "6.6",
                },
                {
                    "product_name": "Gamma Fund",
                    "product_strategy": "事件驱动",
                    "strategy_structure": "打板",
                    "nav_date": "2026-07-01",
                    "one_day_return": "-0.1",
                    "five_day_return": "0.5",
                    "twenty_day_return": "1.4",
                    "ytd_return": "4.2",
                    "max_drawdown": "-3.0",
                    "annual_return": "5.1",
                },
                {
                    "product_name": "Gamma Fund",  # duplicate - should be deduped
                    "product_strategy": "事件驱动",
                    "strategy_structure": "打板",
                    "nav_date": "2026-07-15",
                    "one_day_return": "9.9",
                    "five_day_return": "9.9",
                    "twenty_day_return": "9.9",
                    "ytd_return": "9.9",
                    "max_drawdown": "-9.9",
                    "annual_return": "9.9",
                },
                {
                    "product_name": "Delta Fund",
                    "product_strategy": "事件驱动",
                    "strategy_structure": None,  # missing structure - sorts to trailing cluster
                    "nav_date": None,  # missing date - sorts last within its cluster
                    "one_day_return": "0.2",
                    "five_day_return": "0.9",
                    "twenty_day_return": "2.7",
                    "ytd_return": "6.3",
                    "max_drawdown": "-2.1",
                    "annual_return": "7.8",
                },
                {
                    "product_name": "Epsilon Fund",
                    "product_strategy": "指数增强",
                    "strategy_structure": "衍生品复合策略",
                    "nav_date": "2026-07-12",
                    "one_day_return": "0.6",
                    "five_day_return": "1.5",
                    "twenty_day_return": "3.4",
                    "ytd_return": "7.1",
                    "max_drawdown": "-1.9",
                    "annual_return": "9.2",
                },
                {
                    "product_name": "Zeta Fund",
                    "product_strategy": "另类策略",  # outside the 3 configured sections
                    "strategy_structure": "打板",
                    "nav_date": "2026-07-05",
                    "one_day_return": "0.3",
                    "five_day_return": "1.0",
                    "twenty_day_return": "2.2",
                    "ytd_return": "5.5",
                    "max_drawdown": "-2.0",
                    "annual_return": "6.0",
                },
                {
                    "product_name": "Eta Fund",
                    "product_strategy": "债券策略",  # outside the 3 configured sections
                    "strategy_structure": "打板",
                    "nav_date": "2026-07-02",
                    "one_day_return": "0.1",
                    "five_day_return": "0.4",
                    "twenty_day_return": "1.0",
                    "ytd_return": "3.0",
                    "max_drawdown": "-1.0",
                    "annual_return": "4.0",
                },
                # "混合策略" is intentionally absent - exercises the empty-section path.
            ],
        }
