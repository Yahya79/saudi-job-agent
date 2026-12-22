from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import hashlib
import re
from typing import Any


def _normalize_text(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9\u0600-\u06ff]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def canonical_url(url: str) -> str:
    """Strip common tracking query parameters for cleaner deduplication."""
    if not url:
        return ""
    base = url.split("#", 1)[0]
    if "?" not in base:
        return base.rstrip("/")
    path, query = base.split("?", 1)
    kept = []
    for pair in query.split("&"):
        if not pair:
            continue
        key = pair.split("=", 1)[0].lower()
        if key.startswith(("utm_", "ref", "trk", "source", "fbclid", "gclid", "mc_")):
            continue
        kept.append(pair)
    cleaned = f"{path}?{'&'.join(kept)}" if kept else path
    return cleaned.rstrip("/")


@dataclass
class Job:
    title: str
    company: str
    location: str
    url: str
    source: str
    description: str = ""
    posted_at: str = ""
    salary: str = ""
    job_type: str = ""
    remote: bool = False
    tags: list[str] = field(default_factory=list)
    score: int = 0
    match_reasons: list[str] = field(default_factory=list)
    region_bucket: str = ""  # "Saudi Arabia", "MENA / Lebanon Remote", "Global Remote"
    discovered_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )

    @property
    def dedupe_key(self) -> str:
        """Stable fingerprint combining normalized title + company, with URL fallback."""
        norm_title = _normalize_text(self.title)
        norm_company = _normalize_text(self.company)
        if norm_title and norm_company and norm_company not in {"unknown", "confidential", "n a"}:
            raw = f"{norm_company}|{norm_title}"
        else:
            raw = canonical_url(self.url) or f"{norm_title}|{self.source}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["dedupe_key"] = self.dedupe_key
        data["url"] = canonical_url(self.url)
        return data
