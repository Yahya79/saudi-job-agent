from __future__ import annotations

import logging

from ..models import Job
from .base import BaseSource, strip_html

logger = logging.getLogger(__name__)


class ATSBoardsSource(BaseSource):
    """Monitors public Greenhouse, Lever, and Ashby job boards configured in config.yaml."""

    name = "ats_boards"

    def fetch(self) -> list[Job]:
        conf = self.cfg.get("sources", {}).get("ats_boards", {})
        jobs: list[Job] = []
        for slug in conf.get("greenhouse", []) or []:
            jobs.extend(self._fetch_greenhouse(str(slug).strip()))
        for slug in conf.get("lever", []) or []:
            jobs.extend(self._fetch_lever(str(slug).strip()))
        for slug in conf.get("ashby", []) or []:
            jobs.extend(self._fetch_ashby(str(slug).strip()))
        return jobs

    def _fetch_greenhouse(self, slug: str) -> list[Job]:
        if not slug:
            return []
        resp = self.safe_get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")
        if resp is None:
            return []
        try:
            items = resp.json().get("jobs", []) or []
        except ValueError:
            return []
        out = []
        for item in items:
            loc = (item.get("location") or {}).get("name") or ""
            out.append(
                Job(
                    title=(item.get("title") or "").strip(),
                    company=slug.replace("-", " ").title(),
                    location=loc,
                    url=(item.get("absolute_url") or "").strip(),
                    source=f"greenhouse:{slug}",
                    description=strip_html(item.get("content") or ""),
                    posted_at=(item.get("updated_at") or "").strip(),
                    remote="remote" in loc.lower(),
                )
            )
        logger.info("[greenhouse:%s] -> %d jobs", slug, len(out))
        return out

    def _fetch_lever(self, slug: str) -> list[Job]:
        if not slug:
            return []
        resp = self.safe_get(f"https://api.lever.co/v0/postings/{slug}?mode=json")
        if resp is None:
            return []
        try:
            items = resp.json() if isinstance(resp.json(), list) else []
        except ValueError:
            return []
        out = []
        for item in items:
            cats = item.get("categories") or {}
            loc = cats.get("location") or ""
            workplace = str(item.get("workplaceType") or "")
            out.append(
                Job(
                    title=(item.get("text") or "").strip(),
                    company=slug.replace("-", " ").title(),
                    location=loc,
                    url=(item.get("hostedUrl") or "").strip(),
                    source=f"lever:{slug}",
                    description=strip_html(item.get("descriptionPlain") or ""),
                    posted_at=str(item.get("createdAt") or ""),
                    job_type=cats.get("commitment") or "",
                    remote="remote" in loc.lower() or workplace.lower() == "remote",
                )
            )
        logger.info("[lever:%s] -> %d jobs", slug, len(out))
        return out

    def _fetch_ashby(self, slug: str) -> list[Job]:
        if not slug:
            return []
        resp = self.safe_get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
        if resp is None:
            return []
        try:
            items = resp.json().get("jobs", []) or []
        except ValueError:
            return []
        out = []
        for item in items:
            loc = item.get("location") or ""
            out.append(
                Job(
                    title=(item.get("title") or "").strip(),
                    company=slug.replace("-", " ").title(),
                    location=loc,
                    url=(item.get("jobUrl") or "").strip(),
                    source=f"ashby:{slug}",
                    description=strip_html(item.get("descriptionPlain") or ""),
                    posted_at=(item.get("publishedAt") or "").strip(),
                    job_type=item.get("employmentType") or "",
                    remote=bool(item.get("isRemote", False)),
                )
            )
        logger.info("[ashby:%s] -> %d jobs", slug, len(out))
        return out
