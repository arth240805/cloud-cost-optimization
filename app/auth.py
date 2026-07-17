# Import Streamlit for UI rendering and hashlib for password hashing
import streamlit as st
import hashlib
from datetime import datetime

# Import database modules
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.connection import init_db, get_session
from database.repository import CostRepository
from database.models import User, Organization, Team
# Initialize database and seed if needed
def _ensure_db_initialized():
    from database.seed import seed_database
    init_db()
    repo = CostRepository()
    if repo.session.query(Organization).count() == 0:
        seed_database()
    repo.close()


# Hash a password using SHA-256
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


# Validate login credentials against the database
def verify_login(email: str, password: str) -> tuple:
    if not email or not password:
        return False, "Please enter both email and password."

    repo = CostRepository()
    user = repo.get_user_by_email(email)
    repo.close()

    if not user:
        return False, "No account found with this email address."

    password_hash = hash_password(password)
    if user.password_hash != password_hash:
        return False, "Incorrect password. Please try again."

    if not user.is_active:
        return False, "This account has been deactivated. Contact your administrator."

    return True, "Login successful!"


# Get user data dict from User ORM object
def _user_to_dict(user):
    repo = CostRepository()
    org = repo.get_organization(user.org_id)
    team = repo.session.query(Team).filter(Team.id == user.team_id).first() if user.team_id else None

    # Get recent activities
    activities = repo.get_user_activities(user.id, limit=50)
    activities_list = [
        {
            "timestamp": a.timestamp.strftime("%Y-%m-%d %H:%M:%S") if a.timestamp else "",
            "action": a.action,
            "details": a.details or ""
        }
        for a in activities
    ]

    repo.close()

    return {
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "avatar": user.avatar or "👤",
        "joined": user.joined.strftime("%Y-%m-%d") if user.joined else "",
        "company": user.company or (org.name if org else ""),
        "department": user.department or "",
        "last_login": user.last_login.strftime("%Y-%m-%d %H:%M:%S") if user.last_login else "Never",
        "org_id": user.org_id,
        "org_name": org.name if org else "",
        "org_slug": org.slug if org else "",
        "team_name": team.name if team else "",
        "team_id": team.id if team else None,
        "user_id": user.id,
        "activities": activities_list,
    }


# Perform login: validate credentials, update session, record login activity
def perform_login(email: str, password: str) -> bool:
    success, message = verify_login(email, password)
    if not success:
        return False

    repo = CostRepository()
    user = repo.get_user_by_email(email)
    if user:
        repo.record_login(user.id)
        user_dict = _user_to_dict(user)
        st.session_state.update({
            "authenticated": True,
            "user_email": email,
            "user_data": user_dict,
        })
    repo.close()
    return True


# Check if the current user has a specific permission
def check_permission(resource_type: str, action: str) -> bool:
    """Check if the current session user has permission for a resource+action combo."""
    if not st.session_state.get("authenticated", False):
        return False
    user_data = st.session_state.get("user_data", {})
    role = user_data.get("role", "viewer")

    # super_admin has all permissions
    if role == "super_admin":
        return True

    repo = CostRepository()
    has_perm = repo.check_permission(role, resource_type, action)
    repo.close()
    return has_perm


# Get the current user's organization ID
def get_current_org_id() -> int:
    user_data = st.session_state.get("user_data", {})
    return user_data.get("org_id", 1)


# Get the current user's role
def get_current_role() -> str:
    user_data = st.session_state.get("user_data", {})
    return user_data.get("role", "viewer")


# Register a new organization with admin account
def register_organization(org_name: str, org_slug: str, admin_email: str,
                          admin_password: str, admin_name: str) -> tuple:
    """Register a new organization. Returns (success: bool, message: str)."""
    if not org_name or not org_slug or not admin_email or not admin_password or not admin_name:
        return False, "All fields are required."

    repo = CostRepository()

    # Check if slug is taken
    existing_org = repo.get_organization_by_slug(org_slug)
    if existing_org:
        repo.close()
        return False, f"Organization slug '{org_slug}' is already taken."

    # Check if email is taken
    existing_user = repo.get_user_by_email(admin_email)
    if existing_user:
        repo.close()
        return False, "An account with this email already exists."

    try:
        password_hash = hash_password(admin_password)
        repo.create_organization(
            name=org_name,
            slug=org_slug,
            admin_email=admin_email,
            admin_password_hash=password_hash,
            admin_name=admin_name,
            description=f"{org_name} - Auto-registered organization"
        )
        repo.close()
        return True, f"Organization '{org_name}' created successfully! You can now log in."
    except Exception as e:
        repo.close()
        return False, f"Registration failed: {str(e)}"


