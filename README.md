# Saudi Arabia & Remote Sales Job Search Agent

An autonomous Python job search agent that monitors Saudi Arabia (Riyadh, Jeddah, Dammam/Khobar, NEOM, etc.) and MENA / Lebanon-eligible remote roles across **Sales, Business Development, Account Executive, Key Accounts, Marketing, Growth, Commercial Operations, and Senior Leadership** — running **24/7 via GitHub Actions** and pushing instant **Telegram bot alerts**.

## Features

- **Multi-Source Search (No Paid Keys Required)**
  - **LinkedIn Public Guest Jobs**: Recent Saudi Arabia & Middle East / Lebanon remote listings (polite delays + graceful HTTP 429 handling).
  - **Remotive**, **RemoteOK**, **Jobicy**, **Himalayas**, **We Work Remotely RSS**, and **Arbeitnow**: Live remote sales, marketing, growth, and business APIs/feeds.
  - **Google News RSS**: Supplementary Saudi Arabia hiring announcements.
  - **Optional ATS Monitors**: Add Greenhouse / Lever / Ashby company slugs directly in `config.yaml`.
  - **Optional API Keys**: Auto-activates **JSearch (RapidAPI)**, **Adzuna**, or **Jooble** if you add secrets for even deeper coverage of Bayt/Indeed/Glassdoor/LinkedIn KSA.
- **Smart Scoring & Filtering (`matcher.py`)**
  - Prioritizes **Saudi Arabia** roles (onsite, hybrid, or remote) and **MENA / Lebanon / EMEA remote** roles.
  - Includes **global/anywhere remote** jobs while rejecting US-only / EU-only / LATAM-only / APAC-only restrictions.
  - Boosts **Sales / BD / Account Executive / Commercial**, **Marketing / Growth / RevOps**, **Senior / Manager / Head / Director** titles, salary transparency, and listings posted within the last 24–72 hours.
  - Filters out unrelated roles (retail cashiers, software engineers, drivers, unpaid internships, etc.).
- **Deduplication & Git-Friendly State**
  - Stores seen jobs and run history in `data/seen_jobs.json`, so you only get alerted once per job.
- **Telegram Alerts + Interactive Dashboard**
  - Sends clean, rate-limited HTML alerts to your Telegram chat.
  - Auto-generates `reports/latest_digest.md` and a searchable, filterable `reports/dashboard.html`.

---

## Quick Setup (24/7 on GitHub Actions + Telegram)

### Step 1: Create Your Telegram Bot (2 minutes)
1. Open Telegram and message **`@BotFather`**.
2. Send `/newbot`, choose a name & username, and copy the **Bot Token** (`123456:ABC...`).
3. Start a chat with your new bot and send `/start` (or add it to a private channel/group).
4. Get your **Chat ID**: message **`@userinfobot`** (or visit `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates` after sending a message to your bot) and copy the numeric `id`.

### Step 2: Push This Repo to GitHub
Create a **private** (or public) repository on GitHub and push this folder:
```bash
git remote add origin https://github.com/<your-username>/saudi-job-agent.git
git push -u origin main
```

### Step 3: Add GitHub Secrets
In your GitHub repo go to **Settings → Secrets and variables → Actions → New repository secret**:
- `TELEGRAM_BOT_TOKEN` — token from `@BotFather`
- `TELEGRAM_CHAT_ID` — your numeric chat ID

*(Optional)* For even wider Saudi job board coverage (Indeed, Glassdoor, LinkedIn KSA via API), add any of:
- `RAPIDAPI_KEY` (JSearch API on RapidAPI)
- `ADZUNA_APP_ID` + `ADZUNA_APP_KEY`
- `JOOBLE_API_KEY`

### Step 4: Turn It On
1. Go to the **Actions** tab in your repo.
2. Select **Saudi Job Agent 24/7 Search** and click **Run workflow** to trigger your first scan immediately.
3. From then on, it runs **automatically every 30 minutes, 24/7**!

> **Tip:** To avoid burning GitHub Actions minutes on a private repo, you can switch the cron in `.github/workflows/job-search.yml` to `"0 * * * *"` (hourly). Public repos have unlimited free Actions minutes, though keep your Telegram secrets strictly inside GitHub Secrets.

---

## Running Locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID

# Test Telegram connection
PYTHONPATH=src python -m job_agent test-telegram

# Run a search without sending Telegram alerts
PYTHONPATH=src python -m job_agent run --dry-run

# Run a live search and send alerts
PYTHONPATH=src python -m job_agent run

# View stats and top matches
PYTHONPATH=src python -m job_agent stats --top 15
```

## Customizing Filters

Edit `config.yaml` to:
- Raise or lower `agent.min_alert_score` (default: `45`)
- Disable generic global remote (`locations.include_global_remote: false`) to receive **only** Saudi Arabia + explicit MENA/Lebanon remote jobs
- Add target companies under `sources.ats_boards.greenhouse` / `lever` / `ashby`
- Add or exclude job title keywords in `roles.*`
- Change LinkedIn query combinations under `sources.linkedin.queries`

## Running Unit Tests

```bash
PYTHONPATH=src pytest -v
```
