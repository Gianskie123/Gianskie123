from collections import Counter
from datetime import datetime, timezone
from xml.etree import ElementTree

from conftest import assert_inside
from commit_times import grid, render
from gh_data import Commit
from theme import THEMES


def commit(iso):
    return Commit("o/r", datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(timezone.utc))


def test_manila_shift():
    # 17:30 UTC Sunday is 01:30 Monday in Manila
    assert list(grid([commit("2026-03-01T17:30:00Z")])) == [(0, 1)]


def test_counts():
    g = grid([commit("2026-03-01T17:05:00Z"), commit("2026-03-08T17:55:00Z")])
    assert g[(0, 1)] == 2


def test_empty():
    svg = render(0, Counter(), THEMES["dark"])
    ElementTree.fromstring(svg)


def test_inside():
    g = grid([commit("2026-03-01T17:30:00Z"), commit("2026-03-04T12:00:00Z")])
    for t in THEMES.values():
        svg = render(2, g, t)
        ElementTree.fromstring(svg)
        assert_inside(svg, 440)
        assert 'role="img"' in svg and "When I commit: 2 commits" in svg


def test_busiest_lists_hours_individually():
    # Manila hours 20, 21, 22 (UTC 12, 13, 14), the busiest three
    cs = [commit(f"2026-03-04T{h:02d}:00:00Z") for h in (12, 12, 13, 13, 14, 14, 3)]
    svg = render(len(cs), grid(cs), THEMES["dark"])
    assert "busiest 8pm, 9pm and 10pm Manila time" in svg


def test_singular_commit():
    svg = render(1, grid([commit("2026-03-04T12:00:00Z")]), THEMES["dark"])
    assert "When I commit: 1 commit," in svg and "· 1 commit, Manila" in svg
    assert "1 commits" not in svg
