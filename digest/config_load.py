from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def load_feeds(path: Path) -> list[tuple[str, str]]:
    data: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    feeds_raw = data.get("feeds") or []
    feeds: list[tuple[str, str]] = []
    for item in feeds_raw:
        name = (item.get("name") or "unknown").strip()
        url = (item.get("url") or "").strip()
        if url:
            feeds.append((name, url))
    return feeds
