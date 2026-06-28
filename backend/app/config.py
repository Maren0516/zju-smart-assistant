"""
应用配置：集中读取环境变量与服务地址。
内置多个 LLM 服务商 preset，方便切换。
"""
from functools import lru_cache
from typing import Dict
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMProfile:
    """单个 LLM 服务商 preset。"""
    def __init__(self, provider: str, base_url: str, model: str, label: str, supports_tools: bool = True, api_key: str = ""):
        self.provider = provider
        self.base_url = base_url
        self.model = model
        self.label = label
        self.supports_tools = supports_tools
        self.api_key = api_key

    def __repr__(self) -> str:
        return f"<LLMProfile {self.label} model={self.model}>"


# ============ LLM 服务商预设 ============

LLM_PRESETS: Dict[str, LLMProfile] = {
    "mock": LLMProfile(
        provider="mock", base_url="", model="mock",
        label="🧪 Mock (本地)", supports_tools=False,
    ),
    "doubao": LLMProfile(
        provider="openai", base_url="https://ark.cn-beijing.volces.com/api/v3",
        model="doubao-seed-evolving", label="🔥 豆包 doubao-seed-evolving", supports_tools=True,
    ),
    "doubao-pro": LLMProfile(
        provider="openai", base_url="https://ark.cn-beijing.volces.com/api/v3",
        model="doubao-pro-32k", label="🔥 豆包 Pro 32K", supports_tools=True,
    ),
    "doubao-lite": LLMProfile(
        provider="openai", base_url="https://ark.cn-beijing.volces.com/api/v3",
        model="doubao-lite-32k", label="🔥 豆包 Lite 32K", supports_tools=True,
    ),
    "qwen": LLMProfile(
        provider="openai", base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model="qwen-plus", label="☁ 通义千问 Plus", supports_tools=True,
    ),
    "zhipu": LLMProfile(
        provider="openai", base_url="https://open.bigmodel.cn/api/paas/v4",
        model="glm-4-flash", label="🧠 智谱 GLM-4-Flash", supports_tools=True,
    ),
    "deepseek": LLMProfile(
        provider="openai", base_url="https://api.deepseek.com/v1",
        model="deepseek-chat", label="🐳 DeepSeek Chat", supports_tools=True,
    ),
    "moonshot": LLMProfile(
        provider="openai", base_url="https://api.moonshot.cn/v1",
        model="moonshot-v1-8k", label="🌙 Moonshot Kimi", supports_tools=True,
    ),
    "openai": LLMProfile(
        provider="openai", base_url="https://api.openai.com/v1",
        model="gpt-4o-mini", label="🤖 OpenAI gpt-4o-mini", supports_tools=True,
    ),
}


class Settings(BaseSettings):
    """应用配置。"""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="ZJU_", extra="ignore")

    # 应用
    app_name: str = "ZJU Smart Assistant"
    debug: bool = True
    host: str = "0.0.0.0"
    port: int = 8000

    # LLM (env: ZJU_LLM_PROFILE=doubao)
    llm_profile: str = "doubao"            # 在 LLM_PRESETS 中选一个
    llm_api_key: str = ""                   # 空字符串表示从 env 读
    llm_timeout: float = 90.0               # 真实 LLM 调用较慢,留足余量
    llm_temperature: float = 0.1            # 降低随机性,避免重复输出
    llm_max_tokens: int = 2048
    # 单点覆盖（env 可改 model / base_url / api_key）
    llm_model_override: str = ""            # ZJU_LLM_MODEL_OVERRIDE
    llm_base_url_override: str = ""         # ZJU_LLM_BASE_URL_OVERRIDE
    # 思考模式（豆包 doubao-seed-* 默认开启很啰嗦,关掉更干脆）
    llm_disable_thinking: bool = True       # ZJU_LLM_DISABLE_THINKING

    # 限流
    rate_limit_per_user_per_day: int = 100

    # 缓存
    cache_ttl_seconds: int = 3600

    # 记忆
    stm_window_size: int = 8
    ltm_top_k: int = 5

    # 向量库
    vector_backend: str = "mock"
    qdrant_url: str = "http://localhost:6333"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # JWT
    jwt_secret: str = "zju-smart-assistant-dev-secret"
    jwt_alg: str = "HS256"
    jwt_expire_minutes: int = 60 * 12

    # 当前学期
    current_semester: str = "2025-2026-2"

    # ReAct
    react_max_iterations: int = 6

    # ---------- 派生属性 ----------

    def get_llm(self) -> LLMProfile:
        """根据 profile 名称获取 LLMProfile。如果 env 覆盖了 base_url/model/api_key，使用覆盖值。"""
        from copy import copy
        profile = LLM_PRESETS.get(self.llm_profile, LLM_PRESETS["mock"])
        p = copy(profile)
        # 优先从 settings 读取（pydantic 已加载 env），再退到 os.environ
        api_key = self.llm_api_key or __import__("os").getenv("ZJU_LLM_API_KEY", "")
        if api_key:
            p.api_key = api_key
        if self.llm_model_override:
            p.model = self.llm_model_override
        if self.llm_base_url_override:
            p.base_url = self.llm_base_url_override
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
