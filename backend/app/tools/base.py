"""
Tool 基类与注册表：所有 Tool 都继承 BaseTool 并使用 @register_tool 装饰器。
Tool 是真正执行 IO 的原子能力，Skill 负责编排。
"""
from __future__ import annotations
import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from loguru import logger

from app.models.schemas import Role, User
from app.monitoring.metrics import metrics


@dataclass
class ToolContext:
    """Tool 执行时的运行时上下文。"""
    user: User
    args: Dict[str, Any] = field(default_factory=dict)
    trace_id: Optional[str] = None


@dataclass
class ToolResult:
    """Tool 统一返回结构。"""
    ok: bool
    data: Any = None
    error: Optional[str] = None
    raw: Optional[Any] = None

    def to_dict(self) -> Dict[str, Any]:
        return {"ok": self.ok, "data": self.data, "error": self.error}


class BaseTool:
    """Tool 基类。子类需设置 tool_id / name / method / endpoint 并实现 run()。"""

    tool_id: str = ""
    name: str = ""
    method: str = "GET"
    endpoint: str = ""
    description: str = ""
    required_role: List[Role] = []   # 允许调用该 Tool 的角色

    # 子类可重写：参数 schema（仅描述）
    params_schema: Dict[str, Any] = {}
    # 子类可重写：返回 schema（仅描述）
    response_schema: Dict[str, Any] = {}
    # 超时（ms）
    timeout_ms: int = 5000

    async def run(self, ctx: ToolContext) -> ToolResult:
        raise NotImplementedError

    # ----------- OpenAI Function Calling schema -----------

    def to_openai_tool_schema(self) -> Dict[str, Any]:
        """生成 OpenAI 兼容的 tools[] 项。"""
        properties: Dict[str, Any] = {}
        required: List[str] = []
        for pname, pdesc in (self.params_schema or {}).items():
            # 推断类型
            if isinstance(pdesc, dict):
                # 用户直接给了 {type, description, ...}
                properties[pname] = pdesc
                if pdesc.get("required"):
                    required.append(pname)
            else:
                # 简化：字符串描述
                properties[pname] = {
                    "type": "string",
                    "description": str(pdesc),
                }
        # 始终允许的"默认参数"
        properties.setdefault("__raw_query", {
            "type": "string",
            "description": "可选：如果你想从用户原话中提取的参数都直接塞这里，传一个 JSON 字符串",
        })

        return {
            "type": "function",
            "function": {
                "name": self.tool_id,
                "description": self.description or self.name,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                },
            },
        }

    # ----------- 工具方法 -----------

    async def safe_run(self, ctx: ToolContext) -> ToolResult:
        """带超时、监控埋点的执行入口。"""
        # 权限校验
        if self.required_role and ctx.user.role not in self.required_role:
            err = f"角色 {ctx.user.role} 无权调用 {self.tool_id}"
            metrics.record_tool_call(self.tool_id, success=False, latency_ms=0)
            return ToolResult(ok=False, error=err)

        start = time.perf_counter()
        try:
            res = await asyncio.wait_for(self.run(ctx), timeout=self.timeout_ms / 1000)
        except asyncio.TimeoutError:
            latency = int((time.perf_counter() - start) * 1000)
            metrics.record_tool_call(self.tool_id, success=False, latency_ms=latency)
            return ToolResult(ok=False, error=f"{self.tool_id} 调用超时（>{self.timeout_ms}ms）")
        except Exception as e:  # noqa: BLE001
            latency = int((time.perf_counter() - start) * 1000)
            metrics.record_tool_call(self.tool_id, success=False, latency_ms=latency)
            logger.exception(f"[tool:{self.tool_id}] exception")
            return ToolResult(ok=False, error=f"{self.tool_id} 调用异常: {e}")

        latency = int((time.perf_counter() - start) * 1000)
        metrics.record_tool_call(self.tool_id, success=res.ok, latency_ms=latency)
        return res


# ----------- 注册表 -----------

class ToolRegistry:
    def __init__(self) -> None:
        self._tools: Dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        if not tool.tool_id:
            raise ValueError("tool_id 不能为空")
        if tool.tool_id in self._tools:
            logger.warning(f"tool {tool.tool_id} 重复注册，将被覆盖")
        self._tools[tool.tool_id] = tool
        logger.info(f"[tool-registry] +{tool.tool_id} ({tool.name})")

    def get(self, tool_id: str) -> BaseTool:
        if tool_id not in self._tools:
            raise KeyError(f"Tool {tool_id} 未注册")
        return self._tools[tool_id]

    def all(self) -> List[BaseTool]:
        return list(self._tools.values())

    def info(self) -> List[Dict[str, Any]]:
        return [
            {
                "tool_id": t.tool_id,
                "name": t.name,
                "method": t.method,
                "endpoint": t.endpoint,
                "description": t.description,
                "params": t.params_schema,
                "response_schema": t.response_schema,
                "required_role": t.required_role,
            }
            for t in self.all()
        ]

    def to_openai_tools(self) -> List[Dict[str, Any]]:
        """生成 OpenAI Function Calling 用的 tools 列表。"""
        out = []
        for t in self.all():
            out.append(t.to_openai_tool_schema())
        return out


tool_registry = ToolRegistry()


def register_tool(cls: type) -> type:
    """装饰器：实例化并注册到 tool_registry。"""
    inst = cls()
    tool_registry.register(inst)
    return cls