# Record a user activity entry
def record_activity(email: str, action: str, details: str = ""):
    repo = CostRepository()
    user = repo.get_user_by_email(email)
    if user:
        repo.record_activity(user.id, action, details)
    repo.close()


# Render the full login page with custom CSS animations, demo credentials panel, and input fields
def render_login_page():
    _ensure_db_initialized()

    # Login page CSS (light theme)
    login_bg = "linear-gradient(145deg,#FFFFFF,#F8F9FA)"
    login_border = "rgba(21,101,192,0.08)"
    login_shadow = "rgba(21,101,192,0.12)"
    title_color = "#1A237E"
    subtitle_color = "#78909C"
    footer_color = "#90A4AE"
    input_border = "rgba(21,101,192,0.12)"
    input_focus = "#1565C0"
    divider_bg = "rgba(21,101,192,0.15)"
    
    st.markdown(f"""<style>
    @keyframes loginSlideUp{{from{{opacity:0;transform:translateY(40px) scale(0.97)}}to{{opacity:1;transform:translateY(0) scale(1)}}}}
    @keyframes loginFadeIn{{from{{opacity:0}}to{{opacity:1}}}}
    @keyframes logoFloat{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-8px)}}}}
    @keyframes shimmerBorder{{0%{{background-position:-200% 0}}100%{{background-position:200% 0}}}}
    @keyframes pulseDot{{0%,100%{{opacity:0.3;transform:scale(0.8)}}50%{{opacity:1;transform:scale(1.2)}}}}
    @keyframes slideInRight{{from{{opacity:0;transform:translateX(20px)}}to{{opacity:1;transform:translateX(0)}}}}
    @keyframes gradientShift{{0%{{background-position:0% 50%}}50%{{background-position:100% 50%}}100%{{background-position:0% 50%}}}}
    .login-container{{max-width:420px;margin:60px auto;padding:40px;background:{login_bg};border-radius:24px;box-shadow:0 20px 60px {login_shadow};border:1px solid {login_border};animation:loginSlideUp 0.6s cubic-bezier(0.34,1.56,0.64,1) both;position:relative;overflow:hidden}}
    .login-container::before{{content:'';position:absolute;top:0;left:0;right:0;height:3px;background:linear-gradient(90deg,#1565C0,#0D47A1,#1B5E20,#1565C0);background-size:200% 100%;animation:shimmerBorder 3s ease-in-out infinite}}
    .login-header{{text-align:center;margin-bottom:32px;animation:loginFadeIn 0.8s ease-out 0.2s both}}
    .login-header .logo{{font-size:3.5rem;margin-bottom:8px;display:inline-block;animation:logoFloat 3s ease-in-out infinite}}
    .login-header h1{{font-size:1.8rem;font-weight:800;color:{title_color};margin:0;letter-spacing:-0.5px}}
    .login-header p{{color:{subtitle_color};font-size:0.95rem;margin-top:6px}}
    .login-divider{{height:2px;background:linear-gradient(90deg,transparent,{divider_bg},transparent);margin:24px 0}}
    .login-footer{{text-align:center;margin-top:24px;color:{footer_color};font-size:0.85rem;animation:loginFadeIn 0.6s ease-out 0.6s both}}
    .stTextInput>div>div{{border-radius:12px;border:1px solid {input_border};transition:border-color 0.3s ease,box-shadow 0.3s ease}}
    .stTextInput>div>div:focus-within{{border-color:{input_focus};box-shadow:0 0 0 3px rgba(100,181,246,0.1)}}
    .stButton>button{{border-radius:12px;font-weight:600;height:48px;background:linear-gradient(135deg,#1565C0,#0D47A1);color:white;border:none;transition:transform 0.3s cubic-bezier(0.34,1.56,0.64,1),box-shadow 0.3s ease;position:relative;overflow:hidden}}
    .stButton>button:hover{{transform:translateY(-2px) scale(1.02);box-shadow:0 8px 24px rgba(21,101,192,0.25)}}
    .stButton>button:active{{transform:scale(0.97)}}
    .demo-credentials{{background:rgba(46,125,50,0.06);border:1px solid rgba(46,125,50,0.15);border-radius:12px;padding:16px;margin:20px 0;text-align:center;animation:slideInRight 0.5s ease-out 0.3s both;position:relative;overflow:hidden}}
    .demo-credentials::before{{content:'';position:absolute;left:0;top:0;bottom:0;width:3px;background:linear-gradient(180deg,#43A047,#2E7D32);border-radius:0 3px 3px 0}}
    .demo-credentials p{{color:#2E7D32;font-size:0.85rem;margin:4px 0;font-weight:500}}
    .demo-credentials code{{background:rgba(46,125,50,0.1);padding:2px 8px;border-radius:6px;font-size:0.85rem;color:#1B5E20}}
    .register-link{{text-align:center;margin-top:12px;font-size:0.85rem;color:#546E7A}}
    .register-link a{{color:{input_focus};font-weight:600;cursor:pointer;text-decoration:none}}
    .register-link a:hover{{text-decoration:underline}}
    .role-badge{{display:inline-block;padding:2px 10px;border-radius:12px;font-size:0.75rem;font-weight:600;margin-left:6px}}
    .role-badge.admin{{background:rgba(21,101,192,0.1);color:#1565C0}}
    .role-badge.lead{{background:rgba(230,81,0,0.1);color:#E65100}}
    .role-badge.opt{{background:rgba(46,125,50,0.1);color:#2E7D32}}
    .role-badge.view{{background:rgba(120,144,156,0.1);color:#546E7A}}
    .role-badge.super{{background:rgba(156,39,176,0.1);color:#9C27B0}}
    </style>""", unsafe_allow_html=True)

    # Login container with animated header and cloud logo
    st.markdown("<div class='login-container'>", unsafe_allow_html=True)
    st.markdown(
        f"<div class='login-header'>"
        f"<div class='logo'>☁️</div>"
        f"<h1 style='color:{title_color};'>Cloud Cost Optimizer</h1>"
        f"<p style='color:{subtitle_color};'>Multi-Tenant · Role-Based Access Control</p>"
        f"</div>",
        unsafe_allow_html=True
    )

    # Tab: Login / Register
    tab_login, tab_register = st.tabs(["🔐 Sign In", "📝 Register Organization"])

    with tab_login:
        # Demo credentials panel
        st.markdown(
            "<div class='demo-credentials'>"
            "<p>🔑 <strong>Demo Credentials</strong></p>"
            "<p>👑 <code>superadmin@cloudopt.com</code> / <code>superadmin123</code>"
            "<span class='role-badge super'>Super Admin</span></p>"
            "<p>👨‍💼 <code>admin@cloudopt-inc.com</code> / <code>admin123</code>"
            "<span class='role-badge admin'>Org Admin</span></p>"
            "<p>👩‍🔧 <code>devops@cloudopt-inc.com</code> / <code>devops123</code>"
            "<span class='role-badge lead'>Team Lead</span></p>"
            "<p>🧑‍💻 <code>optimizer@cloudopt-inc.com</code> / <code>opt123</code>"
            "<span class='role-badge opt'>Optimizer</span></p>"
            "<p>👤 <code>viewer@cloudopt-inc.com</code> / <code>view123</code>"
            "<span class='role-badge view'>Viewer</span></p>"
            "</div>",
            unsafe_allow_html=True
        )

        st.markdown("<div class='login-divider'></div>", unsafe_allow_html=True)

        # Email and password input fields for login
        email = st.text_input("📧 Email Address", placeholder="Enter your email", key="login_email")
        password = st.text_input("🔒 Password", placeholder="Enter your password", type="password", key="login_password")

        # Sign-in button: validates credentials, updates session state, and records login activity
        if st.button("🚀 Sign In", use_container_width=True, type="primary"):
            if perform_login(email, password):
                st.success("✅ Login successful!")
                st.rerun()
            else:
                success, message = verify_login(email, password)
                if not success:
                    st.error("❌ " + message)
                else:
                    st.error("❌ Login failed. Please try again.")

    with tab_register:
        st.markdown("### 🏢 Register New Organization")
        st.markdown(
            "<p style='color:#546E7A;font-size:0.9rem;'>"
            "Create a new organization with an admin account to get started.</p>",
            unsafe_allow_html=True
        )
        org_name = st.text_input("🏢 Organization Name", placeholder="e.g., My Company")
        org_slug = st.text_input("🔗 Organization Slug", placeholder="e.g., my-company",
                                 help="Used in URLs. Must be unique. Lowercase letters, numbers, hyphens.")
        admin_name = st.text_input("👤 Admin Name", placeholder="e.g., John Doe")
        admin_email = st.text_input("📧 Admin Email", placeholder="admin@mycompany.com")
        admin_password = st.text_input("🔒 Admin Password", type="password", placeholder="Choose a strong password")
        admin_confirm = st.text_input("🔒 Confirm Password", type="password", placeholder="Confirm your password")

        if st.button("🚀 Create Organization", use_container_width=True, type="primary"):
            if admin_password != admin_confirm:
                st.error("❌ Passwords do not match.")
            else:
                success, message = register_organization(
                    org_name, org_slug, admin_email, admin_password, admin_name
                )
                if success:
                    st.success("✅ " + message)
                else:
                    st.error("❌ " + message)

    # Footer
    st.markdown(
        "<div class='login-divider'></div>"
        "<div class='login-footer'>"
        "<p>🔒 Multi-Tenant · Role-Based Access Control</p>"
        "<p style='font-size:0.8rem;margin-top:4px;'>Built with ❤️ using Streamlit · SQLite</p>"
        "</div>",
        unsafe_allow_html=True
    )
    st.markdown("</div>", unsafe_allow_html=True)


