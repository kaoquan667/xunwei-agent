"""并行执行器：同时跑互不依赖的 Agent。

交通、住宿、探店三者互不依赖（都只读 request + 已选城市），
串行执行纯属浪费时间；并发跑能把这一段耗时压到「最慢的那个」。

三个工程细节：
  1. asyncio.wait_for 给每个 Agent 设超时，防止某个外部 API 卡死整条链；
  2. return_exceptions=True，一个 Agent 挂了不影响其他两个产出；
  3. 只有全部成功才继续，否则把错误写进 warnings 并在 BudgetAgent 里体现。
"""

from __future__ import annotations

import asyncio
from typing import Sequence

from loguru import logger

from ..config import settings
from ..schemas import PlanState
from ..agents.base import BaseAgent


class ParallelExecutor:
    def __init__(self, agents: Sequence[BaseAgent], timeout: float | None = None) -> None:
        self.agents = list(agents)
        self.timeout = timeout or settings.parallel_timeout

    async def run(self, state: PlanState) -> PlanState:
        logger.info("[Parallel] 并发启动 {} 个 Agent", len(self.agents))
        tasks = [
            asyncio.wait_for(agent.run(state), timeout=self.timeout)
            for agent in self.agents
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for agent, result in zip(self.agents, results):
            if isinstance(result, Exception):
                msg = f"{agent.name} 并行执行失败：{result}"
                logger.error("[Parallel] {}", msg)
                state.warnings.append(msg)
                # 不在这里改 stage：缺了某项结果时，BudgetAgent 会把缺失项按 0 计入，
                # 让用户仍然拿到一份「不完整但可用」的方案，比整体失败更友好。

        logger.info("[Parallel] 并发执行结束")
        return state
