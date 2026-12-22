from __future__ import annotations

import logging
import time
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from ..models import Job
from .base import BaseSource

logger = logging.getLogger(__name__)


class LinkedInGuestSource(BaseSource):
    """Fetches recent Saudi Arabia and MENA remote jobs from LinkedIn's public guest search endpoint."""

    name = "linkedin"
    ENDPOINT = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"

    def fetch(self) -> list[Job]:
        conf = self.cfg.get("sources", {}).get("linkedin", {})
        if not conf.get("enabled", True):
            return []

        queries = conf.get("queries", [])
        time_window = int(conf.get("time_window_seconds", 86400))
        delay = float(conf.get("request_delay_seconds", 3.0))

        jobs: list[Job] = []
        for idx, q in enumerate(queries):
            if idx > 0 and delay > 0:
                time.sleep(delay)
            kw = q.get("keywords", "").strip()
            loc = q.get("location", "Saudi Arabia").strip()
            remote_only = bool(q.get("remote_only", False))
            params = (
                f"?keywords={quote_plus(kw)}"
                f"&location={quote_plus(loc)}"
                f"&f_TPR=r{time_window}"
                f"&start=0"
            )
            if remote_only:
                params += "&f_WT=2"

            url = self.ENDPOINT + params
            resp = self.safe_get(url, timeout=15)
            if resp is None:
                # Stop early on rate limit/error to stay polite
                if idx == 0:
                    logger.info("[linkedin] Skipping remaining LinkedIn queries this run.")
                    break
                continue

            parsed = self._parse_cards(resp.text, remote_only=remote_only)
            logger.info("[linkedin] '%s' @ '%s' -> %d jobs", kw, loc, len(parsed))
            jobs.extend(parsed)
        return jobs

    def _parse_cards(self, html_text: str, remote_only: bool) -> list[Job]:
        soup = BeautifulSoup(html_text, "html.parser")
        results: list[Job] = []
        for li in soup.select("li"):
            title_el = li.select_one("h3.base-search-card__title")
            company_el = li.select_one("h4.base-search-card__subtitle")
            loc_el = li.select_one("span.job-search-card__location")
            link_el = li.select_one("a.base-card__full-link")
            date_el = li.select_one("time")

            if not title_el or not link_el:
                continue

            title = title_el.get_text(" ", strip=True)
            company = company_el.get_text(" ", strip=True) if company_el else "Unknown"
            location = loc_el.get_text(" ", strip=True) if loc_el else ""
            url = (link_el.get("href") or "").strip()
            posted_at = (date_el.get("datetime") or "").strip() if date_el else ""

            results.append(
                Job(
                    title=title,
                    company=company,
                    location=location,
                    url=url,
                    source=self.name,
                    posted_at=posted_at,
                    remote=remote_only or "remote" in location.lower(),
                )
            )
        return results
