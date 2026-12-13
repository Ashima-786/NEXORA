"""User profile and organization Pydantic schemas."""

from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class UserProfileOut(BaseModel):
    avatar_url: str | None = None
    job_title: str | None = None
    bio: str | None = None
    timezone: str = "UTC"
    theme_preference: str = "midnight-obsidian"
    preferred_provider: str | None = None
    preferred_model: str | None = None
    memory_enabled: bool = True
    notification_preferences: dict = Field(default_factory=dict)


class UserOut(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    is_active: bool
    is_verified: bool
    platform_role: str
    last_login_at: datetime | None = None
    created_at: datetime
    profile: UserProfileOut | None = None


class UserProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    avatar_url: str | None = None
    job_title: str | None = Field(default=None, max_length=120)
    bio: str | None = Field(default=None, max_length=2000)
    timezone: str | None = Field(default=None, max_length=64)
    theme_preference: str | None = Field(default=None, max_length=32)
    preferred_provider: str | None = Field(default=None, max_length=32)
    preferred_model: str | None = Field(default=None, max_length=100)
    memory_enabled: bool | None = None
    notification_preferences: dict | None = None


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class OrganizationOut(BaseModel):
    id: str
    name: str
    slug: str
    description: str | None = None
    owner_id: str
    role: str
    settings: dict = Field(default_factory=dict)
    created_at: datetime


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=1000)


class OrganizationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    settings: dict | None = None


class OrganizationMemberOut(BaseModel):
    user_id: str
    email: EmailStr
    full_name: str
    role: str
    joined_at: datetime


class InviteMemberRequest(BaseModel):
    email: EmailStr
    role: str = Field(default="org_member", pattern="^(org_admin|org_member)$")


class MemberRoleUpdate(BaseModel):
    role: str = Field(pattern="^(org_owner|org_admin|org_member)$")
