"""LLM 配置加载器。

从 backend/.env 读取接入模型所需配置（provider / model / api_key / base_url）。
.env 已在 .gitignore 中，密钥不入库。

读取策略：优先用 python-dotenv（若已安装）；否则用内置简易解析器兜底，
保证未安装 dotenv 时也能读 .env。进程已有的环境变量优先级最高（不被 .env 覆盖）。

用法：
    from app.config import settings
    settings.llm_api_key
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# backend/.env —— config.py 位于 backend/app/，上两级即 backend/
_ENV_PATH = Path(__file__).resolve().parents[1] / ".env"


def _load_env_file(path: Path) -> None:
    """简易 .env 解析器：KEY=VALUE，忽略注释与空行，去引号。

    仅在 os.environ 中不存在该 key 时写入，保证真实环境变量优先。
    """
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        # 去掉成对的单/双引号
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key and key not in os.environ:
            os.environ[key] = value


# 优先用 python-dotenv（更健壮），不可用则用内置解析器
try:
    from dotenv import load_dotenv  # type: ignore

    if _ENV_PATH.exists():
        load_dotenv(_ENV_PATH, override=False)
except ImportError:
    _load_env_file(_ENV_PATH)
else:
    # dotenv 不会解析注释内联等边角；再补一遍内置解析，确保覆盖
    _load_env_file(_ENV_PATH)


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

    # 数据库连接
    database_url: str = _env(
        "DATABASE_URL",
        "postgresql://postgres:xiyanchuan@localhost:5432/infoloom",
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

    @property
    def database_sync_url(self) -> str:
        """同步数据库连接（SQLAlchemy sync driver）。"""
        return self.database_url

    def is_configured(self) -> bool:
        """是否已配置可用密钥。"""
        return bool(self.llm_api_key) and bool(self.llm_model)


settings = Settings()