# Render a logout button and user profile summary in the sidebar when the user is authenticated
def render_logout_button():
    if st.session_state.get("authenticated", False):
        user = st.session_state.get("user_data", {})

        # Role badge styling
        role = user.get("role", "viewer")
        role_colors = {
            "super_admin": ("Super Admin", "#9C27B0"),
            "org_admin": ("Org Admin", "#1565C0"),
            "team_lead": ("Team Lead", "#E65100"),
            "optimizer": ("Optimizer", "#2E7D32"),
            "viewer": ("Viewer", "#546E7A"),
        }
        role_display, role_color = role_colors.get(role, ("Viewer", "#546E7A"))

        # Display user avatar, name, email, org, role, and team in a styled card
        st.markdown(
            f"<div style='text-align:center;padding:12px;background:rgba(21,101,192,0.06);"
            f"border-radius:12px;margin-bottom:12px;animation:loginFadeIn 0.5s ease-out;'>"
            f"<div style='font-size:2rem;'>{user.get('avatar', '👤')}</div>"
            f"<div style='font-weight:600;color:#1A237E;font-size:0.95rem;'>{user.get('name', 'User')}</div>"
            f"<div style='color:#78909C;font-size:0.8rem;'>{user.get('email', '')}</div>"
            f"<div style='margin-top:6px;'>"
            f"<span style='display:inline-block;background:{role_color}18;color:{role_color};"
            f"padding:2px 10px;border-radius:12px;font-size:0.75rem;font-weight:600;'>{role_display}</span>"
            f"</div>"
            f"<div style='color:#546E7A;font-size:0.8rem;margin-top:4px;'>"
            f"🏢 {user.get('org_name', '')} | 👥 {user.get('team_name', 'No Team')}</div>"
            f"</div>",
            unsafe_allow_html=True
        )

        # Sign-out button that records the logout activity and clears session state
        if st.button("🚪 Sign Out", use_container_width=True):
            record_activity(st.session_state["user_email"], "Logout", "User signed out")
            for key in ["authenticated", "user_email", "user_data"]:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()