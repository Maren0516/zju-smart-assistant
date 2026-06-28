"""
记忆系统启动期种子化（不依赖 engine，避免循环 import）。
"""
from __future__ import annotations
from app.memory import long_term as _lt


async def init_memory() -> None:
    """种子化 LTM。main.py lifespan 中 await 调用。"""
    seeds = {
        "2023010101": [("preferred_features", "每周一查课表"), ("faq_topics", "选课")],
        "T20180055": [("preferred_features", "查看科研项目进度")],
        "A90001":     [("preferred_features", "查看系统监控")],
    }
    for uid, items in seeds.items():
        for method, value in items:
            if method == "preferred_features":
                await _lt.add_preference(uid, value)
            elif method == "faq_topics":
                await _lt.add_faq_topic(uid, value)
