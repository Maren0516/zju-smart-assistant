/**
 * 侧边栏：导航 + 用户信息。
 */
import { NavLink, useNavigate } from 'react-router-dom';
import { useChatStore } from '@/store/chatStore';

const NAV: { to: string; label: string; icon: string; roles?: string[] }[] = [
  { to: '/',         label: '智能对话', icon: '💬' },
  { to: '/admin',    label: '技能 / 工具', icon: '🧩', roles: ['admin'] },
  { to: '/kb',       label: '知识库',     icon: '📚' },
  { to: '/monitor',  label: '监控',       icon: '📊', roles: ['admin'] },
];

const ROLE_LABEL: Record<string, string> = {
  student: '学生', teacher: '教师', admin: '管理员', staff: '行政',
};

export default function Sidebar() {
  const user = useChatStore((s) => s.user);
  const logout = useChatStore((s) => s.logout);
  const clearSession = useChatStore((s) => s.clearSession);
  const llmInfo = useChatStore((s) => s.llmInfo);
  const nav = useNavigate();

  return (
    <aside
      style={{
        width: 220,
        background: '#fff',
        borderRight: '1px solid var(--border)',
        display: 'flex',
        flexDirection: 'column',
        flexShrink: 0,
      }}
    >
      {/* Logo */}
      <div style={{ padding: '20px 18px', borderBottom: '1px solid var(--border)' }}>
        <div style={{ fontSize: 20, fontWeight: 700, color: 'var(--primary)' }}>小慧</div>
        <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>ZJU Smart Assistant</div>
      </div>

      {/* 导航 */}
      <nav style={{ flex: 1, padding: '12px 8px' }}>
        {NAV.filter((n) => !n.roles || (user && n.roles.includes(user.role))).map((n) => (
          <NavLink
            key={n.to}
            to={n.to}
            end={n.to === '/'}
            style={({ isActive }) => ({
              display: 'flex',
              alignItems: 'center',
              gap: 10,
              padding: '10px 12px',
              borderRadius: 6,
              marginBottom: 4,
              color: isActive ? 'var(--primary)' : 'var(--text)',
              background: isActive ? 'var(--primary-light)' : 'transparent',
              fontWeight: isActive ? 600 : 400,
              textDecoration: 'none',
              fontSize: 14,
            })}
          >
            <span style={{ fontSize: 18 }}>{n.icon}</span>
            <span>{n.label}</span>
          </NavLink>
        ))}
      </nav>

      {/* 用户信息 */}
      {user && (
        <div style={{ padding: 14, borderTop: '1px solid var(--border)' }}>
          {llmInfo && (
            <div style={{ marginBottom: 10, padding: '6px 8px', background: 'var(--primary-light)', borderRadius: 6, fontSize: 11 }}>
              <div style={{ fontWeight: 600, color: 'var(--primary-dark)', marginBottom: 2 }}>
                🤖 {llmInfo.model}
              </div>
              <div style={{ color: 'var(--text-secondary)' }}>
                {llmInfo.has_api_key ? '✓ API Key 已配置' : '⚠ 未配置 Key'} ·
                {llmInfo.supports_tools ? ' 🔧 Tools' : ' ❌ 无 Tools'}
              </div>
            </div>
          )}
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div
              style={{
                width: 36,
                height: 36,
                borderRadius: '50%',
                background: 'var(--primary-light)',
                color: 'var(--primary-dark)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontWeight: 700,
                fontSize: 15,
              }}
            >
              {user.name.slice(0, 1)}
            </div>
            <div style={{ flex: 1, overflow: 'hidden' }}>
              <div style={{ fontSize: 13, fontWeight: 600 }}>{user.name}</div>
              <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
                {ROLE_LABEL[user.role]} · {user.department}
              </div>
            </div>
          </div>
          <div style={{ display: 'flex', gap: 6, marginTop: 12 }}>
            <button className="btn ghost" style={{ flex: 1, fontSize: 12, padding: '6px 8px' }} onClick={clearSession}>
              新会话
            </button>
            <button
              className="btn subtle"
              style={{ flex: 1, fontSize: 12, padding: '6px 8px' }}
              onClick={async () => { await logout(); nav('/login'); }}
            >
              退出
            </button>
          </div>
        </div>
      )}
    </aside>
  );
}
