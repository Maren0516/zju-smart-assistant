"""
Tool 注册入口：导入本模块时会触发 @register_tool 装饰器注册。
main.py 在启动期调用 register_all_tools() 强制触发导入。
"""
from __future__ import annotations
from loguru import logger

# 导入即注册
from app.tools import (  # noqa: F401
    academic_schedule,
    score_query,
    attendance_query,
    oa_submit,
    oa_status,
    library_search,
    room_booking,
    canteen_menu,
    knowledge_search,
    web_search,
    send_notification,
    calendar_set,
)


def register_all_tools() -> None:
    from app.tools.base import tool_registry
    n = len(tool_registry.all())
    logger.info(f"[boot] tools registered: {n}")
