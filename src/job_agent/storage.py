from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from .models import Job


class JobStore:
    """Git-friendly JSON store tracking seen jobs and run history."""

    def __init__(self, path: Path, max_seen_jobs: int = 3000) -> None:
        self.path = path
        self.max_seen_jobs = max_seen_jobs
        self.jobs: dict[str, dict[str, Any]] = {}
        self.runs: list[dict[str, Any]] = []
        self.is_first_run = True
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            self.is_first_run = True
            return
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            self.is_first_run = True
            return
        self.jobs = payload.get("jobs", {})
        self.runs = payload.get("runs", [])
        self.is_first_run = len(self.jobs) == 0

    def has_seen(self, job: Job) -> bool:
        return job.dedupe_key in self.jobs

    def record_jobs(self, jobs: list[Job], notified_keys: set[str] | None = None) -> None:
        notified_keys = notified_keys or set()
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for job in jobs:
            key = job.dedupe_key
            if key in self.jobs:
                self.jobs[key]["last_seen_at"] = now
                if key in notified_keys:
                    self.jobs[key]["notified"] = True
                continue
            entry = job.to_dict()
            # Keep stored description concise so git diffs stay small and fast
            if len(entry.get("description", "")) > 400:
                entry["description"] = entry["description"][:400].rstrip() + "..."
            entry["first_seen_at"] = now
            entry["last_seen_at"] = now
            entry["notified"] = key in notified_keys
            self.jobs[key] = entry

    def record_run(self, stats: dict[str, Any]) -> None:
        self.runs.append(stats)
        self.runs = self.runs[-50:]

    def prune(self) -> None:
        if len(self.jobs) <= self.max_seen_jobs:
            return
        ordered = sorted(
            self.jobs.items(),
            key=lambda kv: (kv[1].get("first_seen_at", ""), kv[1].get("score", 0)),
            reverse=True,
        )
        self.jobs = dict(ordered[: self.max_seen_jobs])

    def save(self) -> None:
        self.prune()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "total_tracked": len(self.jobs),
            "runs": self.runs,
            "jobs": dict(
                sorted(
                    self.jobs.items(),
                    key=lambda kv: (kv[1].get("score", 0), kv[1].get("first_seen_at", "")),
                    reverse=True,
                )
            ),
        }
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        tmp.replace(self.path)

    def top_jobs(self, limit: int = 50, min_score: int = 0) -> list[dict[str, Any]]:
        filtered = [j for j in self.jobs.values() if j.get("score", 0) >= min_score]
        return sorted(
            filtered,
            key=lambda j: (j.get("score", 0), j.get("posted_at", ""), j.get("first_seen_at", "")),
            reverse=True,
        )[:limit]
