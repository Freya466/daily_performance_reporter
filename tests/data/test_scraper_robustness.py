import unittest
from unittest import mock

import requests
from cryptography.hazmat.primitives.asymmetric import ec, rsa

from src.data.metrics_scraper import (
    MetricsSiteScraper,
    ScraperAuthError,
    ScraperDataError,
)


def _pem(key):
    from cryptography.hazmat.primitives import serialization
    return key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")


def _config(**overrides):
    cfg = {
        "base_url": "https://example.test",
        "login_challenge_path": "/c",
        "login_path": "/l",
        "nav_path": "/n",
        "timeout_seconds": 30,
        "retry": {"max_attempts": 3, "delay_seconds": 0},
        "interactive": {"timeout_seconds": 20,
                        "retry": {"max_attempts": 1, "delay_seconds": 0}},
        "field_map": {"product_name": "productName", "nav_date": "navDate"},
    }
    cfg.update(overrides)
    return cfg


class ScraperTestCase(unittest.TestCase):
    def setUp(self):
        mock.patch("src.data.metrics_scraper.get_scraper_config",
                   return_value=_config()).start()
        mock.patch("src.data.metrics_scraper.get_credentials_config", return_value={
            "scraper": {"email": "A@Example.COM", "password": "pw"}
        }).start()
        mock.patch("src.data.metrics_scraper.time.sleep").start()
        self.addCleanup(mock.patch.stopall)
        self.scraper = MetricsSiteScraper()


class TestRetryExhaustion(ScraperTestCase):
    def test_raises_the_last_error_after_exhausting_attempts(self):
        boom = ScraperDataError("nav broke")
        func = mock.Mock(side_effect=boom)
        with self.assertRaises(ScraperDataError) as ctx:
            self.scraper._retry(func)
        self.assertIs(ctx.exception, boom)
        self.assertEqual(func.call_count, 3)

    def test_returns_on_first_success(self):
        func = mock.Mock(return_value="ok")
        self.assertEqual(self.scraper._retry(func), "ok")
        self.assertEqual(func.call_count, 1)

    def test_recovers_after_a_transient_failure(self):
        func = mock.Mock(side_effect=[requests.RequestException("flaky"), "ok"])
        self.assertEqual(self.scraper._retry(func), "ok")

    def test_zero_max_attempts_still_runs_once_and_raises_real_error(self):
        # A config of 0 used to skip the loop and `raise None` -> TypeError,
        # hiding whatever actually went wrong.
        self.scraper.retry_config["max_attempts"] = 0
        func = mock.Mock(side_effect=ScraperAuthError("bad login"))
        with self.assertRaises(ScraperAuthError):
            self.scraper._retry(func)
        self.assertEqual(func.call_count, 1)


class TestPublicKeyTypeGuard(ScraperTestCase):
    def test_rsa_key_encrypts(self):
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        out = self.scraper._encrypt_payload(_pem(key), {"a": 1})
        self.assertIsInstance(out, str)
        self.assertTrue(out)

    def test_non_rsa_key_raises_clear_error(self):
        key = ec.generate_private_key(ec.SECP256R1())
        with self.assertRaises(ScraperAuthError) as ctx:
            self.scraper._encrypt_payload(_pem(key), {"a": 1})
        self.assertIn("expected an RSA public key", str(ctx.exception))


class TestScrapeBudget(ScraperTestCase):
    """A manual dashboard click must fail fast at the scrape stage too - it is
    the longer of the two tails, so leaving it patient defeats the point."""

    def test_scheduled_run_uses_the_patient_budget(self):
        s = MetricsSiteScraper()
        self.assertEqual(s.timeout_seconds, 30)
        self.assertEqual(s.retry_config["max_attempts"], 3)
        self.assertEqual(s.retry_config["delay_seconds"], 0)

    def test_interactive_run_uses_the_short_budget(self):
        s = MetricsSiteScraper(interactive=True)
        self.assertEqual(s.timeout_seconds, 20)
        self.assertEqual(s.retry_config["max_attempts"], 1)

    def test_interactive_budget_reaches_the_retry_loop(self):
        s = MetricsSiteScraper(interactive=True)
        func = mock.Mock(side_effect=ScraperDataError("down"))
        with self.assertRaises(ScraperDataError):
            s._retry(func)
        self.assertEqual(func.call_count, 1)

    def test_scheduled_budget_reaches_the_retry_loop(self):
        s = MetricsSiteScraper(interactive=False)
        func = mock.Mock(side_effect=ScraperDataError("down"))
        with self.assertRaises(ScraperDataError):
            s._retry(func)
        self.assertEqual(func.call_count, 3)

    def test_requests_use_the_resolved_timeout(self):
        s = MetricsSiteScraper(interactive=True)
        with mock.patch.object(s.session, "get") as get:
            get.return_value = mock.Mock(status_code=500)
            with self.assertRaises(ScraperAuthError):
                s._fetch_challenge("a@example.com")
        self.assertEqual(get.call_args.kwargs["timeout"], 20)

    def test_falls_back_to_patient_budget_when_no_interactive_block(self):
        cfg = _config()
        del cfg["interactive"]
        with mock.patch("src.data.metrics_scraper.get_scraper_config", return_value=cfg):
            s = MetricsSiteScraper(interactive=True)
        self.assertEqual(s.timeout_seconds, 30)
        self.assertEqual(s.retry_config["max_attempts"], 3)


if __name__ == "__main__":
    unittest.main()
