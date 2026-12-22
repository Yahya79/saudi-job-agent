from __future__ import annotations

import logging
import xml.etree.ElementTree as ET

from ..models import Job
from .base import BaseSource, strip_html

logger = logging.getLogger(__name__)


class WeWorkRemotelySource(BaseSource):
    """Fetches remote sales, marketing, and management jobs from We Work Remotely RSS feeds."""

    name = "weworkremotely"

    def fetch(self) -> list[Job]:
        conf = self.cfg.get("sources", {}).get("weworkremotely", {})
        if not conf.get("enabled", True):
            return []

        feeds = conf.get(
            "feeds",
            ["https://weworkremotely.com/categories/remote-sales-and-marketing-jobs.rss"],
        )
        jobs: list[Job] = []
        for feed_url in feeds:
            resp = self.safe_get(feed_url)
            if resp is None:
                continue
            try:
                root = ET.fromstring(resp.text)
            except ET.ParseError as exc:
                logger.warning("[weworkremotely] XML parse error for %s: %s", feed_url, exc)
                continue
            items = root.findall("./channel/item")
            for item in items:
                raw_title = (item.findtext("title") or "").strip()
                if ": " in raw_title:
                    company, title = raw_title.split(": ", 1)
                else:
                    company, title = "Unknown", raw_title
                region = (item.findtext("region") or "").strip()
                country = (item.findtext("country") or "").strip()
                location = region or country or "Anywhere in the World"
                category = (item.findtext("category") or "").strip()
                skills = (item.findtext("skills") or "").strip()
                tags = [t.strip() for t in f"{category},{skills}".split(",") if t.strip()]
                jobs.append(
                    Job(
                        title=title.strip(),
                        company=company.strip(),
                        location=location,
                        url=(item.findtext("link") or item.findtext("guid") or "").strip(),
                        source=self.name,
                        description=strip_html(item.findtext("description") or ""),
                        posted_at=(item.findtext("pubDate") or "").strip(),
                        job_type=(item.findtext("type") or "").strip(),
                        remote=True,
                        tags=tags,
                    )
                )
            logger.info("[weworkremotely] %s -> %d jobs", feed_url, len(items))
        return jobs
