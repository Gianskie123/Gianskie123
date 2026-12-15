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
    got = year_chart.lanes_from([c], [("kishiagaytano/avilight", date(2026, 1, 5), 4, False)])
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


def _commit(repo):
    return Commit(repo, datetime(2026, 3, 1, 4, 0, tzinfo=timezone.utc))


def test_unmapped_private_is_not_named():
    got = year_chart.lanes_from([_commit("Gianskie123/secret-thing")], [], {"Gianskie123/secret-thing"})
    assert list(got) == ["Private project"]


def test_unmapped_public_keeps_name():
    assert list(year_chart.lanes_from([_commit("Gianskie123/open-thing")], [])) == ["open-thing"]


def test_mapped_private_keeps_label():
    got = year_chart.lanes_from([_commit("Gianskie123/SellerWise")], [], {"Gianskie123/SellerWise"})
    assert list(got) == ["SellerWise"]


def test_others_private_flag():
    rows = [("someone/hidden", date(2026, 1, 5), 2, True), ("someone/shown", date(2026, 1, 6), 1, False),
            ("kishiagaytano/avilight", date(2026, 1, 7), 1, True)]
    assert set(year_chart.lanes_from([], rows)) == {"Private project", "shown", "AviLight"}


def test_lane_cap_keeps_busiest_in_chronological_order():
    lanes = {f"P{i:02d}": {date(2026, 1, 1) + timedelta(days=i * 3 + k): 1 for k in range(i + 1)} for i in range(15)}
    got = _labels(year_chart.render(10, WEEKS, lanes, DARK))
    assert got == [f"P{i:02d}" for i in range(3, 15)]


def test_long_label_truncated():
    got = _labels(year_chart.render(10, WEEKS, {"A very long project name": {date(2026, 1, 1): 1}}, DARK))
    assert got == ["A very long pr…"]


def test_late_month_label_omitted():
    # the window's last 3 days (Jan 1-3) start a month: its label would run past the edge
    weeks = [(date(2026, 12, 28) + timedelta(weeks=i - 51), 1) for i in range(52)]
    assert weeks[-1][0] + timedelta(days=6) == date(2027, 1, 3)
    svg = year_chart.render(10, weeks, {}, DARK)
    months = re.findall(r'font-size="11" fill="#8b949e">([A-Z][a-z]{2})</text>', svg)
    assert "Jan" not in months[-1:] and "Dec" in months
    assert_inside(svg, 900)


def test_root_aria_label():
    svg = year_chart.render(123, WEEKS, {}, DARK)
    assert 'role="img" aria-label="123 contributions in the last 12 months"' in svg


def test_tie_break_by_name():
    lanes = {"Zed": {date(2026, 6, 1): 1}, "Alpha": {date(2026, 6, 1): 1}}
    assert _labels(year_chart.render(10, WEEKS, lanes, DARK)) == ["Alpha", "Zed"]


def test_load_missing_lanes(tmp_path):
    assert year_chart._load_lanes(tmp_path / "nope.json") == {}


def test_lanes_round_trip(tmp_path):
    lanes = {"A": {date(2026, 1, 2): 3, date(2026, 1, 1): 1}, "B": {date(2026, 5, 5): 2}}
    path = tmp_path / "sub" / "lanes.json"
    year_chart._save_lanes(path, lanes)
    assert year_chart._load_lanes(path) == lanes
