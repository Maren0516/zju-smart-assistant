"""监控指标接口（admin 可见）。"""
from __future__ import annotations
from typing import Any, Dict, List

from fastapi import APIRouter, Depends

from app.auth.rbac import require_permission
from app.models.schemas import SystemHealth, User
from app.monitoring.metrics import metrics


router = APIRouter()


@router.get("/health", response_model=SystemHealth, summary="系统健康总览")
async def health(_: User = Depends(require_permission("monitoring.read"))) -> SystemHealth:
    return SystemHealth(
        intent_accuracy=round(metrics.intent_accuracy(), 4),
        tool_success_rate=round(metrics.tool_success_rate(), 4),
        avg_latency_ms=round(metrics.avg_latency_ms(), 1),
        rag_hit_rate=round(metrics.rag_hit_rate(), 4),
        user_satisfaction=round(metrics.user_satisfaction(), 2),
        total_requests=metrics.total_requests(),
        active_users_24h=metrics.active_users_24h(),
    )


@router.get("/tools", summary="Tool 调用统计")
async def tool_stats(_: User = Depends(require_permission("monitoring.read"))) -> List[Dict[str, Any]]:
    return metrics.tool_stats()


@router.get("/llm", summary="LLM 网关统计")
async def llm_stats(_: User = Depends(require_permission("monitoring.read"))) -> Dict[str, Any]:
    return {
        "total_calls": len(metrics._llm_calls),
        "cache_hit_rate": round(metrics.llm_cache_hit_rate(), 4),
    }


@router.post("/reset", summary="清空所有指标（仅 demo 用）")
async def reset(_: User = Depends(require_permission("monitoring.read"))) -> Dict[str, Any]:
    metrics.__init__()
    return {"ok": True}
