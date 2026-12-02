#!/usr/bin/env python3
"""
build_site.py
Reads site_data/*.json (from metrics.py) and builds simple static HTML pages in reports/.
- reports/index.html (links to other pages)
- reports/champions.html
- reports/all_time.html
- reports/records.html

Run after metrics.py:
    python scripts/build_site.py
"""

from pathlib import Path
import json
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
SITE_DATA = ROOT / "site_data"
REPORTS = ROOT / "reports"
REPORTS.mkdir(parents=True, exist_ok=True)

def wrap_page(title: str, body_html: str) -> str:
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    return f"""<!doctype html>
<html lang="en"><head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <link rel="stylesheet" href="../assets/styles.css?v=annual-2">
</head>
<body class="reports-page">
<div class="sitebar"><div class="bar-inner">
  <a class="brand" href="../index.html">Season Ending Roster</a>
  <nav class="tabs" aria-label="Primary"><a href="../index.html">Home</a><a href="../rosters.html">Rosters</a><a href="../franchises.html">Franchises</a><a href="../playoffs.html">Playoffs</a><a href="../seasons/index.html">Seasons</a><a href="../h2h.html">Rivalries</a><a href="../history.html">History</a></nav>
</div></div>
<main class="wrap report-wrap">
<header class="page-header"><p class="mast-kicker">Statistical archive</p><h1>{title}</h1></header>
<nav class="report-nav" aria-label="League reports">
  <a href="index.html">Reports</a><a href="champions.html">Champions</a><a href="all_time.html">All-time standings</a><a href="records.html">Records</a>
</nav>
{body_html}
</main>
<footer class="site-footer"><span>Season Ending Roster</span><span>Report generated {now}</span></footer>
</body>
</html>"""

def load_json(name: str):
    p = SITE_DATA / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

def build_index():
    body = """
<div class="report-list">
  <a class="season-tile" href="champions.html"><strong>Champions</strong><span>Winners and runners-up by season</span></a>
  <a class="season-tile" href="all_time.html"><strong>Standings</strong><span>Career results by team name</span></a>
  <a class="season-tile" href="records.html"><strong>Records</strong><span>High scores, margins and streaks</span></a>
</div>
"""
    (REPORTS / "index.html").write_text(wrap_page("League Reports", body), encoding="utf-8")

def build_champions():
    champs = load_json("champions.json") or []
    runners = load_json("runnerups.json") or []

    rows = "\n".join(
        f"<tr><td>{c['season']}</td><td>{c['team_name']}</td><td>{c.get('manager','')}</td></tr>"
        for c in champs
    )
    rows2 = "\n".join(
        f"<tr><td>{c['season']}</td><td>{c['team_name']}</td><td>{c.get('manager','')}</td></tr>"
        for c in runners
    )

    body = f"""
<div class="card">
  <h2>Champions</h2>
  <table>
    <thead><tr><th>Season</th><th>Team</th><th>Manager</th></tr></thead>
    <tbody>{rows}</tbody>
  </table>
</div>

<div class="card">
  <h2>Runner-ups</h2>
  <table>
    <thead><tr><th>Season</th><th>Team</th><th>Manager</th></tr></thead>
    <tbody>{rows2}</tbody>
  </table>
</div>
"""
    (REPORTS / "champions.html").write_text(wrap_page("Champions & Runner-ups", body), encoding="utf-8")

def build_all_time():
    data = load_json("all_time.json") or []
    rows = "\n".join(
        f"<tr>"
        f"<td>{i+1}</td>"
        f"<td>{d['team_name']}</td>"
        f"<td>{d.get('manager','')}</td>"
        f"<td class='num'>{d['seasons']}</td>"
        f"<td class='num'>{d['titles']}</td>"
        f"<td class='num'>{d['wins']}-{d['losses']}-{d['ties']}</td>"
        f"<td class='num'>{d['win_pct']:.2f}%</td>"
        f"<td class='num'>{d['pf']:.2f}</td>"
        f"<td class='num'>{d['pa']:.2f}</td>"
        f"</tr>"
        for i, d in enumerate(data)
    )
    body = f"""
<div class="card">
  <h2>Team standings</h2>
  <p class="muted">Sorted by titles, then win%, then points for.</p>
  <table>
    <thead>
      <tr>
        <th>#</th><th>Team</th><th>Manager</th>
        <th class="num">Seasons</th>
        <th class="num">Titles</th>
        <th class="num">W-L-T</th>
        <th class="num">Win %</th>
        <th class="num">PF</th>
        <th class="num">PA</th>
      </tr>
    </thead>
    <tbody>{rows}</tbody>
  </table>
</div>
"""
    (REPORTS / "all_time.html").write_text(wrap_page("All-time Standings", body), encoding="utf-8")

def build_records():
    rec = load_json("records.json") or {}
    high = rec.get("single_week_high")
    blow = rec.get("single_week_margin")
    streak = rec.get("longest_win_streak")

    item = lambda label, val: f"<div><span class='chip'>{label}</span> {val}</div>"

    parts = []
    if high:
        parts.append(item(
            "Highest single-week points",
            f"{high['team_name']} — {high['points']:.2f} (Week {high['week']}, {high['season']})"
        ))
    if blow:
        parts.append(item(
            "Biggest blowout",
            f"{blow['team_name']} over {blow['opp_name']} by {blow['margin']:.2f} " +
            f"({blow['pts_for']:.2f}–{blow['pts_against']:.2f}) — Week {blow['week']}, {blow['season']}"
        ))
    if streak and streak.get("longest_win_streak", 0) > 0:
        parts.append(item(
            "Longest win streak",
            f"{streak['team_name']} — {streak['longest_win_streak']} (through Week {streak.get('week')} {streak.get('season')})"
        ))

    body = f"""
<div class="card">
  <h2>League records</h2>
  {"".join(parts) if parts else "<p class='muted'>No matchup data available.</p>"}
</div>
"""
    (REPORTS / "records.html").write_text(wrap_page("Record book", body), encoding="utf-8")

def main():
    build_index()
    build_champions()
    build_all_time()
    build_records()
    print("✅ Wrote reports/*.html")

if __name__ == "__main__":
    main()