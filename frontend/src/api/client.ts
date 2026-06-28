/**
 * API 客户端：基于 axios，自动注入 Bearer Token。
 */
import axios, { AxiosInstance } from 'axios';
import type {
  ChatResponse,
  KBDoc,
  KBMeta,
  LLMInfo,
  SSEEvent,
  SkillInfo,
  SystemHealth,
  TokenResponse,
  ToolInfo,
  User,
} from '@/types';

const TOKEN_KEY = 'zju_token';

export const tokenStore = {
  get(): string | null {
    return localStorage.getItem(TOKEN_KEY);
  },
  set(t: string) {
    localStorage.setItem(TOKEN_KEY, t);
  },
  clear() {
    localStorage.removeItem(TOKEN_KEY);
  },
};

export const api: AxiosInstance = axios.create({
  baseURL: '/api',
  timeout: 60_000,
});

api.interceptors.request.use((cfg) => {
  const t = tokenStore.get();
  if (t) cfg.headers.Authorization = `Bearer ${t}`;
  return cfg;
});

api.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err?.response?.status === 401) {
      tokenStore.clear();
      if (location.pathname !== '/login') location.href = '/login';
    }
    return Promise.reject(err);
  },
);

// ============== 认证 ==============
export const authApi = {
  login: (uid: string, password = 'sso') =>
    api.post<TokenResponse>('/auth/login', { uid, password }).then((r) => r.data),
  me: () => api.get<User>('/auth/me').then((r) => r.data),
  users: () => api.get<User[]>('/auth/users').then((r) => r.data),
  logout: () => api.post('/auth/logout').then((r) => r.data),
};

// ============== 聊天 ==============
export const chatApi = {
  send: (payload: { session_id?: string; query: string; stream?: boolean }) =>
    api.post<ChatResponse>('/chat', payload).then((r) => r.data),

  /**
   * 流式聊天：通过 fetch + ReadableStream 解析 SSE。
   * 每个 onEvent 回调收到一个 SSEEvent；onToken 单独拿到 text（高频）。
   * 返回一个 abort 函数。
   */
  stream(
    payload: { session_id?: string; query: string },
    handlers: {
      onEvent?: (ev: SSEEvent) => void;
      onToken?: (text: string) => void;
      onError?: (err: Error) => void;
    } = {},
  ): () => void {
    const ctrl = new AbortController();
    const t = tokenStore.get();
    void (async () => {
      try {
        const r = await fetch('/api/chat/stream', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json; charset=utf-8',
            ...(t ? { Authorization: `Bearer ${t}` } : {}),
          },
          body: JSON.stringify(payload),
          signal: ctrl.signal,
        });
        if (!r.ok || !r.body) {
          handlers.onError?.(new Error(`HTTP ${r.status}`));
          return;
        }
        const reader = r.body.getReader();
        const decoder = new TextDecoder('utf-8');
        let buf = '';
        let currentEvent = 'message';
        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          buf += decoder.decode(value, { stream: true });
          // SSE 帧以 \n\n 分隔
          let idx: number;
          while ((idx = buf.indexOf('\n\n')) !== -1) {
            const frame = buf.slice(0, idx);
            buf = buf.slice(idx + 2);
            // 解析 frame
            let ev = currentEvent;
            let data = '';
            for (const line of frame.split('\n')) {
              if (line.startsWith('event:')) ev = line.slice(6).trim();
              else if (line.startsWith('data:')) data += line.slice(5).trim();
            }
            currentEvent = 'message';
            if (!data) continue;
            try {
              const obj = JSON.parse(data);
              const evt: SSEEvent = { ...obj, type: ev } as SSEEvent;
              handlers.onEvent?.(evt);
              if (ev === 'token') handlers.onToken?.(obj.text);
            } catch {
              /* ignore parse errors */
            }
          }
        }
      } catch (e: any) {
        if (e?.name !== 'AbortError') handlers.onError?.(e);
      }
    })();
    return () => ctrl.abort();
  },

  sessions: () => api.get('/chat/sessions').then((r) => r.data),
  clearSession: (sid: string) => api.delete(`/chat/sessions/${sid}`).then((r) => r.data),
  profile: () => api.get('/chat/profile').then((r) => r.data),
  feedback: (score: number) => api.post('/chat/feedback', { score }).then((r) => r.data),
  llmInfo: () => api.get<LLMInfo>('/chat/llm/info').then((r) => r.data),
};

// ============== Skill ==============
export const skillApi = {
  list: () => api.get<SkillInfo[]>('/skills').then((r) => r.data),
  get: (id: string) => api.get(`/skills/${id}`).then((r) => r.data),
  invoke: (id: string, query: string) =>
    api.post(`/skills/${id}/invoke`, { query }).then((r) => r.data),
};

// ============== Tool ==============
export const toolApi = {
  list: () => api.get<ToolInfo[]>('/tools').then((r) => r.data),
  get: (id: string) => api.get(`/tools/${id}`).then((r) => r.data),
  invoke: (id: string, args: Record<string, any>) =>
    api.post(`/tools/${id}/invoke`, { args }).then((r) => r.data),
};

// ============== 知识库 ==============
export const kbApi = {
  meta: () => api.get<KBMeta[]>('/kb/meta').then((r) => r.data),
  docs: (kb?: string) => api.get<KBDoc[]>('/kb/docs', { params: kb ? { kb } : {} }).then((r) => r.data),
  search: (query: string, kb?: string, top_k = 5) =>
    api.post('/kb/search', { query, kb, top_k }).then((r) => r.data),
  ingest: (payload: { kb: string; title: string; content: string; source?: string; permission_tag?: string[] }) =>
    api.post('/kb/ingest', payload).then((r) => r.data),
};

// ============== 监控 ==============
export const monitorApi = {
  health: () => api.get<SystemHealth>('/monitoring/health').then((r) => r.data),
  toolStats: () => api.get('/monitoring/tools').then((r) => r.data),
  llmStats: () => api.get('/monitoring/llm').then((r) => r.data),
};
