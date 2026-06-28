"""
长期记忆 (LTM)：
- key = user.uid；
- 记录用户偏好、历史办事摘要、画像。
- 生产应替换为 Redis / 向量库。
"""
from __future__ import annotations
import asyncio
import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional


@dataclass
class UserProfile:
    uid: str
    preferred_features: List[str] = field(default_factory=list)        # ["每周一查课表", ...]
    interaction_history: List[str] = field(default_factory=list)       # 历史办事摘要
    nickname: Optional[str] = None
    department_extra: Optional[str] = None
    last_active_at: Optional[datetime] = None
    faq_topics: List[str] = field(default_factory=list)               # 经常问的话题


class LongTermMemory:
    """长期记忆 mock（进程内 dict），生产请换 Redis。"""

    def __init__(self) -> None:
        self._profiles: Dict[str, UserProfile] = {}
        self._lock = asyncio.Lock()

    async def get(self, uid: str) -> UserProfile:
        async with self._lock:
            if uid not in self._profiles:
                self._profiles[uid] = UserProfile(uid=uid)
            return self._profiles[uid]

    def _get_nolock(self, uid: str) -> UserProfile:
        """内部用：不加锁的 get，前提是调用方已经持锁。"""
        if uid not in self._profiles:
            self._profiles[uid] = UserProfile(uid=uid)
        return self._profiles[uid]

    async def add_preference(self, uid: str, pref: str) -> UserProfile:
        async with self._lock:
            p = self._get_nolock(uid)
            if pref not in p.preferred_features:
                p.preferred_features.append(pref)
            p.last_active_at = datetime.utcnow()
            return p

    async def add_history(self, uid: str, summary: str) -> UserProfile:
        async with self._lock:
            p = self._get_nolock(uid)
            p.interaction_history.append(summary)
            p.interaction_history = p.interaction_history[-50:]
            p.last_active_at = datetime.utcnow()
            return p

    async def add_faq_topic(self, uid: str, topic: str) -> UserProfile:
        async with self._lock:
            p = self._get_nolock(uid)
            if topic not in p.faq_topics:
                p.faq_topics.append(topic)
            p.last_active_at = datetime.utcnow()
            return p

    async def set_nickname(self, uid: str, nickname: str) -> None:
        async with self._lock:
            p = self._get_nolock(uid)
            p.nickname = nickname

    async def to_dict(self, uid: str) -> dict:
        p = await self.get(uid)
        return {
            "uid": p.uid,
            "preferred_features": p.preferred_features,
            "interaction_history": p.interaction_history,
            "nickname": p.nickname,
            "department_extra": p.department_extra,
            "faq_topics": p.faq_topics,
            "last_active_at": p.last_active_at.isoformat() if p.last_active_at else None,
        }


# 模块级单例
long_term = LongTermMemory()
