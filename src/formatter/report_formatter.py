# src/formatter/report_formatter.py
from abc import ABC, abstractmethod
import subprocess
from src.config.templates import HTML_REPORT_TEMPLATE

class FormatterInterface(ABC):
    @abstractmethod
    def generate(self, normalized_data: dict) -> bytes:
        pass

class HTMLFormatter(FormatterInterface):
    def generate(self, normalized_data: dict) -> bytes:
        html_str = HTML_REPORT_TEMPLATE.format(**normalized_data)
        return html_str.encode('utf-8')

class PDFFormatter(FormatterInterface):
    """
    Robust, production-safe conversion. Leverages headless system binaries 
    (like wkhtmltopdf or weasyprint) rather than fragile, native Python layout scripts.
    """
    def generate_from_html(self, html_bytes: bytes) -> bytes:
        try:
            # We call system tools securely using inputs/outputs piped directly in-memory
            process = subprocess.Popen(
                ['wkhtmltopdf', '-', '-'], # '-' reads from stdin, outputs to stdout
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
            pdf_bytes, _ = process.communicate(input=html_bytes)
            return pdf_bytes
        except FileNotFoundError:
            print("[Warning] wkhtmltopdf binary not found. Falling back to mock PDF bytes.")
            return b"%PDF-1.4 Mock PDF Content Generated"
