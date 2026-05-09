#!/usr/bin/env python3
"""生成昨日 AI 相关 RSS 摘要，并发邮件到 163（或其它 SMTP）。"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from digest.config_load import load_feeds
from digest.dates import build_digest_h1, digest_window, format_digest_period, get_timezone
from digest.filters import filter_published_in_window
from digest.mail import send_html_email
from digest.rss import collect_all, dedupe_by_link
from digest.summarize import render_summary_or_fallback


def _env_truthy(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Daily AI digest email")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path(__file__).resolve().parent / "config" / "sources.yaml",
        help="Path to sources.yaml",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=1,
        metavar="N",
        help="统计窗口：从「今天 − N 天」的 0 点起至「昨天」结束（默认 1=仅昨天）。首次测试可用 7",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Do not send email; print HTML to stdout",
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    if args.days < 1:
        logging.error("--days must be >= 1")
        return 2

    load_dotenv()
    _setup_logging(args.verbose)

    tz_name = os.environ.get("DIGEST_TIMEZONE", "Asia/Shanghai").strip()
    tz = get_timezone(tz_name)
    y_start, y_end = digest_window(tz, args.days)
    period = format_digest_period(y_start, y_end, args.days)
    digest_h1 = build_digest_h1(period, args.days)

    feeds = load_feeds(args.config)
    if not feeds:
        logging.error("No feeds in %s", args.config)
        return 2

    logging.info("Collecting feeds (%d sources)…", len(feeds))
    raw = collect_all(feeds)
    logging.info("Total entries fetched: %d", len(raw))

    filtered = filter_published_in_window(raw, tz, y_start, y_end)
    logging.info(
        "Entries in window [%s .. %s] %s: %d",
        y_start,
        y_end,
        tz_name,
        len(filtered),
    )

    unique = dedupe_by_link(filtered)
    logging.info("After dedupe: %d", len(unique))

    html_body, used_llm = render_summary_or_fallback(digest_h1, unique, tz, days=args.days)

    require_llm = _env_truthy("DIGEST_REQUIRE_CLAUDE")
    if require_llm and unique and not used_llm:
        logging.error(
            "DIGEST_REQUIRE_CLAUDE is set but no LLM summary was produced (configure MIMO_API_KEY "
            "or ANTHROPIC_API_KEY, or fix API errors). Unset DIGEST_REQUIRE_CLAUDE to allow RSS-only email."
        )
        return 3

    if args.days == 1:
        subject = f"AI 每日简报 · {period}（昨日）"
    else:
        subject = f"AI 每日简报 · 近{args.days}日 · {period}"
    if used_llm:
        subject = f"{subject} · 中文小结"

    if args.dry_run:
        print(html_body)
        return 0

    smtp_host = os.environ.get("SMTP_HOST", "").strip()
    smtp_port = int(os.environ.get("SMTP_PORT", "465"))
    smtp_user = os.environ.get("SMTP_USER", "").strip()
    smtp_password = os.environ.get("SMTP_PASSWORD", "").strip()
    mail_from = os.environ.get("MAIL_FROM", smtp_user).strip()
    mail_to = os.environ.get("MAIL_TO", smtp_user).strip()

    if not all([smtp_host, smtp_user, smtp_password, mail_to]):
        logging.error(
            "Missing SMTP env vars. Need SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, MAIL_TO "
            "(see .env.example). Or use --dry-run."
        )
        return 1

    send_html_email(
        subject=subject,
        html_body=html_body,
        smtp_host=smtp_host,
        smtp_port=smtp_port,
        smtp_user=smtp_user,
        smtp_password=smtp_password,
        mail_from=mail_from,
        mail_to=mail_to,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
