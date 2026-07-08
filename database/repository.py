# Import datetime for date calculations, typing for type hints, and SQLAlchemy for query building
from datetime import datetime, timedelta, date
from typing import Optional, List, Dict, Any
from sqlalchemy import func, and_, desc, or_
from .connection import get_session
from .models import (
    Organization, Team, User, UserActivity, RolePermission,
    Provider, Service, Resource, DailyCost, CostAnomaly,
    Forecast, Recommendation, TagCompliance
)

# Repository class that encapsulates all database query operations for the cloud cost optimizer
class CostRepository:
    # Initialize with an optional session; create a new one if not provided
    def __init__(self, session=None):
        self.session = session or get_session()

    # ==================== ORGANIZATION METHODS ====================

    # Create a new organization with its first admin user
    def create_organization(self, name: str, slug: str, admin_email: str,
                            admin_password_hash: str, admin_name: str,
                            description: str = "") -> Organization:
        org = Organization(name=name, slug=slug, description=description)
        self.session.add(org)
        self.session.flush()  # Get org.id

        # Create default teams
        for team_name in ["Engineering", "DevOps", "Finance", "Management"]:
            self.session.add(Team(org_id=org.id, name=team_name,
                                  description=f"{team_name} team"))

        # Create admin user
        user = User(
            org_id=org.id, email=admin_email, password_hash=admin_password_hash,
            name=admin_name, role="org_admin", avatar="👨‍💼",
            company=name, department="Management", joined=date.today()
        )
        self.session.add(user)
        self.session.flush()

        # Log activity
        self.session.add(UserActivity(
            user_id=user.id, action="Organization Created",
            details=f"Organization '{name}' created with admin account"
        ))

        self.session.commit()
        return org

    # Get organization by ID
    def get_organization(self, org_id: int) -> Optional[Organization]:
        return self.session.query(Organization).filter(
            Organization.id == org_id, Organization.is_active == True
        ).first()

    # Get organization by slug
    def get_organization_by_slug(self, slug: str) -> Optional[Organization]:
        return self.session.query(Organization).filter(
            Organization.slug == slug, Organization.is_active == True
        ).first()

    # List all organizations (super admin only)
    def list_organizations(self) -> List[Organization]:
        return self.session.query(Organization).all()

    # Update organization settings
    def update_organization(self, org_id: int, **kwargs) -> Optional[Organization]:
        org = self.get_organization(org_id)
        if org:
            for key, value in kwargs.items():
                if hasattr(org, key):
                    setattr(org, key, value)
            self.session.commit()
        return org

    # ==================== TEAM METHODS ====================

    # Get all teams for an organization
    def get_teams(self, org_id: int) -> List[Team]:
        return self.session.query(Team).filter(Team.org_id == org_id).all()

    # Create a team
    def create_team(self, org_id: int, name: str, description: str = "") -> Team:
        team = Team(org_id=org_id, name=name, description=description)
        self.session.add(team)
        self.session.commit()
        return team

    # Update a team
    def update_team(self, team_id: int, **kwargs) -> Optional[Team]:
        team = self.session.query(Team).filter(Team.id == team_id).first()
        if team:
            for key, value in kwargs.items():
                if hasattr(team, key):
                    setattr(team, key, value)
            self.session.commit()
        return team

    # Delete a team
    def delete_team(self, team_id: int) -> bool:
        team = self.session.query(Team).filter(Team.id == team_id).first()
        if team:
            self.session.delete(team)
            self.session.commit()
            return True
        return False

    # ==================== USER METHODS ====================

    # Create a new user in an organization
    def create_user(self, org_id: int, email: str, password_hash: str,
                    name: str, role: str = "viewer", team_id: Optional[int] = None,
                    department: str = "", avatar: str = "👤") -> User:
        user = User(
            org_id=org_id, team_id=team_id, email=email,
            password_hash=password_hash, name=name, role=role,
            department=department, avatar=avatar, joined=date.today()
        )
        self.session.add(user)
        self.session.flush()
        self.session.add(UserActivity(
            user_id=user.id, action="Account Created",
            details=f"User '{name}' ({email}) created with role '{role}'"
        ))
        self.session.commit()
        return user

    # Get user by email (for login)
    def get_user_by_email(self, email: str) -> Optional[User]:
        return self.session.query(User).filter(
            User.email == email, User.is_active == True
        ).first()

    # Get user by ID
    def get_user(self, user_id: int) -> Optional[User]:
        return self.session.query(User).filter(User.id == user_id).first()

    # Get all users in an organization
    def get_org_users(self, org_id: int) -> List[User]:
        return self.session.query(User).filter(
            User.org_id == org_id, User.is_active == True
        ).all()

    # Get users by team
    def get_team_users(self, team_id: int) -> List[User]:
        return self.session.query(User).filter(
            User.team_id == team_id, User.is_active == True
        ).all()

    # Update user
    def update_user(self, user_id: int, **kwargs) -> Optional[User]:
        user = self.get_user(user_id)
        if user:
            for key, value in kwargs.items():
                if hasattr(user, key):
                    setattr(user, key, value)
            self.session.commit()
        return user

    # Deactivate user (soft delete)
    def deactivate_user(self, user_id: int) -> bool:
        user = self.get_user(user_id)
        if user:
            user.is_active = False
            self.session.commit()
            return True
        return False

    # Record user login
    def record_login(self, user_id: int):
        user = self.get_user(user_id)
        if user:
            user.last_login = datetime.utcnow()
            self.session.add(UserActivity(
                user_id=user_id, action="Login",
                details="User logged into the dashboard"
            ))
            self.session.commit()

    # Record user activity
    def record_activity(self, user_id: int, action: str, details: str = ""):
        self.session.add(UserActivity(
            user_id=user_id, action=action, details=details
        ))
        self.session.commit()

    # Get user activities (last N)
    def get_user_activities(self, user_id: int, limit: int = 50) -> List[UserActivity]:
        return self.session.query(UserActivity).filter(
            UserActivity.user_id == user_id
        ).order_by(UserActivity.timestamp.desc()).limit(limit).all()

    # ==================== RBAC METHODS ====================

    # Check if a user has a specific permission
    def check_permission(self, user_role: str, resource_type: str, action: str) -> bool:
        # super_admin has all permissions
        if user_role == "super_admin":
            return True
        perm = self.session.query(RolePermission).filter(
            RolePermission.role == user_role,
            RolePermission.resource_type == resource_type,
            RolePermission.action == action
        ).first()
        return perm is not None

    # Get all permissions for a role
    def get_role_permissions(self, role: str) -> List[RolePermission]:
        return self.session.query(RolePermission).filter(
            RolePermission.role == role
        ).all()

    # Seed default role permissions
    def seed_role_permissions(self):
        # Define the permission matrix
        permissions = {
            "org_admin": {
                "costs": ["read", "write", "admin"],
                "resources": ["read", "write", "admin"],
                "users": ["read", "write", "admin"],
                "teams": ["read", "write", "admin"],
                "settings": ["read", "write", "admin"],
                "recommendations": ["read", "write", "approve"],
                "anomalies": ["read", "admin"],
                "forecasts": ["read", "admin"],
            },
            "team_lead": {
                "costs": ["read", "write"],
                "resources": ["read", "write"],
                "users": ["read"],
                "teams": ["read"],
                "settings": ["read"],
                "recommendations": ["read", "approve"],
                "anomalies": ["read"],
                "forecasts": ["read"],
            },
            "optimizer": {
                "costs": ["read", "write"],
                "resources": ["read", "write"],
                "users": ["read"],
                "teams": ["read"],
                "settings": ["read"],
                "recommendations": ["read", "write"],
                "anomalies": ["read"],
                "forecasts": ["read"],
            },
            "viewer": {
                "costs": ["read"],
                "resources": ["read"],
                "users": ["read"],
                "teams": ["read"],
                "settings": ["read"],
                "recommendations": ["read"],
                "anomalies": ["read"],
                "forecasts": ["read"],
            },
        }
        for role, resources in permissions.items():
            for resource_type, actions in resources.items():
                for action in actions:
                    existing = self.session.query(RolePermission).filter(
                        RolePermission.role == role,
                        RolePermission.resource_type == resource_type,
                        RolePermission.action == action
                    ).first()
                    if not existing:
                        self.session.add(RolePermission(
                            role=role, resource_type=resource_type, action=action
                        ))
        self.session.commit()

    # ==================== DATA METHODS (org-scoped) ====================

    # Get resources for an organization, optionally filtered by status
    def get_resources(self, org_id: int, status=None):
        q = self.session.query(Resource).filter(Resource.org_id == org_id)
        if status:
            q = q.filter(Resource.status == status)
        return [r.__dict__ for r in q.all()]

    # Get idle resources for an organization
    def get_idle_resources(self, org_id: int, cpu_threshold=5.0):
        return [
            r.__dict__ for r in self.session.query(Resource)
            .filter(Resource.org_id == org_id, Resource.cpu_utilization_pct < cpu_threshold)
            .order_by(Resource.monthly_cost.desc()).all()
        ]

    # Get utilization summary for an organization
    def get_utilization_summary(self, org_id: int):
        s = self.session.query(
            func.avg(Resource.cpu_utilization_pct).label("avg_cpu"),
            func.avg(Resource.memory_utilization_pct).label("avg_memory")
        ).filter(Resource.org_id == org_id).first()
        bp = self.session.query(
            Resource.provider_id,
            func.avg(Resource.cpu_utilization_pct).label("avg_cpu"),
            func.avg(Resource.memory_utilization_pct).label("avg_mem"),
            func.count(Resource.id).label("count")
        ).filter(Resource.org_id == org_id).group_by(Resource.provider_id).all()
        return {
            "avg_cpu": round(float(s.avg_cpu or 0), 1),
            "avg_memory": round(float(s.avg_memory or 0), 1),
            "by_provider": {
                str(r.provider_id): {
                    "avg_cpu": round(float(r.avg_cpu), 1),
                    "avg_mem": round(float(r.avg_mem), 1),
                    "count": r.count
                } for r in bp
            }
        }

    # Get cost summary for an organization
    def get_cost_summary(self, org_id: int):
        total = self.session.query(func.sum(DailyCost.cost)).filter(
            DailyCost.org_id == org_id
        ).scalar() or 0
        cutoff = datetime.utcnow().date() - timedelta(days=30)
        monthly = self.session.query(func.sum(DailyCost.cost)).filter(
            DailyCost.org_id == org_id, DailyCost.date >= cutoff
        ).scalar() or 0
        avg = self.session.query(func.avg(DailyCost.cost)).filter(
            DailyCost.org_id == org_id
        ).scalar() or 0
        return {
            "total_annual": round(total, 2),
            "monthly_run_rate": round(monthly, 2),
            "avg_daily": round(avg, 2),
            "num_services": self.session.query(DailyCost.service).filter(
                DailyCost.org_id == org_id
            ).distinct().count(),
            "num_providers": self.session.query(DailyCost.provider).filter(
                DailyCost.org_id == org_id
            ).distinct().count(),
            "num_resources": self.session.query(Resource).filter(
                Resource.org_id == org_id
            ).count()
        }

    # Get cost trend for an organization
    def get_cost_trend(self, org_id: int, provider=None, days=365):
        q = self.session.query(
            DailyCost.date, DailyCost.provider,
            func.sum(DailyCost.cost).label("cost")
        ).filter(
            DailyCost.org_id == org_id,
            DailyCost.date >= datetime.utcnow().date() - timedelta(days=days)
        )
        if provider:
            q = q.filter(DailyCost.provider == provider)
        return [
            r._asdict() for r in q.group_by(DailyCost.date, DailyCost.provider)
            .order_by(DailyCost.date).all()
        ]

    # Get costs by provider for an organization
    def get_costs_by_provider(self, org_id: int):
        return [
            r._asdict() for r in self.session.query(
                DailyCost.provider,
                func.sum(DailyCost.cost).label("total_cost"),
                func.count(DailyCost.id).label("records")
            ).filter(DailyCost.org_id == org_id).group_by(DailyCost.provider).all()
        ]

    # Get top services for an organization
    def get_top_services(self, org_id: int, limit=10):
        return [
            r._asdict() for r in self.session.query(
                DailyCost.provider, DailyCost.service,
                func.sum(DailyCost.cost).label("cost")
            ).filter(DailyCost.org_id == org_id)
            .group_by(DailyCost.provider, DailyCost.service)
            .order_by(desc("cost")).limit(limit).all()
        ]

    # Get anomalies for an organization
    def get_anomalies(self, org_id: int):
        q = self.session.query(CostAnomaly).filter(
            CostAnomaly.org_id == org_id, CostAnomaly.is_anomaly == 1
        )
        total = q.count()
        records = [r.__dict__ for r in q.all()]
        all_count = self.session.query(CostAnomaly).filter(
            CostAnomaly.org_id == org_id
        ).count()
        rate = round(total / max(all_count, 1) * 100, 1)
        return {"total": total, "count": total, "rate": rate, "records": records}

    # Get forecasts for an organization
    def get_forecasts(self, org_id: int):
        return [
            r.__dict__ for r in self.session.query(Forecast)
            .filter(Forecast.org_id == org_id)
            .order_by(Forecast.forecast_date).all()
        ]

    # Get recommendations for an organization
    def get_recommendations(self, org_id: int, category=None, status=None):
        q = self.session.query(Recommendation).filter(
            Recommendation.org_id == org_id
        )
        if category:
            q = q.filter(Recommendation.category == category)
        if status:
            q = q.filter(Recommendation.status == status)
        return [r.__dict__ for r in q.order_by(Recommendation.impact_score.desc()).all()]

    # Get savings summary for an organization
    def get_savings_summary(self, org_id: int):
        q = self.session.query(
            func.sum(Recommendation.potential_monthly_savings).label("monthly"),
            func.sum(Recommendation.potential_annual_savings).label("annual"),
            func.avg(Recommendation.ai_confidence).label("avg_confidence")
        ).filter(Recommendation.org_id == org_id).first()
        bc = self.session.query(
            Recommendation.category,
            func.sum(Recommendation.potential_monthly_savings).label("monthly"),
            func.count(Recommendation.id).label("count")
        ).filter(Recommendation.org_id == org_id).group_by(Recommendation.category).all()
        return {
            "total_monthly": round(float(q.monthly or 0), 2),
            "total_annual": round(float(q.annual or 0), 2),
            "avg_confidence": round(float(q.avg_confidence or 0), 3),
            "by_category": {
                r.category: {"monthly": round(float(r.monthly), 2), "count": r.count}
                for r in bc
            }
        }

    # Get tag compliance for an organization
    def get_tag_compliance(self, org_id: int):
        overall = self.session.query(func.avg(TagCompliance.compliance_pct)).filter(
            TagCompliance.org_id == org_id
        ).scalar() or 0
        bp = self.session.query(
            TagCompliance.provider,
            func.count(TagCompliance.id).label("total_resources"),
            func.avg(TagCompliance.compliance_pct).label("avg_compliance"),
            func.sum(TagCompliance.compliance_pct == 100).label("fully_compliant"),
            func.sum(TagCompliance.compliance_pct < 100).label("non_compliant")
        ).filter(TagCompliance.org_id == org_id).group_by(TagCompliance.provider).all()
        records = self.session.query(TagCompliance).filter(
            TagCompliance.org_id == org_id
        ).all()
        return {
            "overall_pct": round(float(overall), 1),
            "by_provider": [
                {
                    "provider": r.provider,
                    "total_resources": r.total_resources,
                    "avg_compliance": round(float(r.avg_compliance), 1),
                    "fully_compliant": r.fully_compliant,
                    "non_compliant": r.non_compliant,
                    "compliance_rate": round(
                        r.fully_compliant / max(r.total_resources, 1) * 100, 1
                    )
                } for r in bp
            ],
            "records": [r.__dict__ for r in records]
        }

    # Get wastage analysis for an organization
    def get_wastage_analysis(self, org_id: int):
        results = []
        for r in self.session.query(Resource).filter(
            Resource.org_id == org_id, Resource.cpu_utilization_pct < 5
        ).all():
            results.append({
                "resource_id": r.resource_id, "provider_id": r.provider_id,
                "service_name": r.service_name, "issue": "Idle resource (CPU < 5%)",
                "monthly_wastage": r.monthly_cost,
                "annual_wastage": r.monthly_cost * 12
            })
        for r in self.session.query(Resource).filter(
            Resource.org_id == org_id,
            and_(Resource.cpu_utilization_pct >= 5, Resource.cpu_utilization_pct < 20)
        ).all():
            results.append({
                "resource_id": r.resource_id, "provider_id": r.provider_id,
                "service_name": r.service_name, "issue": "Over-provisioned (CPU 5-20%)",
                "monthly_wastage": round(r.monthly_cost * 0.4, 2),
                "annual_wastage": round(r.monthly_cost * 0.4 * 12, 2)
            })
        return sorted(results, key=lambda x: x["monthly_wastage"], reverse=True)

    # Close the database session
    def close(self):
        self.session.close()