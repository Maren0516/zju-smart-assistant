"""
Skill 基类与注册表：
Skill 封装业务能力，ReAct 引擎通过意图路由到 Skill，
Skill 内部再调用若干 Tool 完成 IO。
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from loguru import logger

from app.models.schemas import Role, User


@dataclass
class SkillContext:
    user: User
    query: str
    session_id: str
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ToolCallSpec:
    """Skill 在 plan 阶段声明要调用的 Tool 列表。"""
    tool_id: str
    args: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SkillPlan:
    """Skill 的执行计划，由 ReAct 引擎消费。"""
    skill_id: str
    thought: str
    tool_calls: List[ToolCallSpec] = field(default_factory=list)
    # 是否需要继续循环（不完整结果时由 ReAct 发起下一轮）
    is_complete: bool = True
    # 失败时降级消息
    fallback: Optional[str] = None


class BaseSkill:
    skill_id: str = ""
    name: str = ""
    version: str = "1.0"
    description: str = ""
    trigger_intents: List[str] = []
    required_role: List[Role] = []
    tools_required: List[str] = []
    fallback: str = "请联系相关部门"

    # ----------- 子类可重写 -----------

    def matches(self, query: str) -> bool:
        """是否匹配用户意图（关键词 + 正则）。"""
        for kw in self.trigger_intents:
            if kw.lower() in query.lower():
                return True
        return False

    async def plan(self, ctx: SkillContext) -> SkillPlan:
        """根据用户输入产出执行计划（Tool 调用序列）。"""
        raise NotImplementedError

    async def render(self, ctx: SkillContext, tool_results: Dict[str, Any]) -> str:
        """把 Tool 结果渲染为自然语言回复。"""
        raise NotImplementedError

    def info(self) -> Dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "trigger_intents": self.trigger_intents,
            "required_role": self.required_role,
            "tools_required": self.tools_required,
        }


# ----------- 注册表 -----------

class SkillRegistry:
    def __init__(self) -> None:
        self._skills: Dict[str, BaseSkill] = {}

    def register(self, skill: BaseSkill) -> None:
        if not skill.skill_id:
            raise ValueError("skill_id 不能为空")
        if skill.skill_id in self._skills:
            logger.warning(f"skill {skill.skill_id} 重复注册，将被覆盖")
        self._skills[skill.skill_id] = skill
        logger.info(f"[skill-registry] +{skill.skill_id} ({skill.name})")

    def get(self, skill_id: str) -> BaseSkill:
        if skill_id not in self._skills:
            raise KeyError(f"Skill {skill_id} 未注册")
        return self._skills[skill_id]

    def all(self) -> List[BaseSkill]:
        return list(self._skills.values())

    def route(self, query: str) -> Optional[BaseSkill]:
        """根据 query 路由到第一个匹配的 Skill。"""
        for s in self._skills.values():
            if s.matches(query):
                return s
        return None

    def info(self) -> List[Dict[str, Any]]:
        return [s.info() for s in self.all()]


skill_registry = SkillRegistry()


def register_skill(cls: type) -> type:
    inst = cls()
    skill_registry.register(inst)
    return cls
