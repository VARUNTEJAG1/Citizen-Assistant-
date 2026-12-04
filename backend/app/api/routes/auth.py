from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser
from app.core.config import get_settings
from app.core.db import get_db
from app.core.security import create_access_token
from app.models import User
from app.schemas.auth import OtpIssued, OtpRequest, OtpVerify, RegisterRequest, TokenOut, UserOut, UserUpdate
from app.services.audit import log_event
from app.services.otp import check_otp, find_user, issue_otp

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _issued(code: str | None, message: str) -> OtpIssued:
    echo = get_settings().otp_dev_echo
    return OtpIssued(message=message, delivery="SANDBOX_SIMULATED", dev_otp=code if echo else None)


@router.post("/register", response_model=OtpIssued, status_code=201)
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    email = body.email.lower() if body.email else None
    phone = body.phone.replace(" ", "") if body.phone else None
    clash = db.scalar(select(User).where((User.email == email) if email else (User.phone == phone)))
    if not clash and email and phone:
        clash = db.scalar(select(User).where(User.phone == phone))
    if clash:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with these details already exists")
    user = User(full_name=body.full_name, email=email, phone=phone, role="citizen",
                preferred_language=body.preferred_language)
    db.add(user)
    db.commit()
    code = issue_otp(db, user)
    log_event(db, action="user_registered", actor_type="user", user_id=user.id, entity_type="user", entity_id=user.id)
    return _issued(code, "Account created. Enter the OTP to verify.")


@router.post("/request-otp", response_model=OtpIssued)
def request_otp(body: OtpRequest, db: Session = Depends(get_db)):
    user = find_user(db, body.identifier)
    if user is None or not user.is_active:
        # Same response either way so accounts cannot be enumerated.
        return _issued(None, "If the account exists, an OTP has been sent.")
    code = issue_otp(db, user)
    log_event(db, action="otp_requested", actor_type="user", user_id=user.id)
    return _issued(code, "If the account exists, an OTP has been sent.")


@router.post("/verify-otp", response_model=TokenOut)
def verify_otp(body: OtpVerify, db: Session = Depends(get_db)):
    user = find_user(db, body.identifier)
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid code")
    ok, reason = check_otp(db, user, body.code)
    if not ok:
        log_event(db, action="otp_failed", actor_type="user", user_id=user.id, outcome="refused",
                  details={"reason": reason})
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired code")
    log_event(db, action="login_success", actor_type="user", user_id=user.id, details={"role": user.role})
    return TokenOut(access_token=create_access_token(str(user.id), user.role), user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = CurrentUser):
    return user


@router.patch("/me", response_model=UserOut)
def update_me(body: UserUpdate, user: User = CurrentUser, db: Session = Depends(get_db)):
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(user, k, v)
    db.commit()
    return user
