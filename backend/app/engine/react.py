"""
ReAct 引擎（新架构 · LLM 驱动）：

每次用户请求：
1. 构造 system_prompt（含用户上下文/记忆/Skill 速查）
2. 构造 tools= 列表（所有 Tool 的 OpenAI Function Calling schema）
3. 调 LLM → 若返回 tool_calls → 框架执行 mock Tool → 把结果回填 → 再次调 LLM
4. LLM 输出最终自然语言 → 流式或一次性返回
5. 最多 react_max_iterations 轮后兜底
"""
from __future__ import annotations
import asyncio
import json
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Dict, List, Optional

from loguru import logger

from app.config import settings
from app.llm.gateway import llm_gateway, LLMMessage, LLMResponse, ToolCallRequest
from app.llm.prompts import build_system_prompt, render_messages
from app.memory import short_term, long_term, MemoryLoader
from app.monitoring.metrics import metrics
from app.models.schemas import SkillStep, User
from app.skills.base import skill_registry
from app.tools.base import tool_registry, ToolContext, ToolResult


# 共享实例
memory_loader = MemoryLoader(ltm=long_term)


# ============ 数据结构 ============

@dataclass
class ReactOutput:
    session_id: str
    reply: str
    skill_used: Optional[str]                 # LLM "推荐"用的 skill（从 LLM 推理或监控）
    tools_used: List[str]
    knowledge_hits: List[Dict[str, Any]]
    steps: List[SkillStep]
    latency_ms: int
    llm_model: str = ""
    llm_prompt_tokens: int = 0
    llm_completion_tokens: int = 0


# ============ ReAct 引擎 ============

