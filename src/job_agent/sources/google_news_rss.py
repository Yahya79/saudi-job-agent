from __future__ import annotations

import logging
from urllib.parse import quote_plus
import xml.etree.ElementTree as ET

from ..models import Job
from .base import BaseSource, strip_html

logger = logging.getLogger(__name__)


class GoogleNewsHiringSource(BaseSource):
    """Supplementary Google News RSS feed catching fresh Saudi Arabia hiring announcements."""

    name = "google_news_rss"
    ENDPOINT = "https://news.google.com/rss/search"

    def fetch(self) -> list[Job]:
        conf = self.cfg.get("sources", {}).get("google_news_rss", {})
        if not conf.get("enabled", True):
            return []

        queries = conf.get("queries", [])
        jobs: list[Job] = []
        for q in queries:
            url = f"{self.ENDPOINT}?q={quote_plus(q)}&hl=en-US&gl=SA&ceid=SA:en"
            resp = self.safe_get(url)
            if resp is None:
                continue
            try:
                root = ET.fromstring(resp.text)
            except ET.ParseError:
                continue
            items = root.findall("./channel/item")[:15]
            for item in items:
                raw_title = (item.findtext("title") or "").strip()
                source_el = item.find("source")
                publisher = (source_el.text or "").strip() if source_el is not None else "Hiring News"
                title = raw_title
                if " - " in raw_title:
                    title = raw_title.rsplit(" - ", 1)[0].strip()
                jobs.append(
                    Job(
                        title=title,
                        company=publisher,
                        location="Saudi Arabia",
                        url=(item.findtext("link") or "").strip(),
                        source=self.name,
                        description=strip_html(item.findtext("description") or ""),
                        posted_at=(item.findtext("pubDate") or "").strip(),
                        tags=["hiring-news"],
                    )
                )
            logger.info("[google_news_rss] query -> %d items", len(items))
        return jobs
