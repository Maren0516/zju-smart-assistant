/**
 * 管理员页：左侧 Skill 列表，右侧 Skill 详情 + 关联 Tool。
 */
import { useEffect, useState } from 'react';
import { skillApi, toolApi } from '@/api/client';
import type { SkillInfo, ToolInfo } from '@/types';

export default function AdminPage() {
  const [skills, setSkills] = useState<SkillInfo[]>([]);
  const [tools, setTools] = useState<ToolInfo[]>([]);
  const [active, setActive] = useState<SkillInfo | null>(null);
  const [detail, setDetail] = useState<any>(null);

  useEffect(() => {
    skillApi.list().then((s) => {
      setSkills(s);
      if (s.length) loadDetail(s[0].skill_id);
    });
    toolApi.list().then(setTools);
  }, []);

  const loadDetail = async (id: string) => {
    const d = await skillApi.get(id);
    setDetail(d);
  };

  return (
    <div style={{ display: 'flex', height: '100%' }}>
      {/* 左侧：Skill 列表 */}
      <div style={{ width: 280, borderRight: '1px solid var(--border)', background: '#fff', overflowY: 'auto' }}>
        <div style={{ padding: '14px 18px', fontSize: 15, fontWeight: 600, borderBottom: '1px solid var(--border)' }}>
          🧩 业务 Skill <span style={{ color: 'var(--text-secondary)', fontWeight: 400, fontSize: 12 }}>({skills.length})</span>
        </div>
        {skills.map((s) => (
          <div
            key={s.skill_id}
            onClick={() => { setActive(s); loadDetail(s.skill_id); }}
            style={{
              padding: '12px 18px',
              cursor: 'pointer',
              borderBottom: '1px solid var(--border)',
              background: active?.skill_id === s.skill_id ? 'var(--primary-light)' : 'transparent',
            }}
          >
            <div style={{ fontWeight: 600, fontSize: 14, color: 'var(--primary-dark)' }}>{s.name}</div>
            <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 2 }}>{s.skill_id} · v{s.version}</div>
            <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 4, overflow: 'hidden', textOverflow: 'ellipsis', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical' }}>
              {s.description}
            </div>
            <div style={{ marginTop: 6, display: 'flex', gap: 4, flexWrap: 'wrap' }}>
              {s.required_role.map((r) => (
                <span key={r} style={badge(r)}>{r}</span>
              ))}
            </div>
          </div>
        ))}
      </div>

      {/* 右侧：Skill 详情 */}
      <div style={{ flex: 1, overflowY: 'auto', padding: 28 }}>
        {detail ? (
          <>
            <h2 style={{ marginTop: 0 }}>{detail.name}</h2>
            <div style={{ color: 'var(--text-secondary)', fontSize: 13, marginBottom: 12 }}>
              <code>{detail.skill_id}</code> · v{detail.version}
            </div>
            <p style={{ fontSize: 14 }}>{detail.description}</p>

            <h4 style={{ marginBottom: 8 }}>🎯 触发意图</h4>
            <div style={{ marginBottom: 20 }}>
              {detail.trigger_intents?.length
                ? detail.trigger_intents.map((kw: string) => (
                    <span key={kw} style={chip}>{kw}</span>
                  ))
                : <span style={{ color: 'var(--text-secondary)' }}>（兜底 Skill）</span>}
            </div>

            <h4 style={{ marginBottom: 8 }}>🛡️ 允许角色</h4>
            <div style={{ marginBottom: 20 }}>
              {detail.required_role?.map((r: string) => <span key={r} style={badge(r)}>{r}</span>)}
            </div>

            <h4 style={{ marginBottom: 8 }}>🔧 依赖 Tool</h4>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 12, marginBottom: 20 }}>
              {detail.tools_detail?.map((t: any) => (
                <div key={t.tool_id} className="card">
                  <div style={{ fontWeight: 600 }}>{t.name}</div>
                  <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}><code>{t.tool_id}</code></div>
                  <div style={{ fontSize: 12, marginTop: 6 }}>{t.description}</div>
                  <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: 6 }}>{t.endpoint}</div>
                </div>
              ))}
            </div>

            <h4 style={{ marginBottom: 8 }}>📋 所有 Tool（全局视图）</h4>
            <table style={table}>
              <thead><tr><th style={th}>ID</th><th style={th}>名称</th><th style={th}>Method</th><th style={th}>Endpoint</th></tr></thead>
              <tbody>
                {tools.map((t) => (
                  <tr key={t.tool_id}>
                    <td style={td}><code>{t.tool_id}</code></td>
                    <td style={td}>{t.name}</td>
                    <td style={td}><span style={badge('tool')}>{t.method}</span></td>
                    <td style={td}>{t.endpoint}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        ) : (
          <div style={{ color: 'var(--text-secondary)' }}>加载中…</div>
        )}
      </div>
    </div>
  );
}

const chip: React.CSSProperties = {
  display: 'inline-block',
  margin: '0 6px 6px 0',
  padding: '3px 10px',
  background: 'var(--primary-light)',
  color: 'var(--primary-dark)',
  borderRadius: 12,
  fontSize: 12,
};
function badge(role: string): React.CSSProperties {
  const colors: Record<string, string> = {
    student: '#1565c0', teacher: '#6a1b9a', admin: '#c62828', staff: '#2e7d32',
    tool: '#5d4037',
  };
  return {
    display: 'inline-block', marginRight: 6, padding: '2px 8px',
    background: '#f0f0f0', color: colors[role] ?? '#444',
    borderRadius: 10, fontSize: 11, fontWeight: 600,
  };
}
const table: React.CSSProperties = { width: '100%', borderCollapse: 'collapse', fontSize: 13 };
const th: React.CSSProperties = { textAlign: 'left', padding: '8px 10px', borderBottom: '1px solid var(--border)', background: '#f8f9fb' };
const td: React.CSSProperties = { padding: '8px 10px', borderBottom: '1px solid var(--border)' };
