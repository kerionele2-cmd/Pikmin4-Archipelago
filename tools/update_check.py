"""Lightweight GitHub release version checker for Pikmin 4 Launcher."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request

LAUNCHER_VERSION = "0.1.0-beta.15"
RELEASES_API_URL = "https://api.github.com/repos/kerionele2-cmd/Pikmin4-Archipelago/releases?per_page=10"
RELEASES_PAGE_URL = "https://github.com/kerionele2-cmd/Pikmin4-Archipelago/releases"

_VER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:-([a-z]+)\.?(\d+)?)?$", re.IGNORECASE)
_STAGE_ORDER = {"alpha": 0, "beta": 1, "rc": 2}


def parse_version_key(tag: str) -> tuple[int, int, int, int, int, int] | None:
    """Return a sortable key for tags like v0.1.0-beta.14 < v0.1.0-rc.1 < v0.1.0."""
    text = str(tag or "").strip()
    m = _VER_RE.match(text)
    if not m:
        return None
    major, minor, patch = int(m.group(1)), int(m.group(2)), int(m.group(3))
    stage = m.group(4)
    if not stage:
        return (major, minor, patch, 1, 0, 0)
    stage_rank = _STAGE_ORDER.get(stage.lower(), 0)
    pre_num = int(m.group(5)) if m.group(5) is not None else 0
    return (major, minor, patch, 0, stage_rank, pre_num)


def is_newer_tag(candidate_tag: str, current_version: str = LAUNCHER_VERSION) -> bool:
    cand = parse_version_key(candidate_tag)
    cur = parse_version_key(current_version)
    if cand is None or cur is None:
        return False
    return cand > cur


def check_launcher_update(current_version: str = LAUNCHER_VERSION, timeout: float = 4.0) -> dict | None:
    """Return {'tag', 'url', 'name'} if a newer release exists on GitHub, else None."""
    req = urllib.request.Request(
        RELEASES_API_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"Pikmin4-Archipelago-Launcher/{current_version}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            releases = json.loads(resp.read().decode("utf-8"))
    except (OSError, urllib.error.URLError, ValueError, TimeoutError):
        return None
    if not isinstance(releases, list):
        return None
    best: tuple[tuple[int, int, int, int, int, int], dict] | None = None
    for rel in releases:
        if not isinstance(rel, dict) or rel.get("draft"):
            continue
        tag = str(rel.get("tag_name") or "").strip()
        key = parse_version_key(tag)
        if key is None or not is_newer_tag(tag, current_version):
            continue
        url = str(rel.get("html_url") or "").strip()
        if not url.startswith("https://github.com/"):
            url = RELEASES_PAGE_URL
        info = {"tag": tag, "url": url, "name": str(rel.get("name") or tag).strip()}
        if best is None or key > best[0]:
            best = (key, info)
    return best[1] if best is not None else None
