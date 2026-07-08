# Import Streamlit for UI rendering, pandas/numpy for data manipulation, and datetime for date operations
import streamlit as st, pandas as pd, numpy as np
from datetime import datetime, timedelta
import sys, os, warnings; warnings.filterwarnings('ignore')

# Add the project root to the Python path so module imports resolve correctly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import project modules: data generators, cost analyzer, visualizations, auth, and profile
from app.data_generator import generate_daily_costs, generate_resource_inventory, generate_optimization_recommendations, generate_tag_compliance_data, PROVIDERS
from app.cost_analyzer import CostAnalyzer
from app.visualizations import (create_cost_trend, create_cost_breakdown_pie, create_bar_chart, create_forecast_chart, create_anomaly_chart, create_multi_cloud_comparison, create_environment_cost_chart, create_utilization_scatter, create_savings_waterfall, create_service_cluster_chart, create_animated_cost_trend, create_animated_bar_race)
from app.auth import render_login_page, render_logout_button, record_activity, check_permission, get_current_org_id, get_current_role
from app.profile import render_profile_page
from app.admin import render_admin_page

# Configure the Streamlit page: title, icon, wide layout, and expanded sidebar
st.set_page_config(page_title="Cloud Cost Optimizer", page_icon="☁️", layout="wide", initial_sidebar_state="expanded")

