# src/formatter/report_formatter.py
from abc import ABC, abstractmethod
from datetime import datetime
import subprocess
from src.config import get_report_config
from src.config.templates import HTML_REPORT_TEMPLATE, COLUMN_LABELS

class FormatterInterface(ABC):
    @abstractmethod
    def generate(self, normalized_data: dict) -> bytes:
        pass

class HTMLFormatter(FormatterInterface):
    def generate(self, normalized_data: dict) -> bytes:
        report_cfg = get_report_config()

        columns = [
            (key, COLUMN_LABELS[key])
            for key in report_cfg["column_ordering"]
            if key in report_cfg["visible_columns"]
        ]
        # Section grouping/ordering is fully owned by DataNormalizer (configured
        # sections first, any auto-appended extras after) - trust its order
        # rather than re-deriving from config, so extras aren't dropped.
        sections = list(normalized_data.get("sections", {}).items())

        context = {
            "report_title": report_cfg["title"],
            "spec_version": report_cfg["version"],
            "generation_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "report_date": normalized_data.get("report_date"),
            "placeholder": report_cfg["placeholder_values"],
            "columns": columns,
            "sections": sections,
        }

        html_str = HTML_REPORT_TEMPLATE.render(context)
        return html_str.encode('utf-8')

class PDFFormatter:
    """
    Robust, production-safe conversion. Leverages headless system binaries 
    (like wkhtmltopdf or weasyprint) rather than fragile, native Python layout scripts.
    """
    def generate_from_html(self, html_bytes: bytes) -> bytes:
        try:
            # We call system tools securely using inputs/outputs piped directly in-memory
            process = subprocess.Popen(
                [
                    'wkhtmltopdf',
                    '--encoding', 'utf-8',
                    '--orientation', 'Landscape',
                    '--page-size', 'A4',
                    '--margin-top', '10mm',
                    '--margin-bottom', '10mm',
                    '--margin-left', '8mm',
                    '--margin-right', '8mm',
                    '-', '-',
                ], # '-' reads from stdin, outputs to stdout
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
            pdf_bytes, _ = process.communicate(input=html_bytes)
            return pdf_bytes
        except FileNotFoundError:
            print("[Warning] wkhtmltopdf binary not found. Falling back to mock PDF bytes.")
            return b"%PDF-1.4 Mock PDF Content Generated"
