"""Agent 基类：模板方法模式。

所有子类只需要写 execute()，异常处理、日志、轨迹记录由基类统一负责。
这样做的好处：新增一个 Agent 时，不会有人忘记 try/except，也不会有人忘记写日志。
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any

from loguru import logger

from ..llm import LLMClient
from ..schemas import PlanStage, PlanState


class BaseAgent(ABC):
    """所有 Agent 的父类。"""

    name: str = "BaseAgent"

    def __init__(self, llm: LLMClient | None = None) -> None:
        self.llm = llm or LLMClient()

    # ── 模板方法：子类不要覆盖 ──────────────────────────
    async def run(self, state: PlanState) -> PlanState:
        started = time.perf_counter()
        try:
            state = await self.execute(state)
            cost_ms = (time.perf_counter() - started) * 1000
            state.trace.append(f"{self.name} 完成（{cost_ms:.0f}ms）")
            logger.info("[{}] 完成，耗时 {:.0f}ms", self.name, cost_ms)
        except Exception as exc:
            logger.exception("[{}] 执行失败", self.name)
            state.warnings.append(f"{self.name} 执行失败：{exc}")
            state.stage = PlanStage.FAILED
        return state

    # ── 子类必须实现 ────────────────────────────────
    @abstractmethod
    async def execute(self, state: PlanState) -> PlanState:
        ...

    # ── 工具方法 ────────────────────────────────────
    async def ask_llm(self, prompt: str, system: str = "") -> str:
        return await self.llm.complete(prompt, system)

    def note(self, state: PlanState, message: str) -> None:
        """往轨迹里写一条人类可读的记录，前端会渲染成时间线。"""
        state.trace.append(f"{self.name}: {message}")

    @staticmethod
    def pick_by_score(items: list[Any], scorer) -> Any:
        """通用「按分数取最优」，空列表返回 None。"""
        if not items:
            return None
        return max(items, key=scorer)
