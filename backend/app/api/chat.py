"""聊天主接口（LLM 驱动版）。"""
from __future__ import annotations
import json
from typing import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from loguru import logger

from app.auth.rbac import get_current_user
from app.engine.react import react_engine, short_term, long_term
from app.models.schemas import ChatRequest, ChatResponse, User


router = APIRouter()


@router.post("", response_model=ChatResponse, summary="发送聊天请求（同步）")
async def chat(req: ChatRequest, user: User = Depends(get_current_user)) -> ChatResponse:
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="query 不能为空")
    out = await react_engine.run(user=user, query=req.query, session_id=req.session_id)
    return ChatResponse(
        session_id=out.session_id,
        reply=out.reply,
        steps=out.steps,
        skill_used=out.skill_used,
        tools_used=out.tools_used,
        knowledge_hits=out.knowledge_hits,
        latency_ms=out.latency_ms,
        sources=[h["title"] for h in out.knowledge_hits],
    )


@router.post("/stream", summary="流式聊天（SSE · LLM 实时 token 推送）")
async def chat_stream(req: ChatRequest, user: User = Depends(get_current_user)):
    """SSE：逐事件推送。
    事件类型（event 字段）：meta / step / tool_call / token / done / error
    每个事件 data 是 JSON。"""
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="query 不能为空")

    async def gen() -> AsyncIterator[bytes]:
        try:
            async for ev in react_engine.stream_run(
                user=user, query=req.query, session_id=req.session_id,
            ):
                etype = ev.get("type", "message")
                payload = json.dumps(ev, ensure_ascii=False, default=str)
                yield f"event: {etype}\ndata: {payload}\n\n".encode("utf-8")
        except Exception as e:  # noqa: BLE001
            logger.exception("[chat_stream] unhandled")
            err_payload = json.dumps({
                "type": "error",
                "message": f"{type(e).__name__}: {e or '<empty>'}",
            }, ensure_ascii=False)
            yield f"event: error\ndata: {err_payload}\n\n".encode("utf-8")

    return StreamingResponse(gen(), media_type="text/event-stream")


@router.get("/sessions", summary="列出当前用户的会话")
async def list_sessions(user: User = Depends(get_current_user)):
    sessions = short_term.list_sessions(user.uid)
    return [
        {
            "session_id": s.session_id,
            "turns": len(s.turns),
            "summary": s.summary,
            "skill_used": s.skill_used,
        }
        for s in sessions
    ]


@router.delete("/sessions/{session_id}", summary="清空会话短期记忆")
async def clear_session(session_id: str, user: User = Depends(get_current_user)):
    await short_term.clear(session_id)
    return {"ok": True}


@router.get("/profile", summary="获取当前用户的长期记忆画像")
async def get_profile(user: User = Depends(get_current_user)):
    return await long_term.to_dict(user.uid)


@router.post("/feedback", summary="用户反馈（影响满意度指标）")
async def feedback(payload: dict, user: User = Depends(get_current_user)):
    from app.monitoring.metrics import metrics
    score = int(payload.get("score", 0))
    if not (1 <= score <= 5):
        raise HTTPException(status_code=400, detail="score 必须 1-5")
    metrics.record_user_feedback(score)
    return {"ok": True, "score": score}


@router.get("/llm/info", summary="查看当前 LLM 配置")
async def llm_info(_: User = Depends(get_current_user)):
    from app.config import settings, LLM_PRESETS
    p = settings.get_llm()
    return {
        "profile_name": settings.llm_profile,
        "model": p.model,
        "provider": p.provider,
        "base_url": p.base_url,
        "supports_tools": p.supports_tools,
        "has_api_key": bool(p.api_key),
        "all_presets": [
            {"name": k, "label": v.label, "model": v.model, "supports_tools": v.supports_tools}
            for k, v in LLM_PRESETS.items()
        ],
    }
