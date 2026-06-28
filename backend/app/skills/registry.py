"""
Skill 注册入口：导入即触发 @register_skill。
"""
from __future__ import annotations
from loguru import logger

from app.skills import (  # noqa: F401
    academic_query,
    admin_process,
    research_support,
    campus_life,
    general_qa,
    notification,
)


def register_all_skills() -> None:
    from app.skills.base import skill_registry
    n = len(skill_registry.all())
    logger.info(f"[boot] skills registered: {n}")
