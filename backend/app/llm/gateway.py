"""
LLM 网关（重构版）：
- 真实 HTTP 调用 OpenAI 兼容协议（豆包/通义/智谱/DeepSeek/OpenAI/Moonshot）
- Function Calling 工具调用（OpenAI tools 协议）
- 流式输出（SSE 友好）
- 限流 + 缓存 + 敏感词过滤
- mock 模式作为可降级 fallback
"""
from __future__ import annotations
import asyncio
import hashlib
import json
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, AsyncIterator, Deque, Dict, List, Optional, Tuple

import httpx
from loguru import logger

from app.config import settings, LLMProfile
from app.monitoring.metrics import metrics


# ============== 数据结构 ==============

@dataclass
class LLMMessage:
    role: str          # system / user / assistant / tool
    content: str
    name: Optional[str] = None
    tool_call_id: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None  # assistant 专属


@dataclass
class ToolCallRequest:
    """LLM 决定要调用的工具。"""
    id: str
    name: str
    arguments: Dict[str, Any]


@dataclass
class LLMResponse:
    content: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    tool_calls: List[ToolCallRequest] = field(default_factory=list)
    cached: bool = False
    latency_ms: int = 0
    finish_reason: str = "stop"


@dataclass
class LLMRoute:
    route_name: str
    model: str
    description: str
    max_tokens: int = 1024


ROUTE_TABLE: Dict[str, LLMRoute] = {
    "qa":      LLMRoute("qa",      "", "通用问答",     max_tokens=2048),
    "intent":  LLMRoute("intent",  "", "意图分类",     max_tokens=64),
    "summary": LLMRoute("summary", "", "摘要压缩",     max_tokens=200),
    "rerank":  LLMRoute("rerank",  "", "重排序",       max_tokens=256),
}


# ============== 限流 + 缓存 + 敏感词 ==============

class _RateLimiter:
    def __init__(self, per_user_per_day: int) -> None:
        self.limit = per_user_per_day
        self._buckets: Dict[str, Deque[datetime]] = defaultdict(deque)

    def check(self, user_id: str) -> Tuple[bool, int]:
        now = datetime.utcnow()
        bucket = self._buckets[user_id]
        cutoff = now - timedelta(hours=24)
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.limit:
            return False, 0
        bucket.append(now)
        return True, self.limit - len(bucket)


class _ResponseCache:
    """为「无工具调用」的纯文本生成做缓存。"""

    def __init__(self, ttl_seconds: int) -> None:
        self.ttl = ttl_seconds
        self._store: Dict[str, Tuple[datetime, LLMResponse]] = {}

    @staticmethod
    def _key(model: str, system: str, query: str) -> str:
        raw = f"{model}|{system}|{query}".encode("utf-8")
        return hashlib.md5(raw).hexdigest()

    def get(self, model: str, system: str, query: str) -> Optional[LLMResponse]:
        key = self._key(model, system, query)
        hit = self._store.get(key)
        if not hit:
            return None
        ts, resp = hit
        if datetime.utcnow() - ts > timedelta(seconds=self.ttl):
            self._store.pop(key, None)
            return None
        resp.cached = True
        return resp

    def set(self, model: str, system: str, query: str, resp: LLMResponse) -> None:
        key = self._key(model, system, query)
        self._store[key] = (datetime.utcnow(), resp)


class _SensitiveFilter:
    def __init__(self, words: List[str]) -> None:
        self.words = [w.lower() for w in words]

    def mask(self, text: str) -> str:
        out = text
        for w in self.words:
            out = out.replace(w, "*" * len(w))
            out = out.replace(w.upper(), "*" * len(w))
        return out


# ============== Gateway ==============

