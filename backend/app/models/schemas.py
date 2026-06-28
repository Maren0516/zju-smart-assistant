"""
公共数据模型：覆盖所有接口入参、出参、内部对象。
"""
from __future__ import annotations
from typing import Any, Dict, List, Literal, Optional, Union
from datetime import datetime
from pydantic import BaseModel, Field


# ============== 角色与用户 ==============

Role = Literal["student", "teacher", "admin", "staff"]


class User(BaseModel):
    uid: str                     # 学号 / 工号
    name: str
    role: Role
    department: str
    college: Optional[str] = None
    email: Optional[str] = None
    avatar: Optional[str] = None


class LoginRequest(BaseModel):
    uid: str                     # mock 直接用学工号登录
    password: str = "sso"


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "Bearer"
    expires_in: int
    user: User


# ============== 会话与消息 ==============

class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system", "tool"]
    content: str
    name: Optional[str] = None       # tool name
    tool_call_id: Optional[str] = None
    ts: datetime = Field(default_factory=datetime.utcnow)


class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    query: str
    stream: bool = False


class SkillStep(BaseModel):
    thought: str
    action: Optional[str] = None           # tool id
    action_input: Optional[Dict[str, Any]] = None
    observation: Optional[Any] = None
    ts: datetime = Field(default_factory=datetime.utcnow)


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    steps: List[SkillStep] = []
    skill_used: Optional[str] = None
    tools_used: List[str] = []
    knowledge_hits: List[Dict[str, Any]] = []
    latency_ms: int = 0
    sources: List[str] = []


# ============== Skill / Tool ==============

class SkillInfo(BaseModel):
    skill_id: str
    name: str
    description: str
    version: str
    trigger_intents: List[str]
    required_role: List[Role]
    tools_required: List[str]


class ToolInfo(BaseModel):
    tool_id: str
    name: str
    method: str
    endpoint: str
    description: str
    params: Dict[str, Any]
    response_schema: Dict[str, Any]


# ============== 知识库 ==============

class KBDocument(BaseModel):
    doc_id: str
    title: str
    content: str
    source: str
    kb: Literal["kb_policy", "kb_teaching", "kb_faq", "kb_campus", "kb_research", "kb_announcements"]
    updated_at: datetime
    permission_tag: List[Role] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class KBSearchHit(BaseModel):
    doc: KBDocument
    score: float
    snippet: str


class KBSearchRequest(BaseModel):
    query: str
    kb: Optional[str] = None
    top_k: int = 5
    role: Optional[Role] = None


class KBIngestRequest(BaseModel):
    kb: str
    title: str
    content: str
    source: Optional[str] = "manual"
    permission_tag: Optional[List[Role]] = None


# ============== 监控 ==============

class MetricPoint(BaseModel):
    name: str
    value: float
    ts: datetime = Field(default_factory=datetime.utcnow)


class ToolCallStat(BaseModel):
    tool_id: str
    total: int
    success: int
    failed: int
    avg_latency_ms: float


class SystemHealth(BaseModel):
    intent_accuracy: float
    tool_success_rate: float
    avg_latency_ms: float
    rag_hit_rate: float
    user_satisfaction: float
    total_requests: int
    active_users_24h: int
