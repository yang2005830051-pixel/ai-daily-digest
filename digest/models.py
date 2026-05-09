from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Article:
    title: str
    link: str
    summary: str
    published: datetime | None
    source_name: str
