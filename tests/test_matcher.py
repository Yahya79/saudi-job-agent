from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from job_agent.config import load_config
from job_agent.matcher import JobMatcher
from job_agent.models import Job


def _matcher() -> JobMatcher:
    cfg = load_config()
    return JobMatcher(cfg)


def test_saudi_sales_manager_scores_high():
    m = _matcher()
    now = datetime.now(timezone.utc).isoformat()
    job = Job(
        title="Regional Sales Manager - Enterprise SaaS",
        company="Acme Tech",
        location="Riyadh, Saudi Arabia",
        url="https://example.com/job/1",
        source="linkedin",
        posted_at=now,
        salary="$120k",
    )
    scored = m.score_job(job)
    assert scored is not None
    assert scored.region_bucket == "Saudi Arabia"
    assert scored.score >= 85


def test_mena_lebanon_remote_matches():
    m = _matcher()
    now = datetime.now(timezone.utc).isoformat()
    job = Job(
        title="Account Executive - MENA",
        company="CloudCo",
        location="Remote - Middle East & Lebanon",
        url="https://example.com/job/2",
        source="remotive",
        posted_at=now,
        remote=True,
    )
    scored = m.score_job(job)
    assert scored is not None
    assert scored.region_bucket == "MENA / Lebanon Remote"
    assert scored.score >= 70


def test_us_only_remote_is_rejected():
    m = _matcher()
    job = Job(
        title="Enterprise Account Executive",
        company="USOnlyCorp",
        location="Remote (US only)",
        url="https://example.com/job/3",
        source="remotive",
        remote=True,
    )
    assert m.score_job(job) is None


def test_unrelated_title_is_rejected():
    m = _matcher()
    job = Job(
        title="Senior Software Engineer",
        company="DevCorp",
        location="Riyadh, Saudi Arabia",
        url="https://example.com/job/4",
        source="linkedin",
    )
    assert m.score_job(job) is None


def test_global_remote_growth_marketing_matches():
    m = _matcher()
    job = Job(
        title="Head of Growth Marketing",
        company="GlobalSaaS",
        location="Anywhere in the World",
        url="https://example.com/job/5",
        source="weworkremotely",
        remote=True,
    )
    scored = m.score_job(job)
    assert scored is not None
    assert scored.region_bucket == "Global Remote"
    assert scored.score >= 60


def test_uk_or_europe_location_overrides_emea_title():
    m = _matcher()
    job_uk = Job(
        title="Commercial New Business Account Executive (EMEA)",
        company="Tailscale",
        location="UK",
        url="https://example.com/job/6",
        source="jobicy",
        remote=True,
    )
    job_eu = Job(
        title="Sales Manager, Mid-Market - EMEA",
        company="Ashby",
        location="Europe",
        url="https://example.com/job/7",
        source="jobicy",
        remote=True,
    )
    assert m.score_job(job_uk) is None
    assert m.score_job(job_eu) is None

