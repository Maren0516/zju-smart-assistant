"""tool_send_notification：发送通知。"""
from __future__ import annotations
import uuid
from datetime import datetime
from typing import Any, Dict

from app.tools.base import BaseTool, ToolContext, ToolResult, register_tool


@register_tool
class SendNotificationTool(BaseTool):
    tool_id = "tool_send_notification"
    name = "发送通知"
    method = "POST"
    endpoint = "https://im.school.edu.cn/api/push"
    description = "通过钉钉/企微向用户发送通知。"
    required_role = ["staff", "admin"]
    params_schema = {"to_uid": "接收人 uid", "title": "标题", "content": "正文"}
    response_schema = {"notify_id": "NT-...", "delivered": True}
    timeout_ms = 3000

    async def run(self, ctx: ToolContext) -> ToolResult:
        to_uid = ctx.args.get("to_uid")
        title = ctx.args.get("title")
        content = ctx.args.get("content")
        if not (to_uid and title and content):
            return ToolResult(ok=False, error="to_uid/title/content 必填")
        notify_id = "NT-" + uuid.uuid4().hex[:8].upper()
        return ToolResult(ok=True, data={
            "notify_id": notify_id,
            "to_uid": to_uid,
            "title": title,
            "content": content,
            "delivered": True,
            "ts": datetime.utcnow().isoformat(),
        })
