"""Draws metrics/commit-times-{dark,light}.svg: a weekday x hour punch card of my commits.

Times are shown in Manila time (UTC+8), where I actually work, not UTC. Covers
the last 12 months of commits in my own repos.

Needs a token that can read private repos (METRICS_TOKEN in Actions).
Env: GITHUB_TOKEN, USERNAME.
"""
import os
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

from gh_data import Commit, own_commits
from theme import FONT, write_pair

MANILA = timezone(timedelta(hours=8))
METRICS = Path(__file__).resolve().parents[2] / "metrics"
W, L, T, CW, CH = 440, 34, 36, 16.5, 19
H = T + 7 * CH + 26


def grid(commits: list[Commit]) -> Counter:
    """Count commits per (weekday 0=Mon, hour) in Manila time."""
    local = (c.when.astimezone(MANILA) for c in commits)
    return Counter((d.weekday(), d.hour) for d in local)


def _hour_label(h: int) -> str:
    h %= 24
    return f"{h % 12 or 12}{'am' if h < 12 else 'pm'}"


def _busiest(g: Counter) -> str:
    by_hour = Counter()
    for (_, h), c in g.items():
        by_hour[h] += c
    top = [_hour_label(h) for h in sorted(h for h, _ in by_hour.most_common(3))]
    return ", ".join(top[:-1]) + " and " + top[-1] if len(top) > 1 else top[0]


def render(n: int, g: Counter, t: dict) -> str:
    mx = max(g.values(), default=1)
    noun = "commit" if n == 1 else "commits"
    label = f"When I commit: {n} {noun}"
    if g:
        label += f", busiest {_busiest(g)} Manila time"
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'role="img" aria-label="{escape(label)}">',
         f'<text x="0" y="18" font-family="{FONT}" font-size="15" font-weight="700" fill="{t["ink"]}">When I commit '
         f'<tspan font-weight="400" font-size="12" fill="{t["muted"]}">· {n} {noun}, Manila time</tspan></text>']
    for d, name in enumerate("MTWTFSS"):
        s.append(f'<text x="{L-12}" y="{T+d*CH+CH/2+4:.1f}" text-anchor="end" font-family="{FONT}" font-size="11" fill="{t["muted"]}">{name}</text>')
        for h in range(24):
            c = g.get((d, h), 0)
            cx, cy = L + h * CW + CW / 2, T + d * CH + CH / 2
            if c:
                r = 2 + (c / mx) ** .5 * 6.5
                s.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{t["acc"]}"/>')
            else:
                s.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="1.2" fill="{t["faint"]}"/>')
    for h, lab in ((0, "12a"), (6, "6a"), (12, "12p"), (18, "6p"), (23, "11p")):
        s.append(f'<text x="{L+h*CW+CW/2:.1f}" y="{H-6}" text-anchor="middle" font-family="{FONT}" font-size="11" fill="{t["muted"]}">{lab}</text>')
    s.append("</svg>")
    return "\n".join(s)


def main() -> None:
    user, token = os.environ["USERNAME"], os.environ["GITHUB_TOKEN"]
    since = datetime.now(timezone.utc) - timedelta(days=365)
    commits = own_commits(user, token, since)
    g = grid(commits)
    write_pair(METRICS, "commit-times", lambda t: render(len(commits), g, t))
    by_hour = Counter()
    for (_, h), c in g.items():
        by_hour[h] += c
    print(f"{len(commits)} commits; top hours (Manila): {by_hour.most_common(3)}")


if __name__ == "__main__":
    main()
