"""
短期记忆 (STM)：
- 滑动窗口保留最近 N 轮对话；
- 超出窗口时，调用 LLM 生成 3 句摘要压缩，追加至摘要区。
"""
from __future__ import annotations
import asyncio
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Optional

from app.config import settings
from app.llm.gateway import llm_gateway, LLMMessage


@dataclass
class Turn:
    role: str
    content: str
    name: Optional[str] = None


@dataclass
class SessionMemory:
    """一个会话内的全部短期记忆。"""
    session_id: str
    uid: str
    turns: Deque[Turn] = field(default_factory=deque)
    summary: str = ""
    skill_used: List[str] = field(default_factory=list)

    def add(self, role: str, content: str, name: Optional[str] = None) -> None:
        self.turns.append(Turn(role=role, content=content, name=name))
        if len(self.turns) > settings.stm_window_size:
            self._compress()

    def _compress(self) -> None:
        """把最早一轮挤到摘要里。"""
        oldest = self.turns.popleft()
        snippet = f"[{oldest.role}] {oldest.content[:80]}"
        if self.summary:
            self.summary = f"{self.summary} | {snippet}"
        else:
            self.summary = snippet
        # 摘要最多保留 800 字
        if len(self.summary) > 800:
            self.summary = self.summary[-800:]

    async def compress_with_llm(self) -> str:
        """调用 LLM 把整个窗口压缩成 3 句。"""
        if not self.turns:
            return self.summary
        history = "\n".join(f"[{t.role}] {t.content}" for t in self.turns)
        prompt = f"请把以下对话压缩为 3 句话以内的中文摘要，保留关键事实与意图：\n{history}"
        resp = await llm_gateway.chat(
            [LLMMessage("system", "你是简洁摘要助手"), LLMMessage("user", prompt)],
            task="summary",
            user_id=self.uid,
        )
        self.summary = resp.content
        return self.summary

    def to_openai_messages(self) -> List[dict]:
        msgs: List[dict] = []
        if self.summary:
            msgs.append({"role": "system", "content": f"【历史摘要】{self.summary}"})
        for t in self.turns:
            d = {"role": t.role, "content": t.content}
            if t.name:
                d["name"] = t.name
            msgs.append(d)
        return msgs


class ShortTermMemory:
    """进程内短期记忆管理：session_id -> SessionMemory。"""

    def __init__(self) -> None:
        self._sessions: Dict[str, SessionMemory] = {}
        self._lock = asyncio.Lock()

    async def get_or_create(self, session_id: str, uid: str) -> SessionMemory:
        async with self._lock:
            if session_id not in self._sessions:
                self._sessions[session_id] = SessionMemory(session_id=session_id, uid=uid)
            return self._sessions[session_id]

    async def append(
        self,
        session_id: str,
        role: str,
        content: str,
        name: Optional[str] = None,
    ) -> SessionMemory:
        sess = await self.get_or_create(session_id, uid=name or "anonymous")
        sess.add(role, content, name)
        return sess

    async def clear(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    def list_sessions(self, uid: str) -> List[SessionMemory]:
        return [s for s in self._sessions.values() if s.uid == uid]


# 模块级单例（与 engine.react 共用）
short_term = ShortTermMemory()
