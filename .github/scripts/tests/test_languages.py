import re

from conftest import assert_inside
from languages_chart import count_projects, render
from theme import THEMES

DARK = THEMES["dark"]


def test_grouped_repos_count_once():
    langs = {f"Gianskie123/{n}": {"Python": 100}
             for n in ("avilight_local_version", "FINAL-VERSION_Avilight", "WIREFRAME_AVILIGHT")}
    n, counts = count_projects(langs)
    assert n == 1
    assert counts["Python"] == 1


def test_notebook_is_python():
    n, counts = count_projects({"Gianskie123/nb": {"Jupyter Notebook": 1000}})
    assert n == 1
    assert counts["Python"] == 1


def test_threshold():
    below = {"Gianskie123/a": {"Python": 96, "PHP": 4}}
    above = {"Gianskie123/a": {"Python": 94, "PHP": 6}}
    assert count_projects(below)[1].get("PHP", 0) == 0
    assert count_projects(above)[1]["PHP"] == 1


def test_grouped_repos_summed_before_threshold():
    langs = {"Gianskie123/avilight_local_version": {"Python": 97, "PHP": 3},
             "Gianskie123/WIREFRAME_AVILIGHT": {"Python": 91, "PHP": 9}}
    # combined PHP = 12/200 = 6%
    assert count_projects(langs)[1]["PHP"] == 1


def test_empty_repos_are_not_projects():
    n, _ = count_projects({"Gianskie123/a": {}, "Gianskie123/b": {"PHP": 5}})
    assert n == 1


def test_squares():
    svg = render(8, {"Python": 6, "TypeScript": 2, "JavaScript": 2, "PHP": 2}, DARK)
    rects = re.findall(r'<rect [^>]*fill="(#[0-9a-f]+)"', svg)
    assert len(rects) == 8 * 4
    assert rects.count("#f59e0b") == 6 + 2 + 2 + 2
    python_row = svg.split(">Python<")[1].split(">TypeScript<")[0]
    assert python_row.count('fill="#f59e0b"') == 6
    assert 'role="img"' in svg and "Python 6 of 8" in svg


def test_rows_sorted_and_zero_omitted():
    svg = render(3, {"Python": 1, "TypeScript": 3, "JavaScript": 0, "PHP": 1}, DARK)
    assert "JavaScript" not in svg
    assert svg.index(">TypeScript<") < svg.index(">Python<") < svg.index(">PHP<")


def test_inside():
    assert_inside(render(8, {"Python": 6, "TypeScript": 2, "JavaScript": 2, "PHP": 2}, DARK), 440)


def test_inside_many_projects():
    for n in (11, 14, 20):
        svg = render(n, {"Python": n, "TypeScript": 3, "JavaScript": 0, "PHP": 1}, DARK)
        assert_inside(svg, 440)
        count_xs = [float(x) for x in re.findall(r'<text x="([\d.]+)"[^>]*font-weight="700"[^>]*>\d+</text>', svg)]
        assert count_xs and all(x + 20 <= 436 for x in count_xs)
