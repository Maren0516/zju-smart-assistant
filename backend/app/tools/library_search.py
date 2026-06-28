"""tool_library_search：图书检索。"""
from __future__ import annotations
from typing import Any, Dict, List

from app.tools.base import BaseTool, ToolContext, ToolResult, register_tool
from app.data.mock_data import LIBRARY_BOOKS


@register_tool
class LibrarySearchTool(BaseTool):
    tool_id = "tool_library_search"
    name = "图书检索"
    method = "GET"
    endpoint = "https://lib.school.edu.cn/api/search"
    description = "按书名/作者关键词检索馆藏图书。"
    required_role = ["student", "teacher", "staff", "admin"]
    params_schema = {"keyword": "关键词"}
    response_schema = {"books": [{"id": "B001", "title": "...", "author": "...", "available": 3}]}
    timeout_ms = 3000

    async def run(self, ctx: ToolContext) -> ToolResult:
        kw = ctx.args.get("keyword", "").lower().strip()
        books: List[Dict[str, Any]] = []
        if kw:
            for b in LIBRARY_BOOKS:
                if kw in b["title"].lower() or kw in b["author"].lower():
                    books.append(b)
        return ToolResult(ok=True, data={"books": books, "total": len(books), "keyword": kw})
