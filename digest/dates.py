from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


def get_timezone(name: str) -> ZoneInfo:
    return ZoneInfo(name)


def digest_window(tz: ZoneInfo, days: int = 1) -> tuple[datetime, datetime]:
    """Time range in `tz`: from start of (today − days) through end of yesterday, inclusive.

    `days=1` → only calendar yesterday.
    """
    if days < 1:
        raise ValueError("days must be >= 1")
    now = datetime.now(tz)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    yesterday_end = today_start - timedelta(microseconds=1)
    start = today_start - timedelta(days=days)
    return start, yesterday_end


def format_digest_period(start: datetime, end: datetime, days: int) -> str:
    if days == 1:
        return start.strftime("%Y-%m-%d")
    return f"{start.strftime('%Y-%m-%d')} ~ {end.strftime('%Y-%m-%d')}"


def build_digest_h1(period: str, days: int) -> str:
    if days == 1:
        return f"AI 每日简报 · {period}（昨日）"
    return f"AI 每日简报 · {period}（截至昨日，近 {days} 日）"
