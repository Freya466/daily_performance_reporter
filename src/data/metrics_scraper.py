# fetches raw NAV data from the company metrics site via its authenticated JSON API
# passes data into normalizer, matching DataSourceInterface

import base64
import hashlib
import json
import time

import requests
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

from src.config import get_credentials_config, get_scraper_config
from src.data.data_source import DataSourceInterface

REPORT_SECTIONS = [
    "NAV",
    "Quant L/S Event Driven",
    "Quant L/S Long Short",
    "Quant L/S Combined",
]

# Only NAV is available from the metrics site today. The other sections have
# no upstream data source yet - they stay empty so the existing formatter
# renders its "No Data Available" placeholder for them.


class ScraperAuthError(Exception):
    """Raised when login to the metrics site fails."""


class ScraperDataError(Exception):
    """Raised when the NAV endpoint returns an unexpected or unusable response."""


class MetricsSiteScraper(DataSourceInterface):
    def __init__(self):
        self.config = get_scraper_config()
        self.credentials = get_credentials_config()["scraper"]
        self.session = requests.Session()

    def _retry(self, func, *args, **kwargs):
        retry_cfg = self.config["retry"]
        last_error = None
        for attempt in range(1, retry_cfg["max_attempts"] + 1):
            try:
                return func(*args, **kwargs)
            except (ScraperAuthError, ScraperDataError, requests.RequestException) as exc:
                last_error = exc
                print(f"[Scraper] Attempt {attempt}/{retry_cfg['max_attempts']} failed: {exc}")
                if attempt < retry_cfg["max_attempts"]:
                    time.sleep(retry_cfg["delay_seconds"])
        raise last_error

    def _fetch_challenge(self, email: str) -> dict:
        url = self.config["base_url"] + self.config["login_challenge_path"]
        response = self.session.get(
            url,
            params={"email": email},
            timeout=self.config["timeout_seconds"],
        )
        if response.status_code != 200:
            raise ScraperAuthError(f"Login-challenge request failed with status {response.status_code}")

        payload = response.json()
        if not payload.get("success"):
            raise ScraperAuthError(f"Login-challenge rejected: {payload}")

        data = payload.get("data")
        if not data or "nonce" not in data or "keyId" not in data or "publicKey" not in data:
            raise ScraperAuthError(f"Login-challenge response missing expected fields: {payload}")
        return data

    @staticmethod
    def _hash_password(email: str, password: str) -> str:
        # Mirrors the site's own v5(): SHA-256("<normalized_email>:<password>") as hex.
        digest = hashlib.sha256(f"{email}:{password}".encode("utf-8")).digest()
        return digest.hex()

    @staticmethod
    def _encrypt_payload(public_key_pem: str, plaintext: dict) -> str:
        # Mirrors the site's own x5()/lD(): RSA-OAEP-SHA256 over compact JSON, base64-encoded.
        public_key = serialization.load_pem_public_key(public_key_pem.encode("utf-8"))
        plaintext_bytes = json.dumps(plaintext, separators=(",", ":")).encode("utf-8")
        ciphertext = public_key.encrypt(
            plaintext_bytes,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )
        return base64.b64encode(ciphertext).decode("ascii")

    def login(self) -> str:
        email = self.credentials["email"].strip().lower()
        password = self.credentials["password"]

        challenge = self._fetch_challenge(email)
        password_hash = self._hash_password(email, password)
        plaintext = {
            "email": email,
            "passwordHash": password_hash,
            "nonce": challenge["nonce"],
            "timestamp": int(time.time() * 1000),
        }
        encrypted_payload = self._encrypt_payload(challenge["publicKey"], plaintext)

        url = self.config["base_url"] + self.config["login_path"]
        response = self.session.post(
            url,
            json={"keyId": challenge["keyId"], "encryptedPayload": encrypted_payload},
            timeout=self.config["timeout_seconds"],
        )
        if response.status_code != 200:
            raise ScraperAuthError(f"Login request failed with status {response.status_code}")

        payload = response.json()
        if not payload.get("success"):
            raise ScraperAuthError(f"Login rejected: {payload}")

        token = payload.get("data", {}).get("token")
        if not token:
            raise ScraperAuthError(f"Login response missing token: {payload}")
        return token

    def fetch_nav(self, token: str) -> list:
        url = self.config["base_url"] + self.config["nav_path"]
        response = self.session.get(
            url,
            headers={"Authorization": f"Bearer {token}"},
            timeout=self.config["timeout_seconds"],
        )
        if response.status_code != 200:
            raise ScraperDataError(f"NAV request failed with status {response.status_code}")

        payload = response.json()
        return self._extract_rows(payload)

    def _extract_rows(self, payload) -> list:
        if isinstance(payload, list):
            return payload

        if not payload.get("success", True):
            raise ScraperDataError(f"NAV endpoint returned success=false: {payload}")

        data = payload.get("data", payload)
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            for key in ("rows", "funds", "products", "items"):
                if isinstance(data.get(key), list):
                    return data[key]

        raise ScraperDataError(f"Could not locate row list in NAV response: {payload}")

    def _map_row(self, raw_row: dict) -> dict:
        field_map = self.config["field_map"]
        return {
            report_key: raw_row.get(api_key)
            for report_key, api_key in field_map.items()
        }

    def fetch_raw_data(self) -> dict:
        token = self._retry(self.login)
        raw_rows = self._retry(self.fetch_nav, token)
        nav_rows = [self._map_row(row) for row in raw_rows]

        sections = {name: [] for name in REPORT_SECTIONS}
        sections["NAV"] = nav_rows

        report_date = nav_rows[0]["nav_date"] if nav_rows else None
        return {
            "report_date": report_date,
            "sections": sections,
        }
