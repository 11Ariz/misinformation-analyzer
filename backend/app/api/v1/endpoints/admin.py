import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.session import get_db
from app.core.permissions import require_admin
from app.models.user import User
from app.models.claim import Claim
from app.models.audit import AuditLog
from app.models.role import Role
from app.services.audit_service import log_action

router = APIRouter()


@router.get("/dashboard")
async def admin_dashboard(db: Session = Depends(get_db), _=Depends(require_admin)):
    total_users = db.query(func.count(User.user_id)).scalar()
    active_users = db.query(func.count(User.user_id)).filter(User.is_active == True).scalar()
    total_claims = db.query(func.count(Claim.claim_id)).scalar()
    return {"total_users": total_users, "active_users": active_users, "total_claims": total_claims}


@router.get("/users")
async def list_users(skip: int = 0, limit: int = 50, db: Session = Depends(get_db), _=Depends(require_admin)):
    users = db.query(User).offset(skip).limit(limit).all()
    return [
        {
            "user_id": str(u.user_id),
            "full_name": u.full_name,
            "email": u.email,
            "role": u.role.role_name,
            "is_active": u.is_active,
            "is_verified": u.is_verified,
        }
        for u in users
    ]


@router.patch("/users/{user_id}/role")
async def change_user_role(
    user_id: str,
    role_name: str,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    user = db.query(User).filter(User.user_id == uid).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    role = db.query(Role).filter(Role.role_name == role_name).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    user.role_id = role.role_id
    db.commit()
    log_action(db, "role_changed", user_id=admin_user.user_id, resource_type="user", resource_id=uid, details={"new_role": role_name})
    return {"message": f"Role updated to {role_name}"}


@router.get("/audit-logs")
async def audit_logs(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), _=Depends(require_admin)):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).offset(skip).limit(limit).all()
    return [
        {
            "audit_id": str(l.audit_id),
            "action": l.action,
            "resource_type": l.resource_type,
            "ip_address": l.ip_address,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]
