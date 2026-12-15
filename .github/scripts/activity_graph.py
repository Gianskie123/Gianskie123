"""Draws metrics/activity.svg: daily contributions for the last 31 days.

Reads the public contribution calendar (which includes private contributions
when "Include private contributions on my profile" is on) via the GitHub
GraphQL API. Env: GITHUB_TOKEN, USERNAME.
"""
import datetime as dt
import json
import os
import pathlib
import urllib.request

DAYS = 31
W, H = 900, 300
PAD_L, PAD_R, PAD_T, PAD_B = 56, 28, 64, 44
FONT = "'Segoe UI', -apple-system, Helvetica, Arial, sans-serif"

def fetch(user, token):
    to = dt.datetime.now(dt.timezone.utc)
    frm = to - dt.timedelta(days=DAYS + 1)
    query = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
      contributionsCollection(from:$f,to:$t){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    body = json.dumps({"query": query, "variables": {"u": user, "f": frm.isoformat(), "t": to.isoformat()}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body,
                                 {"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    data = json.load(urllib.request.urlopen(req))
    days = [d for w in data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
            for d in w["contributionDays"]]
    return days[-DAYS:]

def render(days):
    counts = [d["contributionCount"] for d in days]
    top = max(max(counts), 4)
    step = max(1, -(-top // 4))          # 4 gridlines, rounded up
    top = step * 4
    iw, ih = W - PAD_L - PAD_R, H - PAD_T - PAD_B
    xs = [PAD_L + i * iw / (len(days) - 1) for i in range(len(days))]
    ys = [PAD_T + ih - c / top * ih for c in counts]
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    total = sum(counts)
    best = max(days, key=lambda d: d["contributionCount"])
    active = sum(1 for c in counts if c)

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
         f'aria-label="{total} contributions in the last {DAYS} days">',
         '<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0f0c29"/>'
         '<stop offset=".55" stop-color="#302b63"/><stop offset="1" stop-color="#24243e"/></linearGradient>'
         f'<linearGradient id="area" x1="0" y1="{PAD_T}" x2="0" y2="{PAD_T+ih}" gradientUnits="userSpaceOnUse">'
         '<stop offset="0" stop-color="#a78bfa" stop-opacity=".45"/><stop offset="1" stop-color="#a78bfa" stop-opacity="0"/></linearGradient>'
         f'<linearGradient id="line" x1="{PAD_L}" x2="{W-PAD_R}" y1="0" y2="0" gradientUnits="userSpaceOnUse">'
         '<stop offset="0" stop-color="#a78bfa"/><stop offset="1" stop-color="#f472b6"/></linearGradient>'
         f'<clipPath id="reveal"><rect x="0" y="0" width="0" height="{H}">'
         f'<animate attributeName="width" from="0" to="{W}" dur="2.2s" fill="freeze" calcMode="spline" keySplines=".4 0 .2 1" keyTimes="0;1"/></rect></clipPath></defs>',
         f'<rect width="{W}" height="{H}" rx="18" fill="url(#bg)"/>',
         f'<text x="{PAD_L-32}" y="34" font-family="{FONT}" font-size="12" font-weight="700" letter-spacing="3" fill="#a78bfa">ACTIVITY · LAST {DAYS} DAYS</text>']
    # headline stats (right)
    stats = [(str(total), "contributions"), (str(active), "active days"),
             (str(best["contributionCount"]), "best day")]
    x = W - PAD_R
    for val, lab in reversed(stats):
        s.append(f'<text x="{x}" y="30" text-anchor="end" font-family="{FONT}" font-size="20" font-weight="800" fill="#ffffff">{val}</text>')
        s.append(f'<text x="{x}" y="46" text-anchor="end" font-family="{FONT}" font-size="10" fill="#9ca3af">{lab}</text>')
        x -= 110
    # grid + y labels
    for k in range(5):
        y = PAD_T + ih - k * ih / 4
        s.append(f'<line x1="{PAD_L}" y1="{y:.1f}" x2="{W-PAD_R}" y2="{y:.1f}" stroke="#ffffff" stroke-opacity="{.14 if k == 0 else .06}"/>')
        s.append(f'<text x="{PAD_L-10}" y="{y+4:.1f}" text-anchor="end" font-family="{FONT}" font-size="10" fill="#9ca3af">{k*step}</text>')
    # x labels every 5 days
    for i in range(0, len(days), 5):
        d = dt.date.fromisoformat(days[i]["date"])
        s.append(f'<text x="{xs[i]:.1f}" y="{H-18}" text-anchor="middle" font-family="{FONT}" font-size="10" fill="#9ca3af">{d.strftime("%b %d")}</text>')
    # area + line + points, revealed left to right
    s.append('<g clip-path="url(#reveal)">')
    s.append(f'<polygon points="{xs[0]:.1f},{PAD_T+ih} {pts} {xs[-1]:.1f},{PAD_T+ih}" fill="url(#area)"/>')
    s.append(f'<polyline points="{pts}" fill="none" stroke="url(#line)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>')
    for x_, y_, c in zip(xs, ys, counts):
        if c:
            s.append(f'<circle cx="{x_:.1f}" cy="{y_:.1f}" r="3.5" fill="#0f0c29" stroke="#f472b6" stroke-width="2"/>')
    s.append('</g></svg>')
    return "\n".join(s)

if __name__ == "__main__":
    days = fetch(os.environ["USERNAME"], os.environ["GITHUB_TOKEN"])
    out = pathlib.Path("metrics/activity.svg")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(days), encoding="utf-8")
    print(f"wrote {out}: {sum(d['contributionCount'] for d in days)} contributions")
