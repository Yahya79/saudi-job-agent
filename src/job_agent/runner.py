from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any

from .matcher import JobMatcher
from .models import Job
from .notifier import TelegramNotifier
from .reporter import write_html_dashboard, write_markdown_digest
from .sources import build_sources
from .storage import JobStore

logger = logging.getLogger(__name__)


def run_agent(cfg: dict[str, Any], dry_run: bool = False) -> dict[str, Any]:
    """Execute one full search -> score -> dedupe -> notify -> persist -> report cycle."""
    agent_cfg = cfg.get("agent", {})
    paths = cfg["_paths"]
    min_alert_score = int(agent_cfg.get("min_alert_score", 45))
    max_alerts = int(agent_cfg.get("max_alerts_per_run", 15))
    first_run_cap = int(agent_cfg.get("first_run_max_alerts", 10))
    max_seen_jobs = int(agent_cfg.get("max_seen_jobs", 3000))

    store = JobStore(paths["state"], max_seen_jobs=max_seen_jobs)
    matcher = JobMatcher(cfg)
    notifier = TelegramNotifier(cfg)
    sources = build_sources(cfg)

    raw_jobs: list[Job] = []
    source_counts: dict[str, int] = {}
    source_errors: list[str] = []

    for src in sources:
        try:
            items = src.fetch()
            source_counts[src.name] = len(items)
            raw_jobs.extend(items)
        except Exception as exc:
            logger.exception("[%s] Unexpected failure: %s", src.name, exc)
            source_counts[src.name] = 0
            source_errors.append(f"{src.name}: {exc}")

    # Score and deduplicate within this batch
    matched = matcher.filter_and_rank(raw_jobs, min_score=min_alert_score)
    new_matches = [job for job in matched if not store.has_seen(job)]

    cap = first_run_cap if store.is_first_run else max_alerts
    to_notify = new_matches[:cap]

    sent_keys = notifier.send_jobs(to_notify, dry_run=dry_run)

    if not dry_run:
        store.record_jobs(matched, notified_keys=sent_keys)

    stats: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "fetched_total": len(raw_jobs),
        "matched_this_run": len(matched),
        "new_matches": len(new_matches),
        "alert_candidates": len(to_notify),
        "telegram_sent": len(sent_keys),
        "telegram_configured": notifier.is_configured,
        "dry_run": dry_run,
        "sources": source_counts,
        "errors": source_errors,
    }

    if not dry_run:
        store.record_run(stats)
        store.save()

    if agent_cfg.get("generate_reports", True):
        if dry_run:
            report_jobs = [j.to_dict() for j in matched[:250]]
        else:
            report_jobs = store.top_jobs(limit=250, min_score=min_alert_score)
        write_markdown_digest(paths["digest_md"], report_jobs, stats)
        write_html_dashboard(paths["dashboard_html"], report_jobs, stats)

    return stats
