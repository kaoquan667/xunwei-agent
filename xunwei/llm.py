"""LLM 客户端：一个极薄的 OpenAI 兼容接口封装。

为什么要有 mock 模式？
  多智能体系统的价值在「怎么编排」，不在「模型有多强」。
  默认走 mock，任何人 clone 下来 `python cli.py` 就能看到完整流程跑通，
  不需要注册账号、不需要充值。配了 Key 再切换到真实模型，编排代码一行不用改。
"""

from __future__ import annotations

import logging

from .config import Settings, settings

logger = logging.getLogger(__name__)

MOCK_REPLY = "[mock] 未配置真实模型，本次由本地规则引擎给出结果。"


class LLMClient:
    """异步 LLM 客户端，兼容 OpenAI /chat/completions 协议。"""

    def __init__(self, conf: Settings | None = None) -> None:
        self.conf = conf or settings

    @property
    def enabled(self) -> bool:
        return self.conf.llm_available

    async def complete(self, prompt: str, system: str = "") -> str:
        """返回模型文本；未配置或调用失败时返回 mock 文本，绝不抛异常打断流程。"""
        if not self.enabled:
            return MOCK_REPLY
        try:
            return await self._call(prompt, system)
        except Exception as exc:  # 网络抖动不该让整条 Pipeline 挂掉
            logger.warning("LLM 调用失败，降级为 mock：%s", exc)
            return MOCK_REPLY

    async def _call(self, prompt: str, system: str) -> str:
        import httpx

        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.conf.model,
            "messages": messages,
            "temperature": self.conf.temperature,
            "max_tokens": self.conf.max_tokens,
        }
        headers = {
            "Authorization": f"Bearer {self.conf.api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                f"{self.conf.base_url}/chat/completions", json=payload, headers=headers
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
