"""Read public account statistics for the profile card."""

import json
import os
from datetime import date
from urllib.request import Request, urlopen


def _get(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "ruanyudi-profile"}
    if token := os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    request = Request("https://api.github.com/users/ruanyudi" + path, headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_stats():
    profile = _get("")
    joined = date.fromisoformat(profile["created_at"][:10])
    stars = 0
    page = 1
    while True:
        repos = _get(f"/repos?type=owner&per_page=100&page={page}")
        stars += sum(r["stargazers_count"] for r in repos if not r["fork"] and not r["private"])
        if len(repos) < 100:
            break
        page += 1

    return {
        "repos": profile["public_repos"],
        "stars": stars,
        "followers": profile["followers"],
        "since": joined.strftime("%b %Y"),
    }
