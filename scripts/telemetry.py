#!/usr/bin/env python3
"""Live telemetry panel → assets/telemetry.svg

Pulls real numbers from the GitHub GraphQL API and draws them as an incoming
signal: a year of weekly commits as a waveform, headline readouts and top
languages. Runs from .github/workflows/telemetry.yml every six hours.

    GITHUB_TOKEN=... GH_USER=parshvigoyal python3 scripts/telemetry.py
    python3 scripts/telemetry.py --demo      # local preview with sample data
"""
import datetime as dt
import json
import os
import random
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgkit import AURORA, INK3, LINE, MUTED, NEBULA, PAPER, PINK, font, svg, text, write  # noqa: E402
from build_assets import panel, stars, STAR_CSS  # noqa: E402

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    pullRequests { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""

IGNORE_LANGS = {"Jupyter Notebook"}  # notebooks inflate byte counts


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": f"{login}-telemetry"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if payload.get("errors"):
        raise SystemExit(f"GraphQL error: {payload['errors']}")
    return payload["data"]["user"]


def demo():
    rnd = random.Random(5)
    start = dt.date.today() - dt.timedelta(days=364)
    weeks, d = [], start - dt.timedelta(days=start.weekday() + 1)
    for w in range(53):
        days = []
        for i in range(7):
            ramp = 0.2 + 1.6 * (w / 52) ** 1.6
            days.append({"date": (d + dt.timedelta(days=w * 7 + i)).isoformat(), "contributionCount": max(0, int(rnd.gauss(2.2 * ramp, 2.4 * ramp)))})
        weeks.append({"contributionDays": days})
    langs = [("Python", 900_000), ("TypeScript", 640_000), ("JavaScript", 380_000), ("HTML", 210_000), ("CSS", 120_000)]
    return {
        "followers": {"totalCount": 5}, "pullRequests": {"totalCount": 12},
        "repositories": {"totalCount": 13, "nodes": [{"stargazerCount": 2, "languages": {"edges": [{"size": s, "node": {"name": n}} for n, s in langs]}}]},
        "contributionsCollection": {"contributionCalendar": {"totalContributions": sum(x["contributionCount"] for w in weeks for x in w["contributionDays"]), "weeks": weeks}},
    }


def streaks(days):
    today = dt.date.today().isoformat()
    counts = [(x["date"], x["contributionCount"]) for x in days if x["date"] <= today]
    longest = run = 0
    for _, c in counts:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    current = 0
    for i, (date, c) in enumerate(reversed(counts)):
        if c > 0:
            current += 1
        elif i == 0:
            continue  # today can still be empty without breaking the streak
        else:
            break
    return current, longest


def draw(u):
    W, H = 1200, 330
    body, defs = panel(W, H, 22, NEBULA, "telg")
    body += stars(W, H, 40, H, seed=88)
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]][-52:]
    cur, longest = streaks(days)
    repos = u["repositories"]
    stars_ = sum(n["stargazerCount"] for n in repos["nodes"])
    lang = {}
    for n in repos["nodes"]:
        for e in n["languages"]["edges"]:
            name = e["node"]["name"]
            if name not in IGNORE_LANGS:
                lang[name] = lang.get(name, 0) + e["size"]
    top = sorted(lang.items(), key=lambda kv: -kv[1])[:5]
    total = sum(v for _, v in top) or 1

    # readouts
    reads = [(f"{cal['totalContributions']:,}", "contributions, last 12 months"), (str(repos["totalCount"]), "public repositories"),
             (f"{cur} d", f"current streak, best {longest} d"), (str(u["pullRequests"]["totalCount"]), "pull requests opened")]
    for i, (big, small) in enumerate(reads):
        x, y = 40 + (i % 2) * 170, 92 + (i // 2) * 104
        body += text(big, 40, x, y, PAPER, "display")
        body += text(small, 12.5, x, y + 24, MUTED, "body")

    # waveform
    x0, x1, mid = 400, 860, 168
    body += f'<line x1="{x0}" y1="{mid}" x2="{x1}" y2="{mid}" stroke="{LINE}"/>'
    defs += (f'<linearGradient id="wave" gradientUnits="userSpaceOnUse" x1="{x0}" y1="0" x2="{x1}" y2="0"><stop offset="0" stop-color="{NEBULA}"/>'
             f'<stop offset=".7" stop-color="{AURORA}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>')
    peak = max(weekly) or 1
    bw = (x1 - x0) / len(weekly)
    for i, v in enumerate(weekly):
        h = 4 + 96 * (v / peak) ** 0.8 if v else 2
        x = x0 + i * bw
        cls = ' class="live"' if i == len(weekly) - 1 else ""
        body += f'<rect x="{x+1:.1f}" y="{mid-h/2:.1f}" width="{max(2,bw-3):.1f}" height="{h:.1f}" rx="2" fill="url(#wave)" opacity="{0.45+0.55*(i/len(weekly)):.2f}"{cls}/>'
    body += text("A year of commits, one bar per week", 14, x0, 58, PAPER, "body-bold")
    body += text("older", 12, x0, 290, MUTED, "mono")
    body += text("this week", 12, x1, 290, AURORA, "mono", anchor="end")

    # languages
    lx = 920
    body += text("Top languages by code", 14, lx, 58, PAPER, "body-bold")
    cols = [AURORA, NEBULA, PINK, PAPER, MUTED]
    for i, (name, v) in enumerate(top):
        y = 92 + i * 40
        pct = 100 * v / total
        body += text(name, 13.5, lx, y, PAPER, "body")
        body += text(f"{pct:.0f}%", 13, 1160, y, MUTED, "mono", anchor="end")
        body += f'<rect x="{lx}" y="{y+8}" width="240" height="6" rx="3" fill="{INK3}"/>'
        body += f'<rect x="{lx}" y="{y+8}" width="{max(6, 240*pct/100):.1f}" height="6" rx="3" fill="{cols[i]}"/>'

    ist = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30)))
    body += text(f"last signal {ist:%d %b %Y, %H:%M} IST", 12, 40, H - 26, MUTED, "mono")
    css = STAR_CSS + ".live{animation:live 1.6s ease-in-out infinite}@keyframes live{50%{opacity:.35}}"
    title = (f"Live telemetry: {cal['totalContributions']} contributions in the last 12 months, {repos['totalCount']} public repositories, "
             f"current streak {cur} days, top languages " + ", ".join(n for n, _ in top) + ".")
    return svg(W, H, body, title, css, defs)


