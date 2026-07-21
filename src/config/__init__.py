from pathlib import Path

import yaml

CONFIG_DIR = Path(__file__).parent


def load_yaml_config(filename: str) -> dict:
    with open(CONFIG_DIR / filename, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_distribution_config() -> dict:
    return load_yaml_config("distribution.yaml")


def get_credentials_config() -> dict:
    return load_yaml_config("credentials.yaml")


def get_report_config() -> dict:
    return load_yaml_config("report.yaml")


def get_scraper_config() -> dict:
    return load_yaml_config("scraper.yaml")
