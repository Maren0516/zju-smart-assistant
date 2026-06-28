"""
检索器：BM25 + 向量检索，RRF 融合，可选 cross-encoder rerank（mock）。
"""
from __future__ import annotations
import asyncio
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from loguru import logger

from app.config import settings
from app.models.schemas import KBDocument, Role
from app.monitoring.metrics import metrics
from app.rag.chunker import Chunker, Chunk
from app.rag.embedder import Embedder
from app.data.mock_data import seed_kb_documents, KB_LIST_META


# ============== BM25 实现 ==============

class BM25:
    """单语 BM25（中文按字符切）。"""

    def __init__(self, corpus: List[List[str]], k1: float = 1.5, b: float = 0.75) -> None:
        self.corpus = corpus
        self.k1 = k1
        self.b = b
        self.N = len(corpus)
        self.doc_len = [len(d) for d in corpus]
        self.avgdl = sum(self.doc_len) / max(self.N, 1)
        self.df: Dict[str, int] = defaultdict(int)
        self.tf: List[Counter] = [Counter(d) for d in corpus]
        for tf in self.tf:
            for term in set(tf):
                self.df[term] += 1

    def score(self, query_terms: List[str]) -> List[float]:
        scores = [0.0] * self.N
        for q in query_terms:
            n_q = self.df.get(q, 0)
            if n_q == 0:
                continue
            idf = math.log(1 + (self.N - n_q + 0.5) / (n_q + 0.5))
            for i, tf in enumerate(self.tf):
                f = tf.get(q, 0)
                if f == 0:
                    continue
                dl = self.doc_len[i]
                denom = f + self.k1 * (1 - self.b + self.b * dl / self.avgdl)
                scores[i] += idf * f * (self.k1 + 1) / denom
        return scores


def tokenize_cn(text: str) -> List[str]:
    """极简中文 tokenizer：保留中英数字，按字符切。"""
    text = text.lower()
    # 英文/数字 token
    en_tokens = re.findall(r"[a-z0-9]+", text)
    # 中文字符单字
    cn_tokens = [ch for ch in text if "一" <= ch <= "鿿"]
    return en_tokens + cn_tokens


# ============== Retriever ==============

@dataclass
class IndexedChunk:
    chunk: Chunk
    doc: KBDocument
    embedding: List[float] = field(default_factory=list)


class Retriever:
    def __init__(self) -> None:
        self.chunker = Chunker()
        self.embedder = Embedder(dim=128, mode="mock")
        self.chunks: List[IndexedChunk] = []
        self._bm25: Optional[BM25] = None
        self._loaded = False

    async def load_documents(self, docs: List[KBDocument]) -> None:
        """把 KBDocument 切成 chunk，嵌入，写入内存索引。"""
        logger.info(f"[rag] indexing {len(docs)} documents ...")
        indexed: List[IndexedChunk] = []
        for d in docs:
            chunks = self.chunker.split(d.content, d.doc_id)
            for ch in chunks:
                emb = self.embedder.encode(ch.text)
                indexed.append(IndexedChunk(chunk=ch, doc=d, embedding=emb))
        self.chunks = indexed
        # 构建 BM25
        corpus = [tokenize_cn(ic.chunk.text) for ic in self.chunks]
        self._bm25 = BM25(corpus)
        self._loaded = True
        logger.info(f"[rag] indexed {len(self.chunks)} chunks.")

    @property
    def is_ready(self) -> bool:
        return self._loaded

    async def search(
        self,
        query: str,
        top_k: int = 5,
        kb_filter: Optional[str] = None,
        role: Optional[Role] = None,
    ) -> List[Dict[str, Any]]:
        """双路检索 + RRF 融合 + 权限过滤。"""
        if not self._loaded:
            return []

        # 1. BM25
        bm25_scores = self._bm25.score(tokenize_cn(query)) if self._bm25 else [0.0] * len(self.chunks)

        # 2. 向量
        q_emb = self.embedder.encode(query)
        vec_scores = [self.embedder.cosine(q_emb, ic.embedding) for ic in self.chunks]

        # 3. RRF 融合（k=60 是常用值）
        K = 60.0
        bm25_rank = self._rank(bm25_scores)
        vec_rank = self._rank(vec_scores)
        rrf = [0.0] * len(self.chunks)
        for i in range(len(self.chunks)):
            rrf[i] = 1.0 / (K + bm25_rank[i]) + 1.0 / (K + vec_rank[i])

        # 4. 过滤 + 取 Top-K
        candidates: List[Tuple[int, float]] = []
        for i, ic in enumerate(self.chunks):
            if kb_filter and ic.doc.kb != kb_filter:
                continue
            if role and ic.doc.permission_tag and role not in ic.doc.permission_tag:
                continue
            candidates.append((i, rrf[i]))

        candidates.sort(key=lambda x: -x[1])
        top = candidates[:top_k]

        # 5. 记录埋点
        if top:
            metrics.record_rag_hit(hit=True)
        else:
            metrics.record_rag_hit(hit=False)

        # 6. 渲染
        hits: List[Dict[str, Any]] = []
        for idx, score in top:
            ic = self.chunks[idx]
            hits.append({
                "doc_id": ic.doc.doc_id,
                "title": ic.doc.title,
                "snippet": ic.chunk.text[:300],
                "score": round(float(score), 4),
                "kb": ic.doc.kb,
                "source": ic.doc.source,
                "doc": {
                    "doc_id": ic.doc.doc_id,
                    "title": ic.doc.title,
                    "kb": ic.doc.kb,
                    "content": ic.doc.content,
                    "source": ic.doc.source,
                    "updated_at": ic.doc.updated_at.isoformat(),
                },
            })
        return hits

    @staticmethod
    def _rank(scores: List[float]) -> List[int]:
        """返回 rank 列表（rank[原下标] = 名次 1-based）。"""
        order = sorted(range(len(scores)), key=lambda i: -scores[i])
        rank = [0] * len(scores)
        for r, idx in enumerate(order, 1):
            rank[idx] = r
        return rank


# ============== Pipeline ==============

class RAGPipeline:
    """对外暴露的统一管道。"""

    def __init__(self) -> None:
        self.retriever = Retriever()
        self.kb_meta = KB_LIST_META

    @property
    def is_ready(self) -> bool:
        return self.retriever.is_ready

    async def load(self) -> None:
        docs = seed_kb_documents()
        await self.retriever.load_documents(docs)

    async def search(self, query: str, top_k: int = 5, **kwargs) -> List[Dict[str, Any]]:
        return await self.retriever.search(query, top_k=top_k, **kwargs)


rag_pipeline = RAGPipeline()


async def init_kb() -> None:
    await rag_pipeline.load()
