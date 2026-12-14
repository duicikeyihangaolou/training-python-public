from __future__ import annotations

import os

from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai_compatible import OpenAICompatibleProvider

DEFAULT_BASE_URL = "https://gateway.jingyuan.ai/v1"
DEFAULT_MODEL = "DeepSeek-V4.1-Flash"


def require_api_key() -> str:
    key = os.environ.get("API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "缺少环境变量 API_KEY。export API_KEY=... 后重试。"
        )
    return key


def get_model_name() -> str:
    return os.environ.get("MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL


def get_base_url() -> str:
    return os.environ.get("API_BASE", DEFAULT_BASE_URL).rstrip("/")


def build_model() -> OpenAIChatModel:
    provider = OpenAICompatibleProvider(
        "jingyuan",
        base_url=get_base_url(),
        api_key=require_api_key(),
    )
    return OpenAIChatModel(get_model_name(), provider=provider)
