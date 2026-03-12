from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class Entry:
    id: int
    text: str
    pinned: bool
    tags: list[str]
    created_at: datetime
    updated_at: datetime
