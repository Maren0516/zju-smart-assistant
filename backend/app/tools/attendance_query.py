"""tool_attendance_query：查询考勤。"""
from __future__ import annotations
from typing import Any, Dict

from app.tools.base import BaseTool, ToolContext, ToolResult, register_tool
from app.data.mock_data import ATTENDANCE_DB


@register_tool
class AttendanceQueryTool(BaseTool):
    tool_id = "tool_attendance_query"
    name = "查询考勤"
    method = "GET"
    endpoint = "https://smartclass.school.edu.cn/api/attendance"
    description = "查询学生考勤记录，可按日期/课程过滤。"
    required_role = ["student", "teacher", "admin"]
    params_schema = {"uid": "学号", "course": "可选课程名", "date": "可选日期"}
    response_schema = {
        "records": [
            {"date": "2026-06-23", "course": "数据结构", "status": "出勤", "checkin_time": "08:01"}
        ]
    }
    timeout_ms = 3000

    async def run(self, ctx: ToolContext) -> ToolResult:
        uid = ctx.args.get("uid") or ctx.user.uid
        course = ctx.args.get("course")
        date = ctx.args.get("date")
        records = ATTENDANCE_DB.get(uid, [])
        if course:
            records = [r for r in records if r["course"] == course]
        if date:
            records = [r for r in records if r["date"] == date]
        return ToolResult(ok=True, data={"records": records, "absent_count": sum(1 for r in records if r["status"] == "缺勤")})
