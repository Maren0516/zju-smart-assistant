"""tool_score_query：查询成绩。"""
from __future__ import annotations
from typing import Any, Dict, List

from app.tools.base import BaseTool, ToolContext, ToolResult, register_tool
from app.data.mock_data import SCORES_DB


@register_tool
class ScoreQueryTool(BaseTool):
    tool_id = "tool_score_query"
    name = "查询成绩"
    method = "GET"
    endpoint = "https://jwxt.school.edu.cn/api/scores"
    description = "查询学生成绩单，支持按学期/课程过滤。"
    required_role = ["student", "teacher", "admin"]
    params_schema = {
        "uid": "学号",
        "semester": "可选学期",
        "course_id": "可选课程号",
    }
    response_schema = {
        "courses": [
            {"course_name": "数据结构", "credit": 3.0, "score": 92, "grade_point": 4.0, "teacher": "张建国"}
        ],
        "gpa": 3.85,
    }
    timeout_ms = 3000

    async def run(self, ctx: ToolContext) -> ToolResult:
        uid = ctx.args.get("uid") or ctx.user.uid
        course_id = ctx.args.get("course_id")
        all_courses: List[Dict[str, Any]] = SCORES_DB.get(uid, [])
        if course_id:
            all_courses = [c for c in all_courses if c.get("course_id") == course_id]

        scored = [c for c in all_courses if isinstance(c.get("score"), (int, float))]
        if scored:
            total_credit = sum(c["credit"] for c in scored)
            gpa = round(sum(c["credit"] * c["grade_point"] for c in scored) / total_credit, 2)
        else:
            gpa = 0.0

        return ToolResult(ok=True, data={"courses": all_courses, "gpa": gpa})
