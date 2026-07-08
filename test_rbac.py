# Quick test script for Multi-Tenant Organization & RBAC
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 60)
print("Testing Multi-Tenant Organization & RBAC")
print("=" * 60)

# 1. Database initialization
print("\n[1] Initializing database...")
from database.connection import init_db
init_db()
print("    ✅ Database initialized")

# 2. Seed database
print("\n[2] Seeding database...")
from database.seed import seed_database
seed_database()

# 3. Test repository
print("\n[3] Testing Repository...")
from database.repository import CostRepository
from database.models import Organization, Team, User, RolePermission

repo = CostRepository()

# Check organizations
orgs = repo.list_organizations()
print(f"    ✅ Organizations: {len(orgs)}")
for o in orgs:
    teams = repo.get_teams(o.id)
    users = repo.get_org_users(o.id)
    print(f"       - {o.name} ({o.slug}): {len(teams)} teams, {len(users)} users")

# 4. Test auth
print("\n[4] Testing Authentication...")
from app.auth import verify_login, hash_password

# Test valid login
success, msg = verify_login("admin@cloudopt-inc.com", "admin123")
assert success, f"Login should succeed: {msg}"
print(f"    ✅ Admin login: {msg}")

success, msg = verify_login("devops@cloudopt-inc.com", "devops123")
assert success, f"Login should succeed: {msg}"
print(f"    ✅ DevOps login: {msg}")

success, msg = verify_login("viewer@cloudopt-inc.com", "view123")
assert success, f"Login should succeed: {msg}"
print(f"    ✅ Viewer login: {msg}")

success, msg = verify_login("superadmin@cloudopt.com", "superadmin123")
assert success, f"Login should succeed: {msg}"
print(f"    ✅ Super admin login: {msg}")

# Test invalid login
success, msg = verify_login("wrong@email.com", "wrong")
assert not success, "Login should fail"
print(f"    ✅ Invalid login rejected: {msg}")

# 5. Test RBAC permissions
print("\n[5] Testing RBAC Permissions...")

# Get users
admin_user = repo.get_user_by_email("admin@cloudopt-inc.com")
viewer_user = repo.get_user_by_email("viewer@cloudopt-inc.com")
team_lead = repo.get_user_by_email("devops@cloudopt-inc.com")
super_admin = repo.get_user_by_email("superadmin@cloudopt.com")

# Test permissions
print(f"    Admin can manage users: {repo.check_permission(admin_user.role, 'users', 'admin')}")
print(f"    Viewer can manage users: {repo.check_permission(viewer_user.role, 'users', 'admin')}")
print(f"    Viewer can read costs: {repo.check_permission(viewer_user.role, 'costs', 'read')}")
print(f"    Team lead can approve: {repo.check_permission(team_lead.role, 'recommendations', 'approve')}")
print(f"    Super admin can do anything: {repo.check_permission(super_admin.role, 'settings', 'admin')}")

assert repo.check_permission(admin_user.role, "users", "admin") == True
assert repo.check_permission(viewer_user.role, "users", "admin") == False
assert repo.check_permission(viewer_user.role, "costs", "read") == True
assert repo.check_permission(super_admin.role, "anything", "admin") == True
print("    ✅ All RBAC assertions passed!")

# 6. Test organization CRUD
print("\n[6] Testing Organization CRUD...")
new_org = repo.create_organization(
    "Test Org", "test-org",
    "test@test.com", hash_password("test123"),
    "Test User"
)
assert new_org.id is not None
print(f"    ✅ Created organization: {new_org.name} (ID: {new_org.id})")

fetched_org = repo.get_organization(new_org.id)
assert fetched_org is not None
print(f"    ✅ Fetched organization: {fetched_org.name}")

# 7. Test team CRUD
print("\n[7] Testing Team CRUD...")
new_team = repo.create_team(new_org.id, "Data Science", "Data science team")
assert new_team.id is not None
print(f"    ✅ Created team: {new_team.name}")

teams = repo.get_teams(new_org.id)
print(f"    ✅ Teams in org: {len(teams)}")

# 8. Test user CRUD
print("\n[8] Testing User CRUD...")
new_user = repo.create_user(
    new_org.id, "newuser@test.com",
    hash_password("pass123"), "New User",
    role="optimizer", team_id=new_team.id,
    department="Data Science"
)
assert new_user.id is not None
print(f"    ✅ Created user: {new_user.name} ({new_user.role})")

fetched_user = repo.get_user(new_user.id)
assert fetched_user is not None
print(f"    ✅ Fetched user: {fetched_user.name}")

# Test deactivate
repo.deactivate_user(new_user.id)
deactivated = repo.get_user(new_user.id)
assert deactivated is None or not deactivated.is_active
print(f"    ✅ User deactivated")

# 9. Test activity tracking
print("\n[9] Testing Activity Tracking...")
repo.record_activity(admin_user.id, "Test Action", "Testing activity tracking")
activities = repo.get_user_activities(admin_user.id, limit=5)
print(f"    ✅ Activities for admin: {len(activities)}")

repo.close()

print("\n" + "=" * 60)
print("✅ ALL TESTS PASSED!")
print("=" * 60)
print(f"\nDemo login credentials:")
print(f"  Super Admin: superadmin@cloudopt.com / superadmin123")
print(f"  Org Admin:   admin@cloudopt-inc.com / admin123")
print(f"  Team Lead:   devops@cloudopt-inc.com / devops123")
print(f"  Optimizer:   optimizer@cloudopt-inc.com / opt123")
print(f"  Viewer:      viewer@cloudopt-inc.com / view123")