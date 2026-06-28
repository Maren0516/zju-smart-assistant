"""skill_academic_query：教务查询。"""
from __future__ import annotations
import re
from typing import Any, Dict

from app.skills.base import BaseSkill, SkillContext, SkillPlan, ToolCallSpec, register_skill


@register_skill
class AcademicQuerySkill(BaseSkill):
    skill_id = "skill_academic_query"
    name = "教务查询"
    version = "1.0"
    description = "支持学生查询个人课表、成绩单、考勤记录、选课结果；支持教师查询课程学生名单、课堂考勤汇总。"
    trigger_intents = [
        "我的课表", "这学期有什么课", "查一下我的成绩", "GPA", "绩点", "分数", "成绩单",
        "我上次课缺勤了吗", "今天有什么课", "下周四有没有课", "选课", "考勤",
    ]
    required_role = ["student", "teacher"]
    tools_required = ["tool_academic_schedule", "tool_score_query", "tool_attendance_query"]
    fallback = "如查询失败，请前往教务处网站或联系教务员。"

    def matches(self, query: str) -> bool:
        if super().matches(query):
            return True
        # 正则扩展：日期 + 课/课表
        if re.search(r"(下?(这|本|上)?\s*(周|星期|周[一二三四五六日天]|周[末]?)).*(课|课表)", query):
            return True
        return False

    async def plan(self, ctx: SkillContext) -> SkillPlan:
        q = ctx.query
        # 1. 意图细分
        if any(k in q for k in ["成绩", "GPA", "绩点"]):
            query_type = "score"
            tool_id = "tool_score_query"
        elif any(k in q for k in ["缺勤", "考勤", "请假记录"]):
            query_type = "attendance"
            tool_id = "tool_attendance_query"
        else:
            query_type = "schedule"
            tool_id = "tool_academic_schedule"

        # 2. 抽取日期
        date = self._extract_date(q)

        thought = (
            f"用户查询被归类为「教务查询/{query_type}」；"
            + (f"检测到具体日期 {date}。" if date else "未指定具体日期，按当前周返回。")
            + f"将调用 {tool_id}。"
        )

        return SkillPlan(
            skill_id=self.skill_id,
            thought=thought,
            tool_calls=[ToolCallSpec(tool_id=tool_id, args={
                "uid": ctx.user.uid,
                **({"date": date} if date else {}),
            })],
            is_complete=True,
            fallback=self.fallback,
        )

    async def render(self, ctx: SkillContext, tool_results: Dict[str, Any]) -> str:
        # 找到第一个 ok 的结果
        for tid, res in tool_results.items():
            if not res.get("ok"):
                continue
            data = res.get("data") or {}
            if tid == "tool_academic_schedule":
                courses = data.get("courses", [])
                if not courses:
                    return "📅 您当天没有课程安排。"
                lines = ["📅 您的课程安排："]
                for c in courses:
                    lines.append(f"- {c['day']} {c['time']} **{c['name']}** @ {c['room']}（{c['weeks']} 周）")
                return "\n".join(lines)
            if tid == "tool_score_query":
                gpa = data.get("gpa", 0)
                courses = data.get("courses", [])
                lines = [f"📊 本学期绩点 **{gpa}**", "", "课程明细："]
                for c in courses:
                    lines.append(f"- {c['course_name']}（{c['credit']} 学分）：{c['score']} 分（{c['grade_point']}）· {c['teacher']}")
                return "\n".join(lines)
            if tid == "tool_attendance_query":
                records = data.get("records", [])
                if not records:
                    return "📋 近 7 天无考勤记录。"
                lines = ["📋 您的考勤记录："]
                for r in records:
                    lines.append(f"- {r['date']} {r['course']}：{r['status']}（签到 {r['checkin_time']}）")
                absent = data.get("absent_count", 0)
                if absent:
                    lines.append(f"\n⚠️ 缺勤次数：{absent}")
                return "\n".join(lines)
        return "抱歉，我没有拿到您的数据。请稍后再试，或前往教务系统查询。"

    @staticmethod
    def _extract_date(q: str) -> str | None:
        """简易日期抽取：返回 YYYY-MM-DD 或 None。"""
        m = re.search(r"(20\d{2})[-/年](\d{1,2})[-/月](\d{1,2})", q)
        if m:
            return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
        return None
