"""Rewrite the "Recently pushed" block in README.md from the GitHub API."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone

USER = "Shantil-K"
COUNT = 6
SKIP = {USER}  # the profile repo itself

req = urllib.request.Request(
    f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed&type=owner",
    headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-readme-updater"},
)
token = os.environ.get("GITHUB_TOKEN")
if token:
    req.add_header("Authorization", f"Bearer {token}")

with urllib.request.urlopen(req) as resp:
    repos = json.load(resp)

repos = [r for r in repos if not r["fork"] and not r["private"] and r["name"] not in SKIP]
repos.sort(key=lambda r: r["pushed_at"], reverse=True)

now = datetime.now(timezone.utc)


def ago(ts: str) -> str:
    days = (now - datetime.fromisoformat(ts.replace("Z", "+00:00"))).days
    if days <= 0:
        return "today"
    if days == 1:
        return "yesterday"
    if days < 30:
        return f"{days} days ago"
    months = days // 30
    return f"{months} month{'s' if months > 1 else ''} ago"


lines = []
for r in repos[:COUNT]:
    desc = (r["description"] or "").strip().replace("|", "/")
    if len(desc) > 110:
        desc = desc[:107].rstrip() + "..."
    lang = f" `{r['language']}`" if r["language"] else ""
    lines.append(f"- **[{r['name']}]({r['html_url']})**{lang}: {desc} <sub>({ago(r['pushed_at'])})</sub>")

block = "<!-- RECENT:START -->\n" + "\n".join(lines) + "\n<!-- RECENT:END -->"

with open("README.md", encoding="utf-8") as f:
    readme = f.read()

new = re.sub(r"<!-- RECENT:START -->.*?<!-- RECENT:END -->", block, readme, flags=re.S)

if new != readme:
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(new)
    print("README updated")
else:
    print("No change")