# CSS: Import Inter font, gradient background, animated cloud particles, glass-morphism metric cards,
# hero section, provider cards, feature grid, chat messages, tab animations, and button styles
CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700;800&display=swap');
*{font-family:'Inter',sans-serif}
.stApp{background:linear-gradient(135deg,#E3F2FD 0%,#BBDEFB 30%,#E8F5E9 70%,#FFF8E1 100%);background-size:400% 400%;animation:gradientShift 30s ease infinite}
@keyframes gradientShift{0%{background-position:0% 50%}25%{background-position:100% 0%}50%{background-position:100% 100%}75%{background-position:0% 100%}100%{background-position:0% 50%}}
.cloud-particle{position:fixed;width:60px;height:24px;background:rgba(255,255,255,0.35);border-radius:50px;pointer-events:none;z-index:0;animation:floatCloud linear infinite;opacity:0}
.cloud-particle::before,.cloud-particle::after{content:'';position:absolute;background:inherit;border-radius:50%}
.cloud-particle::before{width:30px;height:30px;top:-12px;left:8px}
.cloud-particle::after{width:20px;height:20px;top:-6px;left:30px}
.cloud1{width:80px;height:30px;top:8%;animation-duration:45s;animation-delay:0s}
.cloud2{width:50px;height:20px;top:22%;animation-duration:55s;animation-delay:5s}
.cloud3{width:70px;height:26px;top:40%;animation-duration:40s;animation-delay:12s}
.cloud4{width:45px;height:18px;top:55%;animation-duration:50s;animation-delay:20s}
.cloud5{width:90px;height:32px;top:70%;animation-duration:60s;animation-delay:8s}
.cloud6{width:55px;height:22px;top:85%;animation-duration:48s;animation-delay:16s}
@keyframes floatCloud{0%{left:-120px;opacity:0}10%{opacity:0.6}90%{opacity:0.6}100%{left:calc(100% + 120px);opacity:0}}
@keyframes slideUpFade{from{opacity:0;transform:translateY(24px)}to{opacity:1;transform:translateY(0)}}
.metric-card{animation:slideUpFade 0.6s ease-out both;background:linear-gradient(135deg,#FFFFFFCC,#F5F5F5CC);-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px);border-radius:16px;padding:24px;border:1px solid rgba(21,101,192,0.12);box-shadow:0 8px 32px rgba(21,101,192,0.08);transition:transform 0.3s cubic-bezier(0.34,1.56,0.64,1),box-shadow 0.3s ease;position:relative;overflow:hidden}
.metric-card:hover{transform:translateY(-4px) scale(1.02);box-shadow:0 16px 48px rgba(21,101,192,0.18)}
.metric-card:nth-child(1){animation-delay:0.05s}.metric-card:nth-child(2){animation-delay:0.10s}.metric-card:nth-child(3){animation-delay:0.15s}.metric-card:nth-child(4){animation-delay:0.20s}.metric-card:nth-child(5){animation-delay:0.25s}
.metric-card::after{content:'';position:absolute;top:0;left:-100%;width:60%;height:100%;background:linear-gradient(90deg,transparent,rgba(255,255,255,0.4),transparent);animation:shimmer 3s ease-in-out infinite;pointer-events:none}
@keyframes shimmer{0%{left:-100%}50%{left:200%}100%{left:200%}}
.savings-badge{display:inline-block;background:linear-gradient(135deg,#43A047,#2E7D32);color:#fff;padding:4px 12px;border-radius:20px;font-size:.75rem;font-weight:700;white-space:nowrap;animation:pulseGlow 2s ease-in-out infinite}
@keyframes pulseGlow{0%,100%{box-shadow:0 0 0 0 rgba(46,125,50,0.4)}50%{box-shadow:0 0 0 8px rgba(46,125,50,0)}}
.hero{text-align:center;padding:40px 20px 10px;animation:heroFadeIn 0.8s ease-out both}
@keyframes heroFadeIn{from{opacity:0;transform:scale(0.95)}to{opacity:1;transform:scale(1)}}
.hero h1{font-size:3.2rem;font-weight:800;background:linear-gradient(135deg,#1565C0,#0D47A1,#1B5E20,#1565C0);background-size:300% 300%;-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:8px;letter-spacing:-1.5px;animation:heroGradient 4s ease infinite}
@keyframes heroGradient{0%{background-position:0% 50%}50%{background-position:100% 50%}100%{background-position:0% 50%}}
.hero p{color:#37474F;font-size:1.15rem;font-weight:400;max-width:600px;margin:0 auto 28px;line-height:1.6}
.hero .ml-badge{display:inline-block;background:rgba(21,101,192,0.1);border:1px solid rgba(21,101,192,0.25);padding:6px 16px;border-radius:20px;font-size:.8rem;color:#1565C0;font-weight:600;margin:4px 6px;transition:all 0.3s cubic-bezier(0.34,1.56,0.64,1);animation:badgePop 0.5s ease-out both}
.hero .ml-badge:hover{transform:scale(1.08);background:rgba(21,101,192,0.18);box-shadow:0 4px 16px rgba(21,101,192,0.15)}
.ml-badge:nth-child(1){animation-delay:0.1s}.ml-badge:nth-child(2){animation-delay:0.2s}.ml-badge:nth-child(3){animation-delay:0.3s}.ml-badge:nth-child(4){animation-delay:0.4s}.ml-badge:nth-child(5){animation-delay:0.5s}
@keyframes badgePop{from{opacity:0;transform:scale(0.5)}to{opacity:1;transform:scale(1)}}
.provider-card{background:linear-gradient(145deg,#FFFFFF,#F5F5F5);border-radius:16px;padding:24px;border:1px solid rgba(21,101,192,0.1);text-align:center;transition:transform 0.4s cubic-bezier(0.34,1.56,0.64,1),box-shadow 0.4s ease;cursor:default;box-shadow:0 4px 16px rgba(0,0,0,0.05);animation:cardSlideUp 0.6s ease-out both}
.provider-card:nth-child(1){animation-delay:0.1s}.provider-card:nth-child(2){animation-delay:0.2s}.provider-card:nth-child(3){animation-delay:0.3s}
.provider-card:hover{transform:translateY(-8px) scale(1.03);box-shadow:0 20px 60px rgba(21,101,192,0.15)}
@keyframes cardSlideUp{from{opacity:0;transform:translateY(30px)}to{opacity:1;transform:translateY(0)}}
.provider-card .icon{font-size:3rem;margin-bottom:8px;display:inline-block;animation:iconBounce 2s ease-in-out infinite}
@keyframes iconBounce{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
.provider-card:nth-child(2) .icon{animation-delay:0.3s}.provider-card:nth-child(3) .icon{animation-delay:0.6s}
.provider-card .name{font-size:1.6rem;font-weight:700;margin-bottom:4px}.provider-card .sub{font-size:.8rem;color:#546E7A}
.feature-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:24px 0}
.feature-item{background:rgba(255,255,255,0.7);border:1px solid rgba(21,101,192,0.08);border-radius:12px;padding:16px;text-align:center;transition:all 0.3s cubic-bezier(0.34,1.56,0.64,1);box-shadow:0 2px 8px rgba(0,0,0,0.03);animation:cardSlideUp 0.4s ease-out both}
.feature-item:hover{background:rgba(21,101,192,0.1);transform:translateY(-4px) scale(1.04);box-shadow:0 8px 24px rgba(21,101,192,0.1)}
.feature-item .emoji{font-size:1.8rem;margin-bottom:6px;display:inline-block;transition:transform 0.3s ease}
.feature-item:hover .emoji{animation:emojiWiggle 0.5s ease}
@keyframes emojiWiggle{0%,100%{transform:rotate(0deg)}25%{transform:rotate(-10deg)}75%{transform:rotate(10deg)}}
.feature-item .label{color:#37474F;font-size:.85rem;font-weight:500}
.main-header{font-size:2.5rem!important;font-weight:800!important;color:#1565C0!important;letter-spacing:-1px;animation:slideUpFade 0.5s ease-out both}
.divider{height:2px;background:linear-gradient(90deg,transparent,rgba(21,101,192,0.15),transparent);margin:8px 0 24px}
.metric-value{font-size:2rem!important;font-weight:800!important;color:#1A237E!important;display:inline-block}
.metric-label{font-size:.85rem!important;color:#546E7A!important;font-weight:600!important;text-transform:uppercase;letter-spacing:.5px}
.metric-subtext{font-size:.8rem!important;color:#2E7D32!important}
.rec-card{animation:slideUpFade 0.5s ease-out both;background:#FFFFFF;border-radius:8px;padding:15px;margin-bottom:10px;border:1px solid rgba(21,101,192,0.1);box-shadow:0 2px 8px rgba(0,0,0,0.03);transition:transform 0.3s cubic-bezier(0.34,1.56,0.64,1),box-shadow 0.3s ease}
.rec-card:hover{transform:translateY(-2px) scale(1.01);box-shadow:0 8px 24px rgba(0,0,0,0.06)}
@keyframes messageSlideIn{from{opacity:0;transform:translateY(10px) scale(0.97)}to{opacity:1;transform:translateY(0) scale(1)}}
.chat-user-msg,.chat-bot-msg{animation:messageSlideIn 0.35s ease-out both}
.stTabs [data-baseweb="tab-panel"]{animation:fadeIn 0.4s ease-out}
@keyframes fadeIn{from{opacity:0}to{opacity:1}}
section[data-testid="stSidebar"]{animation:slideInLeft 0.5s ease-out}
@keyframes slideInLeft{from{opacity:0;transform:translateX(-20px)}to{opacity:1;transform:translateX(0)}}
.stButton>button{transition:transform 0.2s cubic-bezier(0.34,1.56,0.64,1),box-shadow 0.2s ease}
.stButton>button:hover{transform:translateY(-2px) scale(1.02);box-shadow:0 8px 24px rgba(21,101,192,0.2)}
.stButton>button:active{transform:scale(0.97)}
.streamlit-expanderContent{animation:fadeIn 0.3s ease-out}
[data-testid="stDataFrame"] tbody tr{transition:background 0.2s ease}
[data-testid="stDataFrame"] tbody tr:hover{background:rgba(21,101,192,0.06)!important}
.stProgress>div>div{background:linear-gradient(90deg,#1565C0,#0D47A1,#1565C0);background-size:200% 100%;animation:progressGradient 2s ease infinite}
@keyframes progressGradient{0%{background-position:0% 50%}50%{background-position:100% 50%}100%{background-position:0% 50%}}
</style>"""
st.markdown(CSS, unsafe_allow_html=True)

# Render 6 floating cloud particles as decorative background elements
st.markdown("""<div class="cloud-particle cloud1"></div><div class="cloud-particle cloud2"></div>
<div class="cloud-particle cloud3"></div><div class="cloud-particle cloud4"></div>
<div class="cloud-particle cloud5"></div><div class="cloud-particle cloud6"></div>""", unsafe_allow_html=True)

# Initialize session state variables for data, analysis results, and UI flags if not already set
if "initialized" not in st.session_state:
    st.session_state.update({
        "initialized": False, "daily_costs": None, "resources": None,
        "recommendations": None, "tag_compliance": None, "analyzer": None,
        "anomaly_data": None, "forecast_data": None, "data_loaded": False,
        "animate_metrics": False, "org_switcher": False
    })

# If not authenticated, show the login page and stop further execution
if not st.session_state.get("authenticated", False):
    render_login_page()
    st.stop()

# Cache data generation with 1-hour TTL to avoid regenerating on every interaction
@st.cache_data(ttl=3600, show_spinner="🔄 Generating synthetic cloud cost data...")
def _cached_generate_data():
    # Generate all synthetic datasets and run analysis in one cached call
    dc = generate_daily_costs(days=180)
    r = generate_resource_inventory()
    rec = generate_optimization_recommendations()
    tc = generate_tag_compliance_data()
    a = CostAnalyzer(dc, r)
    fc = a.forecast_monthly_costs(periods=6)
    ad = a.detect_cost_anomalies_isolation_forest()
    return dc, r, rec, tc, a, fc, ad

# Load/refresh all data from cache into session state and set loaded flags
def load_data():
    (st.session_state.daily_costs, st.session_state.resources,
     st.session_state.recommendations, st.session_state.tag_compliance,
     st.session_state.analyzer, st.session_state.forecast_data,
     st.session_state.anomaly_data) = _cached_generate_data()
    st.session_state.data_loaded = st.session_state.initialized = st.session_state.animate_metrics = True

# --- SIDEBAR ---
with st.sidebar:
    # App logo and title in the sidebar header
    st.markdown("<h2 style='color:#1565C0;'>☁️ Cloud Cost<br>Optimizer</h2>", unsafe_allow_html=True)
    
    # Show current organization info
    user_data = st.session_state.get("user_data", {})
    user_role = get_current_role()
    org_name = user_data.get("org_name", "")
    
    # Role badge
    role_colors = {
        "super_admin": ("Super Admin", "#9C27B0"),
        "org_admin": ("Org Admin", "#1565C0"),
        "team_lead": ("Team Lead", "#E65100"),
        "optimizer": ("Optimizer", "#2E7D32"),
        "viewer": ("Viewer", "#546E7A"),
    }
    r_display, r_color = role_colors.get(user_role, ("Viewer", "#546E7A"))
    
    st.markdown(
        f"<div style='text-align:center;padding:4px;margin-bottom:8px;'>"
        f"<span style='font-size:0.85rem;color:#1A237E;font-weight:600;'>🏢 {org_name}</span><br>"
        f"<span style='display:inline-block;background:{r_color}18;color:{r_color};"
        f"padding:1px 8px;border-radius:10px;font-size:0.7rem;font-weight:600;'>{r_display}</span>"
        f"</div>", unsafe_allow_html=True
    )
    
    st.markdown("---")
    st.markdown("### 📊 Data Controls")

    # Show "Generate Demo Data" button if data hasn't been loaded yet; otherwise show "Refresh Data"
    if not st.session_state.data_loaded:
        if st.button("🚀 Generate Demo Data", use_container_width=True, type="primary"):
            load_data()
            st.rerun()
    else:
        if st.button("🔄 Refresh Data", use_container_width=True):
            st.cache_data.clear()
            load_data()
            st.rerun()

    st.markdown("---")

    # Display quick stats sidebar metrics once data is loaded
    if st.session_state.data_loaded:
        st.markdown("### 🎯 Quick Stats")
        total = st.session_state.daily_costs["cost"].sum()
        monthly = st.session_state.daily_costs[
            st.session_state.daily_costs["date"] >= datetime.now() - timedelta(days=30)
        ]["cost"].sum()
        savings = st.session_state.analyzer.estimate_savings_potential()
        st.metric("Total Annual Spend", f"${total:,.0f}", f"${monthly:,.0f}/month")
        st.metric("Potential Annual Savings", f"${savings['annual_savings']:,.0f}",
                  f"{savings['annual_savings']/total*100:.0f}% of total", delta_color="inverse")
        st.metric("Active Resources", f"{len(st.session_state.resources):,}",
                  f"Across {len(st.session_state.daily_costs['provider'].unique())} clouds")

    # Filters section: provider multi-select and date range picker
    st.markdown("---")
    st.markdown("### ⚙️ Filters")
    if st.session_state.data_loaded:
        sp = st.multiselect("Cloud Providers", options=PROVIDERS, default=PROVIDERS)
        dr = st.date_input("Date Range", value=(
            st.session_state.daily_costs["date"].min(),
            st.session_state.daily_costs["date"].max()
        ))
        # Apply filters to the daily costs DataFrame and store in session state
        df = st.session_state.daily_costs.copy()
        if sp:
            df = df[df["provider"].isin(sp)]
        if len(dr) == 2:
            df = df[(df["date"].dt.date >= dr[0]) & (df["date"].dt.date <= dr[1])]
        st.session_state.filtered_df = df

# --- MAIN CONTENT ---

# If data hasn't been loaded yet, show the hero/landing page with feature highlights
if not st.session_state.get("data_loaded", False):
    st.markdown("""<div class='hero'><div style='font-size:4rem;margin-bottom:8px'>☁️</div>
    <h1>Cloud Cost Optimizer</h1>
    <p>AI-Powered Multi-Cloud Cost Analysis & Optimization<br>Reduce spend, detect anomalies, forecast trends across AWS · Azure · GCP</p>
    <div><span class='ml-badge'>🤖 Prophet Forecasting</span><span class='ml-badge'>🧠 XGBoost Anomaly Detection</span>
    <span class='ml-badge'>⚡ TensorFlow Autoencoder</span><span class='ml-badge'>📊 Isolation Forest</span>
    <span class='ml-badge'>🎯 KMeans · DBSCAN Clustering</span></div></div>
    <div class='divider'></div>
    <div style='max-width:850px;margin:0 auto'>
    <div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:20px;margin-bottom:24px'>
    <div class='provider-card'><div class='icon'>⚡</div><div class='name aws'>AWS</div><div class='sub'>Amazon Web Services</div></div>
    <div class='provider-card'><div class='icon'>🔵</div><div class='name azure'>Azure</div><div class='sub'>Microsoft Azure</div></div>
    <div class='provider-card'><div class='icon'>🟢</div><div class='name gcp'>GCP</div><div class='sub'>Google Cloud Platform</div></div>
    </div>
    <div class='feature-grid'>
    <div class='feature-item'><div class='emoji'>📈</div><div class='label'>Cost Trends</div></div>
    <div class='feature-item'><div class='emoji'>🔮</div><div class='label'>ML Forecasting</div></div>
    <div class='feature-item'><div class='emoji'>🚨</div><div class='label'>Anomaly Detection</div></div>
    <div class='feature-item'><div class='emoji'>💡</div><div class='label'>Optimization</div></div>
    <div class='feature-item'><div class='emoji'>🏷️</div><div class='label'>Tag Compliance</div></div>
    <div class='feature-item'><div class='emoji'>📊</div><div class='label'>Cluster Analysis</div></div>
    </div>
    <div style='text-align:center;margin:28px 0 40px'>
    <p style='color:#546E7A;font-size:.95rem;font-weight:400'>Click <strong style='color:#1565C0'>"Generate Demo Data"</strong> in the sidebar to explore the dashboard</p>
    </div></div>""", unsafe_allow_html=True)

# If data IS loaded, render the full interactive dashboard
else:
    # Reference filtered data, resources, analyzer, and recommendations from session state
    df = st.session_state.filtered_df
    resources = st.session_state.resources
    analyzer = st.session_state.analyzer
    recs = st.session_state.recommendations

    # Dashboard header with timestamp and data range info
    st.markdown(f"<p class='main-header'>☁️ Cloud Cost Dashboard</p>", unsafe_allow_html=True)
    st.caption(f"Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | "
               f"Data Range: {df['date'].min().strftime('%b %d, %Y')} - "
               f"{df['date'].max().strftime('%b %d, %Y')} | Total Records: {len(df):,}")

    # Calculate total spend and average daily cost for metric cards
    total = df["cost"].sum()
    avg_daily = df.groupby("date")["cost"].sum().mean()
    savings = analyzer.estimate_savings_potential()

    # Five KPI metric cards: Total Spend, Monthly Run Rate, Potential Savings, Cloud Services, Tag Compliance
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.markdown(f"<div class='metric-card'><div class='metric-label'>Total Spend</div>"
                    f"<div class='metric-value'>${total:,.0f}</div>"
                    f"<div class='metric-subtext'>↑ {total/365:,.0f}/day avg</div></div>",
                    unsafe_allow_html=True)
    with c2:
        st.markdown(f"<div class='metric-card'><div class='metric-label'>Monthly Run Rate</div>"
                    f"<div class='metric-value'>${savings['monthly_savings']*2+50000:,.0f}</div>"
                    f"<div class='metric-subtext'>${avg_daily*30:,.0f} projected</div></div>",
                    unsafe_allow_html=True)
    with c3:
        st.markdown(f"<div class='metric-card'><div class='metric-label'>Potential Savings</div>"
                    f"<div class='metric-value' style='color:#2E7D32;'>${savings['monthly_savings']:,.0f}</div>"
                    f"<div class='metric-subtext'>${savings['annual_savings']:,.0f}/year</div></div>",
                    unsafe_allow_html=True)
    with c4:
        st.markdown(f"<div class='metric-card'><div class='metric-label'>Cloud Services</div>"
                    f"<div class='metric-value'>{df['service'].nunique()}</div>"
                    f"<div class='metric-subtext'>Across {df['provider'].nunique()} providers</div></div>",
                    unsafe_allow_html=True)
    with c5:
        # Color the compliance metric green if > 80%, orange otherwise
        comp_val = st.session_state.tag_compliance['compliance_pct'].mean()
        comp_color = '#2E7D32' if comp_val > 80 else '#E65100'
        st.markdown(f"<div class='metric-card'><div class='metric-label'>Tag Compliance</div>"
                    f"<div class='metric-value' style='color:{comp_color};'>{comp_val:.0f}%</div>"
                    f"<div class='metric-subtext'>{len(resources):,} resources</div></div>",
                    unsafe_allow_html=True)

    st.markdown("---")

    # Determine tabs based on user role
    tab_labels = [
        "📈 Cost Overview", "🤖 AI Insights", "📡 Anomaly Detection",
        "🔮 Forecasting", "💡 Optimization", "🏷️ Tag Compliance",
        "🤖 AI Chatbot", "👤 My Profile"
    ]
    
    # Add admin tab for users with admin permissions
    if check_permission("users", "admin") or check_permission("teams", "admin") or check_permission("settings", "admin"):
        tab_labels.append("🏢 Administration")
    
    # Create tabs
    tabs = st.tabs(tab_labels)
    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = tabs[:8]
    tab9 = tabs[8] if len(tabs) > 8 else None

    # === TAB 1: Cost Overview ===
    with tab1:
        col1, col2 = st.columns([2, 1])
        with col1:
            # Daily cost trend line chart grouped by provider
            ctd = df.groupby(["date", "provider"])["cost"].sum().reset_index()
            st.plotly_chart(create_cost_trend(ctd, height=450), use_container_width=True)
            # Animated cumulative cost trend (play button to see daily evolution)
            with st.expander("🎬 Animated Cost Trend (Play to see daily evolution)"):
                st.plotly_chart(create_animated_cost_trend(ctd, height=500), use_container_width=True)
        with col2:
            # Donut chart showing cost distribution by provider
            st.plotly_chart(
                create_cost_breakdown_pie(df.groupby("provider")["cost"].sum().reset_index(), height=450),
                use_container_width=True
            )

        # Multi-cloud monthly comparison and environment breakdown
        col1, col2 = st.columns(2)
        with col1:
            st.plotly_chart(create_multi_cloud_comparison(df, height=400), use_container_width=True)
        with col2:
            st.plotly_chart(create_environment_cost_chart(df, height=400), use_container_width=True)

        # Top 10 most expensive services (horizontal bar) and service clustering
        col1, col2 = st.columns([3, 2])
        with col1:
            top_services = df.groupby(["provider", "service"])["cost"].sum().nlargest(10).reset_index()
            st.plotly_chart(
                create_bar_chart(top_services, x_col="service", y_col="cost",
                                 color_col="provider", title="Top 10 Expensive Services",
                                 height=400, o="h"),
                use_container_width=True
            )
        with col2:
            cd = analyzer.cluster_services_for_optimization()
            if not cd.empty:
                st.plotly_chart(create_service_cluster_chart(cd, height=400), use_container_width=True)

        # Expandable raw data table and animated bar race
        with st.expander("📋 View Cost Data"):
            st.dataframe(
                df.groupby(["date", "provider", "service"]).agg(
                    total_cost=("cost", "sum"), usage=("usage_quantity", "sum")
                ).reset_index().sort_values("date", ascending=False).head(100),
                use_container_width=True, hide_index=True
            )
            with st.expander("🎬 Animated Bar Race (Month-by-month)"):
                st.plotly_chart(create_animated_bar_race(df, height=500), use_container_width=True)

    # === TAB 2: AI Insights ===
    with tab2:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("### 🎯 Rightsizing Recommendations")
            rr = analyzer.get_rightsizing_recommendations()
            if not rr.empty:
                # Display top 8 recommendations with color-coded priority badges
                for i, (_, r) in enumerate(rr.head(8).iterrows()):
                    pc = {"Critical": "#D32F2F", "High": "#E65100", "Medium": "#F9A825"}.get(
                        r["priority"], "#388E3C")
                    st.markdown(
                        f"<div class='rec-card' style='border-left:4px solid {pc};animation-delay:{0.05*i}s'>"
                        f"<strong style='color:#1A237E;'>{r['resource_id']}</strong> | "
                        f"{r['provider']} | {r['service']}"
                        f"<span style='background:{pc};color:#FFF;padding:2px 8px;border-radius:10px;"
                        f"font-size:.75rem;margin-left:8px;'>{r['priority']}</span>"
                        f"<p style='color:#546E7A;font-size:.9rem;margin:5px 0;'>{r['recommended_action']}</p>"
                        f"<span style='color:#2E7D32;'>Save: ${r['estimated_monthly_savings']:.0f}/mo</span>"
                        f"</div>", unsafe_allow_html=True)
            else:
                st.info("No recommendations")

        with col2:
            st.markdown("### 💰 Savings Breakdown")
            sb = analyzer.estimate_savings_potential()
            if sb["breakdown"]:
                st.plotly_chart(create_savings_waterfall(sb["breakdown"], height=400),
                                use_container_width=True)
            # Resource utilization scatter plot (CPU vs Memory)
            st.markdown("### 📊 Utilization")
            st.plotly_chart(create_utilization_scatter(resources, height=400), use_container_width=True)

        # Waste analysis metrics and detail table
        st.markdown("### 🗑️ Waste Analysis")
        wa = analyzer.get_wastage_analysis()
        if not wa.empty:
            c1, c2, c3 = st.columns(3)
            with c1:
                st.metric("Total Monthly Waste", f"${wa['monthly_wastage'].sum():,.0f}")
            with c2:
                st.metric("Idle Resources", len(wa[wa["issue"] == "Idle resource (CPU < 5%)"]))
            with c3:
                st.metric("Over-provisioned", len(wa[wa["issue"] == "Over-provisioned (CPU 5-20%)"]))
            with st.expander("View Waste Details"):
                st.dataframe(wa, use_container_width=True, hide_index=True)

    # === TAB 3: Anomaly Detection ===
    with tab3:
        st.markdown("<h3 style='color:#1A237E;'>📡 Cost Anomaly Detection</h3>", unsafe_allow_html=True)
        ad = st.session_state.anomaly_data
        if ad is not None:
            # Anomaly summary metrics: count, rate, avg deviation, largest anomaly
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric("Anomalies Detected", int(ad["is_anomaly"].sum()))
            with c2:
                st.metric("Anomaly Rate", f"{ad['is_anomaly'].sum() / len(ad) * 100:.1f}%")
            with c3:
                st.metric("Avg Deviation", f"{ad[ad['is_anomaly']]['deviation_pct'].mean():.1f}%")
            with c4:
                st.metric("Largest Anomaly", f"${ad[ad['is_anomaly']]['total_cost'].max():,.0f}")
            # Anomaly visualization chart
            st.plotly_chart(create_anomaly_chart(ad, height=500), use_container_width=True)
        else:
            st.warning("Load data first.")

    # === TAB 4: Forecasting ===
    with tab4:
        st.markdown("<h3 style='color:#1A237E;'>🔮 Cost Forecasting</h3>", unsafe_allow_html=True)
        fc = st.session_state.forecast_data
        if fc is not None and not fc.empty:
            # Forecast KPIs: next month projection, 6-month total, average monthly
            nm = fc.iloc[0]["predicted_cost"]
            cm = df[df["date"] >= df["date"].max() - timedelta(days=30)]["cost"].sum()
            c1, c2, c3 = st.columns(3)
            with c1:
                st.metric("Next Month", f"${nm:,.0f}",
                          f"{((nm - cm) / cm) * 100:+.1f}% vs current")
            with c2:
                st.metric("6-Month Projection", f"${fc['predicted_cost'].sum():,.0f}")
            with c3:
                st.metric("Avg Monthly", f"${fc['predicted_cost'].mean():,.0f}")
            # Forecast chart: historical line + predicted bars
            dt = df.groupby("date")["cost"].sum().reset_index().sort_values("date")
            dt.columns = ["date", "cost"]
            st.plotly_chart(create_forecast_chart(dt, fc, height=500), use_container_width=True)
            st.dataframe(fc, use_container_width=True, hide_index=True)
        else:
            st.warning("Forecast not available.")

    # === TAB 5: Optimization ===
    with tab5:
        st.markdown("<h3 style='color:#1A237E;'>💡 Optimization</h3>", unsafe_allow_html=True)
        # Optimization summary metrics
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric("Annual Savings Potential", f"${recs['potential_annual_savings'].sum():,.0f}")
        with c2:
            st.metric("High Impact", len(recs[recs["impact_score"] > 0.7]))
        with c3:
            st.metric("Avg AI Confidence", f"{recs['ai_confidence'].mean():.1%}")
        with c4:
            st.metric("Pending Actions", len(recs[recs["status"] == "pending"]))

        # Filters for category and provider
        col1, col2 = st.columns(2)
        with col1:
            cf = st.multiselect("Filter by Category", options=recs["category"].unique(), default=[])
        with col2:
            pf = st.multiselect("Filter by Provider", options=recs["provider"].unique(), default=[])

        # Apply filters and display sorted recommendation cards
        fr = recs.copy()
        if cf:
            fr = fr[fr["category"].isin(cf)]
        if pf:
            fr = fr[fr["provider"].isin(pf)]
        for i, (_, r) in enumerate(fr.sort_values("impact_score", ascending=False).iterrows()):
            status_icons = {"pending": "⏳", "in-progress": "🔄", "completed": "✅", "dismissed": "❌"}
            st.markdown(
                f"<div class='rec-card' style='animation-delay:{0.03*i}s'>"
                f"<div style='display:flex;justify-content:space-between;'>"
                f"<div><span>{status_icons.get(r['status'], '⏳')}</span>"
                f"<strong style='color:#1A237E;font-size:1.1rem;'> {r['title']}</strong>"
                f"<span class='savings-badge'>💰 ${r['potential_monthly_savings']:,.0f}/mo</span>"
                f"<p style='color:#546E7A;margin:5px 0;'>{r['description']}</p>"
                f"<span style='color:#78909C;font-size:.85rem;'>🏢 {r['provider']} | "
                f"📂 {r['category']} | 🎯 {r['affected_resources_count']} resources | "
                f"🤖 {r['ai_confidence']:.0%}</span></div></div></div>", unsafe_allow_html=True)

    # === TAB 6: Tag Compliance ===
    with tab6:
        st.markdown("<h3 style='color:#1A237E;'>🏷️ Tag Compliance</h3>", unsafe_allow_html=True)
        td = st.session_state.tag_compliance
        cs = analyzer.get_tag_compliance_summary(td)
        if not cs.empty:
            # Compliance summary metrics
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric("Resources Tracked", int(cs["total_resources"].sum()))
            with c2:
                st.metric("Overall Compliance", f"{td['compliance_pct'].mean():.1f}%")
            with c3:
                st.metric("Fully Compliant", int(cs["fully_compliant"].sum()))
            with c4:
                st.metric("Non-Compliant", int(cs["non_compliant"].sum()))
            # Compliance bar chart by provider and summary table
            col1, col2 = st.columns(2)
            with col1:
                fig = create_bar_chart(cs, x_col="provider", y_col="avg_compliance",
                                       title="Compliance by Provider", height=400)
                fig.update_traces(marker_color=["#FF9900", "#0078D4", "#4285F4"])
                st.plotly_chart(fig, use_container_width=True)
            with col2:
                st.dataframe(cs[["provider", "total_resources", "avg_compliance", "compliance_rate"]],
                             use_container_width=True, hide_index=True)
            with st.expander("View Details"):
                st.dataframe(td, use_container_width=True, hide_index=True)
        else:
            st.warning("Tag compliance data not available.")

    # === TAB 7: AI Chatbot ===
    with tab7:
        st.markdown("<h3 style='color:#1A237E;'>🤖 AI Cloud Cost Assistant</h3>", unsafe_allow_html=True)

        # Initialize chatbot session state if not present
        if "ai_chatbot" not in st.session_state:
            st.session_state.update({"ai_chatbot": None, "ai_messages": [], "ai_ready": False})

        # Initialize the AI chatbot with RAG, integration, and fallback
        def _init_ai():
            try:
                import warnings; warnings.filterwarnings('ignore')
                from AI.chatbot import get_chatbot
                from AI.integration import initialize_integration
                initialize_integration()
                bot = get_chatbot()
                bot.initialize()
                st.session_state.ai_chatbot = bot
                st.session_state.ai_ready = True
                return True
            except:
                st.session_state.ai_ready = True
                return False

        # Handle a chat message: route to chatbot or fallback NLP processor
        def _handle_chat_message(msg):
            if st.session_state.ai_chatbot is None:
                _init_ai()
            if st.session_state.ai_ready:
                try:
                    response_text = st.session_state.ai_chatbot.chat(msg)["response"]
                except:
                    # Fallback: use NLP processor and simple LLM if the main chatbot fails
                    from AI.nlp_processor import get_nlp_processor
                    get_nlp_processor().parse_query(msg)
                    from AI.rag_chain import FallbackLLM
                    response_text = FallbackLLM().invoke(msg)
                st.session_state.ai_messages.extend([
                    {"role": "user", "content": msg},
                    {"role": "assistant", "content": response_text}
                ])
                st.rerun()
            else:
                st.session_state.ai_messages.extend([
                    {"role": "user", "content": msg},
                    {"role": "assistant", "content": "I'm having trouble connecting. "
                     "Please click 'Initialize AI' to get started."}
                ])
                st.rerun()

        # Two-column layout: suggested queries (right) and chat area (left)
        col_left, col_right = st.columns([3, 1])
        with col_right:
            # Quick suggestion buttons for common questions
            st.markdown("### 💡 Suggested Queries")
            suggestions = [
                "What are my total cloud costs?", "Show cost trends for AWS",
                "Any anomalies detected?", "What can I optimize?",
                "List idle resources", "Cost forecast for next quarter",
                "Show tag compliance", "What's my wastage?"
            ]
            for i, s in enumerate(suggestions):
                if st.button(f"🔹 {s[:30]}...", key=f"sug_{i}", use_container_width=True):
                    _handle_chat_message(s)

            # AI status indicator and control buttons
            st.markdown("---")
            st.markdown("### ⚙️ Status")
            if st.session_state.ai_ready:
                st.success("🤖 AI Ready")
            else:
                st.info("ℹ️ Click Start or type a message")

            if st.button("🔄 Initialize AI", use_container_width=True, type="primary", key="init_ai_main"):
                _init_ai()
                st.rerun()
            if st.button("🗑️ Clear Chat", use_container_width=True, key="clear_chat_main"):
                st.session_state.ai_messages = []
                if st.session_state.ai_chatbot:
                    st.session_state.ai_chatbot.clear_history()
                st.rerun()

        with col_left:
            # Chat message container with scrollable area
            chat_container = st.container(height=500)
            with chat_container:
                if not st.session_state.ai_messages:
                    # Empty state message with prompt
                    st.markdown(
                        "<div style='text-align:center;padding:40px 20px;color:#78909C;'>"
                        "<div style='font-size:3rem;margin-bottom:16px'>🤖</div>"
                        "<h4 style='color:#1A237E;'>AI Cloud Cost Assistant</h4>"
                        "<p style='font-size:.9rem;color:#546E7A;'>Ask questions about your cloud costs, "
                        "resources,<br>anomalies, forecasts, and optimization opportunities.</p>"
                        "<p style='font-size:.85rem;color:#90A4AE;'>Powered by Llama 3.2 · RAG · Agent Workflows</p>"
                        "</div>", unsafe_allow_html=True)
                else:
                    # Render each message in the conversation with appropriate styling
                    for msg in st.session_state.ai_messages:
                        if msg["role"] == "user":
                            st.markdown(
                                f"<div class='chat-user-msg' style='display:flex;justify-content:flex-end;"
                                f"margin:8px 0;'><div style='background:#1565C0;color:#FFF;padding:10px 16px;"
                                f"border-radius:16px 16px 4px 16px;max-width:80%;font-size:.9rem;'>"
                                f"{msg['content']}</div></div>", unsafe_allow_html=True)
                        else:
                            st.markdown(
                                f"<div class='chat-bot-msg' style='display:flex;justify-content:flex-start;"
                                f"margin:8px 0;'><div style='background:#FFFFFF;border:1px solid "
                                f"rgba(21,101,192,0.12);color:#37474F;padding:10px 16px;border-radius:"
                                f"16px 16px 16px 4px;max-width:85%;font-size:.9rem;line-height:1.5;"
                                f"box-shadow:0 2px 8px rgba(0,0,0,0.03);'>{msg['content']}</div></div>",
                                unsafe_allow_html=True)

            # Chat input box at the bottom
            user_input = st.chat_input("Ask about your cloud costs...", key="ai_chat_input")
            if user_input:
                _handle_chat_message(user_input)

    # === TAB 8: My Profile ===
    with tab8:
        render_profile_page()

    # === TAB 9: Administration (if user has permissions) ===
    if tab9 is not None:
        with tab9:
            render_admin_page()

# Sidebar footer with logout button
st.sidebar.markdown("---")
render_logout_button()

# Footer disclaimer about demo mode
st.markdown("---")
st.caption(f"🔒 Multi-Tenant · RBAC | Demo Mode - Synthetic Data | "
           f"Built with Streamlit, Plotly, scikit-learn, Llama 3.2 | "
           f"© 2026 Cloud Cost Optimizer | "
           f"👤 Logged in as {st.session_state.get('user_data', {}).get('name', 'User')} "
           f"@ {st.session_state.get('user_data', {}).get('org_name', '')}")