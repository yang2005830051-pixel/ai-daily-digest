from __future__ import annotations

import logging
import os
import re
from zoneinfo import ZoneInfo

from digest.models import Article

logger = logging.getLogger(__name__)


def _trim(text: str, max_len: int = 600) -> str:
    plain = re.sub(r"<[^>]+>", "", text).strip()
    plain = re.sub(r"\s+", " ", plain)
    if len(plain) <= max_len:
        return plain
    return plain[: max_len - 1] + "…"


def build_digest_context(articles: list[Article], tz: ZoneInfo) -> str:
    blocks: list[str] = []
    for i, a in enumerate(articles, 1):
        when = ""
        if a.published:
            when = a.published.astimezone(tz).strftime("%Y-%m-%d %H:%M %Z")
        blocks.append(
            f"[{i}] 来源: {a.source_name}\n"
            f"标题: {a.title}\n"
            f"链接: {a.link}\n"
            f"时间: {when or '未知'}\n"
            f"摘要: {_trim(a.summary) if a.summary else '（无）'}\n"
        )
    return "\n".join(blocks)


def build_summary_user_prompt(
    digest_h1: str,
    articles: list[Article],
    tz: ZoneInfo,
    *,
    days: int = 1,
) -> str:
    context = build_digest_context(articles, tz)
    scope_phrase = "昨日" if days == 1 else f"最近 {days} 个自然日（截至昨日）"
    return f"""你是资深科技编辑。下列为 AI 相关 RSS 条目（标题/摘要可能为英文）。请**整理并写成简体中文小结**，面向技术人员阅读。

输出格式（邮件正文 HTML **片段**，禁止外层 <html><body>；仅用 <h1> <h2> <h3> <p> <ul><li> <strong> <a href>）：
1. <h1> 必须与下一行完全一致（逐字）：{digest_h1}
2. <h2>本期导读</h2>：用 2～4 条 <li>，概括<strong>{scope_phrase}</strong>最值得关注的动向（合并相近话题，避免重复）。
3. <h2>分类小结</h2>：按主题自拟小节标题（如「模型与产品」「开源与基础设施」「产业与应用」等），每个小节内用列表。
4. 每条新闻请写：<strong>一句话结论</strong> + 2～3 句中文补充说明 + 文末「阅读原文：<a href="URL">链接</a>」。链接必须与 RSS 给定的一致，禁止编造 URL。
5. 若 RSS 摘要不足以判断，如实写「公开信息有限」，仍附上原文链接。
6. 专有名词可保留英文缩写（GPT、API、CUDA 等）。

--- RSS 原始条目 ---
{context}
"""


def summarize_with_anthropic(
    digest_h1: str,
    articles: list[Article],
    tz: ZoneInfo,
    *,
    days: int = 1,
) -> str | None:
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        return None

    model = os.environ.get("ANTHROPIC_MODEL", "claude-3-5-haiku-20241022").strip()

    try:
        import anthropic
    except ImportError:
        logger.warning("anthropic package not installed; skipping Anthropic summarization")
        return None

    prompt = build_summary_user_prompt(digest_h1, articles, tz, days=days)
    client = anthropic.Anthropic(api_key=api_key)
    try:
        msg = client.messages.create(
            model=model,
            max_tokens=8192,
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception:
        logger.exception("Anthropic API call failed")
        return None

    parts: list[str] = []
    for block in msg.content:
        if block.type == "text":
            parts.append(block.text)
    raw = "".join(parts).strip()
    if not raw:
        return None
    raw = re.sub(r"^```(?:html)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    return raw


def summarize_with_llm(
    digest_h1: str,
    articles: list[Article],
    tz: ZoneInfo,
    *,
    days: int = 1,
) -> tuple[str | None, str]:
    """Try MiMo first, then Anthropic. Returns (html_fragment_or_none, provider_used).

    provider_used is 'mimo', 'anthropic', or ''.
    """
    if not articles:
        return None, ""

    prompt = build_summary_user_prompt(digest_h1, articles, tz, days=days)

    if os.environ.get("MIMO_API_KEY", "").strip():
        from digest.mimo import chat_completion

        out = chat_completion(user_prompt=prompt)
        if out:
            return out, "mimo"
        logger.warning("MiMo summarization failed or empty; trying Anthropic if configured.")

    if os.environ.get("ANTHROPIC_API_KEY", "").strip():
        out = summarize_with_anthropic(digest_h1, articles, tz, days=days)
        if out:
            return out, "anthropic"

    return None, ""


def wrap_html_fragment(fragment: str) -> str:
    """Ensure minimal safety: strip script/style if accidentally present."""
    fragment = re.sub(r"(?is)<script.*?>.*?</script>", "", fragment)
    fragment = re.sub(r"(?is)<style.*?>.*?</style>", "", fragment)
    return fragment


def render_summary_or_fallback(
    digest_h1: str,
    articles: list[Article],
    tz: ZoneInfo,
    *,
    days: int = 1,
) -> tuple[str, bool]:
    """Returns (html_body, used_llm)."""
    from digest.render import render_fallback_html

    llm_html, provider = summarize_with_llm(digest_h1, articles, tz, days=days)
    if llm_html:
        if provider:
            logger.info("Digest summary generated via %s", provider)
        return wrap_html_fragment(llm_html), True

    if articles:
        logger.info(
            "Using RSS-only template (no LLM). Set MIMO_API_KEY or ANTHROPIC_API_KEY in .env."
        )
    return render_fallback_html(digest_h1, articles, tz, days=days), False
