#!/usr/bin/env python3
"""Draw a GitHub activity line graph (last 90 days by default) as an SVG.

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
# The GraphQL API allows at most one year between `from` and `to`.
DAYS = min(int(os.environ.get("GRAPH_DAYS", "90")), 365)
# Above this many days the graph sums each week into one point.
WEEKLY_FROM = int(os.environ.get("GRAPH_WEEKLY_FROM", "120"))
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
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


def weekly(days):
    """Sum days into 7-day buckets that end on the last day; each bucket is dated by its last day."""
    out = []
    for end in range(len(days), 0, -7):
        chunk = days[max(0, end - 7):end]
        out.append({"date": chunk[-1]["date"], "start": chunk[0]["date"],
                    "contributionCount": sum(c["contributionCount"] for c in chunk)})
    return out[::-1]


def nice_step(top):
    """Round the grid step up to 1, 2, 2.5 or 5 times a power of ten."""
    raw = max(top, 4) / 4
    mag = 10 ** (len(str(int(raw))) - 1)
    for m in (1, 2, 2.5, 3, 4, 5, 10):
        if raw <= m * mag:
            return int(m * mag) or 1
    return int(10 * mag)


def smooth_path(xs, ys, floor):
    """Catmull-Rom curve through the points, kept at or above the baseline."""
    d = f"M{xs[0]:.1f},{ys[0]:.1f}"
    for i in range(len(xs) - 1):
        x0, y0 = (xs[i - 1], ys[i - 1]) if i else (xs[i], ys[i])
        x1, y1, x2, y2 = xs[i], ys[i], xs[i + 1], ys[i + 1]
        x3, y3 = (xs[i + 2], ys[i + 2]) if i + 2 < len(xs) else (x2, y2)
        c1 = (x1 + (x2 - x0) / 6, min(y1 + (y2 - y0) / 6, floor))
        c2 = (x2 - (x3 - x1) / 6, min(y2 - (y3 - y1) / 6, floor))
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {x2:.1f},{y2:.1f}"
    return d


def svg(days):
    long_range = len(days) > 45
    per_week = len(days) > WEEKLY_FROM
    if per_week:
        days = weekly(days)
    counts = [d["contributionCount"] for d in days]
    step = nice_step(max(counts))
    top = step * 4
    pw, ph = W - PAD_L - PAD_R, H - PAD_T - PAD_B
    xs = [PAD_L + pw * i / max(len(days) - 1, 1) for i in range(len(days))]
    ys = [PAD_T + ph * (1 - c / top) for c in counts]
    base = PAD_T + ph
    line = smooth_path(xs, ys, base)
    area = f"{line} L{xs[-1]:.1f},{base} L{xs[0]:.1f},{base} Z"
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
    out.append('<defs><linearGradient id="fade" x1="0" y1="0" x2="0" y2="1">'
               f'<stop offset="0" stop-color="{AREA}" stop-opacity="0.35"/>'
               f'<stop offset="1" stop-color="{AREA}" stop-opacity="0"/></linearGradient></defs>')
    out.append(f'<path d="{area}" fill="url(#fade)"/>')
    out.append(f'<path d="{line}" fill="none" stroke="{LINE}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>')
    prev_month = None
    for i, (x, y, d) in enumerate(zip(xs, ys, days)):
        when = f'{d["start"]} to {d["date"]}' if per_week else d["date"]
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{2.5 if long_range else 3.5}" fill="{POINT}">'
                   f'<title>{when}: {d["contributionCount"]}</title></circle>')
        day, month = int(d["date"][8:]), int(d["date"][5:7])
        anchor = "middle"
        if long_range:
            last = i == len(days) - 1
            if last:
                # The chart ends on today: name its day and month at the right edge.
                label, anchor = f"{day} {MONTHS[month - 1]}", "end"
            else:
                # One label per month, on its first day (or the first day shown),
                # unless it would run into the end label.
                new_month = month != prev_month
                prev_month = month
                if not new_month or xs[-1] - x < 70:
                    continue
                label, anchor = MONTHS[month - 1], "start"
                if month == 1 or i == 0:
                    label += f" {d['date'][:4]}"
        else:
            label = str(day)
        out.append(f'<text x="{x:.1f}" y="{base + 20}" fill="{TEXT}" font-family="Segoe UI,Helvetica,Arial,sans-serif" '
                   f'font-size="11" text-anchor="{anchor}">{label}</text>')
    out.append(f'<text x="{W / 2}" y="{H - 8}" fill="{TEXT}" font-family="Segoe UI,Helvetica,Arial,sans-serif" '
               f'font-size="12" text-anchor="middle">{f"Last {len(days) * 7 if per_week else len(days)} days" + (", per week" if per_week else "") if long_range else "Days"}</text>')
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
