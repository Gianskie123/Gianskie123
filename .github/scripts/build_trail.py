"""Builds assets/stack-trail-{dark,light}.svg: the tech stack as a trail up Mt Pulag.

"Numbers -> Narratives": five outlined stage cards step up a ridge, a hiker
climbs from Basecamp (Collect) to the Summit (Ship), and each card's outline
flashes as the hiker passes. No background panel and no card fills, so it sits
directly on the README page in either colour scheme; faint contour lines fade in
behind the cards. Summit height is Mt Pulag's real elevation (2,926 m).

Usage: python build_trail.py <icons_dir> <out_dir>
"""
import base64
import math
import sys
from pathlib import Path

from theme import FONT, THEMES

W, H = 960, 440
CW, GAP, X0 = 168, 18, 24          # card width, gap between cards, left margin
WAY = [400, 382, 360, 338, 306]    # waypoint heights, Basecamp -> Summit
DUR = 9.0                          # seconds per climb
MONO = "Consolas, monospace"
ARIA = ("Numbers to Narratives: Collect (Earth Engine, MySQL), Process (pandas, NumPy, Jupyter), "
        "Model (TensorFlow, scikit-learn, OpenCV), Visualize (Plotly, Streamlit), "
        "Ship (FastAPI, React, Docker). Core: Python, TypeScript.")

# Trail-only look: icon tile colour and which skillicons variant suits the page.
TRAIL = {
    "dark":  dict(tile="#242938", sk="sk_"),
    "light": dict(tile="#F4F2ED", sk="skl_"),
}
# Icons that vanish on their tile unless recoloured.
RECOLOR = {
    "dark": {"dv_pandas.svg": {"#130754": "#ffffff"}, "dv_plotly.svg": {"#3d4c73": "#c7d2fe"}},
    "light": {"si_ee.svg": {"#ffffff": "#1f2328"}},
}
STAGES = [
    ("COLLECT", [("si_ee.svg", "Earth Engine"), ("sk_mysql.svg", "MySQL")]),
    ("PROCESS", [("dv_pandas.svg", "pandas"), ("dv_numpy.svg", "NumPy"), ("dv_jupyter.svg", "Jupyter")]),
    ("MODEL", [("sk_tensorflow.svg", "TensorFlow"), ("sk_sklearn.svg", "scikit-learn"), ("dv_opencv.svg", "OpenCV")]),
    ("VISUALIZE", [("dv_plotly.svg", "Plotly"), ("dv_streamlit.svg", "Streamlit")]),
    ("SHIP", [("sk_fastapi.svg", "FastAPI"), ("sk_react.svg", "React"), ("sk_docker.svg", "Docker")]),
]
CX = [X0 + i * (CW + GAP) + CW / 2 for i in range(5)]   # waypoint x per stage


def ridge_y(x: float) -> float:
    """Trail height at x: smoothstep between waypoints plus small natural bumps."""
    xs = [0] + CX + [W]
    ys = [WAY[0] + 10] + WAY + [WAY[-1] + 26]
    for k in range(len(xs) - 1):
        if xs[k] <= x <= xs[k + 1]:
            u = (x - xs[k]) / (xs[k + 1] - xs[k])
            u = u * u * (3 - 2 * u)
            return ys[k] + (ys[k + 1] - ys[k]) * u + 4 * math.sin(x / 23) * math.sin(math.pi * u)
    return ys[-1]


def card_height(tools: list) -> int:
    return 54 + len(tools) * 42 + 6


def data_uri(icons: Path, name: str, theme: str) -> str:
    svg = (icons / name).read_text(encoding="utf-8")
    for old, new in RECOLOR[theme].get(name, {}).items():
        svg = svg.replace(old, new)
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def icon(icons: Path, name: str, x: float, y: float, size: float, theme: str) -> str:
    """Skillicons draw their own tile; other icons get one so they read on any page."""
    tr = TRAIL[theme]
    if name.startswith("sk_"):
        uri = data_uri(icons, tr["sk"] + name[3:], theme)
        return f'<image href="{uri}" x="{x}" y="{y}" width="{size}" height="{size}"/>'
    pad = size * .18
    return (f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{size * .234:.1f}" fill="{tr["tile"]}"/>'
            f'<image href="{data_uri(icons, name, theme)}" x="{x + pad:.1f}" y="{y + pad:.1f}" '
            f'width="{size - 2 * pad:.1f}" height="{size - 2 * pad:.1f}"/>')


