from enum import Enum
from fastapi import Depends, HTTPException, status
from app.core.auth_deps import get_current_active_user
from app.models.user import User


class RoleName(str, Enum):
    ADMIN = "admin"
    ANALYST = "research_analyst"
    FACT_CHECKER = "fact_checker"
    GENERAL = "general_user"
    GUEST = "guest"


def require_roles(*roles: RoleName):
    async def checker(current_user: User = Depends(get_current_active_user)):
        if current_user.role.role_name not in [r.value for r in roles]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return current_user
    return checker


require_admin = require_roles(RoleName.ADMIN)
require_analyst = require_roles(RoleName.ADMIN, RoleName.ANALYST)
require_fact_checker = require_roles(RoleName.ADMIN, RoleName.ANALYST, RoleName.FACT_CHECKER)
require_authenticated = require_roles(RoleName.ADMIN, RoleName.ANALYST, RoleName.FACT_CHECKER, RoleName.GENERAL)
