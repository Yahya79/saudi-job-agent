from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import re
from typing import Any

from .models import Job


def _contains_term(text: str, term: str) -> bool:
    """Match term cleanly with word boundaries for ASCII terms, substring for Arabic/symbols."""
    t = term.lower().strip()
    if not t:
        return False
    # If purely ASCII alphanumeric (with spaces/hyphens/dots), enforce word boundaries
    if re.fullmatch(r"[a-z0-9\s\-\./]+", t):
        # Allow punctuation before/after short acronyms/terms
        escaped = re.escape(t)
        pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
        return re.search(pattern, text) is not None
    return t in text


def parse_posted_datetime(raw: str) -> datetime | None:
    if not raw:
        return None
    value = raw.strip()
    # Unix timestamp string
    if re.fullmatch(r"\d{10,13}", value):
        ts = int(value)
        if ts > 10_000_000_000:
            ts /= 1000
        return datetime.fromtimestamp(ts, tz=timezone.utc)
    # ISO 8601
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        pass
    # RFC 2822 (RSS pubDate)
    try:
        dt = parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


class JobMatcher:
    """Scores jobs for Saudi Arabia sales/business/marketing and MENA/Lebanon remote fit."""

    def __init__(self, cfg: dict[str, Any]) -> None:
        self.roles = cfg.get("roles", {})
        self.locations = cfg.get("locations", {})
        self.max_age_days = int(cfg.get("agent", {}).get("max_job_age_days", 14) or 0)
        self.include_global_remote = bool(self.locations.get("include_global_remote", True))

        self.sales_terms = [t.lower() for t in self.roles.get("sales_and_bd", [])]
        self.marketing_terms = [t.lower() for t in self.roles.get("marketing_growth_ops", [])]
        self.senior_terms = [t.lower() for t in self.roles.get("senior_leadership", [])]
        self.exclude_titles = [t.lower() for t in self.roles.get("exclude_titles", [])]

        self.saudi_kw = [t.lower() for t in self.locations.get("saudi_keywords", [])]
        self.mena_kw = [t.lower() for t in self.locations.get("mena_remote_keywords", [])]
        self.global_kw = [t.lower() for t in self.locations.get("global_remote_keywords", [])]
        self.exclude_remote = [t.lower() for t in self.locations.get("exclude_remote_restrictions", [])]

    def _is_too_old(self, job: Job) -> bool:
        if self.max_age_days <= 0 or not job.posted_at:
            return False
        dt = parse_posted_datetime(job.posted_at)
        if dt is None:
            return False
        age_days = (datetime.now(timezone.utc) - dt).total_seconds() / 86400.0
        return age_days > self.max_age_days

    def _age_bonus(self, job: Job) -> tuple[int, str | None]:
        dt = parse_posted_datetime(job.posted_at)
        if dt is None:
            return 0, None
        hours = (datetime.now(timezone.utc) - dt).total_seconds() / 3600.0
        if hours <= 24:
            return 10, "Posted <24h ago"
        if hours <= 72:
            return 5, "Posted <3d ago"
        return 0, None

    def classify_location(self, job: Job) -> tuple[str, int, str | None]:
        """Return (region_bucket, location_score, reason). Empty bucket means rejected."""
        loc_lower = (job.location or "").lower()
        title_lower = (job.title or "").lower()
        desc_lower = (job.description or "")[:800].lower()
        combined_loc = f"{loc_lower} {title_lower}"

        # 1. Explicit Saudi Arabia match (highest priority — onsite, hybrid, or remote)
        if any(_contains_term(combined_loc, kw) for kw in self.saudi_kw) or (
            any(_contains_term(desc_lower, kw) for kw in ("riyadh", "jeddah", "saudi arabia", "dammam", "khobar", "neom"))
            and ("hiring" in desc_lower or "based in" in desc_lower or "location" in desc_lower)
        ):
            if job.remote or "remote" in combined_loc:
                return "Saudi Arabia", 40, "Saudi Arabia (Remote)"
            return "Saudi Arabia", 38, "Saudi Arabia"

        # 2. Check explicit remote eligibility / restrictions
        is_remote = job.remote or any(
            _contains_term(combined_loc, w) for w in ("remote", "anywhere", "worldwide", "work from home", "wfh")
        )
        if not is_remote:
            return "", 0, None

        # Reject remote listings explicitly restricted to other geographies in the location field
        strict_non_mena = (
            "united states", "usa", "u.s.", "canada", "united kingdom", "uk",
            "germany", "france", "spain", "poland", "brazil", "mexico",
            "australia", "new zealand", "india", "philippines", "argentina",
            "colombia", "netherlands", "sweden", "norway", "italy", "japan",
            "singapore", "south africa", "nigeria", "kenya", "latin america", "latam",
            "north america", "apac", "europe", "eu", "eea",
        )
        loc_mentions_mena_or_sa = any(_contains_term(loc_lower, kw) for kw in self.mena_kw + self.saudi_kw if kw != "emea")
        loc_mentions_emea = _contains_term(loc_lower, "emea")
        if loc_lower and not loc_mentions_mena_or_sa and not loc_mentions_emea:
            if any(_contains_term(loc_lower, ex) for ex in self.exclude_remote):
                return "", 0, None
            if any(_contains_term(loc_lower, r) for r in strict_non_mena):
                return "", 0, None

        # 3. MENA / Lebanon / GCC / EMEA remote
        if loc_mentions_mena_or_sa or loc_mentions_emea or any(
            _contains_term(combined_loc, kw) for kw in self.mena_kw
        ):
            return "MENA / Lebanon Remote", 34, "Remote (MENA / Lebanon / EMEA)"

        # 4. Global / Anywhere remote
        if self.include_global_remote:
            if any(_contains_term(combined_loc, kw) for kw in self.global_kw) or loc_lower.strip() in {"", "remote"}:
                return "Global Remote", 24, "Remote (Global / Anywhere)"
            # Ambiguous remote location without exclusion: check description for worldwide cues
            if any(_contains_term(desc_lower, kw) for kw in ("anywhere in the world", "work from anywhere", "globally remote", "remote worldwide")):
                return "Global Remote", 22, "Remote (Global / Anywhere)"

        return "", 0, None

    def score_job(self, job: Job) -> Job | None:
        """Score a Job in-place and return it if relevant, otherwise return None."""
        if not job.title or not job.url:
            return None
        if self._is_too_old(job):
            return None

        title_lower = job.title.lower()
        tags_lower = " ".join(job.tags).lower()
        desc_lower = (job.description or "")[:1200].lower()

        # Hard exclude unrelated titles
        if any(_contains_term(title_lower, ex) for ex in self.exclude_titles):
            return None

        # Location check first
        bucket, loc_score, loc_reason = self.classify_location(job)
        if not bucket:
            return None

        score = loc_score
        reasons: list[str] = [loc_reason] if loc_reason else []

        # Role scoring (title matches weigh strongly; tags/description give modest boost)
        sales_title_hits = [t for t in self.sales_terms if _contains_term(title_lower, t)]
        mkt_title_hits = [t for t in self.marketing_terms if _contains_term(title_lower, t)]
        senior_hits = [t for t in self.senior_terms if _contains_term(title_lower, t)]

        role_matched = False
        if sales_title_hits:
            score += 36
            role_matched = True
            reasons.append(f"Sales/BD ({sales_title_hits[0]})")
        if mkt_title_hits:
            score += 28 if not sales_title_hits else 10
            role_matched = True
            reasons.append(f"Growth/Mkt ({mkt_title_hits[0]})")

        if not role_matched:
            # Check tags or description snippet for clearly commercial roles
            if any(_contains_term(tags_lower, t) for t in self.sales_terms + self.marketing_terms):
                score += 22
                role_matched = True
                reasons.append("Commercial tag match")
            elif any(_contains_term(desc_lower, t) for t in ("business development", "account executive", "b2b sales", "revenue target", "sales pipeline", "growth marketing")):
                score += 18
                role_matched = True
                reasons.append("Commercial description match")

        if not role_matched:
            return None

        # Senior / leadership bonus
        if senior_hits:
            score += 12
            reasons.append(f"Seniority ({senior_hits[0].strip()})")

        # Salary transparency bonus
        if job.salary:
            score += 4
            reasons.append("Salary listed")

        # Freshness bonus
        age_pts, age_reason = self._age_bonus(job)
        score += age_pts
        if age_reason:
            reasons.append(age_reason)

        job.score = min(100, score)
        job.region_bucket = bucket
        job.match_reasons = reasons
        return job

    def filter_and_rank(self, jobs: list[Job], min_score: int = 0) -> list[Job]:
        matched: dict[str, Job] = {}
        for job in jobs:
            scored = self.score_job(job)
            if scored is None or scored.score < min_score:
                continue
            key = scored.dedupe_key
            existing = matched.get(key)
            if existing is None or scored.score > existing.score:
                matched[key] = scored
        return sorted(
            matched.values(),
            key=lambda j: (j.score, j.region_bucket == "Saudi Arabia", j.posted_at),
            reverse=True,
        )
