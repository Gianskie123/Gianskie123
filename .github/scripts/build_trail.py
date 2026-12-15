"""Builds assets/stack-trail.svg: my data workflow as a trail up a mountain.
Stage cards sit above a ridge; a hiker climbs from Basecamp (Collect) to the
Summit (Ship). Summit height uses Mt Pulag's real elevation (2,926 m).
Usage: python build_trail.py <icons_dir> <out_svg>
"""
import base64, math, sys, pathlib, random

icons_dir = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2])
RECOLOR = {"dv_pandas.svg": {"#130754": "#ffffff"}, "dv_plotly.svg": {"#3d4c73": "#c7d2fe"}}

def data_uri(name):
    s = (icons_dir / name).read_text(encoding="utf-8")
    for a, b in RECOLOR.get(name, {}).items():
        s = s.replace(a, b)
    return "data:image/svg+xml;base64," + base64.b64encode(s.encode()).decode()

def icon(name, x, y, size):
    if name.startswith("sk_"):
        return f'<image href="{data_uri(name)}" x="{x}" y="{y}" width="{size}" height="{size}"/>'
    pad = size * .18
    return (f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{size*.234:.1f}" fill="#242938"/>'
            f'<image href="{data_uri(name)}" x="{x+pad:.1f}" y="{y+pad:.1f}" width="{size-2*pad:.1f}" height="{size-2*pad:.1f}"/>')

STAGES = [
    ("01", "COLLECT",   "Gather &amp; store",   [("si_ee.svg", "Earth Engine"), ("sk_mysql.svg", "MySQL")]),
    ("02", "PROCESS",   "Clean &amp; explore",  [("dv_pandas.svg", "pandas"), ("dv_numpy.svg", "NumPy"), ("dv_jupyter.svg", "Jupyter")]),
    ("03", "MODEL",     "Train &amp; evaluate", [("sk_tensorflow.svg", "TensorFlow"), ("sk_sklearn.svg", "scikit-learn"), ("dv_opencv.svg", "OpenCV")]),
    ("04", "VISUALIZE", "Tell the story",   [("dv_plotly.svg", "Plotly"), ("dv_streamlit.svg", "Streamlit")]),
    ("05", "SHIP",      "Build &amp; deploy",   [("sk_fastapi.svg", "FastAPI"), ("sk_react.svg", "React"), ("sk_docker.svg", "Docker")]),
]
W, H = 960, 500
CARD_W, GAP, X0, CARD_Y, CARD_H = 168, 18, 24, 112, 214
DUR = 9.0
FONT = "'Segoe UI', -apple-system, Helvetica, Arial, sans-serif"
INK, MUTED, SUN, SAGE = "#e8edf2", "#94a3b8", "#f59e0b", "#8fa876"
centers = [X0 + i * (CARD_W + GAP) + CARD_W / 2 for i in range(5)]
n = len(STAGES)

# Ridge: rises left->right; waypoint heights chosen per stage
WAY_Y = [452, 430, 404, 382, 352]
def ridge_y(x):
    """Interpolated trail height with small natural bumps."""
    xs = [0] + centers + [W]
    ys = [WAY_Y[0] + 12] + WAY_Y + [WAY_Y[-1] + 30]
    for k in range(len(xs) - 1):
        if xs[k] <= x <= xs[k + 1]:
            t = (x - xs[k]) / (xs[k + 1] - xs[k])
            t = t * t * (3 - 2 * t)                       # smoothstep
            base = ys[k] + (ys[k + 1] - ys[k]) * t
            bump = 5 * math.sin(x / 23) * math.sin(math.pi * t)
            return base + bump
    return ys[-1]

trail = [(x, ridge_y(x)) for x in range(0, W + 1, 6)]
trail_d = "M" + " L".join(f"{x} {y:.1f}" for x, y in trail)
climb = [(x, y) for x, y in trail if centers[0] <= x <= centers[-1]]
climb_d = "M" + " L".join(f"{x} {y:.1f}" for x, y in climb)

p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
     'aria-label="How I work with data, as a trail: Collect (Earth Engine, MySQL), Process (pandas, NumPy, Jupyter), '
     'Model (TensorFlow, scikit-learn, OpenCV), Visualize (Plotly, Streamlit), Ship (FastAPI, React, Docker). Core languages: Python and TypeScript.">']
