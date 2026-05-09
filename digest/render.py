from __future__ import annotations

import html
import re
from zoneinfo import ZoneInfo

from digest.models import Article


def _strip_html_tags(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text)


def _trim(text: str, max_len: int = 400) -> str:
    plain = _strip_html_tags(text).strip()
    plain = re.sub(r"\s+", " ", plain)
    if len(plain) <= max_len:
        return plain
    return plain[: max_len - 1] + "…"


def render_fallback_html(
    digest_h1: str,
    articles: list[Article],
    tz: ZoneInfo,
    *,
    days: int = 1,
) -> str:
    """无 API 时的模板：中文栏目 + 原文标题/摘要/链接。"""
    lines: list[str] = []
    lines.append(f"<h1>{html.escape(digest_h1)}</h1>")
    if days == 1:
        scope = "昨日"
    else:
        scope = f"截至昨日、最近 {days} 个自然日内"
    lines.append(
        f"<p>以下为订阅源在<strong>{scope}</strong>更新条目的摘要；摘要多为 RSS 原文语言。"
        "若已在环境变量中配置 <code>MIMO_API_KEY</code> 或 <code>ANTHROPIC_API_KEY</code>，将自动改为由模型整理的简体中文综述。</p>"
    )
    if not articles:
        lines.append("<p>该时段内暂无抓到条目（或全部未带发布日期而被跳过）。可尝试增大 <code>--days</code> 做测试。</p>")
        return "\n".join(lines)

    lines.append("<h2>条目列表</h2><ul>")
    for a in articles:
        title = html.escape(a.title)
        link = html.escape(a.link)
        src = html.escape(a.source_name)
        when = ""
        if a.published:
            local = a.published.astimezone(tz)
            when = html.escape(local.strftime("%H:%M"))
        summary = html.escape(_trim(a.summary)) if a.summary else ""
        meta = f"{src}"
        if when:
            meta += f" · {when}"
        item = f"<li><strong>{title}</strong><br/>"
        item += f"<small>{meta}</small><br/>"
        if summary:
            item += f"<span style='color:#444'>{summary}</span><br/>"
        item += f"<a href=\"{link}\">{link}</a></li>"
        lines.append(item)
    lines.append("</ul>")
    return "\n".join(lines)


def plain_text_from_html(html_body: str) -> str:
    text = _strip_html_tags(html_body)
    return re.sub(r"\n{3,}", "\n\n", text).strip()
