from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from job_agent.models import Job, canonical_url
from job_agent.notifier import format_job_telegram_html
from job_agent.storage import JobStore


def test_canonical_url_strips_tracking():
    url = "https://example.com/jobs/123?utm_source=api&refId=abc&role=ae#apply"
    assert canonical_url(url) == "https://example.com/jobs/123?role=ae"


def test_dedupe_key_matches_same_company_and_title():
    j1 = Job(
        title="Account Executive",
        company="Acme Corp.",
        location="Riyadh",
        url="https://a.com/1",
        source="linkedin",
    )
    j2 = Job(
        title="account  executive",
        company="ACME Corp",
        location="Riyadh, Saudi Arabia",
        url="https://b.com/2",
        source="jobicy",
    )
    assert j1.dedupe_key == j2.dedupe_key


def test_job_store_persists_and_prunes(tmp_path: Path):
    state_file = tmp_path / "seen_jobs.json"
    store = JobStore(state_file, max_seen_jobs=2)
    assert store.is_first_run is True

    jobs = [
        Job(title=f"Sales Manager {i}", company=f"Co{i}", location="Riyadh", url=f"https://x.com/{i}", source="test", score=50 + i)
        for i in range(4)
    ]
    store.record_jobs(jobs, notified_keys={jobs[0].dedupe_key})
    store.save()

    reloaded = JobStore(state_file, max_seen_jobs=2)
    assert reloaded.is_first_run is False
    assert len(reloaded.jobs) == 2


def test_telegram_html_escapes_special_chars():
    job = Job(
        title="Sales & BD <Lead>",
        company="A & B Corp",
        location="Jeddah, Saudi Arabia",
        url="https://example.com/job?a=1&b=2",
        source="linkedin",
        score=88,
        region_bucket="Saudi Arabia",
        match_reasons=["Saudi Arabia", "Sales/BD (sales)"],
    )
    msg = format_job_telegram_html(job)
    assert "Sales &amp; BD &lt;Lead&gt;" in msg
    assert "A &amp; B Corp" in msg
    assert "Score: 88/100" in msg
