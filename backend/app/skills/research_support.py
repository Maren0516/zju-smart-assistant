"""skill_research_support：科研支持。"""
from __future__ import annotations
from typing import Any, Dict

from app.skills.base import BaseSkill, SkillContext, SkillPlan, ToolCallSpec, register_skill


@register_skill
class ResearchSupportSkill(BaseSkill):
    skill_id = "skill_research_support"
    name = "科研支持"
    version = "1.0"
    description = "对接科研管理系统：项目申报、经费报销、论文查重、流程查询。"
    trigger_intents = [
        "经费报销", "报销流程", "项目申报", "国基申报", "国家自然科学基金",
        "论文查重", "科研经费", "科研项目", "差旅报销",
    ]
    required_role = ["teacher", "admin"]
    tools_required = ["tool_oa_submit", "tool_oa_status", "tool_knowledge_search"]
    fallback = "请到科研院或财务处线下办理。"

    async def plan(self, ctx: SkillContext) -> SkillPlan:
        q = ctx.query
        if "报销" in q or "差旅" in q:
            thought = "识别为「经费报销」场景：先调用知识库检索流程，再发起 OA 草稿。"
            return SkillPlan(
                skill_id=self.skill_id,
                thought=thought,
                tool_calls=[
                    ToolCallSpec(tool_id="tool_knowledge_search", args={"query": "科研经费报销操作指引", "kb": "kb_research"}),
                    ToolCallSpec(tool_id="tool_oa_submit", args={"tpl_id": "tpl_reimburse", "title": "科研经费报销"}),
                ],
                is_complete=True,
                fallback=self.fallback,
            )
        if "申报" in q or "国基" in q or "基金" in q:
            thought = "识别为「项目申报」场景：先检索申报指南。"
            return SkillPlan(
                skill_id=self.skill_id,
                thought=thought,
                tool_calls=[ToolCallSpec(tool_id="tool_knowledge_search", args={"query": "国家自然科学基金申报时间表", "kb": "kb_research"})],
                is_complete=True,
                fallback=self.fallback,
            )
        thought = "未明确子场景，查询个人 OA 记录。"
        return SkillPlan(
            skill_id=self.skill_id,
            thought=thought,
            tool_calls=[ToolCallSpec(tool_id="tool_oa_status", args={"uid": ctx.user.uid})],
            is_complete=True,
            fallback=self.fallback,
        )

    async def render(self, ctx: SkillContext, tool_results: Dict[str, Any]) -> str:
        # 知识库结果优先
        if "tool_knowledge_search" in tool_results and tool_results["tool_knowledge_search"].get("ok"):
            hits = tool_results["tool_knowledge_search"]["data"]["hits"]
            if hits:
                lines = ["🔬 我从科研知识库中检索到以下信息："]
                for h in hits[:3]:
                    lines.append(f"- **{h['title']}** ({h['source']})\n  {h['snippet']}")
                return "\n".join(lines)
        if "tool_oa_submit" in tool_results and tool_results["tool_oa_submit"].get("ok"):
            data = tool_results["tool_oa_submit"]["data"]
            return (
                f"✅ 已为您发起 **{data['title']}**\n\n"
                f"- 流程编号：`{data['record_id']}`\n- 状态：{data['status']}\n- 提交时间：{data['submitted_at']}"
            )
        if "tool_oa_status" in tool_results and tool_results["tool_oa_status"].get("ok"):
            records = tool_results["tool_oa_status"]["data"].get("records", [])
            if not records:
                return "📂 您暂无相关 OA 记录。请告诉我具体场景（报销/申报/查重）。"
            lines = ["📂 您的 OA 记录："]
            for r in records:
                lines.append(f"- `{r['record_id']}` · {r['title']} · {r['status']}")
            return "\n".join(lines)
        return self.fallback
