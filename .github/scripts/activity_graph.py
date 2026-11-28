#!/usr/bin/env python3
"""Generate a line/area SVG of daily GitHub contributions for the last N days.

Usage: activity_graph.py <username> <out.svg> [days]
Needs GITHUB_TOKEN in the environment (the workflow's default token works).
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from xml.sax.saxutils import escape

USER = sys.argv[1]
OUT = sys.argv[2]
DAYS = int(sys.argv[3]) if len(sys.argv) > 3 else 31

BG, LINE, AREA, TEXT, GRID, MUTED = "#0D1117", "#7F3FBF", "#7F3FBF", "#FFFFFF", "#30363D", "#8B949E"
W, H = 1000, 340
PAD_L, PAD_R, PAD_T, PAD_B = 60, 30, 70, 50

end = dt.datetime.now(dt.timezone.utc).replace(hour=23, minute=59, second=59, microsecond=0)
start = (end - dt.timedelta(days=DAYS - 1)).replace(hour=0, minute=0, second=0)

query = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    name
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}"""
body = json.dumps({"query": query, "variables": {
    "login": USER, "from": start.isoformat(), "to": end.isoformat()}}).encode()
req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
    "Authorization": f"bearer {os.environ['GITHUB_TOKEN']}",
    "Content-Type": "application/json",
    "User-Agent": "activity-graph-action",
})
with urllib.request.urlopen(req, timeout=30) as r:
    resp = json.load(r)
if "errors" in resp:
    sys.exit(f"GraphQL error: {resp['errors']}")

user = resp["data"]["user"]
days = [d for w in user["contributionsCollection"]["contributionCalendar"]["weeks"]
        for d in w["contributionDays"]]
days = sorted(days, key=lambda d: d["date"])[-DAYS:]
counts = [d["contributionCount"] for d in days]

# y-axis scale: round the max up to a "nice" number with 4 gridlines
peak = max(counts + [1])
step = max(1, -(-peak // 4))
for nice in (1, 2, 5, 10, 20, 25, 50, 100, 200, 500):
    if nice >= step:
        step = nice
        break
ymax = step * 4

plot_w, plot_h = W - PAD_L - PAD_R, H - PAD_T - PAD_B
n = len(counts)


def x(i):
    return PAD_L + (plot_w * i / (n - 1) if n > 1 else plot_w / 2)


def y(v):
    return PAD_T + plot_h - plot_h * v / ymax


pts = [(x(i), y(c)) for i, c in enumerate(counts)]
line = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
area = f"{PAD_L:.1f},{PAD_T + plot_h:.1f} {line} {x(n - 1):.1f},{PAD_T + plot_h:.1f}"
total = sum(counts)
name = user["name"] or USER
title = f"{name}'s GitHub Activity Graph"

parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
    f'font-family="Segoe UI, Ubuntu, Helvetica, Arial, sans-serif" role="img" aria-label="{escape(title)}">',
    f"<title>{escape(title)}: {total} contributions in the last {n} days</title>",
    f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">'
    f'<stop offset="0" stop-color="{AREA}" stop-opacity=".45"/>'
    f'<stop offset="1" stop-color="{AREA}" stop-opacity="0"/></linearGradient></defs>',
    f'<rect width="{W}" height="{H}" rx="8" fill="{BG}"/>',
    f'<text x="{W / 2}" y="36" text-anchor="middle" fill="{TEXT}" font-size="20" font-weight="600">{escape(title)}</text>',
    f'<text x="{W / 2}" y="56" text-anchor="middle" fill="{MUTED}" font-size="12">'
    f"{total} contributions · last {n} days</text>",
]
for k in range(5):
    v = step * k
    gy = y(v)
    parts.append(f'<line x1="{PAD_L}" y1="{gy:.1f}" x2="{W - PAD_R}" y2="{gy:.1f}" stroke="{GRID}" '
                 f'stroke-dasharray="{"0" if k == 0 else "3 4"}"/>')
    parts.append(f'<text x="{PAD_L - 10}" y="{gy + 4:.1f}" text-anchor="end" fill="{MUTED}" font-size="11">{v}</text>')
for i, d in enumerate(days):
    if i % max(1, n // 10) == 0 or i == n - 1:
        parts.append(f'<text x="{x(i):.1f}" y="{H - PAD_B + 20}" text-anchor="middle" fill="{MUTED}" '
                     f'font-size="11">{int(d["date"][8:])}</text>')
parts.append(f'<text x="{W / 2}" y="{H - 8}" text-anchor="middle" fill="{MUTED}" font-size="11">Days</text>')
parts.append(f'<polygon points="{area}" fill="url(#g)"/>')
parts.append(f'<polyline points="{line}" fill="none" stroke="{LINE}" stroke-width="2.5" '
             f'stroke-linejoin="round" stroke-linecap="round"/>')
for i, ((px, py), d) in enumerate(zip(pts, days)):
    parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" '
                 f'r="4" fill="{BG}" stroke="{LINE}" stroke-width="2">'
                 f'<title>{d["date"]}: {d["contributionCount"]} contributions</title></circle>')
parts.append("</svg>")

os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
with open(OUT, "w") as f:
    f.write("\n".join(parts))
print(f"wrote {OUT}: {total} contributions over {n} days (peak {peak})")