def card_outline(x: float, top: float, ch: float) -> str:
    """Rounded card with a notch pointing down at its waypoint (absolute M/L/C only)."""
    r, k = 12, 12 * .5523
    mid, b, r_ = x + CW / 2, top + ch, x + CW

    def f(n):
        return f"{n:.2f}".rstrip("0").rstrip(".")
    pts = [f"M{f(x + r)} {f(top)}", f"L{f(r_ - r)} {f(top)}",
           f"C{f(r_ - r + k)} {f(top)} {f(r_)} {f(top + r - k)} {f(r_)} {f(top + r)}",
           f"L{f(r_)} {f(b - r)}",
           f"C{f(r_)} {f(b - r + k)} {f(r_ - r + k)} {f(b)} {f(r_ - r)} {f(b)}",
           f"L{f(mid + 7)} {f(b)}", f"L{f(mid)} {f(b + 8)}", f"L{f(mid - 7)} {f(b)}",
           f"L{f(x + r)} {f(b)}",
           f"C{f(x + r - k)} {f(b)} {f(x)} {f(b - r + k)} {f(x)} {f(b - r)}",
           f"L{f(x)} {f(top + r)}",
           f"C{f(x)} {f(top + r - k)} {f(x + r - k)} {f(top)} {f(x + r)} {f(top)} Z"]
    return " ".join(pts)


def contours(t: dict) -> str:
    """Faint topographic lines following the ridge, faded out toward the top and behind cards/headline."""
    holes = "".join(
        f'<rect x="{X0 + i * (CW + GAP) - 6}" y="{ridge_y(CX[i]) - 30 - card_height(tl) - 6:.1f}" '
        f'width="{CW + 12}" height="{card_height(tl) + 20}" rx="16" fill="black"/>'
        for i, (_, tl) in enumerate(STAGES))
    holes += f'<rect x="0" y="0" width="{W}" height="86" fill="black"/>'
    d = ['<defs><linearGradient id="fade" x1="0" y1="0" x2="0" y2="1">'
         '<stop offset=".05" stop-color="white" stop-opacity="0"/><stop offset=".75" stop-color="white" stop-opacity="1"/></linearGradient>'
         f'<mask id="bgm" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
         f'<rect width="{W}" height="{H}" fill="url(#fade)"/>{holes}</mask></defs>', '<g mask="url(#bgm)">']
    for k in range(1, 15):
        pts = " L".join(f"{x} {ridge_y(x) - k * 21 + 6 * math.sin(x / 97 + k * 1.7) + 3 * math.sin(x / 41 - k):.1f}"
                        for x in range(0, W + 1, 8))
        major = k % 5 == 0
        d.append(f'<path d="M{pts}" fill="none" stroke="{t["acc"] if major else t["muted"]}" '
                 f'stroke-opacity="{.55 if major else .3}" stroke-width="1"/>')
    d.append(f'<text x="{W - 24}" y="{ridge_y(W - 24) - 5 * 21 - 4:.1f}" text-anchor="end" font-family="{MONO}" '
             f'font-size="10" fill="{t["muted"]}" fill-opacity=".7">2,800</text>')
    d.append("</g>")
    return "".join(d)


