# ZJU Smart Assistant · Backend

基于 FastAPI 的智能助理后端，覆盖文档中的 7 个阶段：
SSO + RBAC · LLM 网关 · 三级记忆 · Skill / Tool 注册表 · RAG 管道 · ReAct 引擎 · 监控指标。

## 启动

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
# 默认监听 http://localhost:8000，Swagger UI: /docs
```

## 测试账号（密码统一为 `sso`）

| UID | 角色 | 姓名 |
|---|---|---|
| `2023010101` | student | 林一帆 |
| `2023010102` | student | 陈思琪 |
| `T20180055` | teacher | 张建国 |
| `T20180056` | teacher | 李慧敏 |
| `A90001` | admin | 王伟 |
| `S30001` | staff | 赵敏 |

## 关键路由

| Method | Path | 说明 |
|---|---|---|
| POST | /api/auth/login | SSO 登录 |
| GET  | /api/auth/me | 当前用户 |
| POST | /api/chat | 同步聊天（ReAct） |
| POST | /api/chat/stream | SSE 流式聊天 |
| GET  | /api/chat/sessions | 列出当前用户会话 |
| GET  | /api/chat/profile | LTM 用户画像 |
| POST | /api/chat/feedback | 用户评分 1-5 |
| GET  | /api/skills | 列出 Skill |
| GET  | /api/skills/{id} | Skill 详情 |
| POST | /api/skills/{id}/invoke | 手动触发 Skill |
| GET  | /api/tools | 列出 Tool |
| GET  | /api/tools/{id} | Tool 详情 |
| POST | /api/tools/{id}/invoke | 手动调用 Tool |
| GET  | /api/kb/meta | 知识库列表 |
| GET  | /api/kb/docs | 文档列表 |
| POST | /api/kb/search | 检索知识库 |
| POST | /api/kb/ingest | 录入文档（admin） |
| GET  | /api/monitoring/health | 系统健康总览 |
| GET  | /api/monitoring/tools | Tool 调用统计 |

## 目录结构

```
backend/
├── main.py                  FastAPI 入口
├── requirements.txt
└── app/
    ├── config.py
    ├── auth/                SSO + RBAC
    ├── llm/                 LLM 网关 + Prompt
    ├── memory/              STM / LTM / 分层加载
    ├── tools/               12 个原子 Tool
    ├── skills/              6 个业务 Skill
    ├── rag/                 Chunker + Embedder + Retriever
    ├── engine/              ReAct 主循环
    ├── api/                 FastAPI 路由
    ├── data/                Mock 数据
    ├── monitoring/          指标采集
    └── models/              Pydantic 模型
```

## 切到真实 LLM

修改 `.env`（或环境变量）：

```
ZJU_LLM_PROVIDER=openai
ZJU_LLM_API_KEY=sk-...
ZJU_LLM_MODEL=gpt-4o-mini
ZJU_LLM_API_BASE=https://api.openai.com/v1
```

Embedding 真实接入可在 `app/rag/embedder.py` 增加 OpenAI mode。
向量库真实接入可在 `app/rag/retriever.py` 增加 Qdrant mode。
