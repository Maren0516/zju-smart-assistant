"""tool_knowledge_search：知识库检索（RAG）。"""
from __future__ import annotations
from typing import Any, Dict, List

from app.tools.base import BaseTool, ToolContext, ToolResult, register_tool
from app.rag import rag_pipeline


@register_tool
class KnowledgeSearchTool(BaseTool):
    tool_id = "tool_knowledge_search"
    name = "知识库检索"
    method = "POST"
    endpoint = "internal://rag/search"
    description = "从私有知识库按语义检索相关文档片段。"
    required_role = ["student", "teacher", "staff", "admin"]
    params_schema = {
        "query": "查询文本",
        "kb": "可选知识库过滤",
        "top_k": "返回数量，默认 5",
    }
    response_schema = {"hits": [{"doc_id": "...", "title": "...", "snippet": "...", "score": 0.86}]}
    timeout_ms = 3000

    async def run(self, ctx: ToolContext) -> ToolResult:
        query = ctx.args.get("query") or ""
        kb = ctx.args.get("kb")
        top_k = int(ctx.args.get("top_k", 5))

        if not rag_pipeline.is_ready:
            return ToolResult(ok=False, error="RAG 管道尚未初始化")

        hits = await rag_pipeline.search(
            query=query,
            top_k=top_k,
            kb_filter=kb,
            role=ctx.user.role,
        )
        return ToolResult(ok=True, data={"hits": hits, "total": len(hits)})
