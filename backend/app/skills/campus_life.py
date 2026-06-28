"""skill_campus_life：校园生活。"""
from __future__ import annotations
from typing import Any, Dict

from app.skills.base import BaseSkill, SkillContext, SkillPlan, ToolCallSpec, register_skill


@register_skill
class CampusLifeSkill(BaseSkill):
    skill_id = "skill_campus_life"
    name = "校园生活"
    version = "1.0"
    description = "查询校园服务：餐厅菜单、图书馆、场地预约、校车时刻表等。"
    trigger_intents = [
        "今天吃什么", "中午吃什么", "晚上吃什么", "食堂", "菜单", "餐厅",
        "图书馆", "借书", "自习",
        "场馆", "场地", "预约",
        "宿舍", "校车", "校历", "地图",
    ]
    required_role = ["student", "teacher", "staff", "admin"]
    tools_required = ["tool_canteen_menu", "tool_library_search", "tool_room_booking", "tool_knowledge_search"]
    fallback = "如需进一步帮助，请联系校园服务热线 8888。"

    async def plan(self, ctx: SkillContext) -> SkillPlan:
        q = ctx.query
        if "食堂" in q or "餐厅" in q or "菜单" in q or "今天吃什么" in q:
            canteen = self._extract_canteen(q) or "紫金港·一楼"
            return SkillPlan(
                skill_id=self.skill_id,
                thought=f"识别为「食堂菜单」查询，目标食堂 {canteen}。",
                tool_calls=[ToolCallSpec(tool_id="tool_canteen_menu", args={"canteen": canteen})],
                is_complete=True,
                fallback=self.fallback,
            )
        if "图书" in q or "借书" in q:
            keyword = self._extract_keyword(q) or q
            return SkillPlan(
                skill_id=self.skill_id,
                thought=f"识别为「图书检索」，关键词 {keyword}。",
                tool_calls=[ToolCallSpec(tool_id="tool_library_search", args={"keyword": keyword})],
                is_complete=True,
                fallback=self.fallback,
            )
        if "场地" in q or "场馆" in q or "预约" in q:
            return SkillPlan(
                skill_id=self.skill_id,
                thought="识别为「场地预约」，先列出可预约场地。",
                tool_calls=[ToolCallSpec(tool_id="tool_room_booking", args={"action": "list"})],
                is_complete=True,
                fallback=self.fallback,
            )
        return SkillPlan(
            skill_id=self.skill_id,
            thought="未明确子场景，检索校园知识库。",
            tool_calls=[ToolCallSpec(tool_id="tool_knowledge_search", args={"query": q, "kb": "kb_campus"})],
            is_complete=True,
            fallback=self.fallback,
        )

    async def render(self, ctx: SkillContext, tool_results: Dict[str, Any]) -> str:
        for tid, res in tool_results.items():
            if not res.get("ok"):
                continue
            data = res.get("data") or {}
            if tid == "tool_canteen_menu":
                menu = data["menu"]
                lines = [f"🍽️ **{data['canteen']}** 今日菜单（{data['date']}）："]
                for meal, items in menu.items():
                    lines.append(f"- **{meal}**：{'、'.join(items)}")
                return "\n".join(lines)
            if tid == "tool_library_search":
                books = data.get("books", [])
                if not books:
                    return "📚 没有匹配的馆藏图书。可以换一个关键词试试。"
                lines = [f"📚 找到 {data['total']} 本相关图书："]
                for b in books:
                    lines.append(f"- 《{b['title']}》· {b['author']} · 在馆 {b['available']} 本 · {b['location']}")
                return "\n".join(lines)
            if tid == "tool_room_booking":
                rooms = data.get("rooms", [])
                lines = ["🏛️ 当前可预约场地："]
                for r in rooms:
                    slots = "、".join(r["available_slots"]) or "暂无"
                    lines.append(f"- `{r['room_id']}` **{r['name']}**（容纳 {r['capacity']} 人）：{slots}")
                lines.append("\n回复「预约 A101 周三 19:00」即可发起预约。")
                return "\n".join(lines)
            if tid == "tool_knowledge_search":
                hits = data.get("hits", [])
                if not hits:
                    return "🔍 没有找到相关信息。可以换个说法试试。"
                lines = ["🔍 校园知识库检索结果："]
                for h in hits[:3]:
                    lines.append(f"- **{h['title']}** ({h['source']})\n  {h['snippet']}")
                return "\n".join(lines)
        return self.fallback

    @staticmethod
    def _extract_canteen(q: str) -> str | None:
        for name in ["紫金港·一楼", "紫金港·二楼", "紫金港·清真"]:
            if name in q:
                return name
        return None

    @staticmethod
    def _extract_keyword(q: str) -> str | None:
        import re
        m = re.search(r"借(?:一本)?(.+?)(?:书|$)", q)
        if m:
            return m.group(1).strip()
        return None
