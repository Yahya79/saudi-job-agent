from __future__ import annotations

from datetime import datetime, timezone
import html
import json
from pathlib import Path
from typing import Any


def write_markdown_digest(path: Path, jobs: list[dict[str, Any]], stats: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Saudi Arabia & Remote Sales Job Digest",
        "",
        f"**Updated:** {updated}  ",
        f"**Scanned:** {stats.get('fetched_total', 0)} listings across {len(stats.get('sources', {}))} sources  ",
        f"**Matched (tracked):** {len(jobs)}  ",
        f"**New this run:** {stats.get('new_matches', 0)}  ",
        f"**Telegram alerts sent:** {stats.get('telegram_sent', 0)}",
        "",
        "| Score | Bucket | Title | Company | Location | Source | Posted |",
        "|------:|--------|-------|---------|----------|--------|--------|",
    ]
    for j in jobs[:60]:
        title = j.get("title", "").replace("|", "\\|")
        url = j.get("url", "")
        company = j.get("company", "").replace("|", "\\|")
        loc = (j.get("location") or "").replace("|", "\\|")
        bucket = j.get("region_bucket", "")
        source = j.get("source", "")
        posted = (j.get("posted_at") or "")[:10]
        score = j.get("score", 0)
        lines.append(f"| {score} | {bucket} | [{title}]({url}) | {company} | {loc} | `{source}` | {posted} |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def write_html_dashboard(path: Path, jobs: list[dict[str, Any]], stats: dict[str, Any]) -> None:
    """Generate a self-contained interactive HTML dashboard for browsing matched jobs."""
    path.parent.mkdir(parents=True, exist_ok=True)
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    safe_json = json.dumps(jobs[:250], ensure_ascii=False).replace("</", "<\\/")
    source_rows = "".join(
        f'<span class="chip">{html.escape(name)}: <b>{count}</b></span>'
        for name, count in (stats.get("sources") or {}).items()
    )
    sa_count = sum(1 for j in jobs if j.get("region_bucket") == "Saudi Arabia")
    mena_count = sum(1 for j in jobs if j.get("region_bucket") == "MENA / Lebanon Remote")
    glob_count = sum(1 for j in jobs if j.get("region_bucket") == "Global Remote")

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Saudi &amp; Remote Sales Job Agent Dashboard</title>
<style>
  :root {{
    --bg: #0b1220; --card: #121b2e; --card-hover: #172238; --border: #23314f;
    --text: #e6ecf8; --muted: #93a4c3; --accent: #10b981; --accent-soft: rgba(16,185,129,.14);
    --blue: #38bdf8; --amber: #f59e0b;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg); color: var(--text); padding: 28px 20px 60px; line-height: 1.45;
  }}
  .wrap {{ max-width: 1180px; margin: 0 auto; }}
  header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: end; gap: 16px; margin-bottom: 22px; }}
  h1 {{ margin: 0; font-size: 26px; letter-spacing: -.02em; }}
  .sub {{ color: var(--muted); font-size: 14px; margin-top: 4px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin-bottom: 18px; }}
  .kpi {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px; }}
  .kpi .lbl {{ color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: .05em; }}
  .kpi .val {{ font-size: 26px; font-weight: 700; margin-top: 4px; }}
  .kpi.sa .val {{ color: var(--accent); }}
  .kpi.mena .val {{ color: var(--blue); }}
  .kpi.glob .val {{ color: var(--amber); }}
  .sources {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 18px; }}
  .chip {{ background: #162036; border: 1px solid var(--border); border-radius: 999px; padding: 4px 10px; font-size: 12px; color: var(--muted); }}
  .chip b {{ color: var(--text); }}
  .controls {{
    display: flex; flex-wrap: wrap; gap: 10px; align-items: center;
    background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 12px; margin-bottom: 16px;
  }}
  .controls input, .controls select {{
    background: #0d1628; color: var(--text); border: 1px solid var(--border); border-radius: 8px;
    padding: 8px 12px; font-size: 14px; outline: none;
  }}
  .controls input {{ flex: 1; min-width: 220px; }}
  .list {{ display: grid; gap: 10px; }}
  .job {{
    background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 15px 18px;
    display: grid; grid-template-columns: 64px 1fr auto; gap: 16px; align-items: center; transition: background .15s;
  }}
  .job:hover {{ background: var(--card-hover); }}
  .score {{
    width: 56px; height: 56px; border-radius: 12px; display: flex; flex-direction: column;
    align-items: center; justify-content: center; font-weight: 800; font-size: 18px;
    background: var(--accent-soft); color: var(--accent); border: 1px solid rgba(16,185,129,.3);
  }}
  .score span {{ font-size: 10px; font-weight: 600; color: var(--muted); }}
  .job h3 {{ margin: 0 0 4px; font-size: 16px; }}
  .meta {{ color: var(--muted); font-size: 13px; display: flex; flex-wrap: wrap; gap: 10px; }}
  .tags {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
  .tag {{ font-size: 11px; padding: 2px 8px; border-radius: 6px; background: #1a2742; color: #b7c8e6; }}
  .tag.sa {{ background: rgba(16,185,129,.16); color: #34d399; }}
  .tag.mena {{ background: rgba(56,189,248,.16); color: #7dd3fc; }}
  .tag.glob {{ background: rgba(245,158,11,.15); color: #fcd34d; }}
  .apply {{
    display: inline-block; padding: 9px 14px; border-radius: 8px; background: var(--accent);
    color: #062118; font-weight: 700; font-size: 13px; text-decoration: none; white-space: nowrap;
  }}
  .apply:hover {{ filter: brightness(1.08); }}
  .empty {{ text-align: center; color: var(--muted); padding: 40px 10px; }}
  @media (max-width: 680px) {{
    .job {{ grid-template-columns: 1fr; }}
    .score {{ width: auto; height: auto; flex-direction: row; gap: 8px; padding: 6px 10px; justify-self: start; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>Saudi &amp; Remote Sales Job Agent</h1>
      <div class="sub">Last scan: {html.escape(updated)} &middot; 24/7 GitHub Actions + Telegram Alerts</div>
    </div>
    <div class="sub" id="shownCount"></div>
  </header>

  <section class="kpis">
    <div class="kpi"><div class="lbl">Tracked Matches</div><div class="val">{len(jobs)}</div></div>
    <div class="kpi sa"><div class="lbl">Saudi Arabia</div><div class="val">{sa_count}</div></div>
    <div class="kpi mena"><div class="lbl">MENA / Lebanon Remote</div><div class="val">{mena_count}</div></div>
    <div class="kpi glob"><div class="lbl">Global Remote</div><div class="val">{glob_count}</div></div>
    <div class="kpi"><div class="lbl">Scanned Last Run</div><div class="val">{stats.get('fetched_total', 0)}</div></div>
  </section>

  <div class="sources">{source_rows}</div>

  <div class="controls">
    <input id="q" type="search" placeholder="Search title, company, city (e.g. Riyadh, Account Executive, Growth)..." />
    <select id="bucket">
      <option value="">All Regions</option>
      <option value="Saudi Arabia">Saudi Arabia</option>
      <option value="MENA / Lebanon Remote">MENA / Lebanon Remote</option>
      <option value="Global Remote">Global Remote</option>
    </select>
    <select id="minScore">
      <option value="0">Any Score</option>
      <option value="45">Score 45+ (Alert threshold)</option>
      <option value="65">Score 65+ (Strong fit)</option>
      <option value="80">Score 80+ (Top match)</option>
    </select>
  </div>

  <div class="list" id="list"></div>
</div>
<script>
const JOBS = {safe_json};
const esc = s => String(s || "").replace(/[&<>"']/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[c]));
function bucketClass(b) {{
  if (b === "Saudi Arabia") return "sa";
  if (b === "MENA / Lebanon Remote") return "mena";
  return "glob";
}}
function render() {{
  const q = document.getElementById("q").value.trim().toLowerCase();
  const bucket = document.getElementById("bucket").value;
  const minScore = Number(document.getElementById("minScore").value || 0);
  const filtered = JOBS.filter(j => {{
    if (bucket && j.region_bucket !== bucket) return false;
    if ((j.score || 0) < minScore) return false;
    if (!q) return true;
    const hay = `${{j.title}} ${{j.company}} ${{j.location}} ${{j.source}} ${{(j.match_reasons||[]).join(" ")}}`.toLowerCase();
    return hay.includes(q);
  }});
  document.getElementById("shownCount").textContent = `Showing ${{filtered.length}} of ${{JOBS.length}} jobs`;
  const list = document.getElementById("list");
  if (!filtered.length) {{
    list.innerHTML = '<div class="empty">No matching jobs for these filters.</div>';
    return;
  }}
  list.innerHTML = filtered.map(j => {{
    const reasons = (j.match_reasons || []).slice(0, 4).map(r => `<span class="tag">${{esc(r)}}</span>`).join("");
    const sal = j.salary ? `<span>💰 ${{esc(j.salary)}}</span>` : "";
    const posted = j.posted_at ? `<span>📅 ${{esc(j.posted_at.slice(0, 10))}}</span>` : "";
    return `
      <article class="job">
        <div class="score">${{j.score}}<span>MATCH</span></div>
        <div>
          <h3>${{esc(j.title)}}</h3>
          <div class="meta">
            <span>🏢 ${{esc(j.company)}}</span>
            <span>📍 ${{esc(j.location || "Remote")}}</span>
            ${{sal}}
            ${{posted}}
            <span>🔎 ${{esc(j.source)}}</span>
          </div>
          <div class="tags">
            <span class="tag ${{bucketClass(j.region_bucket)}}">${{esc(j.region_bucket)}}</span>
            ${{reasons}}
          </div>
        </div>
        <a class="apply" href="${{esc(j.url)}}" target="_blank" rel="noopener noreferrer">View &amp; Apply →</a>
      </article>`;
  }}).join("");
}}
document.getElementById("q").addEventListener("input", render);
document.getElementById("bucket").addEventListener("change", render);
document.getElementById("minScore").addEventListener("change", render);
render();
</script>
</body>
</html>
"""
    path.write_text(doc, encoding="utf-8")
