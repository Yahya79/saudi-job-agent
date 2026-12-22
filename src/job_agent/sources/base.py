from __future__ import annotations

from abc import ABC, abstractmethod
import html
import logging
import re
from typing import Any

import requests

from ..models import Job

logger = logging.getLogger(__name__)

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def strip_html(raw: str, max_len: int = 1200) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_len]


class BaseSource(ABC):
    name: str = "base"

    def __init__(self, cfg: dict[str, Any]) -> None:
        self.cfg = cfg
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)

    @abstractmethod
    def fetch(self) -> list[Job]:
        raise NotImplementedError

    def safe_get(self, url: str, timeout: int = 15, **kwargs: Any) -> requests.Response | None:
        try:
            resp = self.session.get(url, timeout=timeout, **kwargs)
            if resp.status_code == 429:
                logger.warning("[%s] Rate limited (HTTP 429) on %s", self.name, url)
                return None
            resp.raise_for_status()
            return resp
        except requests.RequestException as exc:
            logger.warning("[%s] Request failed for %s: %s", self.name, url, exc)
            return None
