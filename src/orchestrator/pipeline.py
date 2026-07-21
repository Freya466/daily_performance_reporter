# src/orchestrator/pipeline.py
from src.data.data_source import DataSourceInterface
from src.data.metrics_scraper import MetricsSiteScraper
from src.data.normalizer import DataNormalizer
from src.formatter.report_formatter import HTMLFormatter, PDFFormatter
from src.storage.local_storage import ReportStorage
from src.distribution.email_distributor import DistributionInterface

class ReportPipelineOrchestrator:
    def __init__(self, distributor: DistributionInterface, data_source: DataSourceInterface = None):
        # Dependencies are injected via the constructor
        self.data_source = data_source or MetricsSiteScraper()
        self.normalizer = DataNormalizer()
        self.html_formatter = HTMLFormatter()
        self.pdf_formatter = PDFFormatter()
        self.storage = ReportStorage()
        self.distributor = distributor

    def run_pipeline(self, recipient_list: list):
        print("--- Starting Scheduled Reporting Pipeline ---")
        
        # 1. Extraction & Normalization
        raw = self.data_source.fetch_raw_data()
        normalized_data = self.normalizer.normalize(raw)
        
        # 2. Compilation
        html_report = self.html_formatter.generate(normalized_data)
        pdf_report = self.pdf_formatter.generate_from_html(html_report)
        
        # 3. Storage Archiving
        html_path = self.storage.save_report(html_report, "html")
        pdf_path = self.storage.save_report(pdf_report, "pdf")
        print(f"[Storage] Saved copies at:\n -> {html_path}\n -> {pdf_path}")
        
        # 4. Delivery
        self.distributor.distribute(recipient_list, html_report, pdf_report)
        print("--- Pipeline Execution Finished Seamlessly ---")
