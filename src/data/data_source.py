# fetches raw data from the data source 
# passes data into normalizer

# replace with real
class DataSource:
    def fetch_raw_data(self) -> dict:
        # Simulate querying a production database or API
        return {
            "rev_cents": 14250000, 
            "prev_rev_cents": 12723200,
            "user_logs": ["user1", "user2", "user1", "user3"]
        }