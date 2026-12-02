"""Admin user management routes."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from ..auth import require_admin
from ..database import get_db
from ..models import User
from ..schemas import AdminUserUpdateRequest, UserResponse
from ..services.audit_service import log_audit_event

router = APIRouter(prefix="/api/admin/users", tags=["Admin User Management"])


@router.get("", response_model=List[UserResponse])
def list_users(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(desc(User.created_at)).all()
    return [UserResponse.model_validate(u) for u in users]


@router.put("/{user_id}", response_model=UserResponse)
def update_user_account(
    user_id: int,
    payload: AdminUserUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    if user.id == admin.id:
        if payload.is_active is False:
            raise HTTPException(status_code=400, detail="You cannot deactivate your own admin account.")
        if payload.role == "customer":
            raise HTTPException(status_code=400, detail="You cannot remove your own admin privileges.")

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.role is not None:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active

    log_audit_event(
        db,
        action="ADMIN_USER_UPDATE",
        entity_type="user",
        entity_id=user.id,
        user_id=admin.id,
        details=f"role={user.role}, active={user.is_active}",
    )
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)
