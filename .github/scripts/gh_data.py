"""GitHub data access shared by the chart scripts (stdlib only).

Token and username come from the caller (scripts read GITHUB_TOKEN, USERNAME).
Repos in projects.SKIP are never requested: Environment-Files holds secrets.
"""
import json
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from typing import NamedTuple

from projects import SKIP

API = "https://api.github.com"


class Commit(NamedTuple):
    repo: str          # full name, "owner/name"
    when: datetime     # UTC-aware


def _request(token, url, data=None):
    headers = {"Authorization": f"bearer {token}", "Accept": "application/vnd.github+json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    return urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=30)


def _gql(token, query, variables):
    body = json.dumps({"query": query, "variables": variables}).encode()
    out = json.load(_request(token, f"{API}/graphql", body))
    if "errors" in out:
        raise RuntimeError(out["errors"])
    return out["data"]


def _rest_pages(token, path):
    """All items of a paginated REST list, following Link rel="next"."""
    url = f"{API}{path}"
    items = []
    while url:
        resp = _request(token, url)
        items += json.load(resp)
        match = re.search(r'<([^>]+)>;\s*rel="next"', resp.headers.get("Link") or "")
        url = match.group(1) if match else None
    return items


def _own_repos(user, token):
    """Own, non-fork repos minus the skipped ones: full name -> is private."""
    repos = _rest_pages(token, "/user/repos?affiliation=owner&per_page=100")
    return {r["full_name"]: bool(r.get("private")) for r in repos
            if r["owner"]["login"] == user and not r["fork"] and r["name"] not in SKIP}


def private_repos(user, token) -> set[str]:
    """Full names of own private repos (charts must not publish unmapped ones by name)."""
    return {name for name, private in _own_repos(user, token).items() if private}


def contribution_weeks(user, token):
    """(total contributions, last 52 weeks as (week start, count))."""
    q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
           totalContributions weeks{firstDay contributionDays{contributionCount}}}}}}"""
    cal = _gql(token, q, {"u": user})["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [(date.fromisoformat(w["firstDay"]), sum(d["contributionCount"] for d in w["contributionDays"]))
             for w in cal["weeks"]][-52:]
    return cal["totalContributions"], weeks


def own_commits(user, token, since):
    """Commits by `user` in own repos since `since`, deduped by sha."""
    stamp = since.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    seen, out = set(), []
    for repo in _own_repos(user, token):
        try:
            commits = _rest_pages(token, f"/repos/{repo}/commits?since={stamp}&per_page=100")
        except urllib.error.HTTPError as e:
            if e.code in (404, 409):          # gone, or empty repository
                continue
            raise
        for c in commits:
            if (c.get("author") or {}).get("login") != user or c["sha"] in seen:
                continue
            seen.add(c["sha"])
            when = datetime.fromisoformat(c["commit"]["author"]["date"].replace("Z", "+00:00"))
            out.append(Commit(repo, when.astimezone(timezone.utc)))
    return out


def others_commit_days(user, token):
    """(repo full name, day, commits, is private) for repos not owned by `user`."""
    q = """query($u:String!){user(login:$u){contributionsCollection{commitContributionsByRepository(maxRepositories:100){
           repository{nameWithOwner isPrivate owner{login}} contributions(first:100){nodes{occurredAt commitCount}}}}}}"""
    repos = _gql(token, q, {"u": user})["user"]["contributionsCollection"]["commitContributionsByRepository"]
    return [(r["repository"]["nameWithOwner"], date.fromisoformat(n["occurredAt"][:10]), n["commitCount"],
             bool(r["repository"]["isPrivate"]))
            for r in repos if r["repository"]["owner"]["login"] != user
            for n in r["contributions"]["nodes"]]


def repo_languages(user, token):
    """full name -> {language: bytes} for own non-fork repos."""
    out = {}
    for repo in _own_repos(user, token):
        resp = _request(token, f"{API}/repos/{repo}/languages")
        out[repo] = json.load(resp)
    return out
