"""FoodieAgent —— 探店排程（本项目的核心 Agent）。

它要同时满足四个互相打架的约束：
  1. 想吃好（评分、招牌菜、口味匹配）
  2. 不能踩雷（辣度上限、忌口食材）
  3. 不能重复（同一家店一顿就够，除非没得选）
  4. 不能超支（每天的餐标由总预算反推）

做法是「按时间槽贪心 + 打分」：
  一天拆成早餐 / 午餐 / 晚餐 / 夜宵四个槽，每个槽先从候选池里过滤掉踩雷项，
  再按分数取最高的一家。贪心的好处是每一步都可解释，坏处是全局未必最优——
  对「每天吃三顿」这种规模，贪心已经足够，而且用户看得懂为什么选这家。

可选的 LLM 增强：用模型给每天起一个「今日主题」。
  模型没配 Key 时自动退回规则版主题，流程不中断。
"""

from __future__ import annotations

from loguru import logger

from ..data.knowledge import eateries_of
from ..schemas import (
    SPICE_CAP,
    BudgetTier,
    DayPlan,
    Eatery,
    FoodieResult,
    Meal,
    PlanState,
)
from ..utils import date_sequence, trip_days
from .base import BaseAgent

# 每天吃几顿 → 时间槽
SLOT_PLAN = {
    2: ["lunch", "dinner"],
    3: ["breakfast", "lunch", "dinner"],
    4: ["breakfast", "lunch", "dinner", "late_night"],
    5: ["breakfast", "afternoon", "lunch", "dinner", "late_night"],
}

# 时间槽 → 适合的门店品类（按优先级）
SLOT_CATEGORY = {
    "breakfast": ["早餐", "小吃"],
    "afternoon": ["甜品", "小吃", "茶"],
    "lunch": ["正餐", "小吃", "火锅"],
    "dinner": ["正餐", "火锅"],
    "late_night": ["夜宵", "小吃"],
}

SLOT_LABEL = {
    "breakfast": "早餐",
    "afternoon": "下午茶",
    "lunch": "午餐",
    "dinner": "晚餐",
    "late_night": "夜宵",
}

FOOD_BUDGET_RATIO = 0.30  # 餐饮占总预算的比例
TIER_PRICE_CAP = {BudgetTier.ECONOMY: 60, BudgetTier.COMFORT: 130, BudgetTier.PREMIUM: 400}
# 这几类门店不受时段限制：早上也能吃碗甜品、来份小吃
ANYTIME_CATEGORIES = {"小吃", "甜品"}


