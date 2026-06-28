"""tool_oa_submit：提交 OA 流程。"""
from __future__ import annotations
import uuid
from datetime import datetime
from typing import Any, Dict

from app.tools.base import BaseTool, ToolContext, ToolResult, register_tool


@register_tool
class OASubmitTool(BaseTool):
    tool_id = "tool_oa_submit"
    name = "提交 OA 流程"
    method = "POST"
    endpoint = "https://oa.school.edu.cn/api/flow/submit"
    description = "提交 OA 流程（请假/报销/证明等），返回 record_id。"
    required_role = ["student", "teacher", "staff", "admin"]
    params_schema = {
        "tpl_id": "模板 id，如 tpl_leave",
        "form": {"field": "value"},
        "title": "流程标题",
    }
    response_schema = {"record_id": "OA202606001", "status": "审批中", "submitted_at": "2026-06-21"}
    timeout_ms = 4000

    async def run(self, ctx: ToolContext) -> ToolResult:
        tpl_id = ctx.args.get("tpl_id")
        form = ctx.args.get("form", {})
        title = ctx.args.get("title") or f"{tpl_id} by {ctx.user.name}"

        record_id = "OA" + datetime.utcnow().strftime("%Y%m%d") + uuid.uuid4().hex[:4].upper()
        return ToolResult(
            ok=True,
            data={
                "record_id": record_id,
                "title": title,
                "tpl_id": tpl_id,
                "form": form,
                "status": "审批中",
                "submitted_at": datetime.utcnow().isoformat(),
            },
        )