def render(theme: str, icons: Path) -> str:
    t = THEMES[theme]
    icons = Path(icons)
    trail = [(x, ridge_y(x)) for x in range(0, W + 1, 6)]
    climb = [(x, y) for x, y in trail if CX[0] <= x <= CX[-1]]
    td = "M" + " L".join(f"{x} {y:.1f}" for x, y in trail)
    cd = "M" + " L".join(f"{x} {y:.1f}" for x, y in climb)
    length = sum(math.dist(climb[k], climb[k + 1]) for k in range(len(climb) - 1))

    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'role="img" aria-label="{ARIA}">',
         contours(t)]
    # headline + core languages
    p.append(f'<text x="{X0}" y="58" font-family="{FONT}" font-size="34" font-weight="800" letter-spacing="-.5" '
             f'fill="{t["ink"]}">Numbers<tspan fill="{t["acc"]}" font-weight="400" dx="10" dy="-2">→</tspan>'
             f'<tspan dx="10" dy="2">Narratives</tspan></text>')
    p.append(f'<text x="{W - 24}" y="24" text-anchor="end" font-family="{FONT}" font-size="10" font-weight="700" '
             f'letter-spacing="3" fill="{t["muted"]}">CORE</text>')
    p.append(icon(icons, "sk_py.svg", W - 122, 34, 44, theme))
    p.append(icon(icons, "sk_ts.svg", W - 68, 34, 44, theme))
    # mountain: faint fill + ridge line
    p.append(f'<path d="M0 {H} L{td[1:]} L{W} {H} Z" fill="{t["acc"]}" fill-opacity="{t["accop"]}"/>')
    p.append(f'<path d="{td}" fill="none" stroke="{t["faint"]}" stroke-width="1.5"/>')
    # climbed trail fills in as the hiker goes
    p.append(f'<path d="{cd}" fill="none" stroke="{t["acc"]}" stroke-width="2.5" stroke-linecap="round" '
             f'stroke-dasharray="{length:.0f}" stroke-dashoffset="{length:.0f}">'
             f'<animate attributeName="stroke-dashoffset" values="{length:.0f};0;0" keyTimes="0;.9;1" '
             f'dur="{DUR:g}s" repeatCount="indefinite"/></path>')
    # stage cards stepped above their waypoints; only the summit card stays highlighted
    for i, (name, tools) in enumerate(STAGES):
        x = X0 + i * (CW + GAP)
        wy = ridge_y(CX[i])
        ch = card_height(tools)
        bottom = wy - 30
        top = bottom - ch
        summit = i == 4
        tprog = (CX[i] - CX[0]) / (CX[-1] - CX[0]) * .9
        if tprog:
            kt = f"0;{max(tprog - .001, 0):.3f};{tprog + .03:.3f};{tprog + .16:.3f};1"
            vals = f"{t['faint']};{t['faint']};{t['acc']};{t['faint']};{t['faint']}"
        else:
            kt = "0;.03;.16;1"
            vals = f"{t['acc']};{t['acc']};{t['faint']};{t['faint']}"
        flash = "" if summit else (f'<animate attributeName="stroke" values="{vals}" keyTimes="{kt}" '
                                   f'dur="{DUR:g}s" repeatCount="indefinite"/>')
        p.append(f'<path d="{card_outline(x, top, ch)}" fill="{t["acc"] if summit else "none"}" '
                 f'fill-opacity="{.07 if summit else 0}" stroke="{t["acc"] if summit else t["faint"]}" '
                 f'stroke-width="1.25">{flash}</path>')
        p.append(f'<text x="{x + 16}" y="{top + 28}" font-family="{MONO}" font-size="11" font-weight="700" '
                 f'fill="{t["acc"]}">0{i + 1}</text>')
        p.append(f'<text x="{x + 38}" y="{top + 28}" font-family="{FONT}" font-size="12.5" font-weight="800" '
                 f'letter-spacing="1.6" fill="{t["ink"]}">{name}</text>')
        p.append(f'<line x1="{x + 16}" y1="{top + 42}" x2="{x + CW - 16}" y2="{top + 42}" stroke="{t["faint"]}"/>')
        for j, (ic, label) in enumerate(tools):
            iy = top + 52 + j * 42
            p.append(icon(icons, ic, x + 16, iy, 32, theme))
            p.append(f'<text x="{x + 58}" y="{iy + 21}" font-family="{FONT}" font-size="13" font-weight="600" '
                     f'fill="{t["ink"]}">{label}</text>')
        p.append(f'<line x1="{CX[i]}" y1="{bottom + 8}" x2="{CX[i]}" y2="{wy - 7:.1f}" '
                 f'stroke="{t["acc"] if summit else t["faint"]}" stroke-width="1.25"/>')
        p.append(f'<circle cx="{CX[i]}" cy="{wy:.1f}" r="4.5" fill="{t["acc"] if summit else "none"}" '
                 f'stroke="{t["acc"]}" stroke-width="2"/>')
    # summit flag, labels, hiker
    fx, fy = CX[-1], ridge_y(CX[-1])
    p.append(f'<line x1="{fx}" y1="{fy - 6:.1f}" x2="{fx}" y2="{fy - 30:.1f}" stroke="{t["ink"]}" stroke-width="1.5"/>'
             f'<path d="M{fx} {fy - 30:.1f} L{fx + 15} {fy - 25:.1f} L{fx} {fy - 20:.1f} Z" fill="{t["acc"]}"/>')
    p.append(f'<text x="{CX[0]}" y="{ridge_y(CX[0]) + 24:.1f}" text-anchor="middle" font-family="{FONT}" '
             f'font-size="11" fill="{t["muted"]}">Basecamp</text>')
    p.append(f'<text x="{fx}" y="{fy + 24:.1f}" text-anchor="middle" font-family="{FONT}" font-size="11" '
             f'fill="{t["muted"]}">Summit · 2,926 m</text>')
    p.append(f'<circle r="5" fill="{t["acc"]}"><animateMotion path="{cd}" keyPoints="0;1;1" keyTimes="0;.9;1" '
             f'calcMode="linear" dur="{DUR:g}s" repeatCount="indefinite"/></circle>')
    p.append("</svg>")
    return "\n".join(p)


def main(icons_dir: str, out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        path = out / f"stack-trail-{theme}.svg"
        path.write_text(render(theme, Path(icons_dir)), encoding="utf-8")
        print(f"wrote {path} ({path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main(*sys.argv[1:3])
