from __future__ import annotations

import logging

from ..models import Job
from .base import BaseSource, strip_html

logger = logging.getLogger(__name__)


class RemotiveSource(BaseSource):
    """Fetches remote sales, marketing, and business jobs from Remotive's public API."""

    name = "remotive"
    ENDPOINT = "https://remotive.com/api/remote-jobs"

    def fetch(self) -> list[Job]:
        conf = self.cfg.get("sources", {}).get("remotive", {})
        if not conf.get("enabled", True):
            return []

        jobs: list[Job] = []
        for category in conf.get("categories", ["sales", "marketing", "business"]):
            resp = self.safe_get(self.ENDPOINT, params={"category": category, "limit": 50})
            if resp is None:
                continue
            try:
                payload = resp.json()
            except ValueError:
                continue
            items = payload.get("jobs", [])
            for item in items:
                jobs.append(
                    Job(
                        title=(item.get("title") or "").strip(),
                        company=(item.get("company_name") or "Unknown").strip(),
                        location=(item.get("candidate_required_location") or "Worldwide").strip(),
                        url=(item.get("url") or "").strip(),
                        source=self.name,
                        description=strip_html(item.get("description") or ""),
                        posted_at=(item.get("publication_date") or "").strip(),
                        salary=(item.get("salary") or "").strip(),
                        job_type=(item.get("job_type") or "").strip(),
                        remote=True,
                        tags=[str(t) for t in (item.get("tags") or [])],
                    )
                )
            logger.info("[remotive] category='%s' -> %d jobs", category, len(items))
        return jobs