def placeholder():
    W, H = 1200, 330
    body, defs = panel(W, H, 22, NEBULA, "telg")
    body += stars(W, H, 50, H, seed=88)
    body += text("Waiting for the first signal", 36, W / 2, 160, PAPER, "display", anchor="middle")
    body += text("The telemetry Action draws live GitHub numbers here a minute after the first push.", 15, W / 2, 196, MUTED, "body", anchor="middle")
    css = STAR_CSS + ".b{animation:b 1.4s steps(1) infinite}@keyframes b{50%{opacity:0}}"
    body += f'<circle cx="{W/2}" cy="236" r="5" fill="{AURORA}" class="b"/>'
    return svg(W, H, body, "Live telemetry: waiting for the first signal.", css, defs)


if __name__ == "__main__":
    if "--placeholder" in sys.argv:
        print("wrote", write("telemetry.svg", placeholder()))
        raise SystemExit
    if "--demo" in sys.argv:
        data = demo()
    else:
        token, login = os.environ.get("GITHUB_TOKEN"), os.environ.get("GH_USER", "parshvigoyal")
        if not token:
            raise SystemExit("GITHUB_TOKEN is not set (use --demo for a local preview)")
        data = fetch(login, token)
    out = write("telemetry.svg" if "--demo" not in sys.argv else "telemetry-demo.svg", draw(data))
    print("wrote", out)
