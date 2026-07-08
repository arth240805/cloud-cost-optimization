# Organization admin page for managing users, teams, and settings
import streamlit as st
import hashlib
from datetime import datetime

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.repository import CostRepository
from database.models import Organization, Team, User
from app.auth import check_permission, get_current_org_id, get_current_role, record_activity, hash_password


# Render the organization admin page
def render_admin_page():
    if not st.session_state.get("authenticated", False):
        return st.warning("Please log in to access the admin page.")

    user_data = st.session_state.get("user_data", {})
    role = user_data.get("role", "viewer")
    email = st.session_state.get("user_email", "")
    org_id = user_data.get("org_id")

    # Check permissions
    can_manage_users = check_permission("users", "admin")
    can_manage_teams = check_permission("teams", "admin")
    can_manage_settings = check_permission("settings", "admin")

    if not (can_manage_users or can_manage_teams or can_manage_settings):
        st.warning("You don't have permission to access the admin page.")
        return

    st.markdown("<h1 style='color:#1A237E;'>🏢 Organization Administration</h1>", unsafe_allow_html=True)

    repo = CostRepository()
    org = repo.get_organization(org_id)
    teams = repo.get_teams(org_id)
    users = repo.get_org_users(org_id)
    team_map = {t.id: t.name for t in teams}

    # Organization info bar
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Organization", org.name if org else "N/A")
    with col2:
        st.metric("Teams", len(teams))
    with col3:
        st.metric("Users", len(users))
    with col4:
        st.metric("Your Role", role.replace("_", " ").title())

    st.markdown("---")

    # Tabs for different admin functions
    if can_manage_users:
        tab_users, tab_teams, tab_settings = st.tabs(["👥 Users", "👥 Teams", "⚙️ Settings"])
    else:
        tab_users = None
        tab_teams = st.tabs(["👥 Teams"])[0] if can_manage_teams else None
        tab_settings = st.tabs(["⚙️ Settings"])[0] if can_manage_settings else None

    # ===================== USERS TAB =====================
    if can_manage_users and tab_users:
        with tab_users:
            st.markdown("### 👥 User Management")
            st.markdown("Manage users in your organization. Add, edit roles, or deactivate users.")

            # Add new user form
            with st.expander("➕ Add New User", expanded=False):
                col1, col2 = st.columns(2)
                with col1:
                    new_name = st.text_input("Full Name", placeholder="e.g., Jane Doe")
                    new_email = st.text_input("Email", placeholder="user@company.com")
                with col2:
                    new_role = st.selectbox("Role", options=[
                        ("org_admin", "Org Admin"),
                        ("team_lead", "Team Lead"),
                        ("optimizer", "Optimizer"),
                        ("viewer", "Viewer"),
                    ], format_func=lambda x: x[1])
                    team_options = [(t.id, t.name) for t in teams]
                    new_team = st.selectbox("Team", options=team_options,
                                            format_func=lambda x: x[1])
                new_password = st.text_input("Temporary Password", type="password",
                                              placeholder="Set initial password")
                new_dept = st.text_input("Department", placeholder="e.g., Engineering")

                if st.button("🚀 Create User", use_container_width=True, type="primary"):
                    if new_name and new_email and new_password:
                        try:
                            pw_hash = hash_password(new_password)
                            selected_role = new_role[0] if isinstance(new_role, tuple) else new_role
                            selected_team = new_team[0] if isinstance(new_team, tuple) else new_team
                            repo.create_user(
                                org_id=org_id, email=new_email,
                                password_hash=pw_hash, name=new_name,
                                role=selected_role, team_id=selected_team,
                                department=new_dept
                            )
                            record_activity(email, "User Created",
                                            f"Created user '{new_name}' ({new_email}) with role '{selected_role}'")
                            st.success(f"✅ User '{new_name}' created successfully!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Failed to create user: {str(e)}")
                    else:
                        st.error("❌ Name, email, and password are required.")

            # Existing users table
            if users:
                st.markdown("### Current Users")
                role_config = {
                    "super_admin": ("Super Admin", "#9C27B0", "#F3E5F5"),
                    "org_admin": ("Org Admin", "#1565C0", "#E3F2FD"),
                    "team_lead": ("Team Lead", "#E65100", "#FFF3E0"),
                    "optimizer": ("Optimizer", "#2E7D32", "#E8F5E9"),
                    "viewer": ("Viewer", "#546E7A", "#ECEFF1"),
                }

                for u in users:
                    r_display, r_color, r_bg = role_config.get(u.role, ("Viewer", "#546E7A", "#ECEFF1"))
                    team_name = team_map.get(u.team_id, "No Team")

                    col1, col2, col3, col4, col5 = st.columns([1, 2, 1.5, 1.5, 1])
                    with col1:
                        st.markdown(f"<div style='font-size:1.5rem;'>{u.avatar or '👤'}</div>",
                                    unsafe_allow_html=True)
                    with col2:
                        st.markdown(f"<strong>{u.name}</strong><br>"
                                    f"<span style='color:#78909C;font-size:0.85rem;'>{u.email}</span>",
                                    unsafe_allow_html=True)
                    with col3:
                        st.markdown(f"<span style='background:{r_bg};color:{r_color};"
                                    f"padding:2px 10px;border-radius:10px;font-size:0.8rem;font-weight:600;'>"
                                    f"{r_display}</span>", unsafe_allow_html=True)
                    with col4:
                        st.markdown(f"<span style='color:#546E7A;font-size:0.9rem;'>{team_name}</span>",
                                    unsafe_allow_html=True)
                    with col5:
                        # Only allow editing non-super_admin users and not yourself
                        if u.role != "super_admin" and u.email != email:
                            if st.button(f"✏️ Edit", key=f"edit_{u.id}", use_container_width=True):
                                st.session_state[f"editing_user_{u.id}"] = True

                    # Edit form (shown inline after clicking Edit)
                    if st.session_state.get(f"editing_user_{u.id}", False):
                        with st.expander(f"✏️ Editing: {u.name}", expanded=True):
                            ec1, ec2 = st.columns(2)
                            with ec1:
                                edit_name = st.text_input("Name", value=u.name, key=f"name_{u.id}")
                                edit_email = st.text_input("Email", value=u.email, key=f"email_{u.id}")
                            with ec2:
                                edit_role = st.selectbox("Role", options=[
                                    ("org_admin", "Org Admin"), ("team_lead", "Team Lead"),
                                    ("optimizer", "Optimizer"), ("viewer", "Viewer"),
                                ], index=[r[0] for r in [
                                    ("org_admin", ""), ("team_lead", ""), ("optimizer", ""), ("viewer", "")
                                ]].index(u.role) if u.role in ["org_admin", "team_lead", "optimizer", "viewer"] else 3,
                                    key=f"role_{u.id}")
                                edit_team = st.selectbox("Team", options=team_options,
                                                          format_func=lambda x: x[1], key=f"team_{u.id}")
                            edit_dept = st.text_input("Department", value=u.department or "",
                                                       key=f"dept_{u.id}")

                            ec1, ec2 = st.columns(2)
                            with ec1:
                                if st.button("💾 Save", key=f"save_{u.id}", use_container_width=True):
                                    selected_role = edit_role[0] if isinstance(edit_role, tuple) else edit_role
                                    selected_team = edit_team[0] if isinstance(edit_team, tuple) else edit_team
                                    repo.update_user(u.id, name=edit_name, email=edit_email,
                                                     role=selected_role, team_id=selected_team,
                                                     department=edit_dept)
                                    record_activity(email, "User Updated",
                                                    f"Updated user '{edit_name}'")
                                    st.session_state[f"editing_user_{u.id}"] = False
                                    st.success("✅ User updated!")
                                    st.rerun()
                            with ec2:
                                if st.button("🗑️ Deactivate", key=f"deact_{u.id}", use_container_width=True):
                                    repo.deactivate_user(u.id)
                                    record_activity(email, "User Deactivated",
                                                    f"Deactivated user '{u.name}'")
                                    st.session_state[f"editing_user_{u.id}"] = False
                                    st.success("✅ User deactivated!")
                                    st.rerun()
                                if st.button("❌ Cancel", key=f"cancel_{u.id}", use_container_width=True):
                                    st.session_state[f"editing_user_{u.id}"] = False
                                    st.rerun()

                    st.markdown("<hr style='margin:4px 0;opacity:0.3;'>", unsafe_allow_html=True)
            else:
                st.info("No users found in this organization.")
        repo.close()

    # ===================== TEAMS TAB =====================
    if can_manage_teams and tab_teams:
        with tab_teams:
            st.markdown("### 👥 Team Management")
            st.markdown("Create and manage teams within your organization.")

            # Create new team
            col1, col2, col3 = st.columns([2, 3, 1])
            with col1:
                new_team_name = st.text_input("New Team Name", placeholder="e.g., Data Science")
            with col2:
                new_team_desc = st.text_input("Description", placeholder="Team purpose")
            with col3:
                if st.button("➕ Create", use_container_width=True):
                    if new_team_name:
                        try:
                            repo.create_team(org_id, new_team_name, new_team_desc)
                            record_activity(email, "Team Created",
                                            f"Created team '{new_team_name}'")
                            st.success(f"✅ Team '{new_team_name}' created!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ {str(e)}")

            st.markdown("---")

            # List existing teams
            if teams:
                for team in teams:
                    team_users = repo.get_team_users(team.id)
                    col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
                    with col1:
                        st.markdown(f"**{team.name}**<br>"
                                    f"<span style='color:#78909C;font-size:0.85rem;'>{team.description or ''}</span>",
                                    unsafe_allow_html=True)
                    with col2:
                        st.metric("Members", len(team_users))
                    with col3:
                        edit_key = st.text_input("Rename", value=team.name,
                                                  key=f"team_rename_{team.id}",
                                                  label_visibility="collapsed")
                    with col4:
                        if st.button("💾 Save", key=f"save_team_{team.id}", use_container_width=True):
                            if edit_key != team.name:
                                repo.update_team(team.id, name=edit_key)
                                record_activity(email, "Team Updated",
                                                f"Renamed team '{team.name}' to '{edit_key}'")
                                st.rerun()
                        if st.button("🗑️ Delete", key=f"del_team_{team.id}", use_container_width=True):
                            repo.delete_team(team.id)
                            record_activity(email, "Team Deleted",
                                            f"Deleted team '{team.name}'")
                            st.rerun()
                    st.markdown("<hr style='margin:4px 0;opacity:0.3;'>", unsafe_allow_html=True)
            else:
                st.info("No teams created yet.")

    # ===================== SETTINGS TAB =====================
    if can_manage_settings and tab_settings:
        with tab_settings:
            st.markdown("### ⚙️ Organization Settings")

            if org:
                col1, col2 = st.columns(2)
                with col1:
                    new_org_name = st.text_input("Organization Name", value=org.name or "")
                    new_org_desc = st.text_area("Description", value=org.description or "",
                                                 height=100)
                with col2:
                    st.markdown("**Organization Details**")
                    st.markdown(f"- **Slug:** `{org.slug}`")
                    st.markdown(f"- **Created:** {org.created_at.strftime('%Y-%m-%d') if org.created_at else 'N/A'}")
                    st.markdown(f"- **Active:** {'✅ Yes' if org.is_active else '❌ No'}")

                if st.button("💾 Save Settings", use_container_width=True, type="primary"):
                    repo.update_organization(org.id, name=new_org_name, description=new_org_desc)
                    record_activity(email, "Settings Updated",
                                    f"Updated organization settings for '{new_org_name}'")
                    st.success("✅ Organization settings updated!")
                    st.rerun()

            # Super admin section: all organizations
            if role == "super_admin":
                st.markdown("---")
                st.markdown("### 🌐 Super Admin: All Organizations")
                st.markdown("You have access to manage all organizations in the system.")

                all_orgs = repo.list_organizations()
                if all_orgs:
                    org_data = []
                    for o in all_orgs:
                        user_count = len(repo.get_org_users(o.id))
                        team_count = len(repo.get_teams(o.id))
                        org_data.append({
                            "ID": o.id, "Name": o.name, "Slug": o.slug,
                            "Users": user_count, "Teams": team_count,
                            "Active": "✅" if o.is_active else "❌",
                            "Created": o.created_at.strftime("%Y-%m-%d") if o.created_at else ""
                        })
                    import pandas as pd
                    st.dataframe(pd.DataFrame(org_data), use_container_width=True, hide_index=True)

    repo.close()