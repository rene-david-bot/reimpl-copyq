from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable


Transform = Callable[[str], str]


@dataclass(slots=True)
class Rule:
    name: str
    transform: Transform


def trim_whitespace(value: str) -> str:
    return value.strip()


def collapse_spaces(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def apply_rules(value: str, rules: list[Rule]) -> str:
    result = value
    for rule in rules:
        result = rule.transform(result)
    return result
