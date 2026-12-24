import json
import os
import re
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("PROFILE_USER", "ezzImStep")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
SVG_PATH = Path("profile.svg")


def api_get(url: str) -> tuple[object, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-svg-updater",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        link = resp.headers.get("Link", "")
        data = json.loads(resp.read().decode("utf-8"))
        return data, link


def parse_last_page(link: str, fallback_len: int) -> int:
    match = re.search(r'[?&]page=(\d+)[^>]*>;\s*rel="last"', link)
    return int(match.group(1)) if match else fallback_len


def fetch_counts() -> tuple[int, int]:
    user, _ = api_get(f"https://api.github.com/users/{USERNAME}")
    public_repos = int(user["public_repos"])
    starred, link = api_get(f"https://api.github.com/users/{USERNAME}/starred?per_page=1")
    starred_count = parse_last_page(link, len(starred))
    return public_repos, starred_count


def replace_stat(svg: str, element_id: str, value: int, label_singular: str, label_plural: str) -> str:
    pattern = rf'(<text id="{re.escape(element_id)}"[^>]*>)(\d+)(</text>)'
    updated, count = re.subn(pattern, rf"\g<1>{value}\g<3>", svg, count=1)
    if count != 1:
        raise ValueError(f"missing element id={element_id} in {SVG_PATH}")
    label = label_singular if value == 1 else label_plural
    updated = re.sub(
        rf'(<text id="{re.escape(element_id)}"[^>]*>\d+</text>\s*<text[^>]*>)[^<]+(</text>)',
        rf"\g<1>{label}\g<2>",
        updated,
        count=1,
    )
    return updated


def main() -> None:
    public_repos, starred_count = fetch_counts()
    original = SVG_PATH.read_text(encoding="utf-8")
    updated = replace_stat(original, "public-repos", public_repos, "public repo", "public repos")
    updated = replace_stat(updated, "starred-repos", starred_count, "starred repo", "starred repos")
    if updated != original:
        SVG_PATH.write_text(updated, encoding="utf-8")
        print(f"updated {SVG_PATH}: repos={public_repos}, stars={starred_count}")
    else:
        print(f"no change: repos={public_repos}, stars={starred_count}")


if __name__ == "__main__":
    main()
