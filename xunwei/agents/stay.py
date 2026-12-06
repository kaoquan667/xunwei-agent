"""StayAgent —— 住宿。

为吃出门，住宿的第一优先级不是星级，而是「离美食街几步路」。
晚上吃完夜宵能走回酒店，比多一个泳池有用得多。

评分：价格是否在单晚预算内 25 + 评分 30 + 步行距离 30 + 档位契合 15
"""

from __future__ import annotations

from loguru import logger

from ..data.knowledge import STAY_TEMPLATES, TIER_STAY_MULT
from ..schemas import BudgetTier, PlanState, StayOption, StayResult
from ..utils import rooms_needed, trip_nights
from .base import BaseAgent

# 各档位期望的步行时长（分钟）
_WALK_TARGET = {BudgetTier.ECONOMY: 12, BudgetTier.COMFORT: 8, BudgetTier.PREMIUM: 5}


class StayAgent(BaseAgent):
    name = "StayAgent"

    async def execute(self, state: PlanState) -> PlanState:
        req = state.request
        city = state.chosen_city
        if city is None:
            raise ValueError("缺少目的地，CityAgent 未产出结果")

        nights = trip_nights(req.start_date, req.end_date)
        rooms = rooms_needed(req.people)
        nightly_budget = req.budget * 0.32 / nights / rooms * state.stay_scale

        options = self._build(city.city, city.food_streets, req.budget_tier)
        rec = self._best(options, nightly_budget, req.budget_tier)
        total = rec.nightly_price * nights * rooms if rec else 0.0

        state.stay = StayResult(
            options=options,
            recommended=rec,
            nights=nights,
            total_cost=total,
        )
        logger.info(
            "[StayAgent] {} 晚 × {} 间，推荐 {}（¥{:.0f}/晚），合计 ¥{:.0f}",
            nights, rooms, rec.name if rec else "N/A", rec.nightly_price if rec else 0, total,
        )
        self.note(
            state,
            f"住 {nights} 晚 {rooms} 间，推荐「{rec.name}」，步行到{rec.area}约 {rec.walk_to_food_street_min} 分钟",
        )
        return state

    @staticmethod
    def _build(city: str, streets: list[str], tier: BudgetTier) -> list[StayOption]:
        mult = TIER_STAY_MULT[tier.value]
        options: list[StayOption] = []
        for i, tpl in enumerate(STAY_TEMPLATES):
            area = streets[i % len(streets)] if streets else f"{city}老城区"
            options.append(StayOption(
                name=f"{city}·{tpl['suffix']}（{area}店）",
                area=area,
                nightly_price=round(tpl["base"] * mult, -1),
                rating=tpl["rating"],
                walk_to_food_street_min=tpl["walk"],
                tags=tpl["tags"],
            ))
        return options

    @staticmethod
    def _best(options: list[StayOption], nightly_budget: float, tier: BudgetTier) -> StayOption | None:
        if not options:
            return None
        target_walk = _WALK_TARGET[tier]

        def score(opt: StayOption) -> float:
            price_s = 25 if opt.nightly_price <= nightly_budget else 0
            # 超出单晚预算的部分按比例扣分，预算收紧时自然会滑向更便宜的选项
            price_s -= max(0.0, opt.nightly_price - nightly_budget) / max(nightly_budget, 1) * 25
            rating_s = opt.rating * 3
            walk_s = max(0.0, 30 - abs(opt.walk_to_food_street_min - target_walk) * 4)
            fit_s = 15 if (tier == BudgetTier.PREMIUM and opt.nightly_price >= 500) or (
                tier == BudgetTier.ECONOMY and opt.nightly_price <= 250
            ) or (tier == BudgetTier.COMFORT and 250 <= opt.nightly_price <= 550) else 6
            return price_s + rating_s + walk_s + fit_s

        return max(options, key=score)
