from __future__ import annotations

import logging

from ..models import Job
from .base import BaseSource, strip_html

logger = logging.getLogger(__name__)


class ArbeitnowSource(BaseSource):
    """Fetches jobs from Arbeitnow's public JSON API."""

    name = "arbeitnow"
    ENDPOINT = "https://www.arbeitnow.com/api/job-board-api"

    def fetch(self) -> list[Job]:
        conf = self.cfg.get("sources", {}).get("arbeitnow", {})
        if not conf.get("enabled", True):
            return []

        max_pages = max(1, int(conf.get("max_pages", 2)))
        jobs: list[Job] = []
        for page in range(1, max_pages + 1):
            resp = self.safe_get(self.ENDPOINT, params={"page": page})
            if resp is None:
                break
            try:
                payload = resp.json()
            except ValueError:
                break
            items = payload.get("data", []) or []
            for item in items:
                job_types = item.get("job_types") or []
                jobs.append(
                    Job(
                        title=(item.get("title") or "").strip(),
                        company=(item.get("company_name") or "Unknown").strip(),
                        location=(item.get("location") or "").strip(),
                        url=(item.get("url") or "").strip(),
                        source=self.name,
                        description=strip_html(item.get("description") or ""),
                        posted_at=str(item.get("created_at") or ""),
                        job_type=", ".join(str(t) for t in job_types),
                        remote=bool(item.get("remote", False)),
                        tags=[str(t) for t in (item.get("tags") or [])],
                    )
                )
            logger.info("[arbeitnow] page=%d -> %d jobs", page, len(items))
            if not items:
                break
        return jobs
