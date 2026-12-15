import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone

import year_chart
from conftest import assert_inside
from gh_data import Commit
from theme import THEMES

START = date(2025, 12, 14)   # a Sunday
WEEKS = [(START + timedelta(weeks=i), 3 + i % 5) for i in range(52)]
DARK = THEMES["dark"]


def _labels(svg):
    return re.findall(r'font-weight="600"[^>]*>([^<]*)</text>', svg)


def test_manila_date():
    c = Commit("Gianskie123/SellerWise", datetime(2026, 3, 1, 17, 30, tzinfo=timezone.utc))
    assert year_chart.lanes_from([c], []) == {"SellerWise": {date(2026, 3, 2): 1}}


def test_lanes_merge_own_and_others():
    c = Commit("Gianskie123/WIREFRAME_AVILIGHT", datetime(2026, 1, 5, 4, 0, tzinfo=timezone.utc))
    got = year_chart.lanes_from([c], [("kishiagaytano/avilight", date(2026, 1, 5), 4)])
    assert got == {"AviLight": {date(2026, 1, 5): 5}}


def test_lanes_clip_to_window():
    lanes = {"Old": {date(2025, 1, 1): 3},
             "Straddle": {date(2025, 1, 1): 3, date(2026, 2, 1): 2}}
    svg = year_chart.render(10, WEEKS, lanes, DARK)
    assert "Old" not in _labels(svg)
    assert _labels(svg).count("Straddle") == 1
    assert svg.count("<circle") == 1


def test_lane_order():
    lanes = {"Zed": {date(2026, 6, 1): 1}, "Alpha": {date(2026, 9, 1): 1}, "Mid": {date(2026, 1, 1): 1}}
    assert _labels(year_chart.render(10, WEEKS, lanes, DARK)) == ["Mid", "Zed", "Alpha"]


def test_no_milestone_labels():
    lanes = {"AviLight": {date(2026, 1, 1): 2}}
    svg = year_chart.render(10, WEEKS, lanes, DARK)
    assert "AviLight thesis" not in svg
    assert _labels(svg) == ["AviLight"]


def test_zero_year():
    ET.fromstring(year_chart.render(0, [(START + timedelta(weeks=i), 0) for i in range(52)], {}, DARK))


def test_inside():
    last = WEEKS[-1][0] + timedelta(days=6)
    svg = year_chart.render(99, WEEKS, {"NASA Space Apps": {last: 5}}, THEMES["light"])
    ET.fromstring(svg)
    assert_inside(svg, 900)
