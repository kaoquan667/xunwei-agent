"""全局配置。

设计原则：
1. 代码里不出现任何密钥，全部走环境变量或项目根目录的 .env；
2. 优先使用外部已注入的环境变量，.env 只做兜底（方便 CI / 容器部署）；
3. 不依赖 python-dotenv，自己解析 .env，少一个安装步骤就少一个报错来源。
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load_env_file() -> None:
    """把 .env 里还没设置的变量写进 os.environ。"""
    env_path = PROJECT_ROOT / ".env"
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            # setdefault：外部环境变量优先级更高
            os.environ.setdefault(key, value)


_load_env_file()


def _get_str(key: str, default: str) -> str:
    return (os.getenv(key) or default).strip() or default


def _get_int(key: str, default: int) -> int:
    try:
        return int((os.getenv(key) or "").strip() or default)
    except ValueError:
        return default


def _get_float(key: str, default: float) -> float:
    try:
        return float((os.getenv(key) or "").strip() or default)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """运行时配置快照。"""

    provider: str
    api_key: str
    base_url: str
    model: str
    temperature: float
    max_tokens: int
    parallel_timeout: float
    max_adjust_rounds: int
    host: str
    port: int
    log_level: str

    @property
    def llm_available(self) -> bool:
        """没配 Key 或显式 mock 时走本地规则引擎。"""
        return self.provider != "mock" and bool(self.api_key)


def load_settings() -> Settings:
    return Settings(
        provider=_get_str("LLM_PROVIDER", "mock").lower(),
        api_key=_get_str("LLM_API_KEY", ""),
        base_url=_get_str("LLM_BASE_URL", "https://api.siliconflow.cn/v1").rstrip("/"),
        model=_get_str("LLM_MODEL", "Qwen/Qwen2.5-7B-Instruct"),
        temperature=_get_float("LLM_TEMPERATURE", 0.7),
        max_tokens=_get_int("LLM_MAX_TOKENS", 1024),
        parallel_timeout=_get_float("PARALLEL_TIMEOUT", 30.0),
        max_adjust_rounds=_get_int("MAX_ADJUST_ROUNDS", 3),
        host=_get_str("API_HOST", "127.0.0.1"),
        port=_get_int("API_PORT", 8000),
        log_level=_get_str("LOG_LEVEL", "INFO").upper(),
    )


settings = load_settings()
