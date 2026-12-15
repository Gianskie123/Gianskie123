"""Trail graphic: self-contained, borderless, no stage descriptions, inside the canvas."""
import base64
import os
import re
from pathlib import Path

import pytest
from conftest import assert_inside

import build_trail

ICONS = Path(os.environ.get(
    "TRAIL_ICONS",
    "C:/Users/LOQ/AppData/Local/Temp/claude/s/573677020134/scratchpad/icons"))

if not ICONS.is_dir():
    pytest.skip("trail icons dir missing", allow_module_level=True)

THEMES = ("dark", "light")


def svg_for(theme):
    return build_trail.render(theme, ICONS)


@pytest.mark.parametrize("theme", THEMES)
def test_no_stage_descriptions(theme):
    svg = svg_for(theme)
    for text in ("Gather &amp; store", "Gather & store", "How I work", "From raw data"):
        assert text not in svg


@pytest.mark.parametrize("theme", THEMES)
def test_headline(theme):
    svg = svg_for(theme)
    assert "Numbers" in svg and "Narratives" in svg and "CORE" in svg
    assert "primary" not in svg and "web apps" not in svg
    assert 'role="img"' in svg and "aria-label=" in svg


@pytest.mark.parametrize("theme", THEMES)
def test_self_contained(theme):
    svg = svg_for(theme)
    assert not re.search(r'href="http', svg)
    assert "<script" not in svg


def test_earth_engine_visible_light():
    raw = (ICONS / "si_ee.svg").read_text(encoding="utf-8")
    assert "#ffffff" in raw.lower()  # premise: the source icon is white
    embedded = [base64.b64decode(u).decode() for u in
                re.findall(r'href="data:image/svg\+xml;base64,([^"]+)"', svg_for("light"))]
    ee = [s for s in embedded if s == raw.replace("#ffffff", "#1f2328")]
    assert ee, "recoloured Earth Engine icon not embedded"
    assert raw not in embedded


@pytest.mark.parametrize("theme", THEMES)
def test_inside(theme):
    svg = svg_for(theme)
    # contour lines and the ridge are deliberately full-bleed (reach x=960); check the rest
    svg = re.sub(r"<path\b[^>]*\bd=\"[^\"]*(?<!\d)960(?!\d)[^\"]*\"[^>]*(?:/>|>.*?</path>)", "", svg, flags=re.S)
    assert_inside(svg, 960)
