from pydantic import BaseModel
from typing import Optional, List


class OrgInfo(BaseModel):
    id: int
    name: str
    slug: str
    description: str
    created_at: str


class TeamInfo(BaseModel):
    id: int
    name: str
    org_id: int
    member_count: int


class UserListItem(BaseModel):
    id: int
    name: str
    email: str
    role: str
    is_active: bool
    org_name: str
    team_name: Optional[str] = None
    last_login: Optional[str] = None


class AdminDashboardStats(BaseModel):
    total_organizations: int
    total_users: int
    total_teams: int
    active_users: int


class CreateTeamRequest(BaseModel):
    name: str
    org_id: int


class CreateUserRequest(BaseModel):
    name: str
    email: str
    password: str
    role: str = "viewer"
    org_id: int
    team_id: Optional[int] = None


class UpdateUserRoleRequest(BaseModel):
    user_id: int
    role: str