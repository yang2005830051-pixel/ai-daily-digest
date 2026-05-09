"""Xiaomi MiMo API (OpenAI-compatible). Docs: https://www.mimo-v2.com/zh/docs/api/chat/openai-api"""

from __future__ import annotations

import logging
import os
import re

import httpx

logger = logging.getLogger(__name__)


def chat_completion(
    *,
    user_prompt: str,
    max_tokens: int = 8192,
) -> str | None:
    api_key = os.environ.get("MIMO_API_KEY", "").strip()
    if not api_key:
        return None

    base = os.environ.get("MIMO_API_BASE", "https://api.mimo-v2.com/v1").rstrip("/")
    model = os.environ.get("MIMO_MODEL", "mimo-v2-pro").strip()
    url = f"{base}/chat/completions"

    headers = {
        "Content-Type": "application/json",
        "api-key": api_key,
    }

    body: dict = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "你是资深科技编辑，只输出用户要求的 HTML 邮件正文片段，不要输出解释或 Markdown 代码围栏以外的包裹。",
            },
            {"role": "user", "content": user_prompt},
        ],
        "max_completion_tokens": max_tokens,
        "temperature": 0.4,
    }

    try:
        with httpx.Client(timeout=120.0) as client:
            r = client.post(url, headers=headers, json=body)
            r.raise_for_status()
            data = r.json()
    except httpx.HTTPStatusError:
        logger.exception("MiMo API HTTP error")
        return None
    except Exception:
        logger.exception("MiMo API request failed")
        return None

    try:
        choices = data.get("choices") or []
        if not choices:
            logger.warning("MiMo API returned no choices")
            return None
        msg = choices[0].get("message") or {}
        raw = (msg.get("content") or "").strip()
    except (IndexError, KeyError, TypeError):
        logger.warning("MiMo API response parse failed")
        return None

    if not raw:
        return None
    raw = re.sub(r"^```(?:html)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    return raw
