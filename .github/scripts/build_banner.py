"""Builds the Mt Pulag banner and footer from a photo.

Photo: "Mount Pulag 2.jpg" by SoproniOli713, CC BY-SA 4.0
https://commons.wikimedia.org/wiki/File:Mount_Pulag_2.jpg
The banner and footer are adaptations and are shared under CC BY-SA 4.0.

Usage: python build_banner.py <photo.jpg> <assets_dir>  (needs Pillow)
"""
import base64, io, pathlib, random, sys
from PIL import Image, ImageEnhance

photo, assets = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
src = Image.open(photo).convert("RGB")
SW, SH = src.size                                  # 3840 x 2161
FONT = "'Segoe UI', -apple-system, Helvetica, Arial, sans-serif"
CREDIT = "Photo: SoproniOli713 · CC BY-SA 4.0"

def jpeg_uri(im, q):
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=q, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(), len(buf.getvalue())

# ---------- banner: 3:1 crop through sky, sun, sea of clouds and grass ----------
W, H = 1800, 600
top = int(SH * .225)
crop = src.crop((0, top, SW, top + SW // 3)).resize((W, H), Image.LANCZOS)
crop = ImageEnhance.Contrast(crop).enhance(1.05)
uri, nbytes = jpeg_uri(crop, 80)
sy = lambda y_src: (y_src - top) * H / (SW // 3)   # source y -> banner y
SUN = (2503 * W / SW, sy(760))
CLOUD_Y = sy(900)

rnd = random.Random(11)
mist = "".join(f'<ellipse cx="{x}" cy="{CLOUD_Y + rnd.uniform(-18, 18):.0f}" rx="{rnd.uniform(120, 220):.0f}" ry="{rnd.uniform(14, 26):.0f}"/>'
               for x in range(-200, W + 260, 150))
p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
     'aria-label="Gianskie, Data Science Student. Sunrise over the sea of clouds at Mount Pulag.">',
     f"""<defs>
  <linearGradient id="shade" x1="0" x2="1" y1="0" y2="0">
    <stop offset="0" stop-color="#0b1220" stop-opacity=".78"/><stop offset=".42" stop-color="#0b1220" stop-opacity=".35"/>
    <stop offset=".62" stop-color="#0b1220" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="foot" x1="0" y1="0" x2="0" y2="1">
    <stop offset=".7" stop-color="#0b1220" stop-opacity="0"/><stop offset="1" stop-color="#0b1220" stop-opacity=".55"/>
  </linearGradient>
  <radialGradient id="sun"><stop offset="0" stop-color="#ffd27a" stop-opacity=".55"/><stop offset="1" stop-color="#ffd27a" stop-opacity="0"/></radialGradient>
  <filter id="blur" x="-20%" y="-200%" width="140%" height="500%"><feGaussianBlur stdDeviation="16"/></filter>
  <filter id="txt" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="2" stdDeviation="6" flood-color="#000" flood-opacity=".45"/></filter>
  <clipPath id="frame"><rect width="{W}" height="{H}" rx="24"/></clipPath>
</defs>""",
     '<g clip-path="url(#frame)">',
     f'<image href="{uri}" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice"/>',
     # sun breathing glow
     f'<circle cx="{SUN[0]:.0f}" cy="{SUN[1]:.0f}" r="150" fill="url(#sun)"><animate attributeName="r" values="140;175;140" dur="7s" repeatCount="indefinite"/>'
     f'<animate attributeName="opacity" values=".8;1;.8" dur="7s" repeatCount="indefinite"/></circle>',
     # drifting mist over the sea of clouds
     f'<g fill="#fff4e0" opacity=".20" filter="url(#blur)">{mist}'
     f'<animateTransform attributeName="transform" type="translate" values="0 0;-90 0;0 0" dur="48s" repeatCount="indefinite"/></g>',
     f'<rect width="{W}" height="{H}" fill="url(#shade)"/><rect width="{W}" height="{H}" fill="url(#foot)"/>',
     '<g filter="url(#txt)">',
     f'<text x="90" y="232" font-family="{FONT}" font-size="22" font-weight="700" letter-spacing="6" fill="#fbbf24">DATA SCIENCE STUDENT</text>',
     f'<text x="84" y="322" font-family="{FONT}" font-size="96" font-weight="800" fill="#ffffff">Gianskie</text>',
     f'<text x="90" y="378" font-family="{FONT}" font-size="27" fill="#f1f5f9">Finding the stories in data,</text>',
     f'<text x="90" y="414" font-family="{FONT}" font-size="27" fill="#f1f5f9">and building the tools that make them useful.</text>',
     f'<text x="90" y="468" font-family="{FONT}" font-size="18" font-weight="600" letter-spacing="1" fill="#e2e8f0" fill-opacity=".85">Machine Learning  ·  AI  ·  Data Engineering</text>',
     '</g>',
     f'<text x="{W-24}" y="{H-20}" text-anchor="end" font-family="{FONT}" font-size="14" fill="#ffffff" fill-opacity=".7">{CREDIT}</text>',
     '</g></svg>']
(assets / "banner-pulag.svg").write_text("\n".join(p), encoding="utf-8")
print(f"banner: photo {nbytes//1024} KB")

# ---------- footer: thin strip of the sea of clouds ----------
FW, FH = 1800, 160
ftop = int(SH * .36)
strip = src.crop((0, ftop, SW, ftop + int(SW * FH / FW))).resize((FW, FH), Image.LANCZOS)
furi, fbytes = jpeg_uri(strip, 72)
f = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{FW}" height="{FH}" viewBox="0 0 {FW} {FH}" role="img" aria-label="Sea of clouds at Mount Pulag">',
     f'<defs><clipPath id="c"><rect width="{FW}" height="{FH}" rx="20"/></clipPath>'
     f'<filter id="b" x="-20%" y="-200%" width="140%" height="500%"><feGaussianBlur stdDeviation="14"/></filter></defs>',
     '<g clip-path="url(#c)">',
     f'<image href="{furi}" width="{FW}" height="{FH}" preserveAspectRatio="xMidYMid slice"/>',
     f'<g fill="#fff4e0" opacity=".18" filter="url(#b)">' +
     "".join(f'<ellipse cx="{x}" cy="{FH*.55 + rnd.uniform(-12, 12):.0f}" rx="{rnd.uniform(120, 200):.0f}" ry="18"/>' for x in range(-200, FW + 260, 160)) +
     '<animateTransform attributeName="transform" type="translate" values="0 0;80 0;0 0" dur="44s" repeatCount="indefinite"/></g>',
     f'<text x="{FW-20}" y="{FH-14}" text-anchor="end" font-family="{FONT}" font-size="13" fill="#ffffff" fill-opacity=".7">{CREDIT}</text>',
     '</g></svg>']
(assets / "footer-clouds.svg").write_text("\n".join(f), encoding="utf-8")
print(f"footer: photo {fbytes//1024} KB")
