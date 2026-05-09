from __future__ import annotations

import logging
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Iterable
from urllib.parse import urlsplit, urlunsplit

import feedparser

from digest.models import Article

logger = logging.getLogger(__name__)


def _normalize_link(link: str) -> str:
    parts = urlsplit(link.strip())
    # Strip fragment for dedup
    return urlunsplit((parts.scheme, parts.netloc, parts.path, parts.query, ""))


def _parse_pub_date(entry: feedparser.FeedParserDict) -> datetime | None:
    raw = entry.get("published") or entry.get("updated")
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if parsed:
        try:
            dt = datetime(*parsed[:6], tzinfo=timezone.utc)
            return dt
        except (TypeError, ValueError):
            pass
    if raw:
        try:
            dt = parsedate_to_datetime(raw)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except (TypeError, ValueError, OverflowError):
            pass
    return None


def fetch_feed(feed_name: str, url: str) -> list[Article]:
    parsed = feedparser.parse(url)
    if getattr(parsed, "bozo", False) and not parsed.entries:
        logger.warning("Feed parse issue for %s (%s): %s", feed_name, url, getattr(parsed, "bozo_exception", ""))

    out: list[Article] = []
    for entry in parsed.entries:
        title = (entry.get("title") or "").strip() or "(无标题)"
        link = (entry.get("link") or "").strip()
        if not link:
            continue
        summary = (entry.get("summary") or entry.get("description") or "").strip()
        published = _parse_pub_date(entry)
        out.append(
            Article(
                title=title,
                link=_normalize_link(link),
                summary=summary,
                published=published,
                source_name=feed_name,
            )
        )
    return out


def collect_all(feeds: Iterable[tuple[str, str]]) -> list[Article]:
    articles: list[Article] = []
    for name, url in feeds:
        try:
            articles.extend(fetch_feed(name, url))
        except Exception:
            logger.exception("Failed to fetch feed %s (%s)", name, url)
    return articles


def dedupe_by_link(articles: list[Article]) -> list[Article]:
    seen: set[str] = set()
    unique: list[Article] = []
    def _ts(a: Article) -> float:
        if a.published:
            return a.published.timestamp()
        return 0.0

    for a in sorted(articles, key=_ts, reverse=True):
        if a.link in seen:
            continue
        seen.add(a.link)
        unique.append(a)
    return unique
