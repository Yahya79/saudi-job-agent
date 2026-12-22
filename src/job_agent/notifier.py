from __future__ import annotations

import html
import logging
import time
from typing import Any

import requests

from .models import Job

logger = logging.getLogger(__name__)


def _bucket_badge(bucket: str) -> str:
    if bucket == "Saudi Arabia":
        return "🇸🇦 Saudi Arabia"
    if bucket == "MENA / Lebanon Remote":
        return "🌍 Remote (MENA / Lebanon)"
    return "🌐 Remote (Global)"


def format_job_telegram_html(job: Job) -> str:
    title = html.escape(job.title)
    company = html.escape(job.company)
    location = html.escape(job.location or "Not specified")
    source = html.escape(job.source)
    url = html.escape(job.url, quote=True)
    badge = _bucket_badge(job.region_bucket)
    reasons = html.escape(" • ".join(job.match_reasons[:4]))

    lines = [
        f"<b>{badge}</b>  |  <b>Score: {job.score}/100</b>",
        f"💼 <b>{title}</b>",
        f"🏢 {company}",
        f"📍 {location}",
    ]
    if job.salary:
        lines.append(f"💰 {html.escape(job.salary)}")
    if job.job_type:
        lines.append(f"🕒 {html.escape(job.job_type)}")
    if job.posted_at:
        lines.append(f"📅 Posted: {html.escape(job.posted_at[:10])}")
    if reasons:
        lines.append(f"🎯 <i>{reasons}</i>")
    lines.append(f"🔎 Source: <code>{source}</code>")
    lines.append(f'🔗 <a href="{url}">View &amp; Apply</a>')
    return "\n".join(lines)


class TelegramNotifier:
    """Sends rich HTML job alerts via Telegram Bot API."""

    def __init__(self, cfg: dict[str, Any]) -> None:
        tg_cfg = cfg.get("telegram", {})
        secrets = cfg.get("_secrets", {})
        self.enabled = bool(tg_cfg.get("enabled", True))
        self.disable_preview = bool(tg_cfg.get("disable_web_page_preview", True))
        self.send_summary = bool(tg_cfg.get("send_summary_header", True))
        self.token = secrets.get("telegram_bot_token", "")
        self.chat_id = secrets.get("telegram_chat_id", "")

    @property
    def is_configured(self) -> bool:
        return self.enabled and bool(self.token) and bool(self.chat_id)

    def _post(self, method: str, payload: dict[str, Any]) -> bool:
        url = f"https://api.telegram.org/bot{self.token}/{method}"
        for attempt in range(3):
            try:
                resp = requests.post(url, json=payload, timeout=15)
                if resp.status_code == 429:
                    retry_after = int(resp.json().get("parameters", {}).get("retry_after", 3))
                    time.sleep(min(retry_after + 1, 15))
                    continue
                if not resp.ok:
                    logger.warning("[telegram] HTTP %d: %s", resp.status_code, resp.text[:300])
                    return False
                return True
            except requests.RequestException as exc:
                logger.warning("[telegram] Request error (attempt %d): %s", attempt + 1, exc)
                time.sleep(2)
        return False

    def send_text(self, html_text: str) -> bool:
        if not self.is_configured:
            logger.info("[telegram] Not configured — skipping live send.")
            return False
        return self._post(
            "sendMessage",
            {
                "chat_id": self.chat_id,
                "text": html_text,
                "parse_mode": "HTML",
                "disable_web_page_preview": self.disable_preview,
            },
        )

    def send_test_message(self) -> bool:
        return self.send_text(
            "✅ <b>Saudi &amp; Remote Sales Job Agent connected!</b>\n\n"
            "You will receive automatic alerts here whenever new matching opportunities "
            "are found across Saudi Arabia (Riyadh, Jeddah, Dammam, NEOM, etc.) and MENA / Lebanon remote feeds."
        )

    def send_jobs(self, jobs: list[Job], dry_run: bool = False) -> set[str]:
        """Send alerts for a list of jobs. Returns set of dedupe_keys successfully sent."""
        if not jobs:
            return set()
        if dry_run or not self.is_configured:
            if not dry_run:
                logger.info(
                    "[telegram] TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID not set. "
                    "Skipping Telegram send for %d new jobs.",
                    len(jobs),
                )
            return set()

        sent: set[str] = set()
        if self.send_summary:
            sa_count = sum(1 for j in jobs if j.region_bucket == "Saudi Arabia")
            mena_count = sum(1 for j in jobs if j.region_bucket == "MENA / Lebanon Remote")
            glob_count = len(jobs) - sa_count - mena_count
            summary = (
                f"🚀 <b>{len(jobs)} New Job Match(es) Found!</b>\n"
                f"🇸🇦 Saudi Arabia: <b>{sa_count}</b>  •  "
                f"🌍 MENA/Lebanon Remote: <b>{mena_count}</b>  •  "
                f"🌐 Global Remote: <b>{glob_count}</b>"
            )
            self.send_text(summary)
            time.sleep(0.4)

        for job in jobs:
            ok = self.send_text(format_job_telegram_html(job))
            if ok:
                sent.add(job.dedupe_key)
            time.sleep(0.6)  # stay comfortably under Telegram rate limits
        return sent