p.append(f"""<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#0f1a2e"/><stop offset=".7" stop-color="#1b2a41"/><stop offset="1" stop-color="#4a3a3f"/>
  </linearGradient>
  <radialGradient id="sun" cx="{W-80}" cy="{H-110}" r="320" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{SUN}" stop-opacity=".45"/><stop offset=".4" stop-color="#fb923c" stop-opacity=".15"/><stop offset="1" stop-color="{SUN}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="rock" x1="0" y1="340" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#3b4d66"/><stop offset="1" stop-color="#1a2638"/>
  </linearGradient>
  <linearGradient id="path" gradientUnits="userSpaceOnUse" x1="{centers[0]}" x2="{centers[-1]}" y1="0" y2="0">
    <stop offset="0" stop-color="{SAGE}"/><stop offset="1" stop-color="{SUN}"/>
  </linearGradient>
  <radialGradient id="glow"><stop offset="0" stop-color="{SUN}" stop-opacity=".9"/><stop offset="1" stop-color="{SUN}" stop-opacity="0"/></radialGradient>
  <filter id="cloud" x="-30%" y="-100%" width="160%" height="300%"><feGaussianBlur stdDeviation="9"/></filter>
  <clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>
</defs>""")
p.append('<g clip-path="url(#frame)">')
p.append(f'<rect width="{W}" height="{H}" fill="url(#sky)"/><rect width="{W}" height="{H}" fill="url(#sun)"/>')

# faint topographic contour lines
rnd = random.Random(4)
for k in range(9):
    cx, cy, r0 = 760, 120, 40 + k * 34
    pts = []
    for a in range(0, 361, 12):
        rr = r0 * (1 + .12 * math.sin(math.radians(a) * 3 + k) + .06 * math.sin(math.radians(a) * 7))
        pts.append((cx + rr * 1.5 * math.cos(math.radians(a)), cy + rr * .8 * math.sin(math.radians(a))))
    p.append('<path d="M' + " L".join(f"{x:.0f} {y:.0f}" for x, y in pts) + 'Z" fill="none" stroke="#ffffff" stroke-opacity=".035"/>')

# heading + core languages
p.append(f'<text x="{X0}" y="44" font-family="{FONT}" font-size="12" font-weight="700" letter-spacing="3" fill="{SUN}">THE TRAIL · HOW I WORK WITH DATA</text>')
p.append(f'<text x="{X0}" y="76" font-family="{FONT}" font-size="24" font-weight="700" fill="{INK}">From raw data to shipped insight</text>')
p.append(f'<text x="{W-24}" y="34" text-anchor="end" font-family="{FONT}" font-size="10" font-weight="700" letter-spacing="2" fill="{MUTED}">CORE LANGUAGES</text>')
p.append(icon("sk_py.svg", 700, 44, 50))
p.append(f'<text x="758" y="67" font-family="{FONT}" font-size="18" font-weight="700" fill="{INK}">Python</text>')
p.append(f'<text x="758" y="85" font-family="{FONT}" font-size="11" fill="{SUN}">primary</text>')
p.append(icon("sk_ts.svg", 836, 52, 36))
p.append(f'<text x="878" y="68" font-family="{FONT}" font-size="13" font-weight="600" fill="{INK}">TypeScript</text>')
p.append(f'<text x="878" y="83" font-family="{FONT}" font-size="10" fill="{MUTED}">web apps</text>')

# far ridge + main mountain + drifting sea of clouds
far = [(x, ridge_y(x) - 60 + 22 * math.sin(x / 70) + 14 * math.sin(x / 31)) for x in range(0, W + 1, 8)]
p.append('<path d="M0 ' + str(H) + " L" + " L".join(f"{x} {y:.0f}" for x, y in far) + f' L{W} {H} Z" fill="#2a3850" opacity=".55"/>')
for k, (cy, op, dur, dx) in enumerate(((H - 52, .22, 40, 60), (H - 20, .30, 55, -50))):
    blobs = "".join(f'<ellipse cx="{x}" cy="{cy + rnd.uniform(-6, 6):.0f}" rx="{rnd.uniform(60, 120):.0f}" ry="{rnd.uniform(10, 18):.0f}"/>'
                    for x in range(-120, W + 160, 90))
    p.append(f'<g fill="#e8edf2" opacity="{op}" filter="url(#cloud)">{blobs}'
             f'<animateTransform attributeName="transform" type="translate" values="0 0;{dx} 0;0 0" dur="{dur}s" repeatCount="indefinite"/></g>')
p.append(f'<path d="M0 {H} L{trail_d[1:]} L{W} {H} Z" fill="url(#rock)"/>')
p.append(f'<path d="{trail_d}" fill="none" stroke="#ffffff" stroke-opacity=".18" stroke-width="1.5"/>')

