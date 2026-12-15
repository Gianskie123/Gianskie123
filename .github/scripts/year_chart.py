"""Year chart: weekly contribution ridge with one lane per project below it.

The ridge comes from GitHub's contribution calendar (cheap, always fetched).
The lanes need every commit of the year across all repos, which is slow, so
they are cached in metrics/lanes.json and only recomputed when FULL_DATA=1.
Dates are Manila (UTC+8) so a late-night commit lands on the day I felt it.
"""
import html
import json
import math
import os
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

from gh_data import Commit, contribution_weeks, others_commit_days, own_commits, private_repos
from projects import project_of
from theme import FONT, THEMES, write_pair

MANILA = timezone(timedelta(hours=8))
METRICS = Path(__file__).resolve().parents[2] / "metrics"
W, LEFT, RIGHT = 900, 120, 16
TOP, RIDGE_H = 40, 150
LANE_H = 22
MAX_LANES, MAX_LABEL, MONTH_W = 12, 15, 24


def lanes_from(commits: list[Commit], others: list[tuple[str, date, int, bool]],
               private: frozenset[str] | set[str] = frozenset()) -> dict[str, dict[date, int]]:
    """project -> {Manila day: commits}, merging own commits and others' repos.

    `private` holds own private repos; `others` rows carry their own flag. Unmapped
    private repos land in one "Private project" lane instead of showing their name.
    """
    lanes: dict[str, dict[date, int]] = defaultdict(lambda: defaultdict(int))
    for c in commits:
        if project := project_of(c.repo, c.repo in private):
            lanes[project][c.when.astimezone(MANILA).date()] += 1
    for repo, day, count, is_private in others:
        if project := project_of(repo, is_private):
            lanes[project][day] += count
    return {p: dict(d) for p, d in lanes.items()}


def _short(name: str) -> str:
    return name if len(name) <= MAX_LABEL else name[:MAX_LABEL - 1] + "…"


def render(total: int, weeks: list[tuple[date, int]], lanes: dict[str, dict[date, int]], t: dict) -> str:
    start, end = weeks[0][0], weeks[-1][0] + timedelta(days=6)
    iw = W - LEFT - RIGHT
    x_of = lambda d: LEFT + (d - start).days / (end - start).days * iw
    base = TOP + RIDGE_H
    peak = max(c for _, c in weeks)
    scale = max(peak, 1)
    pts = " ".join(f"{x_of(d + timedelta(days=3)):.1f},{base - c / scale * RIDGE_H:.1f}" for d, c in weeks)

    inwin = {p: {d: c for d, c in days.items() if start <= d <= end} for p, days in lanes.items()}
    busiest = sorted((p for p, days in inwin.items() if days), key=lambda p: (-len(inwin[p]), p))[:MAX_LANES]
    names = sorted(busiest, key=lambda p: (min(inwin[p]), p))
    lane_y0 = base + 34
    height = lane_y0 + len(names) * LANE_H + 30

    def text(x, y, body, size, fill, anchor="", weight=""):
        a = f' text-anchor="{anchor}"' if anchor else ""
        w = f' font-weight="{weight}"' if weight else ""
        return f'<text x="{x}" y="{y}"{a} font-family="{FONT}" font-size="{size}"{w} fill="{fill}">{body}</text>'

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" '
         f'role="img" aria-label="{total} contributions in the last 12 months">',
         f'<text x="0" y="22" font-family="{FONT}" font-size="22" font-weight="700" fill="{t["ink"]}">{total}'
         f'<tspan font-size="13" font-weight="400" fill="{t["muted"]}" dx="8">contributions, last 12 months</tspan></text>',
         f'<polygon points="{LEFT},{base} {pts} {W - RIGHT},{base}" fill="{t["acc"]}" fill-opacity="{t["accop"]}"/>',
         f'<polyline points="{pts}" fill="none" stroke="{t["acc"]}" stroke-width="2" stroke-linejoin="round"/>',
         f'<line x1="{LEFT}" y1="{base}" x2="{W - RIGHT}" y2="{base}" stroke="{t["faint"]}"/>',
         text(LEFT - 12, base, "per week", 11, t["muted"], "end"),
         text(LEFT - 12, TOP + 10, f"peak {peak}", 11, t["muted"], "end")]
    month = date(start.year, start.month, 1)
    while month <= end:
        x = x_of(month)
        if month >= start and x + 3 + MONTH_W <= W - 4:
            s.append(f'<line x1="{x:.1f}" y1="{base}" x2="{x:.1f}" y2="{height - 24}" stroke="{t["faint"]}" stroke-dasharray="2 4"/>')
            s.append(text(f"{x + 3:.1f}", height - 8, f"{month:%b}", 11, t["muted"]))
        month = date(month.year + (month.month == 12), month.month % 12 + 1, 1)
    for k, name in enumerate(names):
        y = lane_y0 + k * LANE_H
        days = inwin[name]
        s.append(text(LEFT - 12, y + 4, html.escape(_short(name)), 12, t["ink"], "end", "600"))
        s.append(f'<line x1="{x_of(min(days)):.1f}" y1="{y}" x2="{x_of(max(days)) + 1:.1f}" y2="{y}" '
                 f'stroke="{t["acc"]}" stroke-opacity=".35" stroke-width="2" stroke-linecap="round"/>')
        for d, c in sorted(days.items()):
            r = min(2 + math.sqrt(c) * 1.3, 9)
            s.append(f'<circle cx="{x_of(d):.1f}" cy="{y}" r="{r:.1f}" fill="{t["acc"]}" fill-opacity=".85"/>')
    s.append("</svg>")
    return "\n".join(s)


def _load_lanes(path: Path) -> dict[str, dict[date, int]]:
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {p: {date.fromisoformat(d): c for d, c in days.items()} for p, days in raw.items()}


def _save_lanes(path: Path, lanes: dict[str, dict[date, int]]) -> None:
    raw = {p: {d.isoformat(): c for d, c in sorted(days.items())} for p, days in sorted(lanes.items())}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(raw, indent=1) + "\n", encoding="utf-8")


def main() -> None:
    user, token = os.environ["USERNAME"], os.environ["GITHUB_TOKEN"]
    total, weeks = contribution_weeks(user, token)
    lanes_path = METRICS / "lanes.json"
    if os.environ.get("FULL_DATA") == "1":
        since = datetime.combine(weeks[0][0], time(0), tzinfo=MANILA)
        lanes = lanes_from(own_commits(user, token, since), others_commit_days(user, token),
                           private_repos(user, token))
        _save_lanes(lanes_path, lanes)
    else:
        lanes = _load_lanes(lanes_path)
    write_pair(METRICS, "year", lambda t: render(total, weeks, lanes, t))


if __name__ == "__main__":
    main()
