import hashlib
import uuid
from datetime import datetime, timezone, timedelta
import pyotp
from fastapi import APIRouter, Depends, HTTPException, Response, Request, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.user import User
from app.models.role import Role
from app.models.token import RefreshSession, EmailVerificationToken, PasswordResetToken
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    MFAVerifyRequest,
    PasswordResetRequest,
    PasswordResetConfirm,
    UserResponse,
)
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    generate_refresh_token,
    hash_refresh_token,
    generate_reset_token,
    generate_verification_token,
)
from app.core.auth_deps import get_current_active_user
from app.core.config import settings
from app.services.audit_service import log_action
from app.services.email_service import send_verification_email, send_password_reset_email

router = APIRouter()


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    general_role = db.query(Role).filter(Role.role_name == "general_user").first()
    if not general_role:
        general_role = Role(role_name="general_user", description="General platform user")
        db.add(general_role)
        db.commit()
        db.refresh(general_role)
    user = User(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role_id=general_role.role_id,
        organization=payload.organization,
        designation=payload.designation,
        # Auto-verify in development if SMTP is not configured
        is_verified=(settings.APP_ENV == "development" and not settings.SMTP_USERNAME),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    raw_token = generate_verification_token()
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    ev_token = EmailVerificationToken(
        user_id=user.user_id,
        token_hash=token_hash,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    db.add(ev_token)
    db.commit()
    send_verification_email(user.email, raw_token, user.full_name)
    log_action(
        db,
        "user_registered",
        user_id=user.user_id,
        resource_type="user",
        resource_id=user.user_id,
        ip_address=request.client.host if request.client else None,
    )
    return {
        "message": "Registration successful. Please check your email to verify your account.",
        "user_id": str(user.user_id),
        "is_verified": user.is_verified,
    }


@router.post("/verify-email")
async def verify_email(token: str, db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    ev = db.query(EmailVerificationToken).filter(
        EmailVerificationToken.token_hash == token_hash,
        EmailVerificationToken.is_used == False,
    ).first()
    if not ev or ev.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")
    ev.is_used = True
    user = db.query(User).filter(User.user_id == ev.user_id).first()
    if user:
        user.is_verified = True
    db.commit()
    return {"message": "Email verified successfully"}


@router.post("/login")
async def login(payload: LoginRequest, response: Response, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    ip = request.client.host if request.client else "unknown"
    auth_error = HTTPException(status_code=401, detail="Invalid credentials")
    if not user:
        raise auth_error
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account deactivated")

    failed = int(user.failed_login_attempts or 0)
    if user.locked_until and user.locked_until.replace(tzinfo=timezone.utc) > datetime.now(timezone.utc):
        raise HTTPException(status_code=429, detail="Account temporarily locked. Please try again later.")

    if not verify_password(payload.password, user.password_hash):
        failed += 1
        user.failed_login_attempts = failed
        if failed >= 5:
            user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=15)
        db.commit()
        log_action(db, "login_failed", user_id=user.user_id, ip_address=ip)
        raise auth_error

    if not user.is_verified:
        raise HTTPException(status_code=403, detail="Please verify your email address before logging in")

    user.failed_login_attempts = 0
    user.locked_until = None
    db.commit()

    if user.mfa_enabled:
        return {"requires_mfa": True, "user_id": str(user.user_id), "token_type": "mfa_pending"}

    log_action(db, "login_success", user_id=user.user_id, ip_address=ip)
    return _issue_tokens(user, response, request, db)


@router.post("/mfa/setup")
async def setup_mfa(current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    secret = pyotp.random_base32()
    current_user.mfa_secret = secret
    db.commit()
    uri = pyotp.totp.TOTP(secret).provisioning_uri(name=current_user.email, issuer_name=settings.MFA_ISSUER_NAME)
    return {"secret": secret, "provisioning_uri": uri}


@router.post("/mfa/verify")
async def verify_mfa(payload: MFAVerifyRequest, response: Response, request: Request, db: Session = Depends(get_db)):
    try:
        uid = uuid.UUID(payload.user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    user = db.query(User).filter(User.user_id == uid).first()
    if not user or not user.mfa_secret:
        raise HTTPException(status_code=400, detail="MFA not configured")
    totp = pyotp.TOTP(user.mfa_secret)
    if not totp.verify(payload.code):
        log_action(db, "mfa_failed", user_id=user.user_id, ip_address=request.client.host if request.client else None)
        raise HTTPException(status_code=401, detail="Invalid MFA code")
    user.mfa_enabled = True
    db.commit()
    return _issue_tokens(user, response, request, db)


@router.post("/refresh")
async def refresh_token(request: Request, response: Response, db: Session = Depends(get_db)):
    raw_token = request.cookies.get("refresh_token")
    if not raw_token:
        raise HTTPException(status_code=401, detail="No refresh token")
    token_hash = hash_refresh_token(raw_token)
    session = db.query(RefreshSession).filter(RefreshSession.token_hash == token_hash).first()
    if not session or session.is_revoked:
        if session:
            db.query(RefreshSession).filter(RefreshSession.family_id == session.family_id).update({"is_revoked": True})
            db.commit()
        raise HTTPException(status_code=401, detail="Invalid or reused refresh token")
    if session.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        session.is_revoked = True
        db.commit()
        raise HTTPException(status_code=401, detail="Refresh token expired")
    session.is_revoked = True
    db.commit()
    user = db.query(User).filter(User.user_id == session.user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    return _issue_tokens(user, response, request, db, family_id=session.family_id)


@router.post("/logout")
async def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    raw_token = request.cookies.get("refresh_token")
    if raw_token:
        token_hash = hash_refresh_token(raw_token)
        session = db.query(RefreshSession).filter(RefreshSession.token_hash == token_hash).first()
        if session:
            session.is_revoked = True
            db.commit()
    response.delete_cookie("refresh_token", path="/api/v1/auth")
    return {"message": "Logged out"}


@router.post("/forgot-password")
async def forgot_password(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if user:
        raw_token = generate_reset_token()
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        reset = PasswordResetToken(
            user_id=user.user_id,
            token_hash=token_hash,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        )
        db.add(reset)
        db.commit()
        send_password_reset_email(user.email, raw_token)
    return {"message": "If that email is registered, a reset link has been sent."}


@router.post("/reset-password")
async def reset_password(payload: PasswordResetConfirm, db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(payload.token.encode()).hexdigest()
    reset = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_hash == token_hash,
        PasswordResetToken.is_used == False,
    ).first()
    if not reset or reset.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    reset.is_used = True
    user = db.query(User).filter(User.user_id == reset.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.password_hash = hash_password(payload.new_password)
    db.query(RefreshSession).filter(RefreshSession.user_id == user.user_id).update({"is_revoked": True})
    db.commit()
    return {"message": "Password reset successful"}


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_active_user)):
    return UserResponse(
        user_id=str(current_user.user_id),
        full_name=current_user.full_name,
        email=current_user.email,
        role=current_user.role.role_name,
        is_verified=current_user.is_verified,
        mfa_enabled=current_user.mfa_enabled,
        organization=current_user.organization,
    )


def _issue_tokens(user: User, response: Response, request: Request, db: Session, family_id=None):
    access_token = create_access_token({"sub": str(user.user_id), "role": user.role.role_name})
    raw_refresh = generate_refresh_token()
    refresh_hash = hash_refresh_token(raw_refresh)
    session = RefreshSession(
        user_id=user.user_id,
        token_hash=refresh_hash,
        family_id=family_id or uuid.uuid4(),
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(session)
    db.commit()
    is_https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    response.set_cookie(
        key="refresh_token",
        value=raw_refresh,
        httponly=True,
        secure=is_https,
        samesite="lax",
        path="/api/v1/auth",
        max_age=60 * 60 * 24 * settings.REFRESH_TOKEN_EXPIRE_DAYS,
    )
    return {"access_token": access_token, "token_type": "bearer", "requires_mfa": False}
