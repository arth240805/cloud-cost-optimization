from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    success: bool
    message: str
    token: Optional[str] = None
    user: Optional[dict] = None


class RegisterRequest(BaseModel):
    org_name: str
    org_slug: str
    admin_name: str
    admin_email: str
    admin_password: str


class RegisterResponse(BaseModel):
    success: bool
    message: str


class UserInfo(BaseModel):
    id: int
    name: str
    email: str
    role: str
    avatar: str
    company: str
    department: str
    org_id: int
    org_name: str
    team_name: str
    last_login: str
    joined: str


class UserActivity(BaseModel):
    timestamp: str
    action: str
    details: str


class UserProfileResponse(BaseModel):
    user: UserInfo
    activities: List[UserActivity]