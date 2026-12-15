"""Draws metrics/languages-{dark,light}.svg: how many of my projects use each language.

Why projects and not bytes: byte counts reward bundled libraries and notebook
outputs, so they misrepresent what I actually write. A language counts for a
project when it is at least 5% of that project's code; repos grouped into one
project (AviLight) are summed before the threshold.

Needs a token that can read private repos (METRICS_TOKEN in Actions).
Env: GITHUB_TOKEN, USERNAME.
"""
import os
from collections import defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

from gh_data import private_repos, repo_languages
from projects import project_of
from theme import FONT, write_pair

ALIASES = {"Jupyter Notebook": "Python"}    # notebooks are Python work
LANGS = ["Python", "TypeScript", "JavaScript", "PHP"]   # programming languages only
THRESHOLD = 0.05

W, SQUARE, PITCH, LABEL_W, ROW_H, TOP = 440, 23, 30, 100, 36, 36
COUNT_W = 30                                 # room for the count text after the squares
METRICS = Path(__file__).resolve().parents[2] / "metrics"


def count_projects(langs: dict[str, dict[str, int]]) -> tuple[int, dict[str, int]]:
    """Return (projects with detected code, projects per language in LANGS)."""
    sizes: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for full_name, by_lang in langs.items():
        project = project_of(full_name)
        if project is None or not sum(by_lang.values()):
            continue                         # skipped repo, or no code detected
        bucket = sizes[project]
        for lang, size in by_lang.items():
            bucket[ALIASES.get(lang, lang)] += size
    counts = {lang: 0 for lang in LANGS}
    for by_lang in sizes.values():
        total = sum(by_lang.values())
        for lang in LANGS:
            if by_lang.get(lang, 0) / total >= THRESHOLD:
                counts[lang] += 1
    return len(sizes), counts


def render(n_projects: int, counts: dict[str, int], t: dict) -> str:
    rows = sorted(((l, counts.get(l, 0)) for l in LANGS), key=lambda r: -r[1])  # stable: ties keep LANGS order
    rows = [r for r in rows if r[1]]
    H = TOP + len(rows) * ROW_H + 10
    label = "Languages by number of projects: " + ", ".join(f"{l} {c} of {n_projects}" for l, c in rows)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'role="img" aria-label="{escape(label)}">',
         f'<text x="0" y="18" font-family="{FONT}" font-size="15" font-weight="700" fill="{t["ink"]}">Languages '
         f'<tspan font-weight="400" font-size="12" fill="{t["muted"]}">· projects using each, of {n_projects}</tspan></text>']
    pitch = min(PITCH, (W - 4 - LABEL_W - COUNT_W) / max(n_projects, 1))   # shrink so many projects still fit
    square = pitch * SQUARE / PITCH
    rx = 5 * square / SQUARE
    for k, (lang, c) in enumerate(rows):
        y = TOP + k * ROW_H
        s.append(f'<text x="0" y="{y+17}" font-family="{FONT}" font-size="13" font-weight="600" fill="{t["ink"]}">{lang}</text>')
        for j in range(n_projects):
            fill = t["acc"] if j < c else t["track"]
            s.append(f'<rect x="{LABEL_W+j*pitch:.1f}" y="{y}" width="{square:.1f}" height="{square:.1f}" rx="{rx:.1f}" fill="{fill}"/>')
        s.append(f'<text x="{LABEL_W+n_projects*pitch+8:.1f}" y="{y+17}" font-family="{FONT}" font-size="13" font-weight="700" fill="{t["ink"]}">{c}</text>')
    s.append("</svg>")
    return "\n".join(s)


def main() -> None:
    user, token = os.environ["USERNAME"], os.environ["GITHUB_TOKEN"]
    langs = repo_languages(user, token)
    n, counts = count_projects(langs)
    write_pair(METRICS, "languages", lambda t: render(n, counts, t))
    # Public Actions log: project labels only, never private repo names or sizes.
    private = private_repos(user, token)
    for label in sorted({project_of(r, r in private) for r, b in langs.items() if sum(b.values())} - {None}):
        print(f"  {label}")
    print(f"{n} projects: {counts}")


if __name__ == "__main__":
    main()
