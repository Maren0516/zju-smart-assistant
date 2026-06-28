"""
SSO 模拟层：真实环境对接 CAS / OAuth2 即可。
此实现提供一个内存 SSO 服务，uid + password = "sso" 即认为登录成功。
"""
from __future__ import annotations
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError

from app.config import settings
from app.models.schemas import Role, User
from app.data.mock_data import MOCK_USERS


# OAuth2 客户端，用于 Swagger "Authorize" 按钮
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


@dataclass
class SSOTicket:
    """SSO 票据：开发态直接用 uid；生产态应换成 st + tgt。"""
    uid: str
    issued_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None

    @property
    def is_valid(self) -> bool:
        if self.expires_at is None:
            return True
        return datetime.utcnow() < self.expires_at


class SSOClient:
    """SSO 客户端 mock。"""

    def __init__(self) -> None:
        self._tickets: Dict[str, SSOTicket] = {}

    def authenticate(self, uid: str, password: str) -> SSOTicket:
        """
        模拟学校统一身份认证：
        1. 校验用户存在于 mock 库；
        2. 密码固定为 "sso"（真实环境走 CAS）；
        3. 颁发票据。
        """
        if password != "sso":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="SSO 认证失败：密码错误",
            )
        if uid not in MOCK_USERS:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"SSO 认证失败：用户 {uid} 不存在",
            )
        ticket = SSOTicket(
            uid=uid,
            expires_at=datetime.utcnow() + timedelta(minutes=settings.jwt_expire_minutes),
        )
        self._tickets[uid] = ticket
        return ticket

    def issue_jwt(self, uid: str) -> tuple[str, int]:
        """根据 uid 签发 JWT（含 role、department 等声明）。"""
        user = MOCK_USERS[uid]
        expire = datetime.utcnow() + timedelta(minutes=settings.jwt_expire_minutes)
        payload = {
            "sub": uid,
            "role": user.role,
            "department": user.department,
            "name": user.name,
            "exp": expire,
            "iat": datetime.utcnow(),
        }
        token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_alg)
        return token, settings.jwt_expire_minutes * 60

    def resolve(self, uid: str) -> User:
        """把 uid 解析为完整 User。"""
        if uid not in MOCK_USERS:
            raise HTTPException(status_code=401, detail="Token 中的 uid 不存在")
        return MOCK_USERS[uid]


sso_client = SSOClient()


def verify_sso_ticket(token: str) -> User:
    """FastAPI 依赖：从 Bearer token 还原当前用户。"""
    if not token:
        raise HTTPException(status_code=401, detail="缺少 Authorization Header")
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_alg])
        uid: Optional[str] = payload.get("sub")
        if not uid:
            raise HTTPException(status_code=401, detail="Token 无效")
        return sso_client.resolve(uid)
    except JWTError as e:
        raise HTTPException(status_code=401, detail=f"Token 解析失败: {e}")


async def get_current_user(token: Optional[str] = Depends(oauth2_scheme)) -> User:
    """FastAPI 路由依赖：拿当前登录用户。"""
    return verify_sso_ticket(token)
