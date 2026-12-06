"""CityAgent —— 美食城市推荐。

它解决的是「信息过载」：能吃的城市有几十个，
但符合你预算、辣度、季节、口味偏好的其实只有两三个。

打分逻辑（加权求和）：
  预算可行性  ±25   —— 先算「去这里大概要花多少」，超太多直接劝退
  辣度适配    ±25   —— 吃不了辣却被推荐去重庆，是最典型的推荐失败
  口味匹配    +27   —— 和用户口味标签的重合度
  当季        +15   —— 不在当季，体验会打折
  消费档位    +10   —— 经济档偏好低消费城市，品质档反之
  指定城市    +100  —— 用户点名要去，尊重用户

注意：这些权重是「显式可调」的，不是模型黑盒里的参数。
面试时被问「为什么是这个城市」，能逐项报出分数，比「模型觉得」有说服力得多。
"""

from __future__ import annotations

from loguru import logger

from ..data.knowledge import CITIES, distance_km
from ..schemas import (
    SPICE_CAP,
    BudgetTier,
    CityPick,
    CityProfile,
    PlanStage,
    PlanState,
)
from ..utils import rooms_needed, trip_days, trip_nights
from .base import BaseAgent

# 交通单价粗估（元/人/公里），用于判断「去得起吗」
_TRANSIT_UNIT = 0.55
# 各档位的餐标系数
_FOOD_MULT = {BudgetTier.ECONOMY: 0.75, BudgetTier.COMFORT: 1.0, BudgetTier.PREMIUM: 1.6}


class CityAgent(BaseAgent):
    name = "CityAgent"

    async def execute(self, state: PlanState) -> PlanState:
        req = state.request
        days = trip_days(req.start_date, req.end_date)
        nights = trip_nights(req.start_date, req.end_date)
        rooms = rooms_needed(req.people)
        cap = SPICE_CAP[req.spice_level]
        month = int(req.start_date[5:7])

        ranked: list[tuple[float, CityProfile]] = []
        detail: dict[str, float] = {}

        for city in CITIES:
            # 出发城市自己就不用推荐了
            if city.city == req.depart_city:
                continue
            score, parts = self._score(city, req, days, nights, rooms, cap, month)
            ranked.append((score, city))
            detail[city.city] = round(score, 1)

        ranked.sort(key=lambda x: x[0], reverse=True)
        top3 = [c for _, c in ranked[:3]]
        chosen = top3[0]

        reason = self._reason(chosen, req, days, nights, rooms, cap, month)
        state.city_pick = CityPick(
            candidates=top3,
            chosen=chosen,
            reason=reason,
            scores=detail,
        )
        state.stage = PlanStage.PARALLEL_SEARCH
        logger.info("[CityAgent] 推荐 {}（{} 分），候选 {}", chosen.city, detail[chosen.city], [c.city for c in top3])
        self.note(state, f"选中 {chosen.city}，得分 {detail[chosen.city]}；备选 {[c.city for c in top3[1:]]}")
        return state

    # ── 打分 ────────────────────────────────────────
    def _score(
        self,
        city: CityProfile,
        req,
        days: int,
        nights: int,
        rooms: int,
        cap: float,
        month: int,
    ) -> tuple[float, dict[str, float]]:
        parts: dict[str, float] = {}

        # 1) 预算可行性
        est = (
            distance_km(req.depart_city, city.city) * _TRANSIT_UNIT * 2 * req.people
            + city.meal_cost_index * _FOOD_MULT[req.budget_tier] * req.meals_per_day * days * req.people
            + 260 * _FOOD_MULT[req.budget_tier] * nights * rooms
        )
        if est <= req.budget * 0.85:
            parts["预算"] = 25.0
        elif est <= req.budget:
            parts["预算"] = 10.0
        elif est <= req.budget * 1.2:
            parts["预算"] = -8.0
        else:
            parts["预算"] = -25.0

        # 2) 辣度适配
        if city.spice_index <= cap:
            parts["辣度"] = 25.0 - abs(cap - city.spice_index) * 0.8
        elif city.spice_index <= cap + 1.5:
            parts["辣度"] = 5.0
        else:
            parts["辣度"] = -25.0

        # 3) 口味匹配
        overlap = set(req.flavors) & set(city.cuisine_tags)
        parts["口味"] = min(len(overlap) * 9.0, 27.0)

        # 4) 当季
        parts["季节"] = 15.0 if month in city.best_months else 0.0

        # 5) 消费档位
        idx = city.meal_cost_index
        if req.budget_tier == BudgetTier.ECONOMY:
            parts["档位"] = max(0.0, (90 - idx) / 9)
        elif req.budget_tier == BudgetTier.PREMIUM:
            parts["档位"] = max(0.0, idx / 10)
        else:
            parts["档位"] = 5.0

        # 6) 用户指定城市
        if req.city_hint and req.city_hint.strip() == city.city:
            parts["指定"] = 100.0

        return sum(parts.values()) + 50.0, parts

    @staticmethod
    def _reason(city, req, days: int, nights: int, rooms: int, cap: float, month: int) -> str:
        bits = [f"综合预算、辣度、口味后推荐 {city.city}：{city.highlight}。"]
        if req.city_hint and req.city_hint.strip() == city.city:
            bits.append("你点名的城市在候选内，优先满足。")
        if city.spice_index <= cap:
            bits.append(f"当地辣度指数 {city.spice_index} 在你的承受范围（{cap}）内。")
        else:
            bits.append(f"当地偏辣（{city.spice_index}），点单时记得要微辣或不辣。")
        bits.append(f"{days} 天 {nights} 晚，{rooms} 间房，人均餐标约 ¥{city.meal_cost_index:.0f}。")
        return "".join(bits)
