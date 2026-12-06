"""公共小工具：日期、房间数、金额格式化。

抽出来的原因：这些换算被 4 个 Agent 反复用到，
如果各写一份，迟早出现「A 算出 4 晚、B 算出 3 晚」这种对不上的 bug。
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta


def parse_date(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%d")


def trip_days(start: str, end: str) -> int:
    """含头含尾的天数：5.1 到 5.5 = 5 天。"""
    return (parse_date(end) - parse_date(start)).days + 1


def trip_nights(start: str, end: str) -> int:
    """住几晚：5 天行程住 4 晚，至少 1 晚。"""
    return max(trip_days(start, end) - 1, 1)


def rooms_needed(people: int) -> int:
    """默认两人一间，一人也占一间。"""
    return max(1, math.ceil(people / 2))


def date_sequence(start: str, days: int) -> list[str]:
    d0 = parse_date(start)
    return [(d0 + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days)]


def money(value: float) -> str:
    return f"¥{value:,.0f}"
