"""tool_canteen_menu：今日菜单。"""
from __future__ import annotations
from datetime import datetime
from typing import Any, Dict

from app.tools.base import BaseTool, ToolContext, ToolResult, register_tool
from app.data.mock_data import CANTEEN_MENU


@register_tool
class CanteenMenuTool(BaseTool):
    tool_id = "tool_canteen_menu"
    name = "今日菜单"
    method = "GET"
    endpoint = "https://mealcard.school.edu.cn/api/menu"
    description = "查询指定食堂的早餐/午餐/晚餐菜单。"
    required_role = ["student", "teacher", "staff", "admin"]
    params_schema = {"canteen": "食堂名称，如 紫金港·一楼"}
    response_schema = {"breakfast": [], "lunch": [], "dinner": []}
    timeout_ms = 2000

    async def run(self, ctx: ToolContext) -> ToolResult:
        canteen = ctx.args.get("canteen", "紫金港·一楼")
        menu = CANTEEN_MENU.get(canteen)
        if not menu:
            return ToolResult(ok=False, error=f"未找到食堂 {canteen}，可选：{list(CANTEEN_MENU)}")
        return ToolResult(ok=True, data={
            "canteen": canteen,
            "date": datetime.utcnow().strftime("%Y-%m-%d"),
            "menu": menu,
        })
