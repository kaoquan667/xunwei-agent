"""Pipeline 编排：把 6 个 Agent 串成一条可解释的流水线。

    TasteAgent（整理偏好）
        ↓
    CityAgent（选城市）
        ↓
    ┌───────────┬───────────┬───────────┐
  Transit      Stay        Foodie      ← 三者并发
    └───────────┴───────────┴───────────┘
        ↓
    BudgetAgent（校验，超预算则降级并回到并发段）
        ↓
     输出

为什么用 Pipeline 而不是让一个大模型「一步到位」？
  因为每一步都能被单独测试、单独替换、单独解释。
  面试官问「为什么推荐这个城市」，你能打开 CityPick.scores 逐项解释；
  问「为什么超预算」，你能指出是哪一轮降级生效了。
"""

from __future__ import annotations

from loguru import logger

from ..agents.budget import BudgetAgent
from ..agents.city import CityAgent
from ..agents.foodie import FoodieAgent
from ..agents.stay import StayAgent
from ..agents.taste import TasteAgent
from ..agents.transit import TransitAgent
from ..config import settings
from ..llm import LLMClient
from ..schemas import FoodieRequest, PlanStage, PlanState
from .budget_loop import BudgetLoopController
from .parallel import ParallelExecutor


class XunweiPipeline:
    """主流程编排器。"""

    def __init__(self, llm: LLMClient | None = None) -> None:
        shared_llm = llm or LLMClient()
        self.taste = TasteAgent(shared_llm)
        self.city = CityAgent(shared_llm)
        self.transit = TransitAgent(shared_llm)
        self.stay = StayAgent(shared_llm)
        self.foodie = FoodieAgent(shared_llm)
        self.budget = BudgetAgent(shared_llm)

        self.parallel = ParallelExecutor([self.transit, self.stay, self.foodie])
        self.budget_loop = BudgetLoopController(self.parallel, self.budget)

    async def run(self, request: FoodieRequest) -> PlanState:
        state = PlanState(request=request, max_rounds=settings.max_adjust_rounds)
        state.trace.append("Pipeline 启动")

        logger.info("=" * 58)
        logger.info("寻味 · 多智能体美食行程规划启动")
        logger.info("=" * 58)

        state = await self.taste.run(state)
        if state.stage == PlanStage.FAILED:
            return state

        state = await self.city.run(state)
        if state.stage == PlanStage.FAILED:
            return state

        state = await self.budget_loop.run(state)

        if state.budget:
            logger.info(
                "完成：{}，总花费 ¥{:.0f} / 预算 ¥{:.0f}",
                state.stage.value, state.budget.total_cost, state.budget.budget,
            )
        state.trace.append(f"Pipeline 结束（{state.stage.value}）")
        return state


async def quick_plan(
    budget: float = 8000,
    people: int = 2,
    depart_city: str = "北京",
    city_hint: str | None = None,
    start_date: str = "2026-05-01",
    end_date: str = "2026-05-04",
    spice_level: str = "medium",
    flavors: list[str] | None = None,
    meals_per_day: int = 3,
) -> PlanState:
    """给 CLI / 测试用的快捷入口。"""
    from ..schemas import SpiceLevel

    request = FoodieRequest(
        budget=budget,
        people=people,
        depart_city=depart_city,
        city_hint=city_hint,
        start_date=start_date,
        end_date=end_date,
        spice_level=SpiceLevel(spice_level),
        flavors=flavors or [],
        meals_per_day=meals_per_day,
    )
    return await XunweiPipeline().run(request)
