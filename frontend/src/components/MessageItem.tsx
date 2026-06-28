/**
 * 单条消息：用户消息简单气泡；助手消息渲染 Markdown + 元数据。
 */
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import type { MessageItem } from '@/store/chatStore';
import { useChatStore } from '@/store/chatStore';

export default function MessageItemView({ m }: { m: MessageItem }) {
  const submitFeedback = useChatStore((s) => s.submitFeedback);
  const isUser = m.role === 'user';

  return (
    <div
      style={{
        display: 'flex',
        gap: 12,
        flexDirection: isUser ? 'row-reverse' : 'row',
        margin: '14px 0',
      }}
    >
      <div
        style={{
          width: 34, height: 34, borderRadius: '50%',
          background: isUser ? 'var(--primary-light)' : 'linear-gradient(135deg, #3b6cf6, #6b8df5)',
          color: isUser ? 'var(--primary-dark)' : '#fff',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontWeight: 700, flexShrink: 0,
        }}
      >
        {isUser ? '我' : '慧'}
      </div>

      <div style={{ maxWidth: '70%' }}>
        <div
          style={{
            background: isUser ? 'var(--primary)' : '#fff',
            color: isUser ? '#fff' : 'var(--text)',
            border: isUser ? 'none' : '1px solid var(--border)',
            padding: '10px 14px',
            borderRadius: 10,
            boxShadow: '0 1px 2px rgba(0,0,0,0.04)',
            wordBreak: 'break-word',
          }}
          className={isUser ? '' : 'md'}
        >
          {isUser ? m.content : <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown>}
        </div>

        {!isUser && m.meta && (
          <div style={{ marginTop: 6, fontSize: 12, color: 'var(--text-secondary)', display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' }}>
            {m.meta.skill && (
              <span style={tagStyle('skill')}>🧠 {m.meta.skill}</span>
            )}
            {m.meta.tools?.map((t) => (
              <span key={t} style={tagStyle('tool')}>🔧 {t}</span>
            ))}
            {m.meta.knowledge_hits && m.meta.knowledge_hits.length > 0 && (
              <span style={tagStyle('kb')}>📖 {m.meta.knowledge_hits.length} 条引用</span>
            )}
            {typeof m.meta.latency_ms === 'number' && (
              <span style={{ color: 'var(--text-secondary)' }}>⏱ {m.meta.latency_ms} ms</span>
            )}
            <span style={{ marginLeft: 'auto' }}>
              这次回答对您有帮助吗？
              <button onClick={() => submitFeedback(5)} style={fbBtn}>👍</button>
              <button onClick={() => submitFeedback(1)} style={fbBtn}>👎</button>
            </span>
          </div>
        )}

        {!isUser && m.meta?.sources && m.meta.sources.length > 0 && (
          <div style={{ marginTop: 4, fontSize: 12, color: 'var(--text-secondary)' }}>
            📚 来源：{m.meta.sources.join(' · ')}
          </div>
        )}
      </div>
    </div>
  );
}

function tagStyle(kind: 'skill' | 'tool' | 'kb'): React.CSSProperties {
  const bg = kind === 'skill' ? '#fff3e0' : kind === 'tool' ? '#e8f5e9' : '#e3f2fd';
  const color = kind === 'skill' ? '#c25a00' : kind === 'tool' ? '#2e7d32' : '#1565c0';
  return {
    padding: '2px 8px',
    borderRadius: 12,
    background: bg,
    color,
    fontSize: 11,
  };
}

const fbBtn: React.CSSProperties = {
  marginLeft: 4,
  border: 'none',
  background: 'transparent',
  fontSize: 14,
  cursor: 'pointer',
};
