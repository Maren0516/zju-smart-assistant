"""
Embedding 抽象：
- mock 模式：基于字符 + 简易哈希构造伪向量（维度 128）。
- 真实模式：调用 OpenAI text-embedding-3-small / 私有模型。

依赖说明：numpy 不是必须的；如果可用就用，否则退化为纯 Python list，
功能等价（点积 + L2 范数手动算）。
"""
from __future__ import annotations
import hashlib
import math
from typing import List

try:
    import numpy as np  # type: ignore
    _HAS_NUMPY = True
except ImportError:  # pragma: no cover
    _HAS_NUMPY = False


class Embedder:
    def __init__(self, dim: int = 128, mode: str = "mock") -> None:
        self.dim = dim
        self.mode = mode

    def encode(self, text: str) -> List[float]:
        if self.mode == "mock":
            return self._mock_embed(text)
        raise NotImplementedError("真实 embedding 模式尚未接入")

    def encode_batch(self, texts: List[str]) -> List[List[float]]:
        return [self.encode(t) for t in texts]

    def _mock_embed(self, text: str) -> List[float]:
        """基于字符 + 哈希桶 + TF 权重的伪向量。"""
        text = text.lower().strip()
        vec = [0.0] * self.dim
        if not text:
            return vec
        # 字符级 n-gram 哈希
        for n in (1, 2, 3):
            for i in range(len(text) - n + 1):
                gram = text[i:i + n]
                h = int(hashlib.md5(gram.encode("utf-8")).hexdigest(), 16)
                bucket = h % self.dim
                sign = 1.0 if (h >> 128) & 1 else -1.0
                vec[bucket] += sign
        # 归一化
        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec

    @staticmethod
    def cosine(a: List[float], b: List[float]) -> float:
        """余弦相似度（无 numpy 也能算）。"""
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(y * y for y in b))
        if na == 0 or nb == 0:
            return 0.0
        return float(dot / (na * nb))
