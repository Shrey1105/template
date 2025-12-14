# app/schemas/admin.py
"""
Pydantic schemas for admin operations.
"""

from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class UserResponse(BaseModel):
    """Response model for user data."""

    id: str
    email: str
    firstName: Optional[str] = None
    lastName: Optional[str] = None
    enabled: bool
    emailVerified: bool
    createdTimestamp: Optional[int] = None
    roles: list[str] = []
    status: str


class UserApprovalResponse(BaseModel):
    """Response for user approval/rejection actions."""

    success: bool
    user_id: str
    action: str
    message: str


class AdminCreateUser(BaseModel):
    """Request model for admin user creation."""

    email: EmailStr
    firstName: str = Field(..., min_length=1, max_length=100)
    lastName: str = Field(..., min_length=1, max_length=100)
    password: Optional[str] = Field(
        None, min_length=8, description="Password (auto-generated if not provided)"
    )
    role: str = Field(
        default="user", description="Initial role: user, admin, or pending"
    )
    temporaryPassword: bool = Field(
        default=True,
        description="If true, user must change password on first login"
    )


class BulkActionResponse(BaseModel):
    """Response for bulk user operations."""

    success: bool
    action: str
    affected_count: int
    message: str


class ApprovedDomainsRequest(BaseModel):
    """Request model for updating approved domains."""

    domains: list[str]


class ApprovedDomainsResponse(BaseModel):
    """Response model for approved domains."""

    domains: list[str]
    message: str

