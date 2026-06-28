"""tool_oa_status：查询 OA 审批状态。"""
from __future__ import annotations
from typing import Any, Dict

from app.tools.base import BaseTool, ToolContext, ToolResult, register_tool
from app.data.mock_data import OA_RECORDS


@register_tool
class OAStatusTool(BaseTool):
    tool_id = "tool_oa_status"
    name = "查询审批状态"
    method = "GET"
    endpoint = "https://oa.school.edu.cn/api/flow/status"
    description = "查询指定 OA 流程或用户全部 OA 记录的状态。"
    required_role = ["student", "teacher", "staff", "admin"]
    params_schema = {"record_id": "可选 record_id", "uid": "可选学号，缺省查询本人"}
    response_schema = {"record_id": "OA202606001", "status": "已通过", "history": []}
    timeout_ms = 3000

    async def run(self, ctx: ToolContext) -> ToolResult:
        record_id = ctx.args.get("record_id")
        uid = ctx.args.get("uid") or ctx.user.uid

        if record_id:
            hit = next((r for r in OA_RECORDS if r["record_id"] == record_id), None)
            if not hit:
                return ToolResult(ok=True, data={"record_id": record_id, "status": "未找到", "records": []})
            return ToolResult(ok=True, data={**hit, "history": [
                {"step": 1, "node": "申请人提交", "operator": ctx.user.name, "time": hit["submitted_at"]},
                {"step": 2, "node": "辅导员审批",   "operator": "张老师",      "time": "-"},
            ]})

        records = [r for r in OA_RECORDS if r["uid"] == uid]
        return ToolResult(ok=True, data={"records": records, "total": len(records)})
