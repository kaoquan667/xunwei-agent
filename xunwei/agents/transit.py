"""TransitAgent —— 往返交通。

和上游「旅游」版本的区别：
  旅游最关心「航班时刻 + 中转次数」；为吃出门的人更在意「到得早不早、走不走得了夜宵」。
  所以这里的评分是：价格 55% + 时长 25% + 到达时段是否适合当天开吃 20%。

数据来源：按城市间里程用公式估算，明确标注为模拟数据。
接真实票务 API 时，只需要把 _options() 换成一次 HTTP 调用。
"""

from __future__ import annotations

from loguru import logger

from ..data.knowledge import distance_km
from ..schemas import PlanState, TransitLeg, TransitResult
from .base import BaseAgent


class TransitAgent(BaseAgent):
    name = "TransitAgent"

    async def execute(self, state: PlanState) -> PlanState:
        req = state.request
        city = state.chosen_city
        if city is None:
            raise ValueError("缺少目的地，CityAgent 未产出结果")

        dist = distance_km(req.depart_city, city.city)
        outbound = self._options(req.depart_city, city.city, req.start_date, dist, outbound=True)
        inbound = self._options(city.city, req.depart_city, req.end_date, dist, outbound=False)

        share = req.budget * 0.32 / max(req.people, 1) * state.transit_scale  # 单程单人的预算上限
        rec_out = self._best(outbound, share, want_early=True)
        rec_in = self._best(inbound, share, want_early=False)

        total = ((rec_out.price if rec_out else 0) + (rec_in.price if rec_in else 0)) * req.people
        state.transit = TransitResult(
            outbound=outbound,
            inbound=inbound,
            recommended_outbound=rec_out,
            recommended_inbound=rec_in,
            total_cost=total,
        )
        logger.info(
            "[TransitAgent] {}→{} 约 {:.0f}km，去程 {} {}，返程 {} {}，合计 ¥{:.0f}",
            req.depart_city, city.city, dist,
            rec_out.mode, rec_out.code, rec_in.mode, rec_in.code, total,
        )
        self.note(
            state,
            f"{req.depart_city}→{city.city} 约 {dist:.0f} 公里；"
            f"去程 {rec_out.mode} {rec_out.code} ¥{rec_out.price:.0f}，"
            f"返程 {rec_in.mode} {rec_in.code} ¥{rec_in.price:.0f}",
        )
        return state

    # ── 生成候选 ────────────────────────────────────
    @staticmethod
    def _options(origin: str, target: str, date: str, dist: float, outbound: bool) -> list[TransitLeg]:
        if dist <= 0:
            return []
        legs: list[TransitLeg] = []
        seed = int(dist) % 8000

        # 高铁：1500 公里以内才合理
        if dist <= 1500:
            dur = round(dist / 230 + 0.6, 1)
            price = round(max(90, dist * 0.46), -1)
            for i, (dep_h, dep_m) in enumerate([(7, 45), (13, 20)]):
                legs.append(TransitLeg(
                    mode="高铁",
                    code=f"G{seed + i * 7 + (1000 if outbound else 2000)}",
                    from_city=origin, to_city=target,
                    depart=f"{date}T{dep_h:02d}:{dep_m:02d}",
                    arrive=_add_hours(date, dep_h, dep_m, dur),
                    price=price, duration_hours=dur,
                ))

        # 飞机：短途也有，但性价比低
        dur_f = round(dist / 650 + 1.2, 1)
        price_f = round(320 + dist * 0.33, -1)
        for i, (dep_h, dep_m) in enumerate([(9, 40), (19, 15)]):
            legs.append(TransitLeg(
                mode="飞机",
                code=f"MU{seed % 7000 + i * 13 + (2100 if outbound else 3200)}",
                from_city=origin, to_city=target,
                depart=f"{date}T{dep_h:02d}:{dep_m:02d}",
                arrive=_add_hours(date, dep_h, dep_m, dur_f),
                price=price_f, duration_hours=dur_f,
            ))

        return sorted(legs, key=lambda x: x.price)

    # ── 选最优 ──────────────────────────────────────
    @staticmethod
    def _best(legs: list[TransitLeg], budget_share: float, want_early: bool) -> TransitLeg | None:
        if not legs:
            return None
        max_price = max(l.price for l in legs) or 1
        max_dur = max(l.duration_hours for l in legs) or 1

        def score(leg: TransitLeg) -> float:
            price_s = (1 - leg.price / max_price) * 55
            dur_s = (1 - leg.duration_hours / max_dur) * 25
            # 去程希望中午前到，好赶上午饭；返程晚点走能多吃一顿
            hour = int(leg.arrive[11:13]) if len(leg.arrive) > 13 else 12
            if want_early:
                time_s = 20 if hour <= 13 else (12 if hour <= 17 else 0)
            else:
                time_s = 20 if hour >= 18 else (12 if hour >= 14 else 0)
            bonus = 8 if leg.price <= budget_share else 0
            return price_s + dur_s + time_s + bonus

        return max(legs, key=score)


def _add_hours(date: str, hour: int, minute: int, hours: float) -> str:
    total = hour * 60 + minute + int(round(hours * 60))
    day_shift, rest = divmod(total, 24 * 60)
    hh, mm = divmod(rest, 60)
    if day_shift == 0:
        return f"{date}T{hh:02d}:{mm:02d}"
    # 跨天：日期字符串简单加一天（够用，且不引入额外依赖）
    from datetime import datetime, timedelta

    d = datetime.strptime(date, "%Y-%m-%d") + timedelta(days=day_shift)
    return f"{d.strftime('%Y-%m-%d')}T{hh:02d}:{mm:02d}"
