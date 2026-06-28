/**
 * 全局状态（流式版）：
 * - send() 通过 SSE 逐 token 累积助手消息
 * - 每个 Tool 调用以"小卡片"形式显示在助手消息上方
 */
import { create } from 'zustand';
import { chatApi, tokenStore, authApi } from '@/api/client';
import type { ChatResponse, User, LLMInfo } from '@/types';

export interface ToolCallCard {
  id: string;
  name: string;
  arguments: Record<string, any>;
  iter?: number;
  status: 'calling' | 'done' | 'error';
}

export interface MessageItem {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  ts: number;
  meta?: {
    skill?: string;
    tools?: string[];
    sources?: string[];
    steps?: any[];
    knowledge_hits?: any[];
    latency_ms?: number;
    model?: string;
    tool_calls?: ToolCallCard[];
  };
}

interface ChatState {
  user: User | null;
  token: string | null;
  sessionId: string | null;
  messages: MessageItem[];
  loading: boolean;
  pendingQuery: string | null;
  llmInfo: LLMInfo | null;

  // actions
  initFromStorage: () => Promise<void>;
  fetchLLMInfo: () => Promise<void>;
  login: (uid: string, password?: string) => Promise<void>;
  logout: () => Promise<void>;
  setQuery: (q: string) => void;
  send: () => Promise<void>;
  abort: () => void;
  clearSession: () => Promise<void>;
  submitFeedback: (score: number) => Promise<void>;
}

function newId() {
  return Math.random().toString(36).slice(2, 11);
}

export const useChatStore = create<ChatState>((set, get) => {
  let abortFn: (() => void) | null = null;

  return {
    user: null,
    token: null,
    sessionId: null,
    messages: [],
    loading: false,
    pendingQuery: null,
    llmInfo: null,

    initFromStorage: async () => {
      const t = tokenStore.get();
      if (!t) return;
      try {
        const u = await authApi.me();
        set({ token: t, user: u });
      } catch {
        tokenStore.clear();
      }
    },

    fetchLLMInfo: async () => {
      try {
        const info = await chatApi.llmInfo();
        set({ llmInfo: info });
      } catch {
        /* 忽略 */
      }
    },

    login: async (uid, password = 'sso') => {
      const r = await authApi.login(uid, password);
      tokenStore.set(r.access_token);
      set({ token: r.access_token, user: r.user, sessionId: null, messages: [] });
      get().fetchLLMInfo();
    },

    logout: async () => {
      try { await authApi.logout(); } catch {/* noop */}
      tokenStore.clear();
      set({ token: null, user: null, sessionId: null, messages: [], llmInfo: null });
    },

    setQuery: (q) => set({ pendingQuery: q }),

    abort: () => {
      if (abortFn) {
        abortFn();
        abortFn = null;
      }
      set({ loading: false });
    },

    send: async () => {
      const { pendingQuery, sessionId, messages } = get();
      if (!pendingQuery?.trim()) return;

      const userMsg: MessageItem = {
        id: newId(),
        role: 'user',
        content: pendingQuery.trim(),
        ts: Date.now(),
      };
      // 先建一个空的 assistant 消息，后续逐 token 填充
      const aiMsgId = newId();
      const aiMsg: MessageItem = {
        id: aiMsgId,
        role: 'assistant',
        content: '',
        ts: Date.now(),
        meta: { tool_calls: [] },
      };
      set({
        messages: [...messages, userMsg, aiMsg],
        pendingQuery: '',
        loading: true,
      });

      // 局部辅助：替换 messages 中某条
      const patch = (id: string, updater: (m: MessageItem) => MessageItem) => {
        set((s) => ({
          messages: s.messages.map((m) => (m.id === id ? updater(m) : m)),
        }));
      };

      const accumTokens: string[] = [];
      const toolCalls: ToolCallCard[] = [];

      abortFn = chatApi.stream(
        { session_id: sessionId ?? undefined, query: userMsg.content },
        {
          onEvent: (ev) => {
            if (ev.type === 'meta') {
              set({ sessionId: ev.session_id });
            } else if (ev.type === 'step') {
              // 记录 LLM 决定调用的 tool
              for (const tc of ev.step.tool_calls) {
                if (!toolCalls.find((c) => c.id === tc.id)) {
                  toolCalls.push({
                    id: tc.id,
                    name: tc.name,
                    arguments: tc.arguments,
                    iter: ev.step.iter,
                    status: 'calling',
                  });
                }
              }
              patch(aiMsgId, (m) => ({ ...m, meta: { ...m.meta, tool_calls: [...toolCalls] } }));
            } else if (ev.type === 'tool_call') {
              for (const tc of ev.tool_calls) {
                const existing = toolCalls.find((c) => c.id === tc.id);
                if (existing) {
                  existing.arguments = tc.arguments;
                  existing.status = 'done';
                } else {
                  toolCalls.push({ id: tc.id, name: tc.name, arguments: tc.arguments, status: 'done' });
                }
              }
              patch(aiMsgId, (m) => ({ ...m, meta: { ...m.meta, tool_calls: [...toolCalls] } }));
            } else if (ev.type === 'done') {
              patch(aiMsgId, (m) => ({
                ...m,
                meta: {
                  ...m.meta,
                  skill: ev.skill_used,
                  tools: ev.tools_used,
                  knowledge_hits: ev.knowledge_hits,
                  latency_ms: ev.latency_ms,
                  model: ev.llm_model,
                  tool_calls: [...toolCalls],
                },
              }));
              set({ loading: false });
            } else if (ev.type === 'error') {
              patch(aiMsgId, (m) => ({ ...m, content: m.content + `\n\n❌ ${ev.message}` }));
              set({ loading: false });
            }
          },
          onToken: (text) => {
            accumTokens.push(text);
            patch(aiMsgId, (m) => ({ ...m, content: m.content + text }));
          },
          onError: (err) => {
            patch(aiMsgId, (m) => ({ ...m, content: m.content + `\n\n❌ ${err.message}` }));
            set({ loading: false });
          },
        },
      );
    },

    clearSession: async () => {
      const { sessionId } = get();
      if (sessionId) {
        try { await chatApi.clearSession(sessionId); } catch {/* noop */}
      }
      set({ sessionId: null, messages: [] });
    },

    submitFeedback: async (score) => {
      try { await chatApi.feedback(score); } catch {/* noop */}
    },
  };
});
