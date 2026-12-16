#!/usr/bin/env python3
"""Count my GitHub work for the last 365 days: PRs, issues and reviews.

Usage: work_stats.py <out.json>
Uses the signed-in `gh` CLI. Search covers every repo the token can see,
private and organisation repos included; only totals are written.
"""
import datetime as dt, json, subprocess, sys

since = (dt.date.today() - dt.timedelta(days=365)).isoformat()
QUERIES = {
    "prs_opened": f"is:pr author:@me created:>={since}",
    "prs_merged": f"is:pr author:@me is:merged merged:>={since}",
    "issues_opened": f"is:issue author:@me created:>={since}",
    "issues_closed": f"is:issue author:@me is:closed closed:>={since}",
    "reviews": f"is:pr reviewed-by:@me -author:@me created:>={since}",
}


def count(q):
    out = subprocess.run(["gh", "api", "-X", "GET", "search/issues", "-f", f"q={q}", "-f", "per_page=1",
                          "--jq", ".total_count"], capture_output=True, text=True, check=True).stdout
    return int(out.strip())


stats = {k: count(q) for k, q in QUERIES.items()}
json.dump(stats, open(sys.argv[1], "w"))
print(stats)