# stage cards with leader lines to their waypoint
for i, (num, name, desc, tools) in enumerate(STAGES):
    x = X0 + i * (CARD_W + GAP)
    t = (centers[i] - centers[0]) / (centers[-1] - centers[0]) * .9
    kt = f"0;{max(t-.001,0):.3f};{t+.03:.3f};{t+.12:.3f};1" if t else "0;.03;.12;1"
    vals = ".22;.22;.9;.22;.22" if t else ".9;.9;.22;.22"
    p.append(f'<rect x="{x}" y="{CARD_Y}" width="{CARD_W}" height="{CARD_H}" rx="14" fill="#0f1a2e" fill-opacity=".72" stroke="{SAGE}" stroke-opacity=".22" stroke-width="1.5">'
             f'<animate attributeName="stroke-opacity" values="{vals}" keyTimes="{kt}" dur="{DUR}s" repeatCount="indefinite"/></rect>')
    p.append(f'<text x="{x+16}" y="{CARD_Y+30}" font-family="Consolas, monospace" font-size="12" font-weight="700" fill="{SUN}">{num}</text>')
    p.append(f'<text x="{x+40}" y="{CARD_Y+30}" font-family="{FONT}" font-size="14" font-weight="800" letter-spacing="1.5" fill="{INK}">{name}</text>')
    p.append(f'<text x="{x+16}" y="{CARD_Y+50}" font-family="{FONT}" font-size="11.5" fill="{MUTED}">{desc}</text>')
    p.append(f'<line x1="{x+16}" y1="{CARD_Y+62}" x2="{x+CARD_W-16}" y2="{CARD_Y+62}" stroke="#ffffff" stroke-opacity=".08"/>')
    for j, (ic, label) in enumerate(tools):
        iy = CARD_Y + 74 + j * 45
        p.append(icon(ic, x + 16, iy, 36))
        p.append(f'<text x="{x+62}" y="{iy+23}" font-family="{FONT}" font-size="13" font-weight="600" fill="{INK}">{label}</text>')
    wy = ridge_y(centers[i])
    p.append(f'<line x1="{centers[i]}" y1="{CARD_Y+CARD_H}" x2="{centers[i]}" y2="{wy-9:.1f}" stroke="{INK}" stroke-opacity=".22" stroke-dasharray="2 4"/>')

# the climbed trail (fills as the hiker goes), waypoints, summit flag
L = sum(math.dist(climb[k], climb[k + 1]) for k in range(len(climb) - 1))
p.append(f'<path d="{climb_d}" fill="none" stroke="url(#path)" stroke-width="3" stroke-linecap="round" stroke-dasharray="{L:.0f}" stroke-dashoffset="{L:.0f}">'
         f'<animate attributeName="stroke-dashoffset" values="{L:.0f};0;0" keyTimes="0;.9;1" dur="{DUR}s" repeatCount="indefinite"/></path>')
labels = {0: "Basecamp", 4: "Summit · 2,926 m"}
for i, cx in enumerate(centers):
    wy = ridge_y(cx)
    p.append(f'<circle cx="{cx}" cy="{wy:.1f}" r="5" fill="#0f1a2e" stroke="{INK}" stroke-width="2"/>')
    if i in labels:
        anchor = "start" if i == 0 else "end"
        lx = cx + 10 if i == 0 else cx - 12
        p.append(f'<text x="{lx}" y="{wy+22:.1f}" text-anchor="{anchor}" font-family="{FONT}" font-size="10.5" font-weight="600" fill="{INK}" fill-opacity=".8">{labels[i]}</text>')
fx, fy = centers[-1], ridge_y(centers[-1])
p.append(f'<line x1="{fx}" y1="{fy-5:.1f}" x2="{fx}" y2="{fy-30:.1f}" stroke="{INK}" stroke-width="1.5"/>'
         f'<path d="M{fx} {fy-30:.1f} l16 5 l-16 5 Z" fill="{SUN}"/>')
p.append(f'<g><circle r="14" fill="url(#glow)"/><circle r="4.5" fill="#ffffff"/>'
         f'<animateMotion path="{climb_d} L{climb[-1][0]} {climb[-1][1]:.1f}" keyPoints="0;1;1" keyTimes="0;.9;1" calcMode="linear" dur="{DUR}s" repeatCount="indefinite"/></g>')
p.append("</g></svg>")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("\n".join(p), encoding="utf-8")
print(f"wrote {out} ({out.stat().st_size//1024} KB)")
