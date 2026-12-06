"""TasteAgent —— 口味偏好归一化。

为什么第一步不是「推荐城市」而是「整理偏好」？
  大模型/规则引擎最怕输入残缺。用户可能只说了「想吃辣」，
  没说几个人、吃几顿、能不能吃海鲜。
  把补全逻辑收敛到一个 Agent 里，后面所有 Agent 都可以放心假设：
  「拿到的 request 一定是完整且自洽的」。

它做三件事：
  1. 校验日期区间，算出天数；
  2. 根据辣度和消费档位补全默认口味标签；
  3. 把「忌口」标签去重，并映射到具体食材。
"""

from __future__ import annotations

from datetime import datetime

from loguru import logger

from ..schemas import BudgetTier, PlanStage, PlanState, SpiceLevel
from .base import BaseAgent

# 辣度 → 默认口味标签
SPICE_DEFAULT_FLAVORS = {
    SpiceLevel.NONE: ["粤菜", "点心", "甜品"],
    SpiceLevel.MILD: ["粤菜", "陕菜", "小吃"],
    SpiceLevel.MEDIUM: ["川菜", "小吃", "面食"],
    SpiceLevel.HOT: ["川菜", "湘菜", "火锅"],
}

# 忌口 → 可能出现的具体食材关键字（用于匹配招牌菜）
AVOID_ALIASES = {
    "牛肉": ["牛肉", "牛丸", "牛腩", "肥牛"],
    "海鲜": ["虾", "蟹", "蚝", "鱼", "生腌"],
    "香菜": ["香菜", "芫荽"],
    "内脏": ["脑花", "毛肚", "肠", "肝", "鸭血"],
    "辣": ["辣", "椒", "麻"],
}


class TasteAgent(BaseAgent):
    name = "TasteAgent"

    async def execute(self, state: PlanState) -> PlanState:
        req = state.request

        days = self._days_between(req.start_date, req.end_date, state)
        logger.info("[TasteAgent] 行程 {} 天，{} 人", days, req.people)

        if not req.flavors:
            req.flavors = list(SPICE_DEFAULT_FLAVORS.get(req.spice_level, ["小吃"]))
            self.note(state, f"未指定口味，按辣度补全默认标签：{req.flavors}")

        req.flavors = list(dict.fromkeys(f.strip() for f in req.flavors if f.strip()))
        req.avoid = list(dict.fromkeys(a.strip() for a in req.avoid if a.strip()))

        # 忌口展开成食材关键字，供 FoodieAgent 直接匹配
        expanded: list[str] = []
        for word in req.avoid:
            expanded.extend(AVOID_ALIASES.get(word, [word]))
        state.avoid_keys = list(dict.fromkeys(expanded))

        tier_note = {
            BudgetTier.ECONOMY: "经济档：以小吃和本地小馆为主",
            BudgetTier.COMFORT: "舒适档：正餐与小吃搭配",
            BudgetTier.PREMIUM: "品质档：安排老字号与高分餐厅",
        }[req.budget_tier]
        self.note(state, f"{tier_note}，每天 {req.meals_per_day} 顿")

        state.stage = PlanStage.CITY_PICKING
        return state

    @staticmethod
    def _days_between(start: str, end: str, state: PlanState) -> int:
        try:
            d1 = datetime.strptime(start, "%Y-%m-%d")
            d2 = datetime.strptime(end, "%Y-%m-%d")
        except (ValueError, TypeError) as exc:
            raise ValueError(f"日期格式应为 YYYY-MM-DD：{exc}") from exc
        if d2 < d1:
            raise ValueError("返程日期不能早于出发日期")
        days = (d2 - d1).days + 1
        if days > 15:
            state.warnings.append("行程超过 15 天，仅按前 15 天生成计划")
            days = 15
        return days
