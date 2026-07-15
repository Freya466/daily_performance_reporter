# src/storage/local_storage.py
import os
from datetime import datetime

# where is this stored
class ReportStorage:
    def __init__(self, base_dir: str = "archive"):
        self.base_dir = base_dir
        os.makedirs(base_dir, exist_ok=True)

    def save_report(self, file_content: bytes, file_extension: str) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"executive_report_{timestamp}.{file_extension}"
        filepath = os.path.join(self.base_dir, filename)
        
        with open(filepath, "wb") as f:
            f.write(file_content)
        return filepath
