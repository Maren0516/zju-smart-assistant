/**
 * App 根组件：路由 + 全局初始化。
 */
import { useEffect } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { useChatStore } from '@/store/chatStore';
import LoginPage from '@/components/LoginPage';
import Sidebar from '@/components/Sidebar';
import ChatPage from '@/pages/ChatPage';
import KBManagePage from '@/pages/KBManagePage';
import MonitorPage from '@/pages/MonitorPage';
import AdminPage from '@/pages/AdminPage';

export default function App() {
  const initFromStorage = useChatStore((s) => s.initFromStorage);
  const token = useChatStore((s) => s.token);

  useEffect(() => {
    initFromStorage();
  }, [initFromStorage]);

  if (!token) {
    return (
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }

  return (
    <div style={{ display: 'flex', height: '100vh' }}>
      <Sidebar />
      <main style={{ flex: 1, overflow: 'hidden', background: 'var(--bg)' }}>
        <Routes>
          <Route path="/" element={<ChatPage />} />
          <Route path="/admin" element={<AdminPage />} />
          <Route path="/kb" element={<KBManagePage />} />
          <Route path="/monitor" element={<MonitorPage />} />
          <Route path="/login" element={<Navigate to="/" replace />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
