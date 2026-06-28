"""
分层上下文加载器：按 token 预算控制热/温/冷三层注入。
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.config import settings
from app.memory.stm import SessionMemory
from app.memory.ltm import UserProfile


# Token 预算（粗略用字符数 / 2）
BUDGET_HOT = 400
BUDGET_WARM = 800
BUDGET_COLD = 1200


@dataclass
class LayeredContext:
    hot: str = ""         # 系统提示词 + 用户基础信息
    warm: str = ""        # session 摘要 + 近 8 轮
    cold: str = ""        # LTM + 知识库检索
    tokens_estimate: int = 0
    sources: List[str] = field(default_factory=list)

    def render(self) -> str:
        parts = []
        if self.warm:
            parts.append(f"【温层 · 当前会话】\n{self.warm}")
        if self.cold:
            parts.append(f"【冷层 · 知识/画像】\n{self.cold}")
        return "\n\n".join(parts)


class MemoryLoader:
    """构造 LayeredContext。"""

    def __init__(self, ltm) -> None:
        self.ltm = ltm

    async def build(
        self,
        session: SessionMemory,
        profile: UserProfile,
        knowledge_hits: Optional[List[Dict[str, Any]]] = None,
    ) -> LayeredContext:
        ctx = LayeredContext()

        # 温层：摘要 + 最近 N 轮
        warm_parts: List[str] = []
        if session.summary:
            warm_parts.append(f"历史摘要：{session.summary}")
        for t in list(session.turns)[-settings.stm_window_size:]:
            warm_parts.append(f"[{t.role}] {t.content[:200]}")
        if session.skill_used:
            warm_parts.append(f"已用 Skill: {', '.join(session.skill_used[-5:])}")
        ctx.warm = "\n".join(warm_parts)[: BUDGET_WARM * 2]

        # 冷层：LTM + 知识库
        cold_parts: List[str] = []
        if profile.preferred_features:
            cold_parts.append(f"用户偏好：{', '.join(profile.preferred_features)}")
        if profile.faq_topics:
            cold_parts.append(f"常问话题：{', '.join(profile.faq_topics)}")
        if profile.interaction_history:
            cold_parts.append("近期办事摘要：\n" + "\n".join(f"- {h}" for h in profile.interaction_history[-5:]))
        if knowledge_hits:
            ctx.sources = [h.get("doc", {}).get("title", "doc") for h in knowledge_hits]
            for h in knowledge_hits[:3]:
                snippet = h.get("snippet", h.get("doc", {}).get("content", ""))[:300]
                cold_parts.append(f"📄 {h.get('doc', {}).get('title', 'doc')}: {snippet}")
        ctx.cold = "\n".join(cold_parts)[: BUDGET_COLD * 2]

        ctx.tokens_estimate = (
            len(ctx.hot) // 2 + len(ctx.warm) // 2 + len(ctx.cold) // 2
        )
        return ctx
