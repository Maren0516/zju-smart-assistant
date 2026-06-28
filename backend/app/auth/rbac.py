"""
RBAC 权限：四种角色 + 资源-权限映射。
"""
from __future__ import annotations
from typing import Dict, List, Set
from fastapi import HTTPException, status, Depends

from app.auth.sso import get_current_user
from app.models.schemas import Role, User


# 资源 -> 允许的角色集合
ROLE_PERMISSIONS: Dict[str, Set[Role]] = {
    "academic.read.self":          {"student", "teacher"},
    "academic.read.class":         {"teacher", "admin"},
    "academic.write":              {"teacher", "admin"},
    "oa.process":                  {"student", "teacher", "staff", "admin"},
    "oa.approve":                  {"staff", "admin"},
    "research.read":               {"teacher", "admin"},
    "research.expense":            {"teacher", "admin"},
    "campus.read":                 {"student", "teacher", "staff", "admin"},
    "kb.manage":                   {"admin"},
    "user.manage":                 {"admin"},
    "notification.send":           {"staff", "admin"},
    "notification.read.self":      {"student", "teacher", "staff", "admin"},
    "monitoring.read":             {"admin"},
}


def has_permission(role: Role, resource: str) -> bool:
    return role in ROLE_PERMISSIONS.get(resource, set())


def require_role(*allowed: Role):
    """依赖工厂：路由只允许特定角色访问。"""
    allowed_set = set(allowed)

    async def _checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_set:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"角色 {user.role} 无权访问该资源，需要 {allowed}",
            )
        return user

    return _checker


def require_permission(resource: str):
    """依赖工厂：路由需要资源权限。"""
    async def _checker(user: User = Depends(get_current_user)) -> User:
        if not has_permission(user.role, resource):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"角色 {user.role} 无权访问资源 {resource}",
            )
        return user

    return _checker


# 别名：统一从 import 拿
current_user = get_current_user
CurrentUserDep = Depends(get_current_user)
