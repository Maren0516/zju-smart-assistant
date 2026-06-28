"""
FastAPI 主入口：装配路由、中间件、生命周期事件。
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.config import settings
from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.skills import router as skills_router
from app.api.tools import router as tools_router
from app.api.kb import router as kb_router
from app.api.monitoring import router as monitoring_router
from app.tools import register_all_tools
from app.skills import register_all_skills
from app.rag import init_kb
from app.memory import init_memory


@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动期：装载 Skill / Tool / 知识库；关闭期：打印统计。"""
    logger.info(f"[startup] {settings.app_name} v{app.version if app.version else '1.0.0'}")
    register_all_tools()
    register_all_skills()
    await init_memory()
    await init_kb()
    logger.info("[startup] ready.")
    yield
    logger.info("[shutdown] bye.")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # 路由
    app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
    app.include_router(chat_router, prefix="/api/chat", tags=["chat"])
    app.include_router(skills_router, prefix="/api/skills", tags=["skills"])
    app.include_router(tools_router, prefix="/api/tools", tags=["tools"])
    app.include_router(kb_router, prefix="/api/kb", tags=["knowledge"])
    app.include_router(monitoring_router, prefix="/api/monitoring", tags=["monitoring"])

    @app.get("/")
    async def root():
        return {
            "app": settings.app_name,
            "version": "1.0.0",
            "docs": "/docs",
            "current_semester": settings.current_semester,
        }

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
