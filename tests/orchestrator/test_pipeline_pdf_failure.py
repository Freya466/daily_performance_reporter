import unittest
from unittest import mock

from src.formatter.report_formatter import PDFGenerationError
from src.orchestrator.pipeline import ReportPipelineOrchestrator


class PipelinePDFTestCase(unittest.TestCase):
    def setUp(self):
        self.distributor = mock.Mock()
        self.data_source = mock.Mock()
        self.data_source.fetch_raw_data.return_value = {}

        # Keep the mocks on the test case rather than reaching back through
        # self.pipeline: the attributes there are declared as the real
        # collaborator types, so mock-only members are invisible on them.
        self.normalizer = mock.Mock()
        self.normalizer.normalize.return_value = {}
        self.html_formatter = mock.Mock()
        self.html_formatter.generate.return_value = b"<html><body>r</body></html>"
        self.pdf_formatter = mock.Mock()
        self.storage = mock.Mock()
        self.storage.save_report.return_value = "archives/report"

        self.pipeline = ReportPipelineOrchestrator(
            distributor=self.distributor, data_source=self.data_source)
        self.pipeline.normalizer = self.normalizer
        self.pipeline.html_formatter = self.html_formatter
        self.pipeline.pdf_formatter = self.pdf_formatter
        self.pipeline.storage = self.storage

    def _saved_extensions(self):
        return [c.args[1] for c in self.storage.save_report.call_args_list]


class TestPDFSucceeds(PipelinePDFTestCase):
    def setUp(self):
        super().setUp()
        self.pdf_formatter.generate_from_html.return_value = b"%PDF-1.4 real"

    def test_both_artifacts_archived(self):
        self.pipeline.run_pipeline(["a@x.com"])
        self.assertEqual(self._saved_extensions(), ["html", "pdf"])

    def test_pdf_passed_to_distributor_with_no_error(self):
        self.pipeline.run_pipeline(["a@x.com"])
        args = self.distributor.distribute.call_args.args
        self.assertEqual(args[2], b"%PDF-1.4 real")
        self.assertIsNone(args[3])


class TestPDFFails(PipelinePDFTestCase):
    def setUp(self):
        super().setUp()
        self.pdf_formatter.generate_from_html.side_effect = PDFGenerationError(
            "wkhtmltopdf binary not found on PATH")

    def test_run_still_completes(self):
        self.pipeline.run_pipeline(["a@x.com"])  # must not raise

    def test_no_pdf_archived(self):
        self.pipeline.run_pipeline(["a@x.com"])
        self.assertEqual(self._saved_extensions(), ["html"])
        self.assertNotIn("pdf", self._saved_extensions())

    def test_html_still_archived(self):
        self.pipeline.run_pipeline(["a@x.com"])
        self.assertIn("html", self._saved_extensions())

    def test_email_still_sent(self):
        self.pipeline.run_pipeline(["a@x.com"])
        self.distributor.distribute.assert_called_once()

    def test_distributor_receives_none_pdf_and_the_reason(self):
        self.pipeline.run_pipeline(["a@x.com"])
        args = self.distributor.distribute.call_args.args
        self.assertIsNone(args[2])
        self.assertEqual(args[3], "wkhtmltopdf binary not found on PATH")

    def test_failure_is_logged_in_required_format(self):
        with mock.patch("builtins.print") as printed:
            self.pipeline.run_pipeline(["a@x.com"])
        lines = [c.args[0] for c in printed.call_args_list if c.args]
        self.assertTrue(
            any("[wkhtmltopdf binary not found on PATH] no PDF was produced" in ln
                for ln in lines),
            f"expected failure line not found in: {lines}")


if __name__ == "__main__":
    unittest.main()
