from __future__ import annotations

import argparse
import json
import logging
import sys

from .config import load_config
from .notifier import TelegramNotifier
from .runner import run_agent
from .storage import JobStore


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="job-agent",
        description="Saudi Arabia & MENA Remote Sales/Business Job Search Agent",
    )
    parser.add_argument("--config", help="Path to config.yaml", default=None)
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable debug logging")

    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Fetch jobs, score, update state/reports, and alert Telegram")
    p_run.add_argument("--dry-run", action="store_true", help="Do not send Telegram alerts")

    sub.add_parser("test-telegram", help="Send a test alert to verify Telegram bot credentials")

    p_stats = sub.add_parser("stats", help="Show tracked job statistics and latest run summary")
    p_stats.add_argument("--top", type=int, default=10, help="Show top N tracked matches")

    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )

    cfg = load_config(args.config)

    if args.command == "run":
        stats = run_agent(cfg, dry_run=args.dry_run)
        print(json.dumps(stats, indent=2))
        return 0

    if args.command == "test-telegram":
        notifier = TelegramNotifier(cfg)
        if not notifier.is_configured:
            print(
                "Error: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set in .env or environment.",
                file=sys.stderr,
            )
            return 1
        ok = notifier.send_test_message()
        if ok:
            print("Test message sent successfully!")
            return 0
        print("Failed to send test message. Check token, chat ID, and bot permissions.", file=sys.stderr)
        return 1

    if args.command == "stats":
        store = JobStore(cfg["_paths"]["state"])
        print(f"Total tracked jobs: {len(store.jobs)}")
        if store.runs:
            print("Last run:", json.dumps(store.runs[-1], indent=2))
        print(f"\nTop {args.top} matches:")
        for j in store.top_jobs(limit=args.top):
            print(
                f"  [{j.get('score'):3d}] {j.get('region_bucket')} | {j.get('title')} "
                f"@ {j.get('company')} ({j.get('location')}) [{j.get('source')}]"
            )
        return 0

    return 1
