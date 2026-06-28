# ZJU Smart Assistant · Frontend

Vite + React 18 + TypeScript + React Router + Zustand。

## 启动

```bash
cd frontend
npm install
npm run dev
# 浏览器访问 http://localhost:5173
```

`/api` 已被代理到 `http://localhost:8000`（FastAPI 后端）。
请先启动后端（见 `../backend/README.md`）。

## 测试账号

| UID | 角色 | 姓名 |
|---|---|---|
| `2023010101` | student | 林一帆 |
| `2023010102` | student | 陈思琪 |
| `T20180055` | teacher | 张建国 |
| `T20180056` | teacher | 李慧敏 |
| `A90001` | admin | 王伟 |
| `S30001` | staff | 赵敏 |

密码均为 `sso`。

## 页面

- `/login`  登录页（点击测试账号可自动填入）
- `/`        聊天主页（ReAct 全流程可视化）
- `/admin`   业务 Skill + Tool 全景（仅 admin）
- `/kb`      知识库浏览 / 检索 / 录入
- `/monitor` 系统监控仪表盘（仅 admin）

## 目录结构

```
frontend/
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
└── src/
    ├── main.tsx           入口
    ├── App.tsx            路由 + 全局初始化
    ├── index.css          全局样式
    ├── types/index.ts     类型定义
    ├── api/client.ts      axios + 全部接口
    ├── store/chatStore.ts Zustand 全局状态
    ├── components/
    │   ├── LoginPage.tsx
    │   ├── Sidebar.tsx
    │   ├── ChatWindow.tsx
    │   └── MessageItem.tsx
    └── pages/
        ├── ChatPage.tsx
        ├── AdminPage.tsx
        ├── KBManagePage.tsx
        └── MonitorPage.tsx
```
