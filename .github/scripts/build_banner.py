"""Builds the Mt Pulag cinemagraph banner and the footer strip from a photo.

The banner is a cinemagraph: the real photo is the base layer and only the
sea of clouds moves (drifting left to right, a seamless 80 s loop). Everything
else (ridges, sun, grass) stays pixel-identical, so it still reads as a photo.
How: a soft mask selects the bright, low-saturation cloud pixels; a mirrored
tile of clean cloud texture slides under that mask.

Photo: "Mount Pulag 2.jpg" by SoproniOli713, CC BY-SA 4.0
https://commons.wikimedia.org/wiki/File:Mount_Pulag_2.jpg
The banner and footer are adaptations and are shared under CC BY-SA 4.0.

Usage: python build_banner.py <photo.jpg> <assets_dir>  (needs Pillow)
"""
import base64, io, pathlib, random, sys
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

photo, assets = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
src = Image.open(photo).convert("RGB")
SW, SH = src.size                                  # 3840 x 2161
FONT = "'Segoe UI', -apple-system, Helvetica, Arial, sans-serif"
CREDIT = "Photo: SoproniOli713 · CC BY-SA 4.0"

def jpeg_uri(im, q):
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=q, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(), len(buf.getvalue())

# ---------- banner: cinemagraph, only the sea of clouds moves ----------
W, H = 1800, 600
PERIOD = 1400                                      # tile shift = two mirrored 700 px patches
top = int(SH * .225)
crop = src.crop((0, top, SW, top + SW // 3)).resize((W, H), Image.LANCZOS)
crop = ImageEnhance.Contrast(crop).enhance(1.05)
sy = lambda y_src: (y_src - top) * H / (SW // 3)   # source y -> banner y
SUN = (int(2503 * W / SW), int(sy(760)))

# cloud mask: bright, low-saturation pixels in the cloud band, minus the sun
_, s_ch, v_ch = crop.convert("HSV").split()
bright = v_ch.point(lambda x: 255 if x > 62 else 0)
grey = s_ch.point(lambda x: 255 if x < 125 else 0)
mask = ImageChops.multiply(bright, grey)
band = Image.new("L", (W, H), 0)
ImageDraw.Draw(band).rectangle((0, int(sy(800)), W, int(sy(1120))), fill=255)   # sea-of-clouds rows
mask = ImageChops.multiply(mask, band.filter(ImageFilter.GaussianBlur(25)))
sun = Image.new("L", (W, H), 255)
ImageDraw.Draw(sun).ellipse((SUN[0] - 130, SUN[1] - 110, SUN[0] + 130, SUN[1] + 110), fill=0)
mask = ImageChops.multiply(mask, sun.filter(ImageFilter.GaussianBlur(30)))
mask = (mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9))
            .filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(7)))

# moving texture: a clean patch of cloud, mirrored side by side so the loop is seamless
y0, y1 = int(sy(780)), int(sy(1140))
patch = crop.crop((300, 125, 1000, 265)).resize((700, y1 - y0), Image.LANCZOS)
tile = Image.new("RGB", (W + PERIOD, y1 - y0))
for n, x in enumerate(range(0, W + PERIOD, 700)):
    tile.paste(patch if n % 2 == 0 else ImageOps.mirror(patch), (x, 0))

def data_uri(im, fmt="JPEG", q=80):
    buf = io.BytesIO()
    im.save(buf, fmt, **({"quality": q, "optimize": True} if fmt == "JPEG" else {"optimize": True}))
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(buf.getvalue()).decode(), len(buf.getvalue())

base_uri, n_base = data_uri(crop)
tile_uri, n_tile = data_uri(tile)
mask_uri, n_mask = data_uri(mask, "PNG")
banner = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Gianskie, Data Science Student. Sunrise over the sea of clouds at Mount Pulag.">
<defs>
  <mask id="clouds" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">
    <image href="{mask_uri}" width="{W}" height="{H}"/>
  </mask>
  <linearGradient id="shade" x1="0" x2="1"><stop offset="0" stop-color="#0b1220" stop-opacity=".6"/><stop offset=".35" stop-color="#0b1220" stop-opacity="0"/></linearGradient>
  <filter id="txt"><feDropShadow dx="0" dy="2" stdDeviation="6" flood-color="#000" flood-opacity=".5"/></filter>
  <clipPath id="frame"><rect width="{W}" height="{H}" rx="24"/></clipPath>
</defs>
<g clip-path="url(#frame)">
  <image href="{base_uri}" width="{W}" height="{H}"/>
  <g mask="url(#clouds)">
    <image href="{tile_uri}" x="0" y="{y0}" width="{W + PERIOD}" height="{y1 - y0}">
      <animateTransform attributeName="transform" type="translate" values="-{PERIOD} 0;0 0" dur="80s" repeatCount="indefinite"/>
    </image>
  </g>
  <rect width="{W}" height="{H}" fill="url(#shade)"/>
  <g filter="url(#txt)">
    <text x="84" y="300" font-family="{FONT}" font-size="104" font-weight="800" fill="#fff">Gianskie</text>
    <text x="90" y="350" font-family="{FONT}" font-size="22" font-weight="700" letter-spacing="6" fill="#fbbf24">DATA SCIENCE STUDENT</text>
  </g>
  <text x="{W-24}" y="{H-20}" text-anchor="end" font-family="{FONT}" font-size="14" fill="#ffffff" fill-opacity=".7">{CREDIT}</text>
</g></svg>'''
(assets / "banner-pulag.svg").write_text(banner, encoding="utf-8")
print(f"banner: base {n_base//1024} KB, clouds {n_tile//1024} KB, mask {n_mask//1024} KB -> {len(banner)//1024} KB")

# The footer's mist positions come from this seeded stream; replay the draws the old
# banner mist consumed so footer-clouds.svg stays byte-identical.
rnd = random.Random(11)
for _ in range(-200, W + 260, 150):
    rnd.uniform(-18, 18); rnd.uniform(120, 220); rnd.uniform(14, 26)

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
