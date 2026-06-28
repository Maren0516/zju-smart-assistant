# ZJU 智能助理 · 全栈工程

> 「学院智能助理小慧」参考实现：SSO + LLM 网关 + 三级记忆 + Skill / Tool + RAG + ReAct + 全链路监控。

## 快速开始

### 1. 启动后端

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
# 监听 http://localhost:8000
# Swagger UI: http://localhost:8000/docs
```

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
# 浏览器访问 http://localhost:5173
```

## 测试账号

| UID | 角色 | 姓名 |
|---|---|---|
| `2023010101` | student | 林一帆 |
| `2023010102` | student | 陈思琪 |
| `T20180055` | teacher | 张建国 |
| `T20180056` | teacher | 李慧敏 |
| `A90001` | admin | 王伟 |
| `S30001` | staff | 赵敏 |

密码统一为 `sso`。

## 体验路径建议

1. 用 `2023010101`（学生）登录 → 输入「我下周四有什么课？」 → 看到 Skill 路由、Tool 调用、知识库引用。
2. 切换到 `A90001`（管理员）→ 进入「监控」和「技能/工具」页，查看全链路指标。
3. 进入「知识库」页，检索「经费报销」或「图书馆开放时间」，或录入一条新文档。

## 架构对应

| 设计文档阶段 | 代码位置 |
|---|---|
| 1.1 SSO + RBAC | `backend/app/auth/` |
| 1.2 LLM 网关（限流+缓存+敏感词） | `backend/app/llm/gateway.py` |
| 2.1 System Prompt 骨架 | `backend/app/llm/prompts.py` |
| 2.2 STM / LTM / 分层加载 | `backend/app/memory/` |
| 3. 6 个 Skill | `backend/app/skills/` |
| 4. 12 个 Tool | `backend/app/tools/` |
| 5. RAG 管道（chunker / embedder / BM25 + 向量 + RRF） | `backend/app/rag/` |
| 6. ReAct 引擎 | `backend/app/engine/react.py` |
| 7. 监控 | `backend/app/monitoring/`、`backend/app/api/monitoring.py` |

## 切换到真实 LLM

编辑 `backend/.env`：

```
ZJU_LLM_PROVIDER=openai
ZJU_LLM_API_KEY=sk-...
ZJU_LLM_MODEL=gpt-4o-mini
ZJU_LLM_API_BASE=https://api.openai.com/v1
```

Embedding/向量库接入点见 `backend/README.md`。
