"""skill_admin_process：行政办事。"""
from __future__ import annotations
from typing import Any, Dict

from app.skills.base import BaseSkill, SkillContext, SkillPlan, ToolCallSpec, register_skill
from app.data.mock_data import OA_TEMPLATES


@register_skill
class AdminProcessSkill(BaseSkill):
    skill_id = "skill_admin_process"
    name = "行政办事"
    version = "1.0"
    description = "引导表单流程：报到、离校、证明开具等。"
    trigger_intents = [
        "我要请假", "我要离校", "开在读证明", "申请缓考", "报到",
        "证明开具", "补办校园卡", "学生证补办", "成绩单",
    ]
    required_role = ["student", "teacher", "staff", "admin"]
    tools_required = ["tool_oa_submit", "tool_oa_status"]
    fallback = "如流程无法在线提交，请到对应学院办公室线下办理。"

    async def plan(self, ctx: SkillContext) -> SkillPlan:
        q = ctx.query
        tpl_id = None
        title = "OA 流程"
        if "请假" in q:
            tpl_id, title = "tpl_leave", "请假申请"
        elif "离校" in q:
            tpl_id, title = "tpl_off_campus", "离校申请"
        elif "证明" in q or "成绩单" in q:
            tpl_id, title = "tpl_certificate", "在读证明开具"

        if tpl_id:
            tpl = next((t for t in OA_TEMPLATES if t["id"] == tpl_id), None)
            thought = f"识别为「{title}」流程，将引导用户填写表单后调用 tool_oa_submit。"
            return SkillPlan(
                skill_id=self.skill_id,
                thought=thought,
                tool_calls=[ToolCallSpec(tool_id="tool_oa_submit", args={
                    "tpl_id": tpl_id,
                    "title": title,
                    "form": {f: "" for f in (tpl or {}).get("form_fields", [])},
                })],
                is_complete=True,
                fallback=self.fallback,
            )

        # 否则先查已有 OA 状态
        thought = "未识别具体流程，查询用户已有 OA 记录。"
        return SkillPlan(
            skill_id=self.skill_id,
            thought=thought,
            tool_calls=[ToolCallSpec(tool_id="tool_oa_status", args={"uid": ctx.user.uid})],
            is_complete=True,
            fallback=self.fallback,
        )

    async def render(self, ctx: SkillContext, tool_results: Dict[str, Any]) -> str:
        for tid, res in tool_results.items():
            if not res.get("ok"):
                continue
            data = res.get("data") or {}
            if tid == "tool_oa_submit":
                fields = list(data.get("form", {}).keys())
                field_text = "\n".join(f"- **{f}**：{data['form'].get(f) or '未填写'}" for f in fields)
                return (
                    f"✅ 已为您发起 **{data['title']}**\n\n"
                    f"- 流程编号：`{data['record_id']}`\n"
                    f"- 状态：{data['status']}\n"
                    f"- 提交时间：{data['submitted_at']}\n\n"
                    f"请补全以下字段后重新提交：\n{field_text}\n\n"
                    f"提交后可在「我的 OA」中跟踪进度。"
                )
            if tid == "tool_oa_status":
                records = data.get("records", [])
                if not records:
                    return "📂 您还没有 OA 流程记录，告诉我您想办理什么（例如「请假」「开证明」）。"
                lines = ["📂 您的 OA 记录："]
                for r in records:
                    lines.append(f"- `{r['record_id']}` · {r['title']} · **{r['status']}**（{r['submitted_at']}）")
                return "\n".join(lines)
        return self.fallback
