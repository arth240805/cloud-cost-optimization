# Seed script to populate the database with default organizations, users, teams, and sample data
from datetime import datetime, date, timedelta
import hashlib
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import init_db, get_session
from database.repository import CostRepository
from database.models import Organization, Team, User, UserActivity, RolePermission


# Seed the database with default organizations, users, teams, and role permissions
def seed_database():
    init_db()
    repo = CostRepository()
    session = repo.session

    # Only seed if no organizations exist
    if session.query(Organization).count() > 0:
        print("[Seed] Database already seeded. Skipping.")
        return

    print("[Seed] Seeding database with default data...")

    # Seed role permissions first
    repo.seed_role_permissions()

    # Create default organizations
    orgs_data = [
        {"name": "CloudOpt Inc.", "slug": "cloudopt-inc", "description": "Primary demo organization"},
        {"name": "Acme Corp", "slug": "acme-corp", "description": "Secondary demo organization"},
    ]

    for org_data in orgs_data:
        org = Organization(
            name=org_data["name"],
            slug=org_data["slug"],
            description=org_data["description"],
        )
        session.add(org)
        session.flush()
        org_id = org.id

        # Create default teams
        teams_data = [
            ("Engineering", "Software engineering team"),
            ("DevOps", "Infrastructure and operations team"),
            ("Finance", "Financial operations team"),
            ("Management", "Management team"),
        ]
        team_map = {}
        for team_name, team_desc in teams_data:
            team = Team(org_id=org_id, name=team_name, description=team_desc)
            session.add(team)
            session.flush()
            team_map[team_name] = team.id

        # Create users for this organization
        users_data = [
            {
                "email": f"admin@{org_data['slug']}.com",
                "password": "admin123",
                "name": "Admin User",
                "role": "org_admin",
                "team": "Management",
                "avatar": "[admin]",
                "department": "Management",
            },
            {
                "email": f"devops@{org_data['slug']}.com",
                "password": "devops123",
                "name": "DevOps Lead",
                "role": "team_lead",
                "team": "DevOps",
                "avatar": "[devops]",
                "department": "DevOps",
            },
            {
                "email": f"optimizer@{org_data['slug']}.com",
                "password": "opt123",
                "name": "Cost Optimizer",
                "role": "optimizer",
                "team": "Engineering",
                "avatar": "[optimizer]",
                "department": "Engineering",
            },
            {
                "email": f"viewer@{org_data['slug']}.com",
                "password": "view123",
                "name": "Read Only User",
                "role": "viewer",
                "team": "Finance",
                "avatar": "[viewer]",
                "department": "Finance",
            },
        ]

        for user_data in users_data:
            password_hash = hashlib.sha256(user_data["password"].encode()).hexdigest()
            user = User(
                org_id=org_id,
                team_id=team_map[user_data["team"]],
                email=user_data["email"],
                password_hash=password_hash,
                name=user_data["name"],
                role=user_data["role"],
                avatar=user_data["avatar"],
                department=user_data["department"],
                company=org_data["name"],
                joined=date.today() - timedelta(days=180),
                last_login=datetime.utcnow() - timedelta(hours=2),
            )
            session.add(user)
            session.flush()

            # Record initial activities
            session.add(UserActivity(
                user_id=user.id,
                action="Account Created",
                details=f"User '{user_data['name']}' created during database seeding",
                timestamp=datetime.utcnow() - timedelta(days=180),
            ))
            session.add(UserActivity(
                user_id=user.id,
                action="Login",
                details="First login after account creation",
                timestamp=datetime.utcnow() - timedelta(days=179),
            ))

    # Create a super admin user who can see all organizations
    super_admin_pw = hashlib.sha256("superadmin123".encode()).hexdigest()
    super_admin = User(
        org_id=1,  # Belongs to the first org but has super_admin role
        email="superadmin@cloudopt.com",
        password_hash=super_admin_pw,
        name="Super Admin",
        role="super_admin",
        avatar="[superadmin]",
        department="Management",
        company="CloudOpt Inc.",
        joined=date.today() - timedelta(days=365),
        last_login=datetime.utcnow(),
    )
    session.add(super_admin)
    session.flush()

    session.add(UserActivity(
        user_id=super_admin.id,
        action="Account Created",
        details="Super admin user created during database seeding",
    ))

    session.commit()
    print(f"[Seed] [OK] Created {len(orgs_data)} organizations, {len(teams_data)} teams per org, and users.")
    print(f"[Seed] Login credentials:")
    print(f"     Super Admin: superadmin@cloudopt.com / superadmin123")
    print(f"     Org Admin:   admin@cloudopt-inc.com / admin123")
    print(f"     DevOps Lead: devops@cloudopt-inc.com / devops123")
    print(f"     Optimizer:   optimizer@cloudopt-inc.com / opt123")
    print(f"     Viewer:      viewer@cloudopt-inc.com / view123")


if __name__ == "__main__":
    seed_database()