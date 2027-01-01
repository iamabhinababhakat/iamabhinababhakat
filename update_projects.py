"""Rebuild the projects table in README.md from this account's public repos."""

import json
import os
import urllib.request
from pathlib import Path

START, END = "<!-- PROJECTS:START -->", "<!-- PROJECTS:END -->"
README = Path(__file__).parent / "README.md"


def fetch_repos(owner: str, token: str = "") -> list[dict]:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": owner}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    repos, page = [], 1
    while True:
        url = f"https://api.github.com/users/{owner}/repos?per_page=100&page={page}"
        request = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(request, timeout=30) as response:
            batch = json.load(response)
        repos += batch
        if len(batch) < 100:
            return repos
        page += 1


def build_table(repos: list[dict], owner: str) -> str:
    """List original repos, newest first. Forks and archived repos are left out."""
    shown = [
        repo for repo in repos
        if not (repo["fork"] or repo["archived"] or repo["private"])
        and repo["name"].lower() != owner.lower()
    ]
    shown.sort(key=lambda repo: repo["created_at"], reverse=True)
    lines = ["| Project | About | Language |", "| --- | --- | --- |"]
    for repo in shown:
        about = " ".join((repo["description"] or "").split()).replace("|", "\\|")
        language = repo["language"] or ""
        lines.append(f"| [{repo['name']}]({repo['html_url']}) | {about} | {language} |")
    return "\n".join(lines)


def replace_table(readme: str, table: str) -> str:
    before, rest = readme.split(START, 1)
    _, after = rest.split(END, 1)
    return f"{before}{START}\n{table}\n{END}{after}"


if __name__ == "__main__":
    account = os.environ["GITHUB_REPOSITORY_OWNER"]
    found = fetch_repos(account, os.getenv("GITHUB_TOKEN", ""))
    text = README.read_text(encoding="utf-8")
    README.write_text(replace_table(text, build_table(found, account)), encoding="utf-8")
