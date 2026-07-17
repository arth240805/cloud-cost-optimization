"""
Admin API routes.
Handles organization, team, and user management.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from fastapi import APIRouter, Depends, HTTPException

from backend.dependencies import get_repository, get_current_user
from backend.schemas.admin import (
    AdminDashboardStats,
    OrgInfo,
    TeamInfo,
    UserListItem,
    CreateTeamRequest,
    CreateUserRequest,
    UpdateUserRoleRequest,
)
from database.models import User, Organization, Team
from database.repository import CostRepository
import hashlib

router = APIRouter(prefix="/api/admin", tags=["Administration"])


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def _require_admin(user: User):
    """Check if user has admin permissions."""
    if user.role not in ("super_admin", "org_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")


@router.get("/stats", response_model=AdminDashboardStats)
def get_stats(
    repo: CostRepository = Depends(get_repository),
    user: User = Depends(get_current_user),
):
    """Get admin dashboard statistics."""
    _require_admin(user)
    
    return AdminDashboardStats(
        total_organizations=repo.session.query(Organization).count(),
        total_users=repo.session.query(User).count(),
        total_teams=repo.session.query(Team).count(),
        active_users=repo.session.query(User).filter(User.is_active == True).count(),
    )


@router.get("/organizations")
def get_organizations(
    repo: CostRepository = Depends(get_repository),
    user: User = Depends(get_current_user),
):
    """List all organizations."""
    _require_admin(user)
    
    orgs = repo.session.query(Organization).all()
    return [
        OrgInfo(
            id=o.id,
            name=o.name,
            slug=o.slug,
            description=o.description or "",
            created_at=str(o.created_at) if o.created_at else "",
        )
        for o in orgs
    ]


@router.get("/teams")
def get_teams(
    org_id: int = None,
    repo: CostRepository = Depends(get_repository),
    user: User = Depends(get_current_user),
):
    """List all teams, optionally filtered by org_id."""
    _require_admin(user)
    
    query = repo.session.query(Team)
    if org_id:
        query = query.filter(Team.org_id == org_id)
    
    teams = query.all()
    result = []
    for t in teams:
        member_count = repo.session.query(User).filter(User.team_id == t.id).count()
        result.append(TeamInfo(
            id=t.id,
            name=t.name,
            org_id=t.org_id,
            member_count=member_count,
        ))
    return result


@router.get("/users")
def list_users(
    repo: CostRepository = Depends(get_repository),
    user: User = Depends(get_current_user),
):
    """List all users with org/team info."""
    _require_admin(user)
    
    users = repo.session.query(User).all()
    result = []
    for u in users:
        org = repo.get_organization(u.org_id)
        team = repo.session.query(Team).filter(Team.id == u.team_id).first() if u.team_id else None
        result.append(UserListItem(
            id=u.id,
            name=u.name,
            email=u.email,
            role=u.role,
            is_active=u.is_active,
            org_name=org.name if org else "",
            team_name=team.name if team else None,
            last_login=str(u.last_login) if u.last_login else None,
        ))
    return result


@router.post("/teams")
def create_team(
    request: CreateTeamRequest,
    repo: CostRepository = Depends(get_repository),
    user: User = Depends(get_current_user),
):
    """Create a new team."""
    _require_admin(user)
    
    team = Team(name=request.name, org_id=request.org_id)
    repo.session.add(team)
    repo.session.commit()
    return {"success": True, "message": f"Team '{request.name}' created.", "team_id": team.id}


@router.post("/users")
def create_user(
    request: CreateUserRequest,
    repo: CostRepository = Depends(get_repository),
    user: User = Depends(get_current_user),
):
    """Create a new user."""
    _require_admin(user)
    
    existing = repo.get_user_by_email(request.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already in use.")
    
    new_user = User(
        name=request.name,
        email=request.email,
        password_hash=_hash_password(request.password),
        role=request.role,
        org_id=request.org_id,
        team_id=request.team_id,
        is_active=True,
    )
    repo.session.add(new_user)
    repo.session.commit()
    
    return {"success": True, "message": f"User '{request.name}' created."}


@router.put("/users/role")
def update_user_role(
    request: UpdateUserRoleRequest,
    repo: CostRepository = Depends(get_repository),
    user: User = Depends(get_current_user),
):
    """Update a user's role."""
    _require_admin(user)
    
    target_user = repo.session.query(User).filter(User.id == request.user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found.")
    
    target_user.role = request.role
    repo.session.commit()
    return {"success": True, "message": f"User '{target_user.name}' role updated to '{request.role}'."}


@router.post("/users/{user_id}/toggle-active")
def toggle_user_active(
    user_id: int,
    repo: CostRepository = Depends(get_repository),
    user: User = Depends(get_current_user),
):
    """Toggle a user's active status."""
    _require_admin(user)
    
    target_user = repo.session.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found.")
    
    target_user.is_active = not target_user.is_active
    repo.session.commit()
    status = "activated" if target_user.is_active else "deactivated"
    return {"success": True, "message": f"User '{target_user.name}' {status}."}