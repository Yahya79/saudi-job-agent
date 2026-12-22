from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

DEFAULT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = DEFAULT_ROOT / "config.yaml"


def load_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """Load YAML configuration and .env environment variables."""
    load_dotenv(DEFAULT_ROOT / ".env")
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
    with path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}

    cfg["_paths"] = {
        "root": DEFAULT_ROOT,
        "config": path,
        "state": DEFAULT_ROOT / "data" / "seen_jobs.json",
        "digest_md": DEFAULT_ROOT / "reports" / "latest_digest.md",
        "dashboard_html": DEFAULT_ROOT / "reports" / "dashboard.html",
    }

    # Environment overrides for secrets & quick toggles
    cfg["_secrets"] = {
        "telegram_bot_token": os.getenv("TELEGRAM_BOT_TOKEN", "").strip(),
        "telegram_chat_id": os.getenv("TELEGRAM_CHAT_ID", "").strip(),
        "rapidapi_key": os.getenv("RAPIDAPI_KEY", "").strip(),
        "adzuna_app_id": os.getenv("ADZUNA_APP_ID", "").strip(),
        "adzuna_app_key": os.getenv("ADZUNA_APP_KEY", "").strip(),
        "jooble_api_key": os.getenv("JOOBLE_API_KEY", "").strip(),
    }

    return cfg
