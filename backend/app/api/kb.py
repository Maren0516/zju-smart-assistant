"""知识库管理接口。"""
from __future__ import annotations
import uuid
from datetime import datetime
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException

from app.auth.rbac import require_permission, get_current_user
from app.data.mock_data import KB_LIST_META
from app.models.schemas import (
    KBDocument,
    KBIngestRequest,
    KBSearchHit,
    KBSearchRequest,
    Role,
    User,
)
from app.rag import rag_pipeline
from app.rag.retriever import Retriever


router = APIRouter()


@router.get("/meta", summary="列出所有知识库元信息")
async def list_kb_meta() -> List[Dict[str, Any]]:
    # 用 rag_pipeline 中的 chunk 数量作为近似
    counts: Dict[str, int] = {}
    if rag_pipeline.is_ready:
        for ic in rag_pipeline.retriever.chunks:
            counts[ic.doc.kb] = counts.get(ic.doc.kb, 0) + 1
    out = []
    for meta in KB_LIST_META:
        kb = meta["kb"]
        out.append({**meta, "actual_chunks": counts.get(kb, 0)})
    return out


@router.get("/docs", summary="列出知识库文档（按 kb 过滤）")
async def list_docs(kb: str = None, _user: User = Depends(get_current_user)) -> List[Dict[str, Any]]:
    if not rag_pipeline.is_ready:
        return []
    seen: Dict[str, Dict[str, Any]] = {}
    for ic in rag_pipeline.retriever.chunks:
        if kb and ic.doc.kb != kb:
            continue
        if ic.doc.doc_id in seen:
            continue
        seen[ic.doc.doc_id] = {
            "doc_id": ic.doc.doc_id,
            "title": ic.doc.title,
            "kb": ic.doc.kb,
            "source": ic.doc.source,
            "permission_tag": ic.doc.permission_tag,
            "updated_at": ic.doc.updated_at.isoformat(),
            "snippet": ic.doc.content[:80] + "...",
        }
    return list(seen.values())


@router.post("/search", response_model=List[KBSearchHit], summary="检索知识库")
async def search(req: KBSearchRequest, user: User = Depends(get_current_user)) -> List[KBSearchHit]:
    if not rag_pipeline.is_ready:
        raise HTTPException(status_code=503, detail="知识库未就绪")
    hits = await rag_pipeline.search(
        query=req.query, top_k=req.top_k, kb_filter=req.kb, role=user.role,
    )
    out: List[KBSearchHit] = []
    for h in hits:
        doc = KBDocument(
            doc_id=h["doc_id"],
            title=h["title"],
            content=h["doc"]["content"],
            source=h["source"],
            kb=h["kb"],
            updated_at=datetime.fromisoformat(h["doc"]["updated_at"]),
        )
        out.append(KBSearchHit(doc=doc, score=h["score"], snippet=h["snippet"]))
    return out


@router.post("/ingest", summary="向知识库写入新文档（仅 admin）")
async def ingest(req: KBIngestRequest, _: User = Depends(require_permission("kb.manage"))) -> Dict[str, Any]:
    if not rag_pipeline.is_ready:
        raise HTTPException(status_code=503, detail="知识库未就绪")
    doc = KBDocument(
        doc_id="d_" + uuid.uuid4().hex[:8],
        title=req.title,
        content=req.content,
        source=req.source or "manual",
        kb=req.kb,
        updated_at=datetime.utcnow(),
        permission_tag=req.permission_tag or [],
    )
    # 重新加载索引（演示用；生产应增量）
    from app.data.mock_data import seed_kb_documents
    base = [d for d in seed_kb_documents() if d.doc_id != doc.doc_id]
    base.append(doc)
    await rag_pipeline.retriever.load_documents(base)
    return {"ok": True, "doc_id": doc.doc_id}
