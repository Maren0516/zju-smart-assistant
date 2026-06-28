"""skill_notification：通知与提醒。"""
from __future__ import annotations
import re
from datetime import datetime, timedelta
from typing import Any, Dict

from app.skills.base import BaseSkill, SkillContext, SkillPlan, ToolCallSpec, register_skill


@register_skill
class NotificationSkill(BaseSkill):
    skill_id = "skill_notification"
    name = "通知与提醒"
    version = "1.0"
    description = "设置提醒、查看最新通知、向用户推送消息。"
    trigger_intents = [
        "提醒我", "设置提醒", "提醒", "查看通知", "最新通知", "公告",
        "帮我提醒", "明天提醒我", "通知", "推送",
    ]
    required_role = ["student", "teacher", "staff", "admin"]
    tools_required = ["tool_calendar_set", "tool_send_notification", "tool_knowledge_search"]
    fallback = "如需推送，请联系学院管理员。"

    async def plan(self, ctx: SkillContext) -> SkillPlan:
        q = ctx.query
        # 1. 提醒场景
        m = re.search(r"(\d{1,2})\s*点(半|30|15)?", q)
        if "提醒" in q or m:
            when = (datetime.utcnow() + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)
            if m:
                hour = int(m.group(1))
                minute = 30 if m.group(2) in ("半", "30") else (15 if m.group(2) == "15" else 0)
                when = when.replace(hour=hour, minute=minute)
            return SkillPlan(
                skill_id=self.skill_id,
                thought="识别为「设置提醒」场景，将写入用户日历。",
                tool_calls=[ToolCallSpec(tool_id="tool_calendar_set", args={
                    "title": f"提醒：{ctx.query}",
                    "time": when.isoformat(),
                    "note": "由智能助理小慧创建",
                })],
                is_complete=True,
                fallback=self.fallback,
            )
        # 2. 查看通知
        if any(k in q for k in ["通知", "公告", "最新"]):
            return SkillPlan(
                skill_id=self.skill_id,
                thought="识别为「查看通知」场景，从公告知识库检索。",
                tool_calls=[ToolCallSpec(tool_id="tool_knowledge_search", args={"query": q, "kb": "kb_announcements"})],
                is_complete=True,
                fallback=self.fallback,
            )
        return SkillPlan(
            skill_id=self.skill_id,
            thought="未明确子场景，检索公告知识库。",
            tool_calls=[ToolCallSpec(tool_id="tool_knowledge_search", args={"query": q, "kb": "kb_announcements"})],
            is_complete=True,
            fallback=self.fallback,
        )

    async def render(self, ctx: SkillContext, tool_results: Dict[str, Any]) -> str:
        for tid, res in tool_results.items():
            if not res.get("ok"):
                continue
            data = res.get("data") or {}
            if tid == "tool_calendar_set":
                return (
                    f"⏰ 已为您创建提醒：\n\n"
                    f"- 标题：{data['title']}\n"
                    f"- 触发时间：{data['time']}\n"
                    f"- 备注：{data.get('note') or '无'}\n"
                    f"- 事件 id：`{data['event_id']}`"
                )
            if tid == "tool_knowledge_search":
                hits = data.get("hits", [])
                if hits:
                    lines = ["📣 最新通知："]
                    for h in hits[:3]:
                        lines.append(f"- **{h['title']}** ({h['source']})\n  {h['snippet']}")
                    return "\n".join(lines)
        return self.fallback
