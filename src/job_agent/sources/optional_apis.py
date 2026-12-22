from __future__ import annotations

import logging

from ..models import Job
from .base import BaseSource, strip_html

logger = logging.getLogger(__name__)


class OptionalAPIsSource(BaseSource):
    """Auto-enabled paid/free-tier job APIs (JSearch/RapidAPI, Adzuna, Jooble) when secrets are set."""

    name = "optional_apis"

    def fetch(self) -> list[Job]:
        conf = self.cfg.get("sources", {}).get("optional_apis", {})
        secrets = self.cfg.get("_secrets", {})
        queries = conf.get("queries", ["Sales Saudi Arabia"])
        jobs: list[Job] = []

        if conf.get("jsearch_enabled", True) and secrets.get("rapidapi_key"):
            jobs.extend(self._fetch_jsearch(queries, secrets["rapidapi_key"]))

        if conf.get("adzuna_enabled", True) and secrets.get("adzuna_app_id") and secrets.get("adzuna_app_key"):
            jobs.extend(self._fetch_adzuna(queries, secrets["adzuna_app_id"], secrets["adzuna_app_key"]))

        if conf.get("jooble_enabled", True) and secrets.get("jooble_api_key"):
            jobs.extend(self._fetch_jooble(queries, secrets["jooble_api_key"]))

        return jobs

    def _fetch_jsearch(self, queries: list[str], api_key: str) -> list[Job]:
        out: list[Job] = []
        headers = {
            "X-RapidAPI-Key": api_key,
            "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
        }
        for q in queries:
            resp = self.safe_get(
                "https://jsearch.p.rapidapi.com/search",
                headers=headers,
                params={"query": q, "date_posted": "today", "num_pages": 1},
            )
            if resp is None:
                continue
            try:
                items = resp.json().get("data", []) or []
            except ValueError:
                continue
            for item in items:
                city = item.get("job_city") or ""
                country = item.get("job_country") or ""
                loc = ", ".join(p for p in (city, country) if p) or "Saudi Arabia"
                out.append(
                    Job(
                        title=(item.get("job_title") or "").strip(),
                        company=(item.get("employer_name") or "Unknown").strip(),
                        location=loc,
                        url=(item.get("job_apply_link") or item.get("job_google_link") or "").strip(),
                        source="jsearch",
                        description=strip_html(item.get("job_description") or ""),
                        posted_at=(item.get("job_posted_at_datetime_utc") or "").strip(),
                        job_type=(item.get("job_employment_type") or "").strip(),
                        remote=bool(item.get("job_is_remote", False)),
                    )
                )
            logger.info("[jsearch] '%s' -> %d jobs", q, len(items))
        return out

    def _fetch_adzuna(self, queries: list[str], app_id: str, app_key: str) -> list[Job]:
        out: list[Job] = []
        for q in queries[:3]:
            resp = self.safe_get(
                "https://api.adzuna.com/v1/api/jobs/gb/search/1",
                params={
                    "app_id": app_id,
                    "app_key": app_key,
                    "results_per_page": 20,
                    "what": q,
                    "content-type": "application/json",
                },
            )
            if resp is None:
                continue
            try:
                items = resp.json().get("results", []) or []
            except ValueError:
                continue
            for item in items:
                loc = (item.get("location") or {}).get("display_name") or ""
                out.append(
                    Job(
                        title=(item.get("title") or "").strip(),
                        company=((item.get("company") or {}).get("display_name") or "Unknown").strip(),
                        location=loc,
                        url=(item.get("redirect_url") or "").strip(),
                        source="adzuna",
                        description=strip_html(item.get("description") or ""),
                        posted_at=(item.get("created") or "").strip(),
                    )
                )
        return out

    def _fetch_jooble(self, queries: list[str], api_key: str) -> list[Job]:
        out: list[Job] = []
        url = f"https://jooble.org/api/{api_key}"
        for q in queries:
            try:
                resp = self.session.post(
                    url,
                    json={"keywords": q, "location": "Saudi Arabia", "page": 1},
                    timeout=15,
                )
                resp.raise_for_status()
                items = resp.json().get("jobs", []) or []
            except Exception as exc:
                logger.warning("[jooble] failed for '%s': %s", q, exc)
                continue
            for item in items:
                out.append(
                    Job(
                        title=(item.get("title") or "").strip(),
                        company=(item.get("company") or "Unknown").strip(),
                        location=(item.get("location") or "Saudi Arabia").strip(),
                        url=(item.get("link") or "").strip(),
                        source="jooble",
                        description=strip_html(item.get("snippet") or ""),
                        posted_at=(item.get("updated") or "").strip(),
                        salary=(item.get("salary") or "").strip(),
                    )
                )
            logger.info("[jooble] '%s' -> %d jobs", q, len(items))
        return out
