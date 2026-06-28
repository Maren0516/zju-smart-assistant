"""Skill 信息与手动触发。"""
from __future__ import annotations
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException

from app.auth.rbac import require_role
from app.models.schemas import SkillInfo, User
from app.skills.base import skill_registry
from app.tools.base import tool_registry
from app.engine.react import react_engine


router = APIRouter()


@router.get("", response_model=List[SkillInfo], summary="列出所有 Skill")
async def list_skills() -> List[SkillInfo]:
    """任意登录用户可调用（接口层不再做权限校验）。"""
    return [SkillInfo(**s.info()) for s in skill_registry.all()]


@router.get("/{skill_id}", summary="获取 Skill 详情")
async def get_skill(skill_id: str) -> Dict[str, Any]:
    try:
        s = skill_registry.get(skill_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Skill {skill_id} 不存在")
    info = s.info()
    info["tools_detail"] = []
    for tid in s.tools_required:
        try:
            t = tool_registry.get(tid)
            info["tools_detail"].append({
                "tool_id": t.tool_id,
                "name": t.name,
                "endpoint": t.endpoint,
                "description": t.description,
            })
        except KeyError:
            info["tools_detail"].append({"tool_id": tid, "error": "未注册"})
    return info


@router.post("/{skill_id}/invoke", summary="手动触发某个 Skill")
async def invoke_skill(
    skill_id: str,
    payload: Dict[str, Any],
    user: User = Depends(require_role("student", "teacher", "staff", "admin")),
):
    if skill_id not in [s.skill_id for s in skill_registry.all()]:
        raise HTTPException(status_code=404, detail=f"Skill {skill_id} 不存在")
    query = payload.get("query", "")
    out = await react_engine.run(user=user, query=query)
    return {
        "skill_id": skill_id,
        "reply": out.reply,
        "tools_used": out.tools_used,
        "steps": [s.model_dump() for s in out.steps],
    }
