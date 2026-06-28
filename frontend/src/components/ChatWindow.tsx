/**
 * 聊天主面板：消息列表 + 输入框 + Abort + Tool 调用卡片可见化。
 */
import { useEffect, useRef } from 'react';
import { useChatStore, ToolCallCard } from '@/store/chatStore';
import MessageItemView from '@/components/MessageItem';

const SUGGESTIONS = [
  '我这学期有什么课？',
  '查一下我的 GPA 和成绩',
  '紫金港一楼今天中午吃什么？',
  '图书馆有什么数据结构的书？',
  '我要请假两天，帮我发起 OA',
  '科研经费怎么报销？',
  '明天 9 点提醒我开组会',
  '学校最近有什么通知？',
];


function ToolCallCards({ cards }: { cards: ToolCallCard[] }) {
  if (!cards || cards.length === 0) return null;
  return (
    <div style={{ marginTop: 6, display: 'flex', flexDirection: 'column', gap: 4 }}>
      {cards.map((c) => (
        <div
          key={c.id}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            padding: '4px 10px',
            background: c.status === 'calling' ? '#fff7e6' : '#e8f5e9',
            border: `1px solid ${c.status === 'calling' ? '#ffd591' : '#a5d6a7'}`,
            borderRadius: 6,
            fontSize: 12,
            color: '#444',
            maxWidth: '100%',
            flexWrap: 'wrap',
          }}
        >
          <span style={{ fontSize: 14 }}>
            {c.status === 'calling' ? '⏳' : '✓'}
          </span>
          <code style={{ fontWeight: 600, color: '#1565c0' }}>{c.name}</code>
          {Object.keys(c.arguments || {}).length > 0 && (
            <span style={{ color: '#666' }}>
              ({Object.entries(c.arguments).map(([k, v]) => `${k}=${JSON.stringify(v)}`).join(', ')})
            </span>
          )}
          <span style={{ marginLeft: 'auto', fontSize: 11, color: '#888' }}>
            iter {c.iter ?? '-'}
          </span>
        </div>
      ))}
    </div>
  );
}


export default function ChatWindow() {
  const messages = useChatStore((s) => s.messages);
  const pending = useChatStore((s) => s.pendingQuery);
  const setQuery = useChatStore((s) => s.setQuery);
  const send = useChatStore((s) => s.send);
  const abort = useChatStore((s) => s.abort);
  const loading = useChatStore((s) => s.loading);
  const llmInfo = useChatStore((s) => s.llmInfo);

  const scrollRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    scrollRef.current?.scrollTo({ top: 9e9, behavior: 'smooth' });
  }, [messages]);

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (loading) return;
    send();
  };

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* 顶部欢迎 + LLM 信息 */}
      <div style={{ padding: '12px 28px', borderBottom: '1px solid var(--border)', background: '#fff', display: 'flex', alignItems: 'center' }}>
        <div style={{ flex: 1 }}>
          <div style={{ fontSize: 17, fontWeight: 600 }}>👋 您好，我是小慧</div>
          <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
            我可以帮您查课表、查成绩、提交 OA、检索知识库、设置提醒……
          </div>
        </div>
        {llmInfo && (
          <div style={{ textAlign: 'right', fontSize: 11, color: 'var(--text-secondary)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <span style={{
                width: 8, height: 8, borderRadius: '50%',
                background: llmInfo.has_api_key ? '#19c37d' : '#f5a623',
              }} />
              <span>LLM: <code style={{ color: 'var(--primary-dark)' }}>{llmInfo.model}</code></span>
            </div>
            <div style={{ marginTop: 2 }}>
              {llmInfo.supports_tools ? '🔧 Function Calling 已启用' : 'mock 模式'}
            </div>
          </div>
        )}
      </div>

      {/* 消息列表 */}
      <div ref={scrollRef} style={{ flex: 1, overflowY: 'auto', padding: '8px 28px 0' }}>
        {messages.length === 0 && (
          <div style={{ marginTop: 24 }}>
            <div style={{ color: 'var(--text-secondary)', fontSize: 13, marginBottom: 10 }}>您可以试试这样问：</div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  className="btn subtle"
                  style={{ fontSize: 13, padding: '6px 12px' }}
                  disabled={loading}
                  onClick={() => { setQuery(s); setTimeout(() => send(), 0); }}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m) => (
          <div key={m.id}>
            {!isUser(m) && m.meta?.tool_calls && m.meta.tool_calls.length > 0 && (
              <div style={{ display: 'flex', justifyContent: 'flex-start', paddingLeft: 46, marginTop: 4 }}>
                <div style={{ maxWidth: '70%' }}>
                  <ToolCallCards cards={m.meta.tool_calls} />
                </div>
              </div>
            )}
            <MessageItemView m={m} />
          </div>
        ))}

        {loading && !hasStreamingAssistant(messages) && (
          <div style={{ color: 'var(--text-secondary)', fontSize: 13, padding: '6px 0' }}>
            <span style={{ display: 'inline-block', animation: 'pulse 1.2s infinite' }}>● ● ●</span> 小慧正在调用 LLM……
          </div>
        )}
      </div>

      {/* 输入框 */}
      <form onSubmit={onSubmit} style={{ padding: 16, borderTop: '1px solid var(--border)', background: '#fff' }}>
        <div style={{ display: 'flex', gap: 10 }}>
          <input
            value={pending ?? ''}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={loading ? '正在生成中…' : '请输入您的问题，按 Enter 发送…'}
            disabled={loading}
            style={{
              flex: 1,
              padding: '10px 14px',
              fontSize: 14,
              border: '1px solid var(--border)',
              borderRadius: 8,
              outline: 'none',
              background: loading ? '#f5f5f5' : 'white',
            }}
          />
          {loading ? (
            <button type="button" className="btn ghost" onClick={abort}>
              ⏹ 停止
            </button>
          ) : (
            <button className="btn" disabled={!pending?.trim()} type="submit">
              发送
            </button>
          )}
        </div>
      </form>

      <style>{`@keyframes pulse { 0%,100%{opacity:.3} 50%{opacity:1} }`}</style>
    </div>
  );
}

function isUser(m: { role: string }) {
  return m.role === 'user';
}
function hasStreamingAssistant(messages: { role: string; content: string }[]) {
  // 找到最后一条 assistant 消息，如果已经有内容，说明正在流式输出
  for (let i = messages.length - 1; i >= 0; i--) {
    if (messages[i].role === 'assistant') return messages[i].content.length > 0;
  }
  return false;
}
