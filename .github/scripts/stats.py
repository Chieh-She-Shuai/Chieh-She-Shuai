#!/usr/bin/env python3
"""Draws the stats card of the profile README (stats-dark.svg, stats-light.svg).

Needs GITHUB_TOKEN and LOGIN. Only the Python standard library is used.
"""
import json
import os
import sys
import urllib.request
from html import escape

WEEKS = 26  # how many weeks the calendar shows
THEMES = {
    "dark": {"text": "#e6edf3", "muted": "#8b949e", "accent": "#3fb950",
             "levels": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]},
    "light": {"text": "#1f2328", "muted": "#59636e", "accent": "#1a7f37",
              "levels": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"]},
}
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
QUERY = """
query($login: String!, $prs: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount contributionLevel } }
      }
    }
  }
  search(query: $prs, type: ISSUE, first: 100) {
    issueCount
    nodes { ... on PullRequest { repository { nameWithOwner } } }
  }
}"""


def fetch(login, token):
    variables = {"login": login, "prs": f"author:{login} is:pr is:merged is:public -user:{login}"}
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": login},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors"):
        sys.exit(f"GitHub API: {answer['errors']}")
    return answer["data"]


def summarize(data):
    calendar = data["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["weekday"], d["contributionCount"], LEVELS.index(d["contributionLevel"]))
              for d in w["contributionDays"]] for w in calendar["weeks"]]
    counts = [count for week in weeks for _, count, _ in week]
    longest = run = 0
    for count in counts:
        run = run + 1 if count else 0
        longest = max(longest, run)
    found = data["search"]
    projects = {node["repository"]["nameWithOwner"] for node in found["nodes"] if node}
    stats = [
        (found["issueCount"], "pull requests merged"),
        (len(projects), "projects contributed to"),
        (calendar["totalContributions"], "contributions in the last year"),
        (sum(1 for count in counts if count), "active days"),
        (longest, "days in the longest streak"),
    ]
    return weeks[-WEEKS:], [(f"{number:,}", label) for number, label in stats if number]


def cube(x, y, height, color, a=13, b=6.5):
    """One day: top face in the full color, side faces darkened."""
    y -= height
    top = f"M{x},{y - b}l{a},{b}l{-a},{b}l{-a},{-b}z"
    left = f"M{x - a},{y}l{a},{b}v{height}l{-a},{-b}z"
    right = f"M{x + a},{y}l{-a},{b}v{height}l{a},{-b}z"
    return (f'<path d="{top}" fill="{color}"/><path d="{left}" fill="{color}"/>'
            f'<path d="{left}" fill="#000" opacity=".25"/><path d="{right}" fill="{color}"/>'
            f'<path d="{right}" fill="#000" opacity=".45"/>')


def draw(weeks, stats, theme):
    colors = THEMES[theme]
    out = []
    for w, week in enumerate(weeks):
        for day, _, level in week:
            x, y = 112 + (w - day) * 14, 50 + (w + day) * 7
            out.append(cube(x, y, 3 + level * 9, colors["levels"][level]))
    for i, (number, label) in enumerate(stats):
        y = 58 + i * 34
        out.append(f'<text x="500" y="{y}" text-anchor="end" font-size="22" font-weight="600" '
                   f'fill="{colors["accent"]}">{escape(number)}</text>'
                   f'<text x="514" y="{y}" font-size="15" fill="{colors["text"]}">{escape(label)}</text>')
    out.append(f'<text x="14" y="286" font-size="12" fill="{colors["muted"]}">last {len(weeks)} weeks</text>')
    title = "; ".join(f"{number} {label}" for number, label in stats)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 300" width="846" height="334" role="img" '
            'font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">'
            f'<title>{escape(title)}</title>{"".join(out)}</svg>\n')


def main():
    weeks, stats = summarize(fetch(os.environ["LOGIN"], os.environ["GITHUB_TOKEN"]))
    os.makedirs("dist", exist_ok=True)
    for theme in THEMES:
        with open(f"dist/stats-{theme}.svg", "w", encoding="utf-8") as file:
            file.write(draw(weeks, stats, theme))


if __name__ == "__main__":
    main()
