"""Draws metrics/languages.svg: how many of my projects use each language.

Why projects and not bytes: byte counts reward bundled libraries and notebook
outputs, so they misrepresent what I actually write. A language counts for a
project when it is at least 5% of that project's code.

Needs a token that can read private repos (METRICS_TOKEN in Actions).
Env: GITHUB_TOKEN, USERNAME.
"""
import json
import os
import pathlib
import urllib.request

SKIP = {"Environment-Files"}               # secrets store, not a project
GROUPS = {                                  # repos that are parts of one project
    "avilight_local_version": "AviLight",
    "FINAL-VERSION_Avilight": "AviLight",
    "WIREFRAME_AVILIGHT": "AviLight",
}
ALIASES = {"Jupyter Notebook": "Python"}    # notebooks are Python work
LANGS = ["Python", "TypeScript", "JavaScript", "PHP"]   # programming languages only
COLORS = {"Python": "#f59e0b", "TypeScript": "#8fa876", "JavaScript": "#8fa876", "PHP": "#8fa876"}
THRESHOLD = 0.05

W = 900
FONT = "'Segoe UI', -apple-system, Helvetica, Arial, sans-serif"
INK, MUTED, FAINT = "#e8edf2", "#94a3b8", "#64748b"

def gql(token, query, variables):
    req = urllib.request.Request("https://api.github.com/graphql",
                                 json.dumps({"query": query, "variables": variables}).encode(),
                                 {"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))["data"]

def projects(user, token):
    q = """query($u:String!){user(login:$u){repositories(first:100, ownerAffiliations:OWNER, isFork:false){
           nodes{name languages(first:20){edges{size node{name}}}}}}}"""
    out = {}
    for r in gql(token, q, {"u": user})["user"]["repositories"]["nodes"]:
        if r["name"] in SKIP or r["name"] == user:
            continue
        sizes = {}
        for e in r["languages"]["edges"]:
            n = ALIASES.get(e["node"]["name"], e["node"]["name"])
            sizes[n] = sizes.get(n, 0) + e["size"]
        total = sum(sizes.values())
        if not total:
            continue                         # no code detected
        used = {n for n, b in sizes.items() if b / total >= THRESHOLD}
        proj = GROUPS.get(r["name"], r["name"])
        out.setdefault(proj, set()).update(used)
    return out

def render(projs):
    n = len(projs)
    rows = sorted(((l, sum(1 for u in projs.values() if l in u)) for l in LANGS), key=lambda r: -r[1])
    rows = [r for r in rows if r[1]]
    bar_x, bar_w, row_h, top = 170, 560, 46, 112
    H = top + len(rows) * row_h + 30
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
         f'aria-label="Languages by number of projects: ' + ", ".join(f"{l} {c} of {n}" for l, c in rows) + '">',
         '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0f1a2e"/>'
         '<stop offset="1" stop-color="#1b2a41"/></linearGradient></defs>',
         f'<rect width="{W}" height="{H}" rx="18" fill="url(#sky)"/>',
         f'<text x="28" y="38" font-family="{FONT}" font-size="11" font-weight="700" letter-spacing="3" fill="#f59e0b">LANGUAGES I BUILD WITH</text>',
         f'<text x="28" y="68" font-family="{FONT}" font-size="22" font-weight="700" fill="{INK}">Python is in {rows[0][1]} of my {n} projects</text>',
         f'<text x="28" y="90" font-family="{FONT}" font-size="12" fill="{MUTED}">Number of projects using each language (≥5% of a project\'s code; notebooks count as Python).</text>']
    for k, (lang, c) in enumerate(rows):
        y = top + k * row_h
        w = bar_w * c / n
        col = COLORS.get(lang, "#8fa876")
        s.append(f'<text x="{bar_x-16}" y="{y+19}" text-anchor="end" font-family="{FONT}" font-size="14" font-weight="600" fill="{INK}">{lang}</text>')
        s.append(f'<rect x="{bar_x}" y="{y+4}" width="{bar_w}" height="22" rx="4" fill="#ffffff" fill-opacity=".05"/>')
        s.append(f'<rect x="{bar_x}" y="{y+4}" width="{w:.1f}" height="22" rx="4" fill="{col}">'
                 f'<animate attributeName="width" from="0" to="{w:.1f}" dur="1.2s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".4 0 .2 1"/></rect>')
        s.append(f'<text x="{bar_x+bar_w+14}" y="{y+20}" font-family="{FONT}" font-size="13" fill="{INK}"><tspan font-weight="700">{c}</tspan><tspan fill="{MUTED}"> of {n} projects</tspan></text>')
    s.append("</svg>")
    return "\n".join(s)

if __name__ == "__main__":
    projs = projects(os.environ["USERNAME"], os.environ["GITHUB_TOKEN"])
    out = pathlib.Path("metrics/languages.svg")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(projs), encoding="utf-8")
    for p, u in sorted(projs.items()):
        print(f"  {p}: {sorted(u)}")
    print(f"wrote {out}: {len(projs)} projects")
