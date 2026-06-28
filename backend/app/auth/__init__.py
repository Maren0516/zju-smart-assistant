"""认证模块导出。"""
from app.auth.sso import sso_client, SSOTicket, verify_sso_ticket
from app.auth.rbac import (
    Role,
    ROLE_PERMISSIONS,
    has_permission,
    require_role,
    current_user,
    CurrentUserDep,
)
