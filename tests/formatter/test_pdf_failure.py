import unittest
from unittest import mock

from src.formatter.report_formatter import PDFFormatter, PDFGenerationError

HTML = b"<html><body>report</body></html>"


def _process(returncode=0, stdout=b"%PDF-1.4 real pdf", stderr=b""):
    proc = mock.MagicMock()
    proc.returncode = returncode
    proc.communicate.return_value = (stdout, stderr)
    return proc


class TestPDFFormatterFailures(unittest.TestCase):
    """No placeholder PDF may ever be returned - a stand-in file in the archive
    or inbox looks like a real report."""

    def test_returns_pdf_on_success(self):
        with mock.patch("subprocess.Popen", return_value=_process()):
            self.assertTrue(PDFFormatter().generate_from_html(HTML).startswith(b"%PDF"))

    def test_missing_binary_raises_instead_of_mock_bytes(self):
        with mock.patch("subprocess.Popen", side_effect=FileNotFoundError()):
            with self.assertRaises(PDFGenerationError) as ctx:
                PDFFormatter().generate_from_html(HTML)
        self.assertIn("wkhtmltopdf binary not found", str(ctx.exception))

    def test_nonzero_exit_raises_with_stderr_detail(self):
        proc = _process(returncode=1, stdout=b"", stderr=b"Warning: something\nError: bad css\n")
        with mock.patch("subprocess.Popen", return_value=proc):
            with self.assertRaises(PDFGenerationError) as ctx:
                PDFFormatter().generate_from_html(HTML)
        self.assertIn("Error: bad css", str(ctx.exception))

    def test_nonzero_exit_without_stderr_reports_exit_code(self):
        with mock.patch("subprocess.Popen", return_value=_process(returncode=3, stdout=b"")):
            with self.assertRaises(PDFGenerationError) as ctx:
                PDFFormatter().generate_from_html(HTML)
        self.assertIn("exit code 3", str(ctx.exception))

    def test_zero_exit_with_non_pdf_output_raises(self):
        with mock.patch("subprocess.Popen", return_value=_process(stdout=b"not a pdf")):
            with self.assertRaises(PDFGenerationError):
                PDFFormatter().generate_from_html(HTML)

    def test_empty_output_raises(self):
        with mock.patch("subprocess.Popen", return_value=_process(stdout=b"")):
            with self.assertRaises(PDFGenerationError):
                PDFFormatter().generate_from_html(HTML)

    def test_never_returns_the_old_mock_placeholder(self):
        with mock.patch("subprocess.Popen", side_effect=FileNotFoundError()):
            with self.assertRaises(PDFGenerationError):
                PDFFormatter().generate_from_html(HTML)
        # Guard against the placeholder being reintroduced.
        import src.formatter.report_formatter as mod
        import inspect
        self.assertNotIn("Mock PDF", inspect.getsource(mod))


if __name__ == "__main__":
    unittest.main()
