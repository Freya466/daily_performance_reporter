import smtplib
import unittest
from unittest import mock

from src.distribution.email_distributor import EmailDistributor, _is_transient
from src.distribution.email_quota import QuotaExceededError

DIST_CONFIG = {
    "email": {
        "sender": "data@linkidgecapital.com",
        "recipients": ["freyai88@163.com"],
        "max_emails_per_day": 100,
    },
    "retry": {"max_attempts": 3, "delay_seconds": 0},
    "delivery_timeout_seconds": 120,
    "interactive": {
        "retry": {"max_attempts": 1, "delay_seconds": 0},
        "delivery_timeout_seconds": 30,
    },
}
CRED_CONFIG = {
    "email": {
        "smtp_server": "smtp.feishu.cn",
        "smtp_port": 465,
        "smtp_username": "data@linkidgecapital.com",
        "smtp_password": "secret",
    }
}


class TestTransientClassification(unittest.TestCase):
    def test_auth_failure_is_permanent(self):
        self.assertFalse(_is_transient(smtplib.SMTPAuthenticationError(535, b"bad login")))

    def test_4xx_response_is_transient(self):
        self.assertTrue(_is_transient(smtplib.SMTPResponseException(451, b"try later")))

    def test_5xx_response_is_permanent(self):
        self.assertFalse(_is_transient(smtplib.SMTPResponseException(550, b"no such user")))

    def test_disconnect_is_transient(self):
        self.assertTrue(_is_transient(smtplib.SMTPServerDisconnected("closed")))

    def test_timeout_is_transient(self):
        self.assertTrue(_is_transient(TimeoutError("timed out")))


