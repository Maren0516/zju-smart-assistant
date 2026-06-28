"""tool_web_search：网页搜索（外部 API mock）。"""
from __future__ import annotations
from typing import Any, Dict, List

from app.tools.base import BaseTool, ToolContext, ToolResult, register_tool


@register_tool
class WebSearchTool(BaseTool):
    tool_id = "tool_web_search"
    name = "网页搜索"
    method = "GET"
    endpoint = "https://search.school.edu.cn/proxy"
    description = "外部搜索引擎代理（仅校内可信站点）。"
    required_role = ["student", "teacher", "staff", "admin"]
    params_schema = {"query": "搜索词", "limit": "返回条数"}
    response_schema = {"results": [{"title": "...", "url": "...", "snippet": "..."}]}
    timeout_ms = 5000

    async def run(self, ctx: ToolContext) -> ToolResult:
        query = ctx.args.get("query", "")
        limit = int(ctx.args.get("limit", 5))
        # mock：避免真实外网
        mock_results: List[Dict[str, Any]] = [
            {"title": f"关于「{query}」的官方说明", "url": "https://www.zju.edu.cn/info/1", "snippet": f"这是与 {query} 相关的校园官方说明。"},
            {"title": f"{query} 常见问题",            "url": "https://faq.zju.edu.cn/q/1",    "snippet": f"汇总 {query} 的常见问题与解答。"},
        ][:limit]
        return ToolResult(ok=True, data={"results": mock_results, "query": query})
