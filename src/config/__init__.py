from pathlib import Path

import yaml

CONFIG_DIR = Path(__file__).parent


def load_yaml_config(filename: str) -> dict:
    with open(CONFIG_DIR / filename, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def normalize_run_time(run_time: str) -> str:
    """The `schedule` library requires a zero-padded HH:MM (e.g. '09:00'), but
    distribution.yaml has historically held '9:00'. Normalize so both forms work
    instead of crashing whichever entry point reads the value."""
    parts = run_time.strip().split(":")
    if len(parts) >= 2 and parts[0].isdigit():
        parts[0] = parts[0].zfill(2)
        return ":".join(parts)
    return run_time


def get_distribution_config() -> dict:
    return load_yaml_config("distribution.yaml")


def get_credentials_config() -> dict:
    return load_yaml_config("credentials.yaml")


def get_report_config() -> dict:
    return load_yaml_config("report.yaml")


def get_scraper_config() -> dict:
    return load_yaml_config("scraper.yaml")
