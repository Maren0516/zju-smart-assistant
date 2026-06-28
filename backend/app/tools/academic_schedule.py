"""tool_academic_schedule：获取个人课表。"""
from __future__ import annotations
from typing import Any, Dict, List

from app.tools.base import BaseTool, ToolContext, ToolResult, register_tool
from app.data.mock_data import schedule_for


@register_tool
class AcademicScheduleTool(BaseTool):
    tool_id = "tool_academic_schedule"
    name = "获取课表"
    method = "GET"
    endpoint = "https://jwxt.school.edu.cn/api/schedule"
    description = "获取学生/教师本学期课表，支持按学期/日期过滤。"
    required_role = ["student", "teacher", "admin"]
    params_schema = {
        "uid": "学号/工号",
        "semester": "学期，如 2025-2026-2（缺省当前学期）",
        "date": "指定日期 YYYY-MM-DD（可选，按天返回）",
    }
    response_schema = {
        "courses": [
            {"day": "周一", "time": "08:00-09:40", "name": "课程名", "room": "教室", "weeks": "1-16"}
        ]
    }
    timeout_ms = 3000

    async def run(self, ctx: ToolContext) -> ToolResult:
        uid = ctx.args.get("uid") or ctx.user.uid
        semester = ctx.args.get("semester", "2025-2026-2")
        date = ctx.args.get("date")
        courses: List[Dict[str, Any]] = schedule_for(uid, semester)

        if date:
            # 极简 date -> weekday 映射：仅做 demo
            from datetime import datetime
            try:
                d = datetime.strptime(date, "%Y-%m-%d")
                weekday_map = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
                target = weekday_map[d.weekday()]
                courses = [c for c in courses if c["day"] == target]
            except ValueError:
                return ToolResult(ok=False, error=f"日期格式错误：{date}")

        return ToolResult(ok=True, data={"semester": semester, "date": date, "courses": courses})
