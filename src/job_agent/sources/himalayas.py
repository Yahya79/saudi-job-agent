from __future__ import annotations

import logging

from ..models import Job
from .base import BaseSource, strip_html

logger = logging.getLogger(__name__)


class HimalayasSource(BaseSource):
    """Fetches remote jobs from Himalayas public API using cursor pagination."""

    name = "himalayas"
    ENDPOINT = "https://himalayas.app/jobs/api"

    def fetch(self) -> list[Job]:
        conf = self.cfg.get("sources", {}).get("himalayas", {})
        if not conf.get("enabled", True):
            return []

        limit = min(int(conf.get("limit", 50)), 100)
        max_pages = max(1, int(conf.get("max_pages", 2)))

        jobs: list[Job] = []
        cursor: str | None = None
        for page in range(max_pages):
            params: dict[str, object] = {"limit": limit}
            if cursor:
                params["cursor"] = cursor
            resp = self.safe_get(self.ENDPOINT, params=params)
            if resp is None:
                break
            try:
                payload = resp.json()
            except ValueError:
                break
            items = payload.get("jobs", []) or []
            for item in items:
                locs = item.get("locationRestrictions") or []
                location = ", ".join(str(x) for x in locs) if locs else "Worldwide"
                sal_min = item.get("minSalary")
                sal_max = item.get("maxSalary")
                curr = item.get("currency") or ""
                period = item.get("salaryPeriod") or ""
                salary = ""
                if sal_min or sal_max:
                    salary = f"{sal_min or ''}–{sal_max or ''} {curr} {period}".strip()
                cats = list(item.get("categories") or []) + list(item.get("parentCategories") or [])
                jobs.append(
                    Job(
                        title=(item.get("title") or "").strip(),
                        company=(item.get("companyName") or "Unknown").strip(),
                        location=location,
                        url=(item.get("applicationLink") or item.get("guid") or "").strip(),
                        source=self.name,
                        description=strip_html(item.get("excerpt") or item.get("description") or ""),
                        posted_at=str(item.get("pubDate") or ""),
                        salary=salary,
                        job_type=(item.get("employmentType") or "").strip(),
                        remote=True,
                        tags=[str(c) for c in cats],
                    )
                )
            logger.info("[himalayas] page=%d -> %d jobs", page + 1, len(items))
            cursor = payload.get("nextCursor")
            if not cursor or not items:
                break
        return jobs
