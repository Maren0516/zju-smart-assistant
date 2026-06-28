"""tool_room_booking：场地预约。"""
from __future__ import annotations
import uuid
from datetime import datetime
from typing import Any, Dict, List

from app.tools.base import BaseTool, ToolContext, ToolResult, register_tool
from app.data.mock_data import ROOMS


@register_tool
class RoomBookingTool(BaseTool):
    tool_id = "tool_room_booking"
    name = "场地预约"
    method = "POST"
    endpoint = "https://room.school.edu.cn/api/book"
    description = "列出可预约场地，并提交预约。"
    required_role = ["student", "teacher", "staff", "admin"]
    params_schema = {
        "action": "list | book",
        "room_id": "book 时必填",
        "date": "日期 YYYY-MM-DD",
        "slot": "时段，如 14:00",
        "purpose": "用途",
    }
    response_schema = {"booking_id": "BK-...", "status": "已确认"}
    timeout_ms = 3000

    async def run(self, ctx: ToolContext) -> ToolResult:
        action = ctx.args.get("action", "list")
        if action == "list":
            return ToolResult(ok=True, data={"rooms": ROOMS})

        room_id = ctx.args.get("room_id")
        date = ctx.args.get("date")
        slot = ctx.args.get("slot")
        purpose = ctx.args.get("purpose", "未填写")

        room = next((r for r in ROOMS if r["room_id"] == room_id), None)
        if not room:
            return ToolResult(ok=False, error=f"场地 {room_id} 不存在")
        target_slot = f"{date} {slot}".strip() if date else slot
        if target_slot and target_slot not in room["available_slots"] and slot not in room["available_slots"]:
            return ToolResult(ok=False, error=f"时段 {target_slot} 不可预约")

        booking_id = "BK-" + uuid.uuid4().hex[:8].upper()
        return ToolResult(ok=True, data={
            "booking_id": booking_id,
            "room_id": room_id,
            "date": date,
            "slot": slot,
            "purpose": purpose,
            "status": "已确认",
            "booked_at": datetime.utcnow().isoformat(),
        })
