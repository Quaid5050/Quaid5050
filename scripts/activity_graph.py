#!/usr/bin/env python3
"""Draw a GitHub activity line graph (last 31 days) as an SVG.

Reads daily contribution counts from the GitHub GraphQL API and writes
assets/activity-graph.svg. Needs GITHUB_TOKEN (the Actions token works).
Only the standard library is used, so the workflow needs no installs.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

USER = os.environ.get("GRAPH_USER", "Quaid5050")
DAYS = int(os.environ.get("GRAPH_DAYS", "31"))
OUT = os.environ.get("GRAPH_OUT", "assets/activity-graph.svg")

# GitHub dark palette (like the old "github-compact" theme)
BG, TITLE, TEXT, GRID = "#0d1117", "#58a6ff", "#8b949e", "#21262d"
LINE, AREA, POINT = "#26a641", "#26a641", "#e6edf3"
W, H = 1200, 360
PAD_L, PAD_R, PAD_T, PAD_B = 60, 30, 60, 50


def fetch_days(token):
    end = dt.datetime.now(dt.timezone.utc).replace(hour=23, minute=59, second=59, microsecond=0)
    start = (end - dt.timedelta(days=DAYS - 1)).replace(hour=0, minute=0, second=0)
    query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          contributionCalendar { weeks { contributionDays { date contributionCount } } }
        }
      }
    }"""
    body = json.dumps({"query": query, "variables": {
        "login": USER, "from": start.isoformat(), "to": end.isoformat()}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": f"bearer {token}", "Content-Type": "application/json",
        "User-Agent": "activity-graph-action"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    if data.get("errors"):
        sys.exit(f"GraphQL error: {data['errors']}")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])
    return days[-DAYS:]


def svg(days):
    counts = [d["contributionCount"] for d in days]
    top = max(max(counts), 4)
    step = max(1, -(-top // 4))  # 4 grid lines, rounded up
    top = step * 4
    pw, ph = W - PAD_L - PAD_R, H - PAD_T - PAD_B
    xs = [PAD_L + pw * i / max(len(days) - 1, 1) for i in range(len(days))]
    ys = [PAD_T + ph * (1 - c / top) for c in counts]
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    base = PAD_T + ph
    area = f"{xs[0]:.1f},{base} {pts} {xs[-1]:.1f},{base}"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'role="img" aria-label="{USER} contributions in the last {DAYS} days">',
           f'<rect width="{W}" height="{H}" rx="6" fill="{BG}"/>',
           f'<text x="{W / 2}" y="34" fill="{TITLE}" font-family="Segoe UI,Helvetica,Arial,sans-serif" '
           f'font-size="20" font-weight="600" text-anchor="middle">{USER}\'s Contribution Graph</text>']
    for k in range(5):
        y = PAD_T + ph * k / 4
        out.append(f'<line x1="{PAD_L}" y1="{y:.1f}" x2="{W - PAD_R}" y2="{y:.1f}" stroke="{GRID}"/>')
        out.append(f'<text x="{PAD_L - 10}" y="{y + 4:.1f}" fill="{TEXT}" font-family="Segoe UI,Helvetica,Arial,sans-serif" '
                   f'font-size="12" text-anchor="end">{top - step * k}</text>')
    out.append(f'<polygon points="{area}" fill="{AREA}" fill-opacity="0.15"/>')
    out.append(f'<polyline points="{pts}" fill="none" stroke="{LINE}" stroke-width="2.5" stroke-linejoin="round"/>')
    for x, y, d in zip(xs, ys, days):
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{POINT}">'
                   f'<title>{d["date"]}: {d["contributionCount"]}</title></circle>')
        out.append(f'<text x="{x:.1f}" y="{base + 20}" fill="{TEXT}" font-family="Segoe UI,Helvetica,Arial,sans-serif" '
                   f'font-size="11" text-anchor="middle">{int(d["date"][8:])}</text>')
    out.append(f'<text x="{W / 2}" y="{H - 8}" fill="{TEXT}" font-family="Segoe UI,Helvetica,Arial,sans-serif" '
               f'font-size="12" text-anchor="middle">Days</text>')
    out.append(f'<text x="18" y="{PAD_T + ph / 2}" fill="{TEXT}" font-family="Segoe UI,Helvetica,Arial,sans-serif" '
               f'font-size="12" text-anchor="middle" transform="rotate(-90 18 {PAD_T + ph / 2})">Contributions</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    days = fetch_days(token)
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w") as f:
        f.write(svg(days))
    print(f"wrote {OUT}: {len(days)} days, {sum(d['contributionCount'] for d in days)} contributions")


if __name__ == "__main__":
    main()
