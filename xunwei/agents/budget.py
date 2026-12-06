"""BudgetAgent —— 预算校验与降级决策。

这里是整个项目最容易写错的地方，也是面试最容易被追问的地方：

错误做法：直接把 state 里的价格乘一个折扣。
    问题：下一轮搜索 Agent 重跑时会重新生成价格，折扣被覆盖，于是永远超预算。

正确做法：只改「输入侧的系数」（food_scale / stay_scale / transit_scale）。
    搜索 Agent 读的是系数，重跑自然产出更省的方案，调整不会丢。

降级哪一项？不是写死的顺序，而是「当前花得最多的那一项」先降——
因为降 10% 的效果和它占总支出的比例成正比。
唯一例外是交通：把人从「能去」变成「去不了」没有意义，所以交通最后才动。

还有一种情况必须提前识别：预算连最低成本都不够。
这时候循环三轮只是浪费用户时间，应该直接告诉他「换个近点的城市」。
"""

from __future__ import annotations

from loguru import logger

from ..schemas import BudgetReport, PlanStage, PlanState
from ..utils import rooms_needed, trip_nights
from .base import BaseAgent

# (字段, 系数, 说明, 触发条件的最小值)
_DEGRADE_RULES = {
    "food": ("food_scale", 0.65, "餐饮降级：优先选人均更低的小馆，招牌菜照点", 0.45),
    "stay": ("stay_scale", 0.60, "住宿降级：换到离美食街稍远的房型，省下的是真金白银", 0.45),
    "transit": ("transit_scale", 0.80, "交通降级：改选更早/更晚的班次，接受更长的在途时间", 0.65),
}


class BudgetAgent(BaseAgent):
    name = "BudgetAgent"

    async def execute(self, state: PlanState) -> PlanState:
        report = self._report(state)
        state.budget = report

        if report.within_budget:
            state.stage = PlanStage.DONE
            logger.info(
                "[BudgetAgent] 预算通过：总花费 ¥{:.0f} / 预算 ¥{:.0f}，剩余 ¥{:.0f}",
                report.total_cost, report.budget, report.remaining,
            )
            self.note(state, f"预算通过，剩余 ¥{report.remaining:.0f}")
            return state

        # 预算连「最省方案」都覆盖不了：不要傻降三轮
        floor = self._floor_cost(state)
        if state.adjust_round == 0 and report.budget < floor:
            state.stage = PlanStage.DONE
            msg = (
                f"预算 ¥{report.budget:.0f} 低于这趟行程的最低可行成本（约 ¥{floor:.0f}），"
                "再降级也压不下来，建议换一个更近的城市或提高预算"
            )
            state.warnings.append(msg)
            report.suggestions = [
                msg,
                "可选做法：把出发地改到离目的地更近的城市、缩短到 2 天、或把预算提到 ¥%.0f 以上" % (floor + 300),
            ]
            self.note(state, "预算低于最低可行成本，提前结束降级")
            return state

        target = self._pick_target(state, report)
        if target is None or state.adjust_round >= state.max_rounds:
            state.stage = PlanStage.DONE
            msg = f"已降级 {state.adjust_round} 轮仍超预算 ¥{report.over_amount:.0f}，返回当前最省方案"
            state.warnings.append(msg)
            report.suggestions = [
                msg,
                f"当前最低配置：交通 ¥{report.transit_cost:.0f} / 住宿 ¥{report.stay_cost:.0f} / 餐饮 ¥{report.food_cost:.0f}",
                "最有效的办法是缩短行程天数——每少一天，住宿和餐饮都会同步下降",
            ]
            self.note(state, "没有可继续压缩的空间，返回当前方案")
            return state

        state.adjust_round += 1
        state.stage = PlanStage.ADJUSTING
        field, factor, tip, _ = target
        setattr(state, field, round(getattr(state, field) * factor, 3))
        report.suggestions = [
            f"超预算 ¥{report.over_amount:.0f}",
            tip,
            f"第 {state.adjust_round} 轮：{field} 调至 {getattr(state, field):.2f}，正在重新搜索更省的方案",
        ]
        logger.warning(
            "[BudgetAgent] 超预算 ¥{:.0f}，第 {} 轮降级（{}）",
            report.over_amount, state.adjust_round, tip,
        )
        self.note(state, f"超预算 ¥{report.over_amount:.0f}，触发第 {state.adjust_round} 轮降级")
        return state

    # ── 决策辅助 ────────────────────────────────────
    @staticmethod
    def _pick_target(state: PlanState, report: BudgetReport):
        """挑「花得最多、也还有压缩空间」的一项来降。"""
        options = []
        costs = {
            "food": report.food_cost,
            "stay": report.stay_cost,
            "transit": report.transit_cost,
        }
        floors = {"food": 0.45, "stay": 0.45, "transit": 0.65}
        for key, (field, factor, tip, min_scale) in _DEGRADE_RULES.items():
            if getattr(state, field) <= floors[key]:
                continue  # 这一项已经压到下限了
            options.append((costs[key], (field, factor, tip, min_scale)))
        if not options:
            return None
        # 交通最后动：能去是前提，去了吃不好比去不成强。
        # 所以只在餐饮和住宿都压到下限时，才动交通。
        non_transit = [o for o in options if not o[1][0].startswith("transit")]
        if non_transit:
            return max(non_transit, key=lambda x: x[0])[1]
        return options[0][1]

    @staticmethod
    def _floor_cost(state: PlanState) -> float:
        """粗算这趟行程的最低可行成本，用于提前识别「预算根本不现实」。"""
        req = state.request
        nights = trip_nights(req.start_date, req.end_date)
        rooms = rooms_needed(req.people)
        transit_min = min(
            [l.price for l in (state.transit.outbound if state.transit else [])] or [0]
        ) * 2 * req.people
        stay_min = min([s.nightly_price for s in (state.stay.options if state.stay else [])] or [0]) * nights * rooms
        food_min = (state.foodie.total_cost if state.foodie else 0) * 0.55
        return round(transit_min + stay_min + food_min, 0)

    @staticmethod
    def _report(state: PlanState) -> BudgetReport:
        req = state.request
        transit = state.transit.total_cost if state.transit else 0.0
        stay = state.stay.total_cost if state.stay else 0.0
        food = state.foodie.total_cost if state.foodie else 0.0
        total = transit + stay + food
        remaining = req.budget - total
        # 允许 1 元以内的浮点误差，避免 9999.9999 被判定超预算
        within = remaining >= -1.0
        return BudgetReport(
            transit_cost=round(transit, 1),
            stay_cost=round(stay, 1),
            food_cost=round(food, 1),
            total_cost=round(total, 1),
            budget=req.budget,
            remaining=round(remaining, 1),
            within_budget=within,
            over_amount=round(max(0.0, -remaining), 1),
        )
