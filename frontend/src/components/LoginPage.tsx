/**
 * 登录页：mock SSO，列出可用测试账号，点击即填入。
 */
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { authApi } from '@/api/client';
import { useChatStore } from '@/store/chatStore';
import type { User } from '@/types';

const ROLE_LABEL: Record<string, string> = {
  student: '学生',
  teacher: '教师',
  admin: '管理员',
  staff: '行政',
};

export default function LoginPage() {
  const [uid, setUid] = useState('2023010101');
  const [password, setPassword] = useState('sso');
  const [users, setUsers] = useState<User[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const login = useChatStore((s) => s.login);
  const nav = useNavigate();

  useEffect(() => {
    authApi.users().then(setUsers).catch(() => setUsers([]));
  }, []);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    setLoading(true);
    try {
      await login(uid, password);
      nav('/');
    } catch (e: any) {
      setErr(e?.response?.data?.detail ?? e.message ?? '登录失败');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        height: '100vh',
        display: 'grid',
        gridTemplateColumns: '1fr 1fr',
        background: 'linear-gradient(135deg, #3b6cf6 0%, #6b8df5 60%, #a4b8ff 100%)',
      }}
    >
      {/* 左侧品牌区 */}
      <div style={{ padding: 60, color: '#fff', display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
        <div style={{ fontSize: 56, fontWeight: 800, letterSpacing: 2, marginBottom: 16 }}>小慧</div>
        <div style={{ fontSize: 22, opacity: 0.9, marginBottom: 40 }}>ZJU 智能助理 · 学院版</div>
        <div style={{ fontSize: 15, lineHeight: 2, opacity: 0.9 }}>
          ✦ 统一 SSO 登录，按角色精准路由<br />
          ✦ 12 个原子 Tool × 6 个业务 Skill 自由编排<br />
          ✦ 三级记忆 + RAG 检索，让回复更懂你<br />
          ✦ 全链路监控，响应时延 ≤ 3s
        </div>
      </div>

      {/* 右侧登录区 */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <form
          onSubmit={onSubmit}
          className="card"
          style={{ width: 380, padding: 32, boxShadow: '0 16px 40px rgba(0,0,0,0.15)' }}
        >
          <h2 style={{ marginTop: 0, marginBottom: 6 }}>登录</h2>
          <div style={{ color: 'var(--text-secondary)', marginBottom: 24, fontSize: 13 }}>
            模拟校园统一身份认证（学工号 + 固定密码 sso）
          </div>

          <label style={{ display: 'block', marginBottom: 14 }}>
            <div style={{ marginBottom: 4, fontSize: 13 }}>学工号 / 工号</div>
            <input
              value={uid}
              onChange={(e) => setUid(e.target.value)}
              placeholder="例如 2023010101"
              style={inputStyle}
            />
          </label>
          <label style={{ display: 'block', marginBottom: 18 }}>
            <div style={{ marginBottom: 4, fontSize: 13 }}>密码</div>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              style={inputStyle}
            />
          </label>

          {err && <div style={{ color: 'var(--error)', marginBottom: 12, fontSize: 13 }}>⚠ {err}</div>}

          <button className="btn" disabled={loading} style={{ width: '100%', padding: 10, fontSize: 15 }}>
            {loading ? '认证中...' : '登录'}
          </button>

          <div style={{ marginTop: 22, fontSize: 13 }}>
            <div style={{ color: 'var(--text-secondary)', marginBottom: 8 }}>测试账号（点击填入）：</div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {users.map((u) => (
                <button
                  type="button"
                  key={u.uid}
                  className="btn subtle"
                  style={{ fontSize: 12, padding: '4px 10px' }}
                  onClick={() => setUid(u.uid)}
                  title={`${u.name} · ${u.department}`}
                >
                  {ROLE_LABEL[u.role]} · {u.name} ({u.uid})
                </button>
              ))}
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}

const inputStyle: React.CSSProperties = {
  width: '100%',
  padding: '10px 12px',
  fontSize: 14,
  border: '1px solid var(--border)',
  borderRadius: 6,
  outline: 'none',
};
