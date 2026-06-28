/**
 * 与后端 Pydantic schema 对齐的前端类型定义。
 */
export type Role = 'student' | 'teacher' | 'admin' | 'staff';

export interface User {
  uid: string;
  name: string;
  role: Role;
  department: string;
  college?: string;
  email?: string;
  avatar?: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface ChatMessage {
  role: 'user' | 'assistant' | 'system' | 'tool';
  content: string;
  name?: string;
  tool_call_id?: string;
  ts?: string;
}

export interface SkillStep {
  thought: string;
  action?: string | null;
  action_input?: Record<string, any> | null;
  observation?: Record<string, any> | null;
  ts: string;
}

export interface ChatResponse {
  session_id: string;
  reply: string;
  steps: SkillStep[];
  skill_used?: string | null;
  tools_used: string[];
  knowledge_hits: Array<{
    doc_id: string;
    title: string;
    snippet: string;
    score: number;
    kb: string;
    source: string;
  }>;
  latency_ms: number;
  sources: string[];
}

export interface SkillInfo {
  skill_id: string;
  name: string;
  version: string;
  description: string;
  trigger_intents: string[];
  required_role: Role[];
  tools_required: string[];
}

export interface ToolInfo {
  tool_id: string;
  name: string;
  method: string;
  endpoint: string;
  description: string;
  params: Record<string, any>;
  response_schema: Record<string, any>;
  required_role?: Role[];
}

export interface KBMeta {
  kb: string;
  name: string;
  count: number | '动态';
  freq: string;
  icon: string;
  actual_chunks: number;
}

export interface KBDoc {
  doc_id: string;
  title: string;
  kb: string;
  source: string;
  permission_tag: Role[];
  updated_at: string;
  snippet: string;
}

export interface SystemHealth {
  intent_accuracy: number;
  tool_success_rate: number;
  avg_latency_ms: number;
  rag_hit_rate: number;
  user_satisfaction: number;
  total_requests: number;
  active_users_24h: number;
}

// ============ SSE 流式事件 ============

export type SSEEvent =
  | { type: 'meta'; session_id: string }
  | { type: 'step'; step: { iter: number; finish_reason: string; tool_calls: Array<{ id: string; name: string; arguments: any }> } }
  | { type: 'tool_call'; tool_calls: Array<{ id: string; name: string; arguments: any }> }
  | { type: 'token'; text: string }
  | { type: 'done'; skill_used: string; tools_used: string[]; knowledge_hits: any[]; latency_ms: number; llm_model: string; session_id: string }
  | { type: 'error'; message: string };

// ============ LLM 配置 ============

export interface LLMPreset {
  name: string;
  label: string;
  model: string;
  supports_tools: boolean;
}

export interface LLMInfo {
  profile_name: string;
  model: string;
  provider: string;
  base_url: string;
  supports_tools: boolean;
  has_api_key: boolean;
  all_presets: LLMPreset[];
}

