# normalizes raw data into a consistent format for reporting

from datetime import datetime

#replace with real and link with data_source
class DataNormalizer:
    def normalize(self, raw_data: dict) -> dict:
        # Business logic logic: transform currencies, clean lists, compute deltas
        rev = raw_data["rev_cents"] / 100
        prev_rev = raw_data["prev_rev_cents"] / 100
        growth = ((rev - prev_rev) / prev_rev) * 100
        unique_users = len(set(raw_data["user_logs"]))
        
        return {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "revenue": rev,
            "revenue_growth": round(growth, 1),
            "active_users": unique_users
        }