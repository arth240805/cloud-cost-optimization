# Import Streamlit for UI rendering and pandas for potential data operations
import streamlit as st
import pandas as pd
from datetime import datetime
from app.auth import record_activity, check_permission, get_current_org_id, get_current_role

# Import database modules
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.repository import CostRepository
from database.models import Organization, Team, User


# Render the full user profile page with personal info, activity log, stats, and settings
def render_profile_page():
    # Guard clause: redirect if user is not authenticated
    if not st.session_state.get("authenticated", False):
        return st.warning("Please log in to view your profile.")

    # Extract current user data and email from session state
    user = st.session_state.get("user_data", {})
    email = st.session_state.get("user_email", "")

    # CSS styles for the profile page: animated header, info cards, activity items, stat cards
    st.markdown("""<style>
    @keyframes profileSlideUp{from{opacity:0;transform:translateY(24px)}to{opacity:1;transform:translateY(0)}}
    @keyframes profileFadeIn{from{opacity:0}to{opacity:1}}
    @keyframes statCountUp{from{opacity:0;transform:scale(0.5)}to{opacity:1;transform:scale(1)}}
    @keyframes avatarPulse{0%,100%{box-shadow:0 0 0 0 rgba(21,101,192,0.3)}50%{box-shadow:0 0 0 12px rgba(21,101,192,0)}}
    @keyframes shimmerLine{0%{background-position:-200% 0}100%{background-position:200% 0}}
    @keyframes staggerItem{from{opacity:0;transform:translateX(-10px)}to{opacity:1;transform:translateX(0)}}
    .profile-header{display:flex;align-items:center;gap:24px;padding:32px;background:linear-gradient(145deg,#FFFFFF,#F8F9FA);border-radius:20px;border:1px solid rgba(21,101,192,0.08);box-shadow:0 8px 32px rgba(21,101,192,0.06);margin-bottom:24px;animation:profileSlideUp 0.6s cubic-bezier(0.34,1.56,0.64,1) both;position:relative;overflow:hidden}
    .profile-header::after{content:'';position:absolute;top:0;left:-100%;width:40%;height:100%;background:linear-gradient(90deg,transparent,rgba(255,255,255,0.3),transparent);animation:shimmerLine 3s ease-in-out infinite;pointer-events:none}
    .profile-avatar{font-size:4.5rem;line-height:1;animation:avatarPulse 2s ease-in-out infinite}
    .profile-name{font-size:1.8rem;font-weight:800;color:#1A237E;margin:0;letter-spacing:-0.5px}
    .profile-role{color:#1565C0;font-weight:600;font-size:0.95rem;margin:2px 0}
    .profile-email{color:#78909C;font-size:0.9rem}
    .profile-badge{display:inline-block;background:rgba(21,101,192,0.08);border:1px solid rgba(21,101,192,0.15);padding:4px 14px;border-radius:20px;font-size:0.8rem;color:#1565C0;font-weight:600;margin:4px 4px 0 0;transition:all 0.3s cubic-bezier(0.34,1.56,0.64,1);animation:profileFadeIn 0.5s ease-out both}
    .profile-badge:hover{transform:scale(1.06);background:rgba(21,101,192,0.15)}
    .info-card{background:#FFFFFF;border-radius:16px;padding:20px;border:1px solid rgba(21,101,192,0.08);box-shadow:0 4px 16px rgba(0,0,0,0.03);height:100%;animation:profileSlideUp 0.5s ease-out both;transition:transform 0.3s cubic-bezier(0.34,1.56,0.64,1),box-shadow 0.3s ease}
    .info-card:hover{transform:translateY(-2px);box-shadow:0 8px 24px rgba(0,0,0,0.06)}
    .info-card h3{color:#1A237E;font-size:1rem;font-weight:700;margin:0 0 16px 0;display:flex;align-items:center;gap:8px}
    .info-row{display:flex;justify-content:space-between;padding:10px 0;border-bottom:1px solid rgba(0,0,0,0.04);animation:staggerItem 0.3s ease-out both}
    .info-row:last-child{border-bottom:none}
    .info-row:hover{background:rgba(21,101,192,0.03);border-radius:8px;margin-left:-8px;margin-right:-8px;padding-left:8px;padding-right:8px}
    .info-label{color:#78909C;font-size:0.85rem;font-weight:500}
    .info-value{color:#1A237E;font-size:0.9rem;font-weight:600}
    .activity-item{padding:12px 16px;background:#FFFFFF;border-radius:12px;border:1px solid rgba(21,101,192,0.06);margin-bottom:8px;transition:all 0.3s cubic-bezier(0.34,1.56,0.64,1);animation:staggerItem 0.4s ease-out both;position:relative;overflow:hidden}
    .activity-item::before{content:'';position:absolute;left:0;top:0;bottom:0;width:3px;background:linear-gradient(180deg,#1565C0,#0D47A1);border-radius:0 3px 3px 0;opacity:0;transition:opacity 0.3s ease}
    .activity-item:hover{background:rgba(21,101,192,0.04);transform:translateX(4px);box-shadow:0 4px 12px rgba(0,0,0,0.05)}
    .activity-item:hover::before{opacity:1}
    .activity-time{color:#90A4AE;font-size:0.8rem;font-weight:500}
    .activity-action{color:#1A237E;font-weight:600;font-size:0.9rem}
    .activity-details{color:#546E7A;font-size:0.85rem;margin-top:2px}
    .stat-card{text-align:center;padding:20px;background:#FFFFFF;border-radius:16px;border:1px solid rgba(21,101,192,0.08);box-shadow:0 4px 16px rgba(0,0,0,0.03);animation:statCountUp 0.5s cubic-bezier(0.34,1.56,0.64,1) both;transition:transform 0.3s ease,box-shadow 0.3s ease}
    .stat-card:hover{transform:translateY(-3px);box-shadow:0 8px 24px rgba(0,0,0,0.06)}
    .stat-card .stat-value{font-size:2rem;font-weight:800;color:#1565C0}
    .stat-card .stat-label{color:#78909C;font-size:0.8rem;font-weight:600;text-transform:uppercase;letter-spacing:0.5px;margin-top:4px}
    .role-badge{display:inline-block;padding:3px 12px;border-radius:14px;font-size:0.8rem;font-weight:600}
    </style>""", unsafe_allow_html=True)

    # Retrieve user activity list for stats display
    activities = user.get("activities", [])

    # Role badge styling
    role = user.get("role", "viewer")
    role_config = {
        "super_admin": ("Super Admin", "#9C27B0", "#F3E5F5"),
        "org_admin": ("Org Admin", "#1565C0", "#E3F2FD"),
        "team_lead": ("Team Lead", "#E65100", "#FFF3E0"),
        "optimizer": ("Optimizer", "#2E7D32", "#E8F5E9"),
        "viewer": ("Viewer", "#546E7A", "#ECEFF1"),
    }
    role_display, role_color, role_bg = role_config.get(role, ("Viewer", "#546E7A", "#ECEFF1"))

    # Render the profile header with avatar, name, role, company, department, join date, and last login
    st.markdown(
        f"<div class='profile-header'>"
        f"<div class='profile-avatar'>{user.get('avatar', '👤')}</div>"
        f"<div>"
        f"<div class='profile-name'>{user.get('name', 'User')}</div>"
        f"<div class='profile-role'>{user.get('role', '')} at {user.get('company', '')}</div>"
        f"<div class='profile-email'>{email}</div>"
        f"<div style='margin-top:8px;'>"
        f"<span class='profile-badge' style='background:{role_bg};color:{role_color};border-color:{role_color}40;'>{role_display}</span>"
        f"<span class='profile-badge'>🏢 {user.get('org_name', '')}</span>"
        f"<span class='profile-badge'>👥 {user.get('team_name', 'No Team')}</span>"
        f"<span class='profile-badge'>🏢 {user.get('department', '')}</span>"
        f"<span class='profile-badge'>📅 Joined {user.get('joined', '')}</span>"
        f"<span class='profile-badge'>🕐 Last login: {user.get('last_login', 'N/A')}</span>"
        f"</div></div></div>",
        unsafe_allow_html=True
    )

    # Display four stat cards: total activities, today's actions, account status, verification status
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            f"<div class='stat-card'><div class='stat-value'>{len(activities)}</div>"
            f"<div class='stat-label'>Total Activities</div></div>",
            unsafe_allow_html=True
        )
    with c2:
        st.markdown(
            f"<div class='stat-card'><div class='stat-value'>"
            f"{sum(1 for a in activities if a['timestamp'].startswith(datetime.now().strftime('%Y-%m-%d')))}"
            f"</div><div class='stat-label'>Today's Actions</div></div>",
            unsafe_allow_html=True
        )
    with c3:
        st.markdown(
            f"<div class='stat-card'><div class='stat-value'>🔒</div>"
            f"<div class='stat-label'>Account Active</div></div>",
            unsafe_allow_html=True
        )
    with c4:
        st.markdown(
            f"<div class='stat-card'><div class='stat-value'>✅</div>"
            f"<div class='stat-label'>Verified</div></div>",
            unsafe_allow_html=True
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # Two-column layout: left column for personal info + settings, right column for activity log
    col1, col2 = st.columns([1, 1.5])

    with col1:
        # Personal Information card showing name, email, role, company, department, dates
        st.markdown("<div class='info-card'><h3>👤 Personal Information</h3>", unsafe_allow_html=True)
        for label, value in [
            ("Full Name", user.get('name', 'N/A')),
            ("Email", email),
            ("Role", role_display),
            ("Organization", user.get('org_name', 'N/A')),
            ("Team", user.get('team_name', 'N/A')),
            ("Company", user.get('company', 'N/A')),
            ("Department", user.get('department', 'N/A')),
            ("Member Since", user.get('joined', 'N/A')),
            ("Last Login", user.get('last_login', 'N/A'))
        ]:
            st.markdown(
                f"<div class='info-row'><span class='info-label'>{label}</span>"
                f"<span class='info-value'>{value}</span></div>",
                unsafe_allow_html=True
            )
        st.markdown("</div><br>", unsafe_allow_html=True)

        # Account Settings card with placeholder buttons for future features
        st.markdown("<div class='info-card'><h3>⚙️ Account Settings</h3>", unsafe_allow_html=True)
        if st.button("🔑 Change Password", use_container_width=True):
            st.info("Password change feature coming soon.")
        if st.button("🔔 Notification Preferences", use_container_width=True):
            st.info("Notification settings coming soon.")
        if st.button("📥 Export My Data", use_container_width=True):
            record_activity(email, "Data Export", "User exported their activity data")
            st.success("✅ Your data export has been initiated. Check your email.")
        st.markdown("</div>", unsafe_allow_html=True)

    with col2:
        # Recent Activity card showing the last 15 user actions with timestamps and emoji icons
        st.markdown("<div class='info-card'><h3>📋 Recent Activity</h3>", unsafe_allow_html=True)
        if not activities:
            st.markdown(
                "<div style='text-align:center;padding:40px 20px;color:#90A4AE;'>"
                "<div style='font-size:2.5rem;margin-bottom:12px;'>📭</div>"
                "<p style='font-weight:500;'>No activities recorded yet</p>"
                "<p style='font-size:0.85rem;'>Your actions will appear here as you use the dashboard</p>"
                "</div>",
                unsafe_allow_html=True
            )
        else:
            # Iterate through the last 15 activities and display with an appropriate emoji
            for i, act in enumerate(activities[:15]):
                emoji_map = {"Login": "🔓", "Logout": "🔒", "Data": "📥", "View": "👁️",
                             "Account": "📝", "Organization": "🏢", "User": "👤"}
                matched_key = next((k for k in ["Login", "Logout", "Data", "View", "Account", "Organization", "User"]
                                   if k in act["action"]), "")
                emoji = emoji_map.get(matched_key, "📋")
                st.markdown(
                    f"<div class='activity-item' style='animation-delay:{0.05 * i}s'>"
                    f"<div style='display:flex;justify-content:space-between;align-items:center;'>"
                    f"<div><span class='activity-action'>{emoji} {act['action']}</span>"
                    f"<div class='activity-details'>{act['details']}</div></div>"
                    f"<div class='activity-time'>{act['timestamp']}</div>"
                    f"</div></div>",
                    unsafe_allow_html=True
                )
        st.markdown("</div>", unsafe_allow_html=True)

    # Footer disclaimer about local-only data storage
    st.markdown("---")
    st.caption("🔒 Multi-Tenant · Role-Based Access Control | "
               "Data is stored locally in SQLite for demo purposes.")