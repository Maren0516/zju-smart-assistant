"""tool_calendar_set：设置提醒。"""
from __future__ import annotations
import uuid
from datetime import datetime
from typing import Any, Dict

from app.tools.base import BaseTool, ToolContext, ToolResult, register_tool


@register_tool
class CalendarSetTool(BaseTool):
    tool_id = "tool_calendar_set"
    name = "设置提醒"
    method = "POST"
    endpoint = "https://cal.school.edu.cn/api/event"
    description = "在用户日历上创建一个提醒事件。"
    required_role = ["student", "teacher", "staff", "admin"]
    params_schema = {"title": "事件标题", "time": "触发时间 ISO 字符串", "note": "备注"}
    response_schema = {"event_id": "EV-...", "status": "已添加"}
    timeout_ms = 2000

    async def run(self, ctx: ToolContext) -> ToolResult:
        title = ctx.args.get("title")
        time_str = ctx.args.get("time")
        note = ctx.args.get("note", "")
        if not (title and time_str):
            return ToolResult(ok=False, error="title/time 必填")
        event_id = "EV-" + uuid.uuid4().hex[:8].upper()
        return ToolResult(ok=True, data={
            "event_id": event_id,
            "uid": ctx.user.uid,
            "title": title,
            "time": time_str,
            "note": note,
            "status": "已添加",
            "created_at": datetime.utcnow().isoformat(),
        })
