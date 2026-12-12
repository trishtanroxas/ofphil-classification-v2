"""Administrator-only staff provisioning and account status management."""

import sqlite3
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, SecretStr, StringConstraints, ValidationError

from app.core.audit import log_audit_event
from app.core.rbac import UserRole, get_current_authenticated_user, require_roles
from app.core.security import hash_password
from app.services import staff_service
from app.services.settings_service import settings_service

router = APIRouter(
    prefix="/admin/staff", tags=["Staff Accounts"],
    dependencies=[Depends(require_roles([UserRole.ADMIN]))],
)

StaffRole = Literal["admin", "msw", "nurse"]
StaffStatus = Literal["Active", "Suspended"]
StaffName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
StaffEmail = Annotated[str, StringConstraints(strip_whitespace=True, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]


class StaffDetails(BaseModel):
    name: StaffName
    email: StaffEmail
    role: StaffRole
    department: str = Field(default="", max_length=120)


class StaffCreate(StaffDetails):
    username: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]{2,63}$")
    contactNumber: str = Field(pattern=r"^09[0-9]{9}$")
    licenseNo: str = Field(default="", max_length=64)
    password: SecretStr


class StaffUpdate(StaffDetails):
    status: StaffStatus


class StaffAccount(BaseModel):
    id: str
    username: str
    name: str
    email: str
    role: StaffRole
    department: str
    contactNumber: str = ""
    licenseNo: str = ""
    status: StaffStatus
    builtIn: bool = False


@router.get("", response_model=list[StaffAccount])
def get_staff_accounts():
    built_in = []
    for role, (key, default_username, staff_id) in staff_service.BUILT_IN_ACCOUNTS.items():
        profile = settings_service._cache.get(key, {})
        username = profile.get("username") or default_username
        built_in.append(StaffAccount(
            id=staff_id, username=username, name=profile.get("full_name") or username,
            email=profile.get("email") or "", role=role, department=profile.get("department") or "",
            contactNumber=profile.get("contact") or "", status="Active", builtIn=True,
        ))
    return [*built_in, *staff_service.list_staff()]


@router.post("", response_model=StaffAccount, status_code=201)
def add_staff_account(payload: dict, actor: dict = Depends(get_current_authenticated_user)):
    try:
        staff = StaffCreate.model_validate(payload)
    except ValidationError as exc:
        fields = ", ".join(str(error["loc"][0]) for error in exc.errors(include_input=False))
        raise HTTPException(422, f"Check these staff account fields: {fields}.") from None
    password = staff.password.get_secret_value()
    if not 8 <= len(password) <= 128 or not password.strip():
        raise HTTPException(422, "Enter a password with 8 to 128 characters.")

    username = staff.username.lower()
    for key, default_username, _ in staff_service.BUILT_IN_ACCOUNTS.values():
        configured = str(settings_service._cache.get(key, {}).get("username") or "").strip().lower()
        if username in (default_username, configured):
            raise HTTPException(409, "That staff username is already in use.")
    try:
        new_staff = staff_service.create_staff(
            username, hash_password(password), staff.model_dump(exclude={"password", "username"})
        )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "That staff username is already in use.") from None
    log_audit_event("STAFF_ACCOUNT_CREATED", actor["sub"], actor["role"], new_staff["id"], "SUCCESS")
    return new_staff


@router.put("/{staff_id}", response_model=StaffAccount)
def edit_staff_account(staff_id: str, payload: StaffUpdate, actor: dict = Depends(get_current_authenticated_user)):
    if staff_id == actor["sub"]:
        raise HTTPException(403, "Ask another administrator to edit your staff access.")
    updated = staff_service.update_staff(staff_id, payload.model_dump())
    if updated is None:
        raise HTTPException(404, "This account cannot be edited on the Staff Roles page.")
    log_audit_event("STAFF_ACCOUNT_UPDATED", actor["sub"], actor["role"], staff_id, "SUCCESS")
    return updated