class LLMGateway:
    def __init__(self) -> None:
        self.limiter = _RateLimiter(settings.rate_limit_per_user_per_day)
        self.cache = _ResponseCache(settings.cache_ttl_seconds)
        from app.llm.prompts import SENSITIVE_WORDS
        self.filter = _SensitiveFilter(SENSITIVE_WORDS)
        self._client = httpx.AsyncClient(timeout=settings.llm_timeout)
        self._profile: Optional[LLMProfile] = None

    async def aclose(self) -> None:
        await self._client.aclose()

    # ---------- 内部：取当前 profile ----------

    def _resolve_profile(self) -> LLMProfile:
        return settings.get_llm()

    # ---------- 非流式：返回完整 LLMResponse（含 tool_calls） ----------

    async def chat(
        self,
        messages: List[LLMMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
        user_id: str = "anonymous",
        temperature: Optional[float] = None,
    ) -> LLMResponse:
        profile = self._resolve_profile()
        start = time.perf_counter()

        # 1. 限流
        ok, remaining = self.limiter.check(user_id)
        if not ok:
            raise PermissionError(f"用户 {user_id} 已达每日 {settings.rate_limit_per_user_per_day} 次上限")

        # 2. mock 模式
        if profile.provider == "mock":
            resp = self._mock_response(messages, tools)
            resp.latency_ms = int((time.perf_counter() - start) * 1000)
            return resp

        # 3. 缓存（仅在无 tool 调用且无 tool 消息时）
        system_str = next((m.content for m in messages if m.role == "system"), "")
        user_str = next((m.content for m in reversed(messages) if m.role == "user"), "")
        if not tools and not any(m.role == "tool" for m in messages):
            cached = self.cache.get(profile.model, system_str, user_str)
            if cached is not None:
                metrics.record_llm_call(task="qa", cached=True, latency_ms=0)
                return cached

        # 4. 真实调用
        payload = self._build_payload(profile, messages, tools, temperature)
        headers = {
            "Authorization": f"Bearer {profile.api_key}",
            "Content-Type": "application/json",
        }
        url = profile.base_url.rstrip("/") + "/chat/completions"
        try:
            r = await self._client.post(url, json=payload, headers=headers)
            r.raise_for_status()
            data = r.json()
        except httpx.TimeoutException as e:
            logger.error(f"[llm] timeout after {settings.llm_timeout}s: {type(e).__name__}: {e!r}")
            raise RuntimeError(
                f"LLM 调用超时（>{settings.llm_timeout}s）。"
                f"可能原因：① 模型响应慢 ② 网络抖动 ③ 模型名 '{profile.model}' 不存在。"
                f"建议调大 ZJU_LLM_TIMEOUT 或检查 ZJU_LLM_MODEL_OVERRIDE。"
            )
        except httpx.HTTPStatusError as e:
            body = e.response.text[:300] if e.response else ""
            logger.error(f"[llm] HTTP {e.response.status_code}: {body}")
            raise RuntimeError(
                f"LLM HTTP {e.response.status_code}: {body or '<empty body>'}"
            )
        except httpx.RequestError as e:
            logger.error(f"[llm] request error: {type(e).__name__}: {e!r}")
            raise RuntimeError(
                f"LLM 网络错误: {type(e).__name__} "
                f"(检查 base_url={profile.base_url} 或网络代理设置)"
            )
        except json.JSONDecodeError as e:
            logger.error(f"[llm] non-JSON response: {e}")
            raise RuntimeError(f"LLM 返回非 JSON 响应: {e}")
        except Exception as e:  # noqa: BLE001
            logger.exception("[llm] call failed")
            raise RuntimeError(
                f"LLM 调用异常: {type(e).__name__}: {e or '<empty message>'}"
            )

        resp = self._parse_response(profile.model, data)

        # 5. 敏感词过滤（仅对最终 content）
        if resp.content:
            resp.content = self.filter.mask(resp.content)

        # 6. 缓存（仅纯文本最终回答）
        if not resp.tool_calls and resp.content and not tools:
            self.cache.set(profile.model, system_str, user_str, resp)

        latency_ms = int((time.perf_counter() - start) * 1000)
        resp.latency_ms = latency_ms
        metrics.record_llm_call(task="qa", cached=False, latency_ms=latency_ms)
        return resp

    # ---------- 流式：yield 文本片段 ----------

    async def stream_chat(
        self,
        messages: List[LLMMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
        user_id: str = "anonymous",
        temperature: Optional[float] = None,
    ) -> AsyncIterator[str]:
        """
        流式 yield 文本 token。遇到 tool_calls 时，先把所有 token 吐完，
        再 yield 一段 [TOOL_CALLS]...[/TOOL_CALLS] 标记（前端按 JSON 解析）。

        兼容性修复：豆包 streaming 偶尔会把完整内容放在第一个 delta.content 里
        （一次性 300+ 字符），然后又逐 token 重发一遍。本方法会自动检测并去重。
        """
        profile = self._resolve_profile()

        # mock 流式
        if profile.provider == "mock":
            resp = self._mock_response(messages, tools)
            for ch in resp.content:
                yield ch
                await asyncio.sleep(0.005)
            if resp.tool_calls:
                yield f"\n\n[TOOL_CALLS]{json.dumps([tc.__dict__ for tc in resp.tool_calls], ensure_ascii=False)}[/TOOL_CALLS]"
            return

        # 限流
        ok, _ = self.limiter.check(user_id)
        if not ok:
            yield "[错误] 用户已达每日调用上限"
            return

        payload = self._build_payload(profile, messages, tools, temperature)
        payload["stream"] = True
        headers = {
            "Authorization": f"Bearer {profile.api_key}",
            "Content-Type": "application/json",
        }
        url = profile.base_url.rstrip("/") + "/chat/completions"

        accumulated_content = ""
        accumulated_tool_calls: Dict[int, Dict[str, Any]] = {}
        # 豆包 quirk 修复：第一个 delta.content 经常是完整内容(>50字符),
        # 后续又逐 token 重发一遍。直接以第一个大 delta 作为最终答案并停止读取。
        first_big_delta = None
        max_token_len = 0
        token_count = 0

        try:
            async with self._client.stream("POST", url, json=payload, headers=headers) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue
                    choice = chunk.get("choices", [{}])[0]
                    delta = choice.get("delta", {})
                    finish_reason = choice.get("finish_reason")

                    # content token
                    if "content" in delta and delta["content"]:
                        token = delta["content"]
                        token_count += 1
                        max_token_len = max(max_token_len, len(token))
                        logger.debug(f"[llm-stream] token #{token_count}: {len(token)} chars")

                        # 豆包 quirk 处理：
                        # 第一个 delta.content 如果 >50 字符，几乎一定是完整答案
                        # 直接采用并停止读后续（它们都是重发）
                        if first_big_delta is None and len(token) > 50 and not tools:
                            first_big_delta = token
                            accumulated_content = token
                            logger.info(
                                f"[llm-stream] 豆包 quirk: 首个 delta.content {len(token)} 字符,"
                                f" 视为完整答案,跳过后续重发"
                            )
                            yield self.filter.mask(token)
                            break

                        accumulated_content += token
                        yield self.filter.mask(token)

                    # tool_calls 增量
                    if "tool_calls" in delta:
                        for tc in delta["tool_calls"]:
                            idx = tc.get("index", 0)
                            if idx not in accumulated_tool_calls:
                                accumulated_tool_calls[idx] = {
                                    "id": tc.get("id", f"call_{idx}"),
                                    "name": "",
                                    "arguments": "",
                                }
                            if "id" in tc and tc["id"]:
                                accumulated_tool_calls[idx]["id"] = tc["id"]
                            if "function" in tc:
                                fn = tc["function"]
                                if "name" in fn and fn["name"]:
                                    accumulated_tool_calls[idx]["name"] = fn["name"]
                                if "arguments" in fn and fn["arguments"]:
                                    accumulated_tool_calls[idx]["arguments"] += fn["arguments"]

                    # finish_reason = stop 时也可以退出
                    if finish_reason == "stop" and accumulated_content:
                        break

            # 流结束后，如果累积了 tool_calls，整体 yield 出去
            if accumulated_tool_calls:
                tcs = []
                for idx in sorted(accumulated_tool_calls.keys()):
                    tc = accumulated_tool_calls[idx]
                    try:
                        args = json.loads(tc["arguments"]) if tc["arguments"] else {}
                    except json.JSONDecodeError:
                        args = {}
                    tcs.append({
                        "id": tc["id"],
                        "name": tc["name"],
                        "arguments": args,
                    })
                yield f"\n\n[TOOL_CALLS]{json.dumps(tcs, ensure_ascii=False)}[/TOOL_CALLS]"

        except httpx.TimeoutException as e:
            logger.error(f"[llm-stream] timeout: {type(e).__name__}")
            yield f"[错误] LLM 流式超时（>{settings.llm_timeout}s）"
        except httpx.HTTPStatusError as e:
            body = e.response.text[:200] if e.response else ""
            logger.error(f"[llm-stream] HTTP {e.response.status_code}: {body}")
            yield f"[错误] LLM HTTP {e.response.status_code}: {body}"
        except Exception as e:
            logger.exception("[llm-stream] failed")
            yield f"[错误] {type(e).__name__}: {e or '<empty>'}"
        finally:
            logger.info(
                f"[llm-stream] 总token={token_count}, max_token_len={max_token_len}, "
                f"final_content={len(accumulated_content)}"
            )

        # 监控
        metrics.record_llm_call(task="qa", cached=False, latency_ms=0)

    @staticmethod
    def _detect_duplicate(content: str) -> Optional[int]:
        """
        检测「内容重复」现象：
        如果 content 的尾部与 content 中某个位置开始的子串高度重复，
        返回该位置（即第二次重复从哪里开始）。

        应对豆包 streaming 把完整内容一次性发在第一个 chunk 里、再逐 token 重发的情况。
        """
        n = len(content)
        if n < 100:
            return None
        # 取尾部 50 字符作为探针
        probe_len = min(60, n // 4)
        tail = content[-probe_len:]
        # 在 content[0 : n - probe_len] 中找匹配
        search_end = n - probe_len
        pos = content.find(tail, 0, search_end)
        if pos == -1:
            return None
        # 进一步验证：再向后扩展 100 字符，确认确实是重复
        verify_len = min(120, search_end - pos)
        if verify_len < 30:
            return None
        if content[pos:pos + verify_len] != content[n - verify_len:n - verify_len + verify_len]:
            return None
        # 找到重复起点 pos
        return pos

    # ---------- 构造 / 解析 ----------

    def _build_payload(
        self,
        profile: LLMProfile,
        messages: List[LLMMessage],
        tools: Optional[List[Dict[str, Any]]],
        temperature: Optional[float],
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "model": profile.model,
            "temperature": temperature if temperature is not None else settings.llm_temperature,
            "max_tokens": settings.llm_max_tokens,
            "messages": [self._msg_to_dict(m) for m in messages],
        }
        if tools and profile.supports_tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        # 关闭思考模式（豆包 doubao-seed-* 等推理模型）
        if settings.llm_disable_thinking:
            # 豆包/Ark 用 thinking.type=disabled
            # DeepSeek-R1 / o1 类用 reasoning_effort=low
            if profile.provider == "openai" and ("doubao" in profile.model or "seed" in profile.model):
                payload["thinking"] = {"type": "disabled"}
            elif "deepseek" in profile.model.lower() and "r1" in profile.model.lower():
                payload["reasoning_effort"] = "low"
        return payload

    @staticmethod
    def _msg_to_dict(m: LLMMessage) -> Dict[str, Any]:
        d: Dict[str, Any] = {"role": m.role, "content": m.content or ""}
        if m.name:
            d["name"] = m.name
        if m.tool_call_id:
            d["tool_call_id"] = m.tool_call_id
        if m.tool_calls:
            d["tool_calls"] = m.tool_calls
        return d

    @staticmethod
    def _parse_response(model: str, data: Dict[str, Any]) -> LLMResponse:
        choice = data["choices"][0]
        msg = choice["message"]
        usage = data.get("usage", {})
        tool_calls_raw = msg.get("tool_calls") or []
        tool_calls: List[ToolCallRequest] = []
        for tc in tool_calls_raw:
            fn = tc.get("function", {})
            args_raw = fn.get("arguments", "{}")
            try:
                args = json.loads(args_raw) if isinstance(args_raw, str) else (args_raw or {})
            except json.JSONDecodeError:
                args = {}
            tool_calls.append(ToolCallRequest(
                id=tc.get("id", f"call_{len(tool_calls)}"),
                name=fn.get("name", ""),
                arguments=args,
            ))
        return LLMResponse(
            content=msg.get("content") or "",
            model=model,
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
            tool_calls=tool_calls,
            finish_reason=choice.get("finish_reason", "stop"),
        )

    # ---------- Mock 实现（仅当 provider=="mock"） ----------

    def _mock_response(
        self,
        messages: List[LLMMessage],
        tools: Optional[List[Dict[str, Any]]],
    ) -> LLMResponse:
        last_user = next((m.content for m in reversed(messages) if m.role == "user"), "")

        # 简单关键词 mock：决定要不要 tool_call
        tool_calls: List[ToolCallRequest] = []
        if tools:
            tool_map = {t["function"]["name"]: t for t in tools}
            if "查" in last_user and "课" in last_user and "tool_academic_schedule" in tool_map:
                tool_calls.append(ToolCallRequest(
                    id="mock_1", name="tool_academic_schedule",
                    arguments={"uid": "current"},
                ))
            elif "成绩" in last_user and "tool_score_query" in tool_map:
                tool_calls.append(ToolCallRequest(
                    id="mock_2", name="tool_score_query",
                    arguments={"uid": "current"},
                ))
            elif "吃" in last_user and "tool_canteen_menu" in tool_map:
                tool_calls.append(ToolCallRequest(
                    id="mock_3", name="tool_canteen_menu",
                    arguments={"canteen": "紫金港·一楼"},
                ))
            elif "tool_knowledge_search" in tool_map:
                tool_calls.append(ToolCallRequest(
                    id="mock_4", name="tool_knowledge_search",
                    arguments={"query": last_user, "top_k": 3},
                ))

        if tool_calls:
            content = ""
        else:
            content = f"【mock】已收到您的提问：「{last_user}」。当前为 mock 模式，未调用任何 Tool。"

        return LLMResponse(
            content=content,
            model="mock",
            tool_calls=tool_calls,
            finish_reason="tool_calls" if tool_calls else "stop",
        )


llm_gateway = LLMGateway()
