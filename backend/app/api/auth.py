"""认证接口：登录、获取当前用户、列出可用测试账号。"""
from __future__ import annotations
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.sso import sso_client
from app.auth.rbac import get_current_user
from app.data.mock_data import MOCK_USERS
from app.models.schemas import LoginRequest, TokenResponse, User


router = APIRouter()


@router.post("/login", response_model=TokenResponse, summary="SSO 登录（mock）")
async def login(req: LoginRequest) -> TokenResponse:
    """
    模拟学校统一身份认证。
    - uid 必须存在于 MOCK_USERS；
    - 密码固定为 "sso"。
    """
    ticket = sso_client.authenticate(req.uid, req.password)
    token, expires_in = sso_client.issue_jwt(ticket.uid)
    return TokenResponse(access_token=token, expires_in=expires_in, user=MOCK_USERS[ticket.uid])


@router.get("/me", response_model=User, summary="获取当前登录用户")
async def me(user: User = Depends(get_current_user)) -> User:
    return user


@router.get("/users", summary="列出所有 mock 用户（仅调试）")
async def list_users() -> List[dict]:
    return [u.model_dump() for u in MOCK_USERS.values()]


@router.post("/logout", summary="登出（mock 仅返回成功）")
async def logout() -> dict:
    return {"ok": True}