class EmailDistributorTestCase(unittest.TestCase):
    """Shared harness: real distribute() path with the network and quota faked."""

    def setUp(self):
        self.quota = mock.Mock()
        self.quota.max_per_day = 100
        self.quota.consume.return_value = 1

        patches = [
            mock.patch("src.distribution.email_distributor.get_distribution_config",
                       return_value=DIST_CONFIG),
            mock.patch("src.distribution.email_distributor.get_credentials_config",
                       return_value=CRED_CONFIG),
            mock.patch("src.distribution.email_distributor.DailyEmailQuota",
                       return_value=self.quota),
            mock.patch("src.distribution.email_distributor.time.sleep"),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

        self.smtp_ssl = mock.patch("smtplib.SMTP_SSL").start()
        self.addCleanup(mock.patch.stopall)

    def _server(self):
        """A mock SMTP session usable as a context manager."""
        server = mock.MagicMock()
        server.__enter__.return_value = server
        return server

    def _distribute(self, recipients: list | None = None,
                    pdf_content: bytes | None = b"%PDF-1.4",
                    pdf_error: str | None = None, interactive: bool = False):
        EmailDistributor(interactive=interactive).distribute(
            recipients=recipients or ["freyai88@163.com"],
            html_content=b"<html><body>report</body></html>",
            pdf_content=pdf_content,
            pdf_error=pdf_error,
        )

    def _sent_message(self, server):
        """The raw RFC822 string handed to sendmail."""
        return server.sendmail.call_args.args[2]


class TestRetryBehaviour(EmailDistributorTestCase):
    def test_succeeds_first_try_without_retrying(self):
        server = self._server()
        self.smtp_ssl.return_value = server
        self._distribute()
        self.assertEqual(self.smtp_ssl.call_count, 1)
        server.sendmail.assert_called_once()

    def test_retries_transient_connect_failure_then_succeeds(self):
        server = self._server()
        self.smtp_ssl.side_effect = [
            smtplib.SMTPServerDisconnected("connection reset"),
            server,
        ]
        self._distribute()
        self.assertEqual(self.smtp_ssl.call_count, 2)
        server.sendmail.assert_called_once()

    def test_gives_up_after_max_attempts(self):
        self.smtp_ssl.side_effect = smtplib.SMTPServerDisconnected("down")
        with self.assertRaises(smtplib.SMTPServerDisconnected):
            self._distribute()
        self.assertEqual(self.smtp_ssl.call_count, 3)

    def test_auth_failure_is_not_retried(self):
        server = self._server()
        server.login.side_effect = smtplib.SMTPAuthenticationError(535, b"bad password")
        self.smtp_ssl.return_value = server
        with self.assertRaises(smtplib.SMTPAuthenticationError):
            self._distribute()
        self.assertEqual(self.smtp_ssl.call_count, 1)

    def test_sendmail_failure_is_not_retried(self):
        # DATA may already have been accepted by the server; retrying risks a
        # duplicate report landing in every inbox.
        server = self._server()
        server.sendmail.side_effect = smtplib.SMTPServerDisconnected("lost after DATA")
        self.smtp_ssl.return_value = server
        with self.assertRaises(smtplib.SMTPServerDisconnected):
            self._distribute()
        self.assertEqual(self.smtp_ssl.call_count, 1)
        self.assertEqual(server.sendmail.call_count, 1)

    def test_uses_timeout_from_config(self):
        self.smtp_ssl.return_value = self._server()
        self._distribute()
        self.assertEqual(self.smtp_ssl.call_args.kwargs["timeout"], 120)


class TestQuotaEnforcement(EmailDistributorTestCase):
    def test_quota_checked_before_connecting(self):
        self.quota.check.side_effect = QuotaExceededError("full")
        with self.assertRaises(QuotaExceededError):
            self._distribute()
        self.smtp_ssl.assert_not_called()

    def test_quota_checked_against_recipient_count(self):
        self.smtp_ssl.return_value = self._server()
        self._distribute(recipients=["a@x.com", "b@x.com", "c@x.com"])
        self.quota.check.assert_called_once_with(3)

    def test_quota_consumed_once_on_success(self):
        self.smtp_ssl.return_value = self._server()
        self._distribute(recipients=["a@x.com", "b@x.com"])
        self.quota.consume.assert_called_once_with(2)

    def test_retries_do_not_multiply_quota_usage(self):
        server = self._server()
        self.smtp_ssl.side_effect = [
            smtplib.SMTPServerDisconnected("reset"),
            smtplib.SMTPServerDisconnected("reset"),
            server,
        ]
        self._distribute()
        self.quota.consume.assert_called_once_with(1)

    def test_quota_not_consumed_when_send_fails(self):
        server = self._server()
        server.sendmail.side_effect = smtplib.SMTPServerDisconnected("boom")
        self.smtp_ssl.return_value = server
        with self.assertRaises(smtplib.SMTPServerDisconnected):
            self._distribute()
        self.quota.consume.assert_not_called()


class TestInteractiveBudget(EmailDistributorTestCase):
    def test_scheduled_run_uses_patient_budget(self):
        self.smtp_ssl.return_value = self._server()
        self._distribute(interactive=False)
        self.assertEqual(self.smtp_ssl.call_args.kwargs["timeout"], 120)

    def test_interactive_run_uses_short_timeout(self):
        self.smtp_ssl.return_value = self._server()
        self._distribute(interactive=True)
        self.assertEqual(self.smtp_ssl.call_args.kwargs["timeout"], 30)

    def test_interactive_run_does_not_retry(self):
        self.smtp_ssl.side_effect = smtplib.SMTPServerDisconnected("down")
        with self.assertRaises(smtplib.SMTPServerDisconnected):
            self._distribute(interactive=True)
        self.assertEqual(self.smtp_ssl.call_count, 1)

    def test_scheduled_run_still_retries(self):
        self.smtp_ssl.side_effect = smtplib.SMTPServerDisconnected("down")
        with self.assertRaises(smtplib.SMTPServerDisconnected):
            self._distribute(interactive=False)
        self.assertEqual(self.smtp_ssl.call_count, 3)

    def test_falls_back_to_default_budget_when_no_interactive_block(self):
        config = {k: v for k, v in DIST_CONFIG.items() if k != "interactive"}
        with mock.patch("src.distribution.email_distributor.get_distribution_config",
                        return_value=config):
            self.smtp_ssl.return_value = self._server()
            self._distribute(interactive=True)
        self.assertEqual(self.smtp_ssl.call_args.kwargs["timeout"], 120)


class TestMissingPDFHandling(EmailDistributorTestCase):
    def test_pdf_attached_when_generated(self):
        server = self._server()
        self.smtp_ssl.return_value = server
        self._distribute(pdf_content=b"%PDF-1.4 real")
        self.assertIn("Daily_Report.pdf", self._sent_message(server))

    def test_no_attachment_when_pdf_missing(self):
        server = self._server()
        self.smtp_ssl.return_value = server
        self._distribute(pdf_content=None, pdf_error="wkhtmltopdf binary not found on PATH")
        message = self._sent_message(server)
        self.assertNotIn("Daily_Report.pdf", message)
        self.assertNotIn("application/pdf", message)

    def test_email_still_sends_when_pdf_missing(self):
        server = self._server()
        self.smtp_ssl.return_value = server
        self._distribute(pdf_content=None, pdf_error="boom")
        server.sendmail.assert_called_once()

    def test_failure_reason_appears_in_email_body(self):
        server = self._server()
        self.smtp_ssl.return_value = server
        self._distribute(pdf_content=None, pdf_error="wkhtmltopdf binary not found on PATH")
        # MIME may fold long header/body lines, so compare on collapsed text.
        body = self._sent_message(server).replace("=\n", "").replace("\n", "")
        self.assertIn("no PDF was produced", body)
        self.assertIn("wkhtmltopdf binary not found on PATH", body)

    def test_banner_absent_on_success(self):
        server = self._server()
        self.smtp_ssl.return_value = server
        self._distribute(pdf_content=b"%PDF-1.4 real")
        body = self._sent_message(server).replace("=\n", "").replace("\n", "")
        self.assertNotIn("no PDF was produced", body)

    def test_missing_pdf_still_counts_against_quota(self):
        # The email went out, so it consumes the daily allowance either way.
        self.smtp_ssl.return_value = self._server()
        self._distribute(pdf_content=None, pdf_error="boom")
        self.quota.consume.assert_called_once_with(1)


if __name__ == "__main__":
    unittest.main()
