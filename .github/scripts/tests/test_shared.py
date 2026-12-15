import urllib.error
from datetime import datetime, timezone

import gh_data
import projects
import theme
from conftest import assert_inside
import pytest


def test_project_of_groups_avilight():
    assert projects.project_of("Gianskie123/WIREFRAME_AVILIGHT") == "AviLight"
    assert projects.project_of("kishiagaytano/avilight") == "AviLight"


def test_project_of_skips():
    assert projects.project_of("Gianskie123/Environment-Files") is None
    assert projects.project_of("Gianskie123/Gianskie123") is None


def test_project_of_fallback():
    assert projects.project_of("Gianskie123/NewThing") == "NewThing"


def test_own_commits_skips_empty_repo(monkeypatch):
    monkeypatch.setattr(gh_data, "_own_repos", lambda u, t: ["Gianskie123/A", "Gianskie123/B"])

    def fake_pages(token, path):
        if "/A/" in path:
            raise urllib.error.HTTPError(path, 409, "Git Repository is empty", {}, None)
        return [
            {"sha": "1", "author": {"login": "Gianskie123"},
             "commit": {"author": {"date": "2026-03-01T10:00:00Z"}}},
            {"sha": "2", "author": {"login": "KaylBOOM"},
             "commit": {"author": {"date": "2026-03-02T10:00:00Z"}}},
        ]

    monkeypatch.setattr(gh_data, "_rest_pages", fake_pages)
    since = datetime(2026, 1, 1, tzinfo=timezone.utc)
    got = gh_data.own_commits("Gianskie123", "tok", since)
    assert got == [gh_data.Commit("Gianskie123/B", datetime(2026, 3, 1, 10, tzinfo=timezone.utc))]


def test_write_pair(tmp_path):
    theme.write_pair(tmp_path, "x", lambda t: f"<svg>{t['acc']}</svg>")
    assert "#f59e0b" in (tmp_path / "x-dark.svg").read_text()
    assert "#d97706" in (tmp_path / "x-light.svg").read_text()


def test_assert_inside():
    assert_inside('<line x1="10" x2="896"/>', 900)
    with pytest.raises(AssertionError):
        assert_inside('<circle cx="897"/>', 900)
    with pytest.raises(AssertionError):
        assert_inside('<polyline points="0,0 898,5"/>', 900)
