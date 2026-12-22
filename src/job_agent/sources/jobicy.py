from __future__ import annotations

import logging

from ..models import Job
from .base import BaseSource, strip_html

logger = logging.getLogger(__name__)


class JobicySource(BaseSource):
    """Fetches remote sales, marketing, and business jobs from Jobicy's public API."""

    name = "jobicy"
    ENDPOINT = "https://jobicy.com/api/v2/remote-jobs"

    def fetch(self) -> list[Job]:
        conf = self.cfg.get("sources", {}).get("jobicy", {})
        if not conf.get("enabled", True):
            return []

        count = min(int(conf.get("count", 50)), 50)
        jobs: list[Job] = []
        for industry in conf.get("industries", ["sales", "marketing", "business"]):
            resp = self.safe_get(self.ENDPOINT, params={"count": count, "industry": industry})
            if resp is None:
                continue
            try:
                payload = resp.json()
            except ValueError:
                continue
            items = payload.get("jobs", []) or []
            for item in items:
                sal_min = item.get("salaryMin")
                sal_max = item.get("salaryMax")
                currency = item.get("salaryCurrency") or ""
                period = item.get("salaryPeriod") or ""
                salary = ""
                if sal_min or sal_max:
                    salary = f"{sal_min or ''}–{sal_max or ''} {currency} {period}".strip()
                job_type = item.get("jobType") or ""
                if isinstance(job_type, list):
                    job_type = ", ".join(str(x) for x in job_type)
                tags = item.get("jobIndustry") or []
                if isinstance(tags, str):
                    tags = [tags]
                jobs.append(
                    Job(
                        title=(item.get("jobTitle") or "").strip(),
                        company=(item.get("companyName") or "Unknown").strip(),
                        location=(item.get("jobGeo") or "Worldwide").strip(),
                        url=(item.get("url") or "").strip(),
                        source=self.name,
                        description=strip_html(item.get("jobExcerpt") or item.get("jobDescription") or ""),
                        posted_at=(item.get("pubDate") or "").strip(),
                        salary=salary,
                        job_type=str(job_type),
                        remote=True,
                        tags=[str(t) for t in tags],
                    )
                )
            logger.info("[jobicy] industry='%s' -> %d jobs", industry, len(items))
        return jobs
