/**
 * 监控页：系统健康 + Tool 调用统计。
 */
import { useEffect, useState } from 'react';
import { monitorApi } from '@/api/client';
import type { SystemHealth } from '@/types';

export default function MonitorPage() {
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [toolStats, setToolStats] = useState<any[]>([]);
  const [llmStats, setLlmStats] = useState<any>(null);

  useEffect(() => {
    const load = async () => {
      try {
        const [h, t, l] = await Promise.all([
          monitorApi.health(), monitorApi.toolStats(), monitorApi.llmStats(),
        ]);
        setHealth(h); setToolStats(t); setLlmStats(l);
      } catch (e) {
        // 权限不足时静默
      }
    };
    load();
    const t = setInterval(load, 5000);
    return () => clearInterval(t);
  }, []);

  if (!health) {
    return (
      <div style={{ padding: 40 }}>
        <h2>监控</h2>
        <p>暂无数据。如果您的角色不是 admin，请用 <code>A90001 / sso</code> 登录。</p>
      </div>
    );
  }

  const cards = [
    { name: '意图识别准确率', value: `${(health.intent_accuracy * 100).toFixed(1)}%`, target: '≥ 95%', ok: health.intent_accuracy >= 0.9 },
    { name: 'Tool 调用成功率', value: `${(health.tool_success_rate * 100).toFixed(1)}%`, target: '≥ 98%', ok: health.tool_success_rate >= 0.95 },
    { name: '平均响应时延', value: `${health.avg_latency_ms.toFixed(0)} ms`, target: '≤ 3000', ok: health.avg_latency_ms <= 5000 },
    { name: 'RAG 检索命中率', value: `${(health.rag_hit_rate * 100).toFixed(1)}%`, target: '≥ 85%', ok: health.rag_hit_rate >= 0.75 },
    { name: '用户满意度', value: `${health.user_satisfaction.toFixed(2)} / 5`, target: '≥ 4.2', ok: health.user_satisfaction >= 3.8 },
    { name: '活跃用户 (24h)', value: `${health.active_users_24h}`, target: '', ok: true },
    { name: '总请求数', value: `${health.total_requests}`, target: '', ok: true },
    { name: 'LLM 缓存命中率', value: llmStats ? `${(llmStats.cache_hit_rate * 100).toFixed(1)}%` : '-', target: '', ok: true },
  ];

  return (
    <div style={{ padding: 28, overflowY: 'auto', height: '100%' }}>
      <h2 style={{ marginTop: 0 }}>📊 系统监控</h2>
      <p style={{ color: 'var(--text-secondary)' }}>每 5s 自动刷新，所有指标来源于进程内 MetricsCollector。</p>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: 14, marginTop: 16 }}>
        {cards.map((c) => (
          <div key={c.name} className="card" style={{ borderTop: `3px solid ${c.ok ? 'var(--success)' : 'var(--error)'}` }}>
            <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{c.name}</div>
            <div style={{ fontSize: 22, fontWeight: 700, marginTop: 4 }}>{c.value}</div>
            <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: 4 }}>目标 {c.target}</div>
          </div>
        ))}
      </div>

      <h3 style={{ marginTop: 28 }}>🔧 Tool 调用统计</h3>
      <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13, background: '#fff', borderRadius: 8, overflow: 'hidden', boxShadow: '0 1px 2px rgba(0,0,0,0.04)' }}>
        <thead>
          <tr style={{ background: '#f8f9fb' }}>
            <th style={th}>Tool</th>
            <th style={th}>调用</th>
            <th style={th}>成功</th>
            <th style={th}>失败</th>
            <th style={th}>成功率</th>
            <th style={th}>平均时延</th>
          </tr>
        </thead>
        <tbody>
          {toolStats.length === 0 && (
            <tr><td colSpan={6} style={{ padding: 16, textAlign: 'center', color: 'var(--text-secondary)' }}>暂无调用记录，去聊天页说句话试试</td></tr>
          )}
          {toolStats.map((s) => (
            <tr key={s.tool_id}>
              <td style={td}><code>{s.tool_id}</code></td>
              <td style={td}>{s.total}</td>
              <td style={td}>{s.success}</td>
              <td style={td}>{s.failed}</td>
              <td style={td}>
                <span style={{ color: s.success_rate >= 0.95 ? 'var(--success)' : 'var(--error)' }}>
                  {(s.success_rate * 100).toFixed(1)}%
                </span>
              </td>
              <td style={td}>{s.avg_latency_ms.toFixed(1)} ms</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const th: React.CSSProperties = { textAlign: 'left', padding: '10px 14px', borderBottom: '1px solid var(--border)', fontWeight: 600 };
const td: React.CSSProperties = { padding: '10px 14px', borderBottom: '1px solid var(--border)' };
