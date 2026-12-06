"""预算循环控制器：搜索 → 校验 → 降级 → 再搜索，直到通过或到达轮次上限。

这本质上是状态机里的一个环（cycle）：
    PARALLEL_SEARCH → BUDGET_CHECK →（超预算）ADJUSTING → PARALLEL_SEARCH ...

三个终止条件缺一不可：
  ① 预算通过         → DONE
  ② 达到最大轮次      → 返回当前方案（不能无限循环，用户等不起，token 也烧不起）
  ③ 执行失败         → FAILED
"""

from __future__ import annotations

from loguru import logger

from ..config import settings
from ..schemas import PlanStage, PlanState
from ..agents.budget import BudgetAgent
from .parallel import ParallelExecutor


class BudgetLoopController:
    def __init__(
        self,
        parallel: ParallelExecutor,
        budget_agent: BudgetAgent | None = None,
        max_rounds: int | None = None,
    ) -> None:
        self.parallel = parallel
        self.budget_agent = budget_agent or BudgetAgent()
        self.max_rounds = max_rounds or settings.max_adjust_rounds

    async def run(self, state: PlanState) -> PlanState:
        state.max_rounds = self.max_rounds

        for attempt in range(self.max_rounds + 1):
            label = "首次搜索" if attempt == 0 else f"第 {attempt} 轮重搜"
            logger.info("[BudgetLoop] —— {} ——", label)

            if attempt == 0 or state.stage == PlanStage.ADJUSTING:
                state = await self.parallel.run(state)

            state.stage = PlanStage.BUDGET_CHECK
            state = await self.budget_agent.run(state)

            if state.stage in (PlanStage.DONE, PlanStage.FAILED):
                logger.info("[BudgetLoop] 第 {} 次校验后结束", attempt + 1)
                return state

        logger.warning("[BudgetLoop] 达到最大轮次 {}", self.max_rounds)
        state.stage = PlanStage.DONE
        return state
