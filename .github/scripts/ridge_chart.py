"""Draws metrics/year.svg: weekly contributions over the last 52 weeks,
shaped like a mountain ridge, with project milestones labelled at the peaks.

Data: GitHub contribution calendar (includes private work when
"Include private contributions on my profile" is on).
Milestones: .github/milestones.json  -> [{"date": "YYYY-MM-DD", "label": "..."}]
Env: GITHUB_TOKEN, USERNAME.
"""
import datetime as dt
import json
import os
import pathlib
import urllib.request

W, H = 900, 340
L, R, T, B = 48, 28, 118, 46          # plot padding
FONT = "'Segoe UI', -apple-system, Helvetica, Arial, sans-serif"
INK, MUTED, FAINT = "#e8edf2", "#94a3b8", "#64748b"
SUN = "#f59e0b"

def fetch(user, token):
    q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
           totalContributions weeks{firstDay contributionDays{contributionCount}}}}}}"""
    req = urllib.request.Request("https://api.github.com/graphql",
                                 json.dumps({"query": q, "variables": {"u": user}}).encode(),
                                 {"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    cal = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [(dt.date.fromisoformat(w["firstDay"]), sum(d["contributionCount"] for d in w["contributionDays"]))
             for w in cal["weeks"]]
    return cal["totalContributions"], weeks[-52:]

def nice_max(v):
    for m in (10, 20, 30, 40, 50, 60, 80, 100, 120, 150, 200, 300, 400, 500, 1000):
        if v <= m:
            return m
    return v

def render(total, weeks, milestones):
    iw, ih = W - L - R, H - T - B
    top = nice_max(max(c for _, c in weeks))
    n = len(weeks)
    X = lambda i: L + i * iw / (n - 1)
    Y = lambda c: T + ih - c / top * ih
    pts = [(X(i), Y(c)) for i, (_, c) in enumerate(weeks)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    start, end = weeks[0][0], weeks[-1][0] + dt.timedelta(days=6)
    active = sum(1 for _, c in weeks if c)

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
         f'aria-label="{total} contributions in the last year, shown as weekly totals with project milestones">',
         '<defs>'
         '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0f1a2e"/>'
         '<stop offset=".75" stop-color="#1b2a41"/><stop offset="1" stop-color="#3a2f3b"/></linearGradient>'
         f'<linearGradient id="rock" x1="0" y1="{T}" x2="0" y2="{T+ih}" gradientUnits="userSpaceOnUse">'
         '<stop offset="0" stop-color="#5b7190"/><stop offset=".55" stop-color="#34465f"/><stop offset="1" stop-color="#1f2d42"/></linearGradient>'
         f'<clipPath id="reveal"><rect x="0" y="0" width="{W}" height="{H}">'
         f'<animate attributeName="width" from="0" to="{W}" dur="2s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".4 0 .2 1"/></rect></clipPath>'
         '</defs>',
         f'<rect width="{W}" height="{H}" rx="18" fill="url(#sky)"/>']

    # title block: the takeaway first, then how to read it
    s.append(f'<text x="{L-20}" y="38" font-family="{FONT}" font-size="11" font-weight="700" letter-spacing="3" fill="{SUN}">MY YEAR IN CODE</text>')
    s.append(f'<text x="{L-20}" y="68" font-family="{FONT}" font-size="22" font-weight="700" fill="{INK}">{total} contributions · {active} active weeks</text>')
    s.append(f'<text x="{L-20}" y="90" font-family="{FONT}" font-size="12" fill="{MUTED}">Weekly contributions, {start:%b %Y} – {end:%b %Y}. Each peak is a project push.</text>')

    # light gridlines (2) + axis labels
    for v in (top // 2, top):
        y = Y(v)
        s.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#ffffff" stroke-opacity=".06"/>')
        s.append(f'<text x="{L-8}" y="{y+4:.1f}" text-anchor="end" font-family="{FONT}" font-size="10" fill="{FAINT}">{v}</text>')
    s.append(f'<line x1="{L}" y1="{T+ih}" x2="{W-R}" y2="{T+ih}" stroke="#ffffff" stroke-opacity=".15"/>')

    # month ticks (first week of each month), every other month to avoid crowding
    seen = set()
    for i, (d, _) in enumerate(weeks):
        key = (d + dt.timedelta(days=6)).replace(day=1)
        if key not in seen and (d + dt.timedelta(days=6)).day <= 7:
            seen.add(key)
            if len(seen) % 2:
                s.append(f'<text x="{X(i):.1f}" y="{H-20}" text-anchor="middle" font-family="{FONT}" font-size="10" fill="{FAINT}">{key:%b}</text>')

    # the ridge
    s.append('<g clip-path="url(#reveal)">')
    s.append(f'<polygon points="{L},{T+ih} {line} {W-R},{T+ih}" fill="url(#rock)"/>')
    s.append(f'<polyline points="{line}" fill="none" stroke="{SUN}" stroke-width="2" stroke-linejoin="round" stroke-opacity=".95"/>')
    s.append('</g>')

    # milestones: snap to the highest week within ±2 weeks of the given date
    placed = []
    for m in milestones:
        md = dt.date.fromisoformat(m["date"])
        near = [i for i, (d, _) in enumerate(weeks) if abs((d - md).days) <= 14]
        if not near:
            continue
        i = max(near, key=lambda k: weeks[k][1])
        x, y = pts[i]
        ly = T - 8 if not placed or abs(x - placed[-1]) > 150 else T + 18   # stagger close labels
        anchor = "start" if x < W - 200 else "end"
        dx = 6 if anchor == "start" else -6
        s.append(f'<line x1="{x:.1f}" y1="{y-5:.1f}" x2="{x:.1f}" y2="{ly+6:.1f}" stroke="{INK}" stroke-opacity=".35" stroke-dasharray="2 3"/>')
        s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{SUN}" stroke="#0f1a2e" stroke-width="2"/>')
        s.append(f'<text x="{x+dx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" font-family="{FONT}" font-size="12" font-weight="700" fill="{INK}">{m["label"]}</text>')
        s.append(f'<text x="{x+dx:.1f}" y="{ly+14:.1f}" text-anchor="{anchor}" font-family="{FONT}" font-size="10" fill="{MUTED}">{weeks[i][1]} that week</text>')
        placed.append(x)

    s.append(f'<text x="{W-R}" y="38" text-anchor="end" font-family="{FONT}" font-size="10" fill="{FAINT}">Source: GitHub contribution calendar · includes private work</text>')
    s.append("</svg>")
    return "\n".join(s)

if __name__ == "__main__":
    total, weeks = fetch(os.environ["USERNAME"], os.environ["GITHUB_TOKEN"])
    ms = json.loads(pathlib.Path(".github/milestones.json").read_text(encoding="utf-8"))
    out = pathlib.Path("metrics/year.svg")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(total, weeks, ms), encoding="utf-8")
    print(f"wrote {out}: {total} contributions, peak {max(c for _, c in weeks)}")