class FoodieAgent(BaseAgent):
    name = "FoodieAgent"

    async def execute(self, state: PlanState) -> PlanState:
        req = state.request
        city = state.chosen_city
        if city is None:
            raise ValueError("缺少目的地，CityAgent 未产出结果")

        days = trip_days(req.start_date, req.end_date)
        slots = SLOT_PLAN.get(req.meals_per_day, SLOT_PLAN[3])
        pool = eateries_of(city.city)
        cap = SPICE_CAP[req.spice_level]

        daily_food_budget = req.budget * FOOD_BUDGET_RATIO / days * state.food_scale
        per_meal_budget = daily_food_budget / max(len(slots), 1) / req.people

        used: set[str] = set()
        day_list: list[DayPlan] = []

        for date in date_sequence(req.start_date, days):
            meals: list[Meal] = []
            for slot in slots:
                chosen = self._choose(
                    pool, slot, req, cap, per_meal_budget, used,
                    price_cap=TIER_PRICE_CAP[req.budget_tier] * state.food_scale,
                    avoid_keys=state.avoid_keys,
                )
                if chosen is None:
                    continue
                used.add(chosen.name)
                cost = chosen.avg_price * req.people
                meals.append(Meal(
                    slot=slot,
                    eatery=chosen,
                    dishes=chosen.signature[:3],
                    cost=round(cost, 1),
                ))

            day_cost = round(sum(m.cost for m in meals), 1)
            theme = await self._theme(date, meals, city.city)
            day_list.append(DayPlan(date=date, theme=theme, meals=meals, day_cost=day_cost))

        total = round(sum(d.day_cost for d in day_list), 1)
        eatery_count = sum(len(d.meals) for d in day_list)
        state.foodie = FoodieResult(days=day_list, total_cost=total, eatery_count=eatery_count)

        logger.info("[FoodieAgent] {} 天共安排 {} 顿，餐饮合计 ¥{:.0f}", days, eatery_count, total)
        self.note(state, f"安排 {eatery_count} 顿，覆盖 {len(used)} 家店，餐饮合计 ¥{total:.0f}")
        return state

    # ── 单顿选店 ────────────────────────────────────
    def _choose(
        self,
        pool: list[Eatery],
        slot: str,
        req,
        cap: float,
        per_meal_budget: float,
        used: set[str],
        price_cap: float,
        avoid_keys: list[str],
    ) -> Eatery | None:
        wanted = SLOT_CATEGORY[slot]
        primary = [e for e in pool if e.category in wanted]
        secondary = [e for e in pool if e.category not in wanted]

        # 硬过滤：忌口
        primary = [e for e in primary if not self._hits_avoid(e, avoid_keys)]
        secondary = [e for e in secondary if not self._hits_avoid(e, avoid_keys)]

        # 选池优先级：
        #   ① 本时段该吃、且没吃过的
        #   ② 小吃/甜品这类「随时都能吃」的、没吃过的（早餐吃个甑糕没问题）
        #   ③ 本时段该吃的（允许重复，也强过把烤串当早餐）
        #   ④ 实在没得选，才跨品类
        fresh_primary = [e for e in primary if e.name not in used]
        fresh_anytime = [e for e in secondary if e.name not in used and e.category in ANYTIME_CATEGORIES]
        fresh_secondary = [e for e in secondary if e.name not in used]
        if fresh_primary:
            candidates = fresh_primary
        elif fresh_anytime:
            candidates = fresh_anytime
        elif primary:
            candidates = primary
        elif fresh_secondary:
            candidates = fresh_secondary
        else:
            candidates = pool or secondary

        def score(e: Eatery) -> float:
            s = e.rating * 4
            s += 12 if e.category == wanted[0] else 5
            s += len(set(e.tags) & set(req.flavors)) * 6
            if e.spice > cap:
                s -= (e.spice - cap) * 12  # 超辣惩罚，越超越狠
            s -= max(0.0, e.avg_price - price_cap) * 0.1
            # 相对餐标的惩罚：预算越紧，便宜的小馆越占优
            s -= (e.avg_price / max(per_meal_budget, 1.0)) * 8.0
            if e.avg_price > per_meal_budget * 1.5:
                s -= 8
            return s

        return max(candidates, key=score) if candidates else None

    @staticmethod
    def _hits_avoid(eatery: Eatery, avoid_keys: list[str]) -> bool:
        if not avoid_keys:
            return False
        text = " ".join([eatery.name, *eatery.signature, *eatery.tags])
        return any(key in text for key in avoid_keys)

    # ── 今日主题 ────────────────────────────────────
    async def _theme(self, date: str, meals: list[Meal], city: str) -> str:
        if not meals:
            return f"{city}自由觅食"
        streets = list(dict.fromkeys(m.eatery.street for m in meals if m.eatery.street))
        dishes = list(dict.fromkeys(d for m in meals for d in m.dishes[:1]))
        rule_based = f"{streets[0]}片区 · " + "、".join(dishes[:2]) if streets else "、".join(dishes[:2])

        if not self.llm.enabled:
            return rule_based

        prompt = (
            f"为美食行程的第 {date} 天起一个 8 字以内的中文主题，"
            f"这天在{city}吃了：{'、'.join(dishes)}。只输出主题，不要解释。"
        )
        text = (await self.ask_llm(prompt)).strip().strip("。")
        if not text or text.startswith("[mock]") or len(text) > 20:
            return rule_based
        return text
