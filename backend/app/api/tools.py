"""Tool 信息与手动调用。"""
from __future__ import annotations
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException

from app.auth.rbac import require_role
from app.models.schemas import ToolInfo, User
from app.tools.base import tool_registry, ToolContext


router = APIRouter()


@router.get("", response_model=List[Dict[str, Any]], summary="列出所有 Tool")
async def list_tools() -> List[Dict[str, Any]]:
    return tool_registry.info()


@router.get("/{tool_id}", summary="获取 Tool 详情")
async def get_tool(tool_id: str) -> Dict[str, Any]:
    try:
        t = tool_registry.get(tool_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Tool {tool_id} 不存在")
    return t.__dict__ if False else {
        "tool_id": t.tool_id,
        "name": t.name,
        "method": t.method,
        "endpoint": t.endpoint,
        "description": t.description,
        "params_schema": t.params_schema,
        "response_schema": t.response_schema,
        "required_role": t.required_role,
        "timeout_ms": t.timeout_ms,
    }


@router.post("/{tool_id}/invoke", summary="手动调用 Tool")
async def invoke_tool(tool_id: str, payload: Dict[str, Any], user: User = Depends(require_role("student", "teacher", "staff", "admin"))):
    try:
        t = tool_registry.get(tool_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Tool {tool_id} 不存在")
    args = payload.get("args", {})
    res = await t.safe_run(ToolContext(user=user, args=args))
    return res.to_dict()