class ReActEngine:
    def __init__(self) -> None:
        self.max_iters = settings.react_max_iterations

    # ---------- 同步版：完整跑完后一次性返回 ----------

    async def run(self, user: User, query: str, session_id: Optional[str] = None) -> ReactOutput:
        start = time.perf_counter()
        session_id = session_id or f"sess-{uuid.uuid4().hex[:10]}"
        await short_term.append(session_id, "user", query)
        session = await short_term.get_or_create(session_id, user.uid)
        profile = await long_term.get(user.uid)
        ctx = await memory_loader.build(session=session, profile=profile)

        system_prompt = build_system_prompt(
            user, settings.current_semester, ctx.render(), college=user.college or "求是",
        )
        history = session.to_openai_messages()[:-1]  # 去掉当前 user
        tools_schema = tool_registry.to_openai_tools()

        steps: List[SkillStep] = []
        tools_used: List[str] = []
        knowledge_hits: List[Dict[str, Any]] = []
        messages = render_messages(system_prompt, history, query)
        final_text = ""
        llm_model = ""
        pt = ct = 0

        for it in range(self.max_iters):
            try:
                resp: LLMResponse = await llm_gateway.chat(
                    messages=messages,
                    tools=tools_schema,
                    user_id=user.uid,
                )
            except Exception as e:  # noqa: BLE001
                logger.exception("[react] llm call failed")
                # 不再加 "LLM 调用失败:" 前缀，gateway 已经写好了
                final_text = f"抱歉，{e}"
                steps.append(SkillStep(thought=f"LLM 调用失败: {e}"))
                break

            llm_model = resp.model
            pt += resp.prompt_tokens
            ct += resp.completion_tokens

            step = SkillStep(
                thought=f"LLM 推理 (iter {it+1}, finish={resp.finish_reason})",
                action=",".join(tc.name for tc in resp.tool_calls) if resp.tool_calls else None,
            )
            steps.append(step)

            if not resp.tool_calls:
                # 最终回答
                final_text = resp.content
                # 推断 skill_used（按 LLM 推理出的工具）
                if resp.tool_calls is not None and not resp.tool_calls:
                    pass
                break

            # 执行工具
            tool_results = await self._exec_tools(user, resp.tool_calls)
            for tc in resp.tool_calls:
                if tc.name not in tools_used:
                    tools_used.append(tc.name)

            # 收集知识库命中
            for tn, res in tool_results.items():
                if tn == "tool_knowledge_search" and res.get("ok"):
                    knowledge_hits = res.get("data", {}).get("hits", [])

            step.observation = {tn: res.get("data") for tn, res in tool_results.items()}

            # 把 assistant 的 tool_calls 和 tool 结果追加到 messages
            # 注意：如果这一轮 LLM 既输出了 content 又输出了 tool_calls，
            # content 大概率是「我来帮你查」之类的开头，会导致下一轮重复输出。
            # 所以只保留 tool_calls，把 content 清空。
            messages.append(LLMMessage(
                role="assistant", content="",  # ← 关键：清空，避免下一轮重复
                tool_calls=[{
                    "id": tc.id, "type": "function",
                    "function": {"name": tc.name, "arguments": json.dumps(tc.arguments, ensure_ascii=False)},
                } for tc in resp.tool_calls],
            ))
            for tc in resp.tool_calls:
                tr = tool_results.get(tc.name, {"ok": False, "error": "no result"})
                payload = tr.get("data") if tr.get("ok") else {"error": tr.get("error")}
                messages.append(LLMMessage(
                    role="tool",
                    content=json.dumps(payload, ensure_ascii=False, default=str)[:6000],
                    name=tc.name,
                    tool_call_id=tc.id,
                ))
        else:
            # 超过 max_iters
            if not final_text:
                final_text = "抱歉，我尝试了多种方式都没能完整解答您的问题，建议您联系对应业务部门或换个说法再问一次。"

        # 写回 STM/LTM
        await short_term.append(session_id, "assistant", final_text, name="llm")
        # 找一个最匹配的 skill 名字给监控用
        skill_used = self._guess_skill(tools_used)
        await long_term.add_history(user.uid, f"[{skill_used}] {query[:30]} -> {final_text[:80]}")

        latency_ms = int((time.perf_counter() - start) * 1000)
        metrics.record_active_user(user.uid)
        return ReactOutput(
            session_id=session_id,
            reply=final_text,
            skill_used=skill_used,
            tools_used=tools_used,
            knowledge_hits=knowledge_hits,
            steps=steps,
            latency_ms=latency_ms,
            llm_model=llm_model,
            llm_prompt_tokens=pt,
            llm_completion_tokens=ct,
        )

    # ---------- 流式版：SSE 推 token ----------

    async def stream_run(
        self,
        user: User,
        query: str,
        session_id: Optional[str] = None,
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        yield dict, type:
          - {"type": "meta", "session_id": ..., "skill_used": ..., "tools_used": [...]}
          - {"type": "step", "step": {...}}
          - {"type": "tool_call", "tool_calls": [...]}
          - {"type": "token", "text": "..."}
          - {"type": "done", "latency_ms": ..., "tokens": {...}}
          - {"type": "error", "message": "..."}
        """
        start = time.perf_counter()
        session_id = session_id or f"sess-{uuid.uuid4().hex[:10]}"
        await short_term.append(session_id, "user", query)
        session = await short_term.get_or_create(session_id, user.uid)
        profile = await long_term.get(user.uid)
        ctx = await memory_loader.build(session=session, profile=profile)

        system_prompt = build_system_prompt(
            user, settings.current_semester, ctx.render(), college=user.college or "求是",
        )
        history = session.to_openai_messages()[:-1]
        tools_schema = tool_registry.to_openai_tools()

        messages = render_messages(system_prompt, history, query)
        all_tools_used: List[str] = []
        knowledge_hits: List[Dict[str, Any]] = []
        # 标记：非流式轮已经拿到完整答案，跳过流式轮
        final_answer_from_nonstream: Optional[str] = None

        yield {"type": "meta", "session_id": session_id}

        for it in range(self.max_iters):
            # 1. 先做一次非流式 chat，看 LLM 是否要 tool_calls
            try:
                resp: LLMResponse = await llm_gateway.chat(
                    messages=messages,
                    tools=tools_schema,
                    user_id=user.uid,
                )
            except Exception as e:  # noqa: BLE001
                # gateway 已包装好错误信息（包含类型 + 修复建议），不再二次包裹
                yield {"type": "error", "message": str(e)}
                return

            yield {
                "type": "step",
                "step": {
                    "iter": it + 1,
                    "finish_reason": resp.finish_reason,
                    "tool_calls": [{"id": tc.id, "name": tc.name, "arguments": tc.arguments} for tc in resp.tool_calls],
                },
            }

            if not resp.tool_calls:
                # LLM 决定不再调工具，可能直接写出了完整答案
                # 直接采用并跳过流式轮（避免豆包 quirk 重复）
                if resp.content:
                    final_answer_from_nonstream = resp.content
                    yield {"type": "token", "text": resp.content}
                break

            # 2. 执行 tool
            yield {
                "type": "tool_call",
                "tool_calls": [{"id": tc.id, "name": tc.name, "arguments": tc.arguments} for tc in resp.tool_calls],
            }
            tool_results = await self._exec_tools(user, resp.tool_calls)
            for tc in resp.tool_calls:
                if tc.name not in all_tools_used:
                    all_tools_used.append(tc.name)
            for tn, res in tool_results.items():
                if tn == "tool_knowledge_search" and res.get("ok"):
                    knowledge_hits = res.get("data", {}).get("hits", [])

            # 3. 把 assistant tool_calls 和 tool 结果加进 messages
            # 关键：清空 content（即便 LLM 写了 preamble，也丢弃），避免下一轮 LLM 重复
            messages.append(LLMMessage(
                role="assistant", content="",
                tool_calls=[{
                    "id": tc.id, "type": "function",
                    "function": {"name": tc.name, "arguments": json.dumps(tc.arguments, ensure_ascii=False)},
                } for tc in resp.tool_calls],
            ))
            for tc in resp.tool_calls:
                tr = tool_results.get(tc.name, {"ok": False, "error": "no result"})
                payload = tr.get("data") if tr.get("ok") else {"error": tr.get("error")}
                messages.append(LLMMessage(
                    role="tool",
                    content=json.dumps(payload, ensure_ascii=False, default=str)[:6000],
                    name=tc.name,
                    tool_call_id=tc.id,
                ))

        # 4. 第二轮（或最后一轮）：流式生成最终回答
        # 但如果非流式轮已经给出完整答案，跳过流式轮，避免豆包 quirk 重复
        final_text = ""
        if final_answer_from_nonstream:
            final_text = final_answer_from_nonstream
        else:
            final_text_parts: List[str] = []
            async for chunk in llm_gateway.stream_chat(
                messages=messages,
                tools=None,           # 第二轮不再给工具
                user_id=user.uid,
            ):
                final_text_parts.append(chunk)
                yield {"type": "token", "text": chunk}
            final_text = "".join(final_text_parts).strip()
            if not final_text:
                final_text = "（模型未生成回答）"

        # 写回记忆
        await short_term.append(session_id, "assistant", final_text, name="llm")
        skill_used = self._guess_skill(all_tools_used)
        await long_term.add_history(user.uid, f"[{skill_used}] {query[:30]} -> {final_text[:80]}")

        latency_ms = int((time.perf_counter() - start) * 1000)
        metrics.record_active_user(user.uid)
        yield {
            "type": "done",
            "skill_used": skill_used,
            "tools_used": all_tools_used,
            "knowledge_hits": knowledge_hits,
            "latency_ms": latency_ms,
            "llm_model": llm_gateway._resolve_profile().model,
            "session_id": session_id,
        }

    # ---------- 工具调用 ----------

    async def _exec_tools(self, user: User, calls: List[ToolCallRequest]) -> Dict[str, Any]:
        """并行调用所有 Tool。失败不会抛出，单个失败记 ok=False。"""
        async def one(tc: ToolCallRequest) -> tuple:
            try:
                tool = tool_registry.get(tc.name)
            except KeyError:
                return tc.name, {"ok": False, "error": f"Tool {tc.name} 未注册"}
            # 自动注入 uid 默认值
            args = dict(tc.arguments or {})
            args.setdefault("uid", user.uid)
            res: ToolResult = await tool.safe_run(ToolContext(user=user, args=args))
            return tc.name, res.to_dict()

        results = await asyncio.gather(*[one(tc) for tc in calls], return_exceptions=True)
        out: Dict[str, Any] = {}
        for r in results:
            if isinstance(r, Exception):
                continue
            name, res = r
            out[name] = res
        return out

    # ---------- 推断 skill_used（用于监控） ----------

    @staticmethod
    def _guess_skill(tools_used: List[str]) -> str:
        if not tools_used:
            return "skill_general_qa"
        # 反查 Skill.tools_required
        for s in skill_registry.all():
            if any(t in s.tools_required for t in tools_used):
                return s.skill_id
        return "skill_general_qa"


react_engine = ReActEngine()
