# src/distribution_layer/email_distributor.py
from abc import ABC, abstractmethod
import smtplib
import ssl
import time

from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication

from src.config import get_distribution_config, get_credentials_config
from src.distribution.email_quota import DailyEmailQuota

# Failures worth another attempt: the connection never got established, or it
# dropped before we had a usable session. Anything the server answers with a 4xx
# is a "try again later" by definition. OSError covers socket timeouts, resets
# and TLS handshake failures.
TRANSIENT_SMTP_ERRORS = (
    smtplib.SMTPConnectError,
    smtplib.SMTPServerDisconnected,
    smtplib.SMTPHeloError,
    OSError,
)

def _is_transient(exc: Exception) -> bool:
    # Bad credentials will never fix themselves, and hammering the server with
    # repeated failed logins risks tripping the provider's lockout.
    if isinstance(exc, smtplib.SMTPAuthenticationError):
        return False
    if isinstance(exc, smtplib.SMTPResponseException):
        return 400 <= exc.smtp_code < 500
    return isinstance(exc, TRANSIENT_SMTP_ERRORS)

# Shown in place of the attachment when the PDF could not be built, so the
# recipient knows the report is incomplete rather than silently missing a file.
PDF_FAILURE_BANNER = (
    '<div style="margin:0 0 16px;padding:12px 16px;border-left:4px solid #c0392b;'
    'background:#fdf3f2;color:#7b241c;font-family:-apple-system,\'Segoe UI\',Arial,sans-serif;'
    'font-size:13px;line-height:1.5;">'
    '<strong>PDF attachment unavailable.</strong><br>[{error}] no PDF was produced. '
    'The full report is included below.'
    '</div>'
)

def _insert_banner(html: str, banner: str) -> str:
    """Put the notice at the top of the rendered body, falling back to a
    prepend if the template ever stops emitting a <body> tag."""
    lower = html.lower()
    idx = lower.find("<body")
    if idx != -1:
        end = html.find(">", idx)
        if end != -1:
            return html[:end + 1] + banner + html[end + 1:]
    return banner + html

class DistributionInterface(ABC):
    @abstractmethod
    def distribute(self, recipients: list, html_content: bytes,
                   pdf_content: bytes | None = None, pdf_error: str | None = None) -> None:
        pass

class EmailDistributor(DistributionInterface):
    def __init__(self, interactive: bool = False):
        # Interactive runs have a human waiting on the dashboard, so they use a
        # shorter retry budget and fail fast; the unattended scheduled run stays
        # patient and rides out a slow SMTP morning.
        self.interactive = interactive

    def _delivery_budget(self, distribution_config: dict) -> tuple:
        timeout = distribution_config.get("delivery_timeout_seconds", 120)
        retry_config = distribution_config.get("retry", {})
        if self.interactive:
            overrides = distribution_config.get("interactive", {})
            timeout = overrides.get("delivery_timeout_seconds", timeout)
            retry_config = overrides.get("retry", retry_config)
        return timeout, retry_config

    def _connect(self, smtp_config: dict, timeout: int, retry_config: dict):
        """Open an authenticated SMTP session, retrying transient failures.

        Only the connect/handshake/login phase is retried. Once the message body
        is on the wire a failure is ambiguous -- the server may already have
        accepted it -- so retrying there could deliver the report twice.
        """
        # Port 465 speaks TLS from the first byte (implicit TLS); 587 and friends
        # open in plaintext and upgrade via STARTTLS. Picking the wrong one hangs
        # the connection, so honour an explicit use_ssl flag and fall back to the port.
        port = int(smtp_config['smtp_port'])
        use_ssl = smtp_config.get('use_ssl', port == 465)
        max_attempts = int(retry_config.get("max_attempts", 1))
        delay_seconds = retry_config.get("delay_seconds", 0)
        context = ssl.create_default_context()
        attempt = 0

        # Re-raise on the final attempt rather than accumulating the error and
        # raising after the loop: one attempt always happens, so a configured 0
        # needs no clamp and there is no unreachable fall-through to guard.
        while True:
            attempt += 1
            print(f"[Email API] Connecting to {smtp_config['smtp_server']}:{port} "
                  f"({'implicit TLS' if use_ssl else 'STARTTLS'}, timeout {timeout}s), "
                  f"attempt {attempt}/{max_attempts}...")
            server = None
            try:
                if use_ssl:
                    server = smtplib.SMTP_SSL(smtp_config['smtp_server'], port,
                                              timeout=timeout, context=context)
                else:
                    server = smtplib.SMTP(smtp_config['smtp_server'], port, timeout=timeout)
                    server.starttls(context=context)
                server.login(smtp_config['smtp_username'], smtp_config['smtp_password'])
                return server
            except Exception as exc:
                if server is not None:
                    server.close()
                if not _is_transient(exc):
                    print(f"[Email API] Permanent failure, not retrying: {type(exc).__name__}: {exc}")
                    raise
                print(f"[Email API] Attempt {attempt}/{max_attempts} failed: "
                      f"{type(exc).__name__}: {exc}")
                if attempt >= max_attempts:
                    raise
                time.sleep(delay_seconds)

    def distribute(self, recipients: list, html_content: bytes,
                   pdf_content: bytes | None = None, pdf_error: str | None = None) -> None:
        distribution_config = get_distribution_config()
        email_config = distribution_config["email"]
        smtp_config = get_credentials_config()["email"]
        timeout, retry_config = self._delivery_budget(distribution_config)

        # Check the daily allowance up front so a doomed send never opens a
        # connection. The batch is refused as a whole -- delivering the report to
        # only part of the list would be worse than failing loudly.
        quota = DailyEmailQuota(email_config["max_emails_per_day"])
        quota.check(len(recipients))

        msg = MIMEMultipart('mixed')
        msg['Subject'] = "Daily Performance Summary"
        msg['From'] = email_config["sender"]
        msg['To'] = ", ".join(recipients)

        # 1. Attach in-line HTML body
        body = html_content.decode('utf-8')
        if pdf_content is None:
            body = _insert_banner(body, PDF_FAILURE_BANNER.format(
                error=pdf_error or "unknown error"))
            print(f"[Email API] [{pdf_error or 'unknown error'}] no PDF was produced - "
                  f"sending HTML report without an attachment.")
        msg.attach(MIMEText(body, 'html'))

        # 2. Attach PDF File, when one was successfully generated. No placeholder
        # is ever substituted - a stand-in attachment would look like a real report.
        if pdf_content is not None:
            pdf_attachment = MIMEApplication(pdf_content, _subtype="pdf")
            pdf_attachment.add_header('Content-Disposition', 'attachment', filename="Daily_Report.pdf")
            msg.attach(pdf_attachment)

        with self._connect(smtp_config, timeout, retry_config) as server:
            server.sendmail(email_config['sender'], recipients, msg.as_string())

        # Only count what actually went out, and only once per delivery.
        used = quota.consume(len(recipients))
        print(f"[Email API] Dispatched fully formatted HTML & PDF package successfully to: {recipients}")
        print(f"[Email API] Daily quota used: {used}/{quota.max_per_day}")
