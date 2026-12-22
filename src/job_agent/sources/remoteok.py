from __future__ import annotations

import logging

from ..models import Job
from .base import BaseSource, strip_html

logger = logging.getLogger(__name__)


class RemoteOKSource(BaseSource):
    """Fetches remote sales, marketing, growth, and business jobs from RemoteOK's public API."""

    name = "remoteok"
    ENDPOINT = "https://remoteok.com/api"

    def fetch(self) -> list[Job]:
        conf = self.cfg.get("sources", {}).get("remoteok", {})
        if not conf.get("enabled", True):
            return []

        jobs: list[Job] = []
        for tag in conf.get("tags", ["sales", "marketing", "growth", "business"]):
            resp = self.safe_get(self.ENDPOINT, params={"tag": tag})
            if resp is None:
                continue
            try:
                payload = resp.json()
            except ValueError:
                continue
            if not isinstance(payload, list):
                continue
            count = 0
            for item in payload:
                if not isinstance(item, dict) or not item.get("position"):
                    continue
                sal_min = item.get("salary_min") or 0
                sal_max = item.get("salary_max") or 0
                salary = ""
                if sal_min or sal_max:
                    salary = f"${sal_min:,.0f}–${sal_max:,.0f}/yr" if sal_max else f"${sal_min:,.0f}+/yr"
                url = (item.get("apply_url") or item.get("url") or "").strip()
                if url.startswith("/"):
                    url = "https://remoteok.com" + url
                jobs.append(
                    Job(
                        title=(item.get("position") or "").strip(),
                        company=(item.get("company") or "Unknown").strip(),
                        location=(item.get("location") or "Worldwide").strip(),
                        url=url,
                        source=self.name,
                        description=strip_html(item.get("description") or ""),
                        posted_at=(item.get("date") or str(item.get("epoch") or "")).strip(),
                        salary=salary,
                        remote=True,
                        tags=[str(t) for t in (item.get("tags") or [])],
                    )
                )
                count += 1
            logger.info("[remoteok] tag='%s' -> %d jobs", tag, count)
        return jobs
