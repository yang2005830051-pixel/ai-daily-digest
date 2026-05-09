from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from digest.models import Article


def filter_published_in_window(
    articles: list[Article],
    tz: ZoneInfo,
    start: datetime,
    end: datetime,
) -> list[Article]:
    out: list[Article] = []
    for a in articles:
        if a.published is None:
            continue
        local = a.published.astimezone(tz)
        if start <= local <= end:
            out.append(a)
    return out
