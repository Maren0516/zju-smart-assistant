"""
文档分块器：512 token，重叠 64 token。
这里以字符近似 token（中英文比例 1:1.5），生产应接 tiktoken。
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from typing import List


@dataclass
class Chunk:
    text: str
    start: int
    end: int
    chunk_id: str = ""


class Chunker:
    def __init__(self, chunk_size: int = 512, overlap: int = 64) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap

    def split(self, text: str, doc_id: str) -> List[Chunk]:
        text = self._clean(text)
        if not text:
            return []
        chunks: List[Chunk] = []
        start = 0
        idx = 0
        n = len(text)
        while start < n:
            end = min(start + self.chunk_size, n)
            # 尝试在句号/换行处截断
            if end < n:
                for sep in ["\n\n", "。", "！", "？", ".", "!", "?", "\n"]:
                    pos = text.rfind(sep, start + self.chunk_size // 2, end)
                    if pos != -1:
                        end = pos + len(sep)
                        break
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(Chunk(
                    text=chunk_text,
                    start=start,
                    end=end,
                    chunk_id=f"{doc_id}#{idx:03d}",
                ))
                idx += 1
            if end == n:
                break
            start = max(end - self.overlap, start + 1)
        return chunks

    @staticmethod
    def _clean(text: str) -> str:
        # 去页眉页脚（页码/章节号）
        text = re.sub(r"^第\s*\d+\s*页\s*$", "", text, flags=re.MULTILINE)
        text = re.sub(r"^-{3,}\s*$", "", text, flags=re.MULTILINE)
        # 合并空行
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()
