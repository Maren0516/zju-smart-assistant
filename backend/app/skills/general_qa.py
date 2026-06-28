"""skill_general_qa：通用问答。"""
from __future__ import annotations
from typing import Any, Dict

from app.skills.base import BaseSkill, SkillContext, SkillPlan, ToolCallSpec, register_skill


@register_skill
class GeneralQASkill(BaseSkill):
    skill_id = "skill_general_qa"
    name = "通用问答"
    version = "1.0"
    description = "兜底 Skill：从知识库检索 + LLM 生成回答。"
    trigger_intents = []  # 永远最后兜底
    required_role = ["student", "teacher", "staff", "admin"]
    tools_required = ["tool_knowledge_search", "tool_web_search"]
    fallback = "抱歉，这个问题我暂时无法回答，建议您联系对应业务部门或查看学校官网。"

    async def plan(self, ctx: SkillContext) -> SkillPlan:
        # 先知识库后外部
        return SkillPlan(
            skill_id=self.skill_id,
            thought="通用问答兜底：先检索校内知识库，必要时再走网页搜索。",
            tool_calls=[
                ToolCallSpec(tool_id="tool_knowledge_search", args={"query": ctx.query, "top_k": 5}),
            ],
            is_complete=True,
            fallback=self.fallback,
        )

    async def render(self, ctx: SkillContext, tool_results: Dict[str, Any]) -> str:
        for tid, res in tool_results.items():
            if not res.get("ok"):
                continue
            data = res.get("data") or {}
            if tid == "tool_knowledge_search":
                hits = data.get("hits", [])
                if hits:
                    lines = ["📖 我从校内知识库中找到以下信息："]
                    for h in hits[:3]:
                        lines.append(f"- **{h['title']}** ({h['source']})\n  {h['snippet']}")
                    lines.append("\n如需进一步说明，请告诉我。")
                    return "\n".join(lines)
        return self.fallback
