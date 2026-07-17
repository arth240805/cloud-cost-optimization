"""
Authentication API routes.
Handles login, registration, and user profile operations.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from fastapi import APIRouter, Depends, HTTPException, status
from typing import Optional

from backend.dependencies import (
    create_access_token,
    get_repository,
    get_current_user,
    get_data_cache,
)
from backend.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    RegisterResponse,
    UserProfileResponse,
    UserInfo,
    UserActivity,
)
from database.repository import CostRepository
from database.models import User, Organization, Team
from database.seed import seed_database
from database.connection import init_db
import hashlib

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _ensure_db():
    """Ensure database is initialized and seeded."""
    from database.connection import init_db
    from database.seed import seed_database
    init_db()
    repo = CostRepository()
    if repo.session.query(Organization).count() == 0:
        seed_database()
    repo.close()


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def _user_to_dict(user, repo: CostRepository):
    """Convert user ORM object to dict."""
    org = repo.get_organization(user.org_id)
    team = repo.session.query(Team).filter(Team.id == user.team_id).first() if user.team_id else None
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "avatar": user.avatar or "👤",
        "company": org.name if org else "",
        "department": user.department or "",
        "org_id": user.org_id,
        "org_name": org.name if org else "",
        "team_name": team.name if team else "",
        "last_login": user.last_login.strftime("%Y-%m-%d %H:%M:%S") if user.last_login else "Never",
        "joined": user.joined.strftime("%Y-%m-%d") if user.joined else "",
    }


@router.post("/login", response_model=LoginResponse)
def login(request: LoginRequest, repo: CostRepository = Depends(get_repository)):
    """Authenticate a user and return a JWT token."""
    _ensure_db()

    user = repo.get_user_by_email(request.email)
    if not user:
        return LoginResponse(success=False, message="No account found with this email address.")

    password_hash = _hash_password(request.password)
    if user.password_hash != password_hash:
        return LoginResponse(success=False, message="Incorrect password.")

    if not user.is_active:
        return LoginResponse(success=False, message="Account has been deactivated.")

    # Record login
    repo.record_login(user.id)
    
    # Create token
    token = create_access_token({"sub": user.email, "role": user.role, "org_id": user.org_id})
    user_dict = _user_to_dict(user, repo)

    return LoginResponse(
        success=True,
        message="Login successful!",
        token=token,
        user=user_dict,
    )


@router.post("/register", response_model=RegisterResponse)
def register(request: RegisterRequest, repo: CostRepository = Depends(get_repository)):
    """Register a new organization with admin account."""
    _ensure_db()

    # Check slug
    existing_org = repo.get_organization_by_slug(request.org_slug)
    if existing_org:
        return RegisterResponse(success=False, message=f"Organization slug '{request.org_slug}' is already taken.")

    # Check email
    existing_user = repo.get_user_by_email(request.admin_email)
    if existing_user:
        return RegisterResponse(success=False, message="An account with this email already exists.")

    try:
        password_hash = _hash_password(request.admin_password)
        repo.create_organization(
            name=request.org_name,
            slug=request.org_slug,
            admin_email=request.admin_email,
            admin_password_hash=password_hash,
            admin_name=request.admin_name,
            description=f"{request.org_name} - Auto-registered organization",
        )
        return RegisterResponse(
            success=True,
            message=f"Organization '{request.org_name}' created successfully! You can now log in.",
        )
    except Exception as e:
        return RegisterResponse(success=False, message=f"Registration failed: {str(e)}")


@router.get("/me", response_model=UserProfileResponse)
def get_profile(
    user: User = Depends(get_current_user),
    repo: CostRepository = Depends(get_repository),
):
    """Get the current authenticated user's profile."""
    user_dict = _user_to_dict(user, repo)
    
    activities = repo.get_user_activities(user.id, limit=50)
    activities_list = [
        UserActivity(
            timestamp=a.timestamp.strftime("%Y-%m-%d %H:%M:%S") if a.timestamp else "",
            action=a.action,
            details=a.details or "",
        )
        for a in activities
    ]

    return UserProfileResponse(
        user=UserInfo(**user_dict),
        activities=activities_list,
    )


@router.get("/users")
def list_users(
    repo: CostRepository = Depends(get_repository),
    user: User = Depends(get_current_user),
):
    """List all users (admin only)."""
    if user.role not in ("super_admin", "org_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    users = repo.session.query(User).all()
    return [
        {
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "role": u.role,
            "is_active": u.is_active,
        }
        for u in users
    ]