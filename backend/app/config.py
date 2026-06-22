"""LLM 配置加载器。

从 backend/.env 读取接入模型所需配置（provider / model / api_key / base_url）。
.env 已在 .gitignore 中，密钥不入库。

用法：
    from app.config import settings
    settings.llm_api_key
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # python-dotenv 未安装时降级：仅依赖进程环境变量
    load_dotenv = None  # type: ignore[assignment]


# backend/.env —— config.py 位于 backend/app/，上两级即 backend/
_ENV_PATH = Path(__file__).resolve().parents[1] / ".env"

if load_dotenv is not None and _ENV_PATH.exists():
    load_dotenv(_ENV_PATH)


def _env(key: str, default: str = "") -> str:
    return os.environ.get(key, default)


@dataclass(frozen=True)
class Settings:
    """全局配置（从 .env / 环境变量读取）。"""

    # LLM provider：openai | anthropic
    llm_provider: str = _env("LLM_PROVIDER", "openai")

    # 模型名称
    llm_model: str = _env("LLM_MODEL", "deepseek-v4-flash")

    # API Key
    llm_api_key: str = _env("LLM_API_KEY")

    # OpenAI 兼容 base_url
    llm_base_url: str = _env("LLM_BASE_URL", "https://api.deepseek.com")

    # Anthropic 兼容 base_url
    llm_anthropic_base_url: str = _env(
        "LLM_ANTHROPIC_BASE_URL", "https://api.deepseek.com/anthropic"
    )

    # 可选参数
    llm_timeout: int = int(_env("LLM_TIMEOUT", "60") or "60")
    llm_temperature: float = float(_env("LLM_TEMPERATURE", "0.3") or "0.3")

    @property
    def base_url(self) -> str:
        """按 provider 返回对应的 base_url。"""
        if self.llm_provider == "anthropic":
            return self.llm_anthropic_base_url
        return self.llm_base_url

    def is_configured(self) -> bool:
        """是否已配置可用密钥。"""
        return bool(self.llm_api_key) and bool(self.llm_model)


settings = Settings()
