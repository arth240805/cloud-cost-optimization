# Import Streamlit for UI rendering, pandas/numpy for data manipulation, and datetime for date operations
import streamlit as st, pandas as pd, numpy as np
from datetime import datetime, timedelta
import sys, os, warnings; warnings.filterwarnings('ignore')

# Add the project root to the Python path so module imports resolve correctly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import project modules: data loader, cost analyzer, visualizations, auth, and profile
from app.data_loader import parse_uploaded_data, generate_sample_template
from app.data_generator import generate_resource_inventory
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
:root{--bg-app:linear-gradient(135deg,#BBDEFB,#E3F2FD,#E8EAF6);--accent:#1565C0;--accent-dark:#0D47A1;--accent-rgb:21,101,192;--card-bg-gradient:linear-gradient(135deg,rgba(255,255,255,0.95),rgba(255,255,255,0.85));--card-bg-solid:#FFFFFF;--card-border:rgba(21,101,192,0.08);--card-shadow:rgba(21,101,192,0.06);--card-shadow-hover:rgba(21,101,192,0.12);--shimmer-color:rgba(21,101,192,0.03);--success-gradient:linear-gradient(135deg,#43A047,#2E7D32);--cloud-bg:rgba(21,101,192,0.08);--text-hero:#546E7A;--text-primary:#1A237E;--text-secondary:#78909C;--text-feature-label:#546E7A;--text-main-header:#1A237E;--text-metric-value:#1A237E;--text-metric-label:#1565C0;--text-metric-subtext:#78909C;--text-provider-sub:#78909C;--provider-card-bg:linear-gradient(135deg,rgba(255,255,255,0.95),rgba(255,255,255,0.85));--provider-card-border:rgba(21,101,192,0.08);--provider-card-shadow:rgba(21,101,192,0.06);--provider-card-shadow-hover:rgba(21,101,192,0.12);--badge-bg:rgba(21,101,192,0.06);--badge-bg-hover:rgba(21,101,192,0.1);--badge-border:rgba(21,101,192,0.15);--badge-text:#1565C0;--divider-color:rgba(21,101,192,0.15);--feature-bg:rgba(255,255,255,0.8);--feature-bg-hover:#FFFFFF;--feature-border:rgba(21,101,192,0.06);--button-shadow-hover:rgba(21,101,192,0.15);--table-row-hover:rgba(21,101,192,0.04);--progress-bg:linear-gradient(90deg,#1565C0,#0D47A1);--sidebar-org-color:#78909C}
.stApp{background:var(--bg-app);background-size:400% 400%;animation:gradientShift 30s ease infinite}
@keyframes gradientShift{0%{background-position:0% 50%}25%{background-position:100% 0%}50%{background-position:100% 100%}75%{background-position:0% 100%}100%{background-position:0% 50%}}
.cloud-particle{position:fixed;width:60px;height:24px;background:var(--cloud-bg);border-radius:50px;pointer-events:none;z-index:0;animation:floatCloud linear infinite;opacity:0}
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
.metric-card{animation:slideUpFade 0.6s ease-out both;background:var(--card-bg-gradient);-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px);border-radius:16px;padding:24px;border:1px solid var(--card-border);box-shadow:0 8px 32px var(--card-shadow);transition:transform 0.3s cubic-bezier(0.34,1.56,0.64,1),box-shadow 0.3s ease;position:relative;overflow:hidden}
.metric-card:hover{transform:translateY(-4px) scale(1.02);box-shadow:0 16px 48px var(--card-shadow-hover)}
.metric-card:nth-child(1){animation-delay:0.05s}.metric-card:nth-child(2){animation-delay:0.10s}.metric-card:nth-child(3){animation-delay:0.15s}.metric-card:nth-child(4){animation-delay:0.20s}.metric-card:nth-child(5){animation-delay:0.25s}
.metric-card::after{content:'';position:absolute;top:0;left:-100%;width:60%;height:100%;background:linear-gradient(90deg,transparent,var(--shimmer-color),transparent);animation:shimmer 3s ease-in-out infinite;pointer-events:none}
@keyframes shimmer{0%{left:-100%}50%{left:200%}100%{left:200%}}
.savings-badge{display:inline-block;background:var(--success-gradient);color:#fff;padding:4px 12px;border-radius:20px;font-size:.75rem;font-weight:700;white-space:nowrap;animation:pulseGlow 2s ease-in-out infinite}
@keyframes pulseGlow{0%,100%{box-shadow:0 0 0 0 rgba(46,125,50,0.4)}50%{box-shadow:0 0 0 8px rgba(46,125,50,0)}}
.hero{text-align:center;padding:40px 20px 10px;animation:heroFadeIn 0.8s ease-out both}
@keyframes heroFadeIn{from{opacity:0;transform:scale(0.95)}to{opacity:1;transform:scale(1)}}
.hero h1{font-size:3.2rem;font-weight:800;background:linear-gradient(135deg,var(--accent),var(--accent-dark),#1B5E20,var(--accent));background-size:300% 300%;-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:8px;letter-spacing:-1.5px;animation:heroGradient 4s ease infinite}
@keyframes heroGradient{0%{background-position:0% 50%}50%{background-position:100% 50%}100%{background-position:0% 50%}}
.hero p{color:var(--text-hero);font-size:1.15rem;font-weight:400;max-width:600px;margin:0 auto 28px;line-height:1.6}
.hero .ml-badge{display:inline-block;background:var(--badge-bg);border:1px solid var(--badge-border);padding:6px 16px;border-radius:20px;font-size:.8rem;color:var(--badge-text);font-weight:600;margin:4px 6px;transition:all 0.3s cubic-bezier(0.34,1.56,0.64,1);animation:badgePop 0.5s ease-out both}
.hero .ml-badge:hover{transform:scale(1.08);background:var(--badge-bg-hover);box-shadow:0 4px 16px rgba(var(--accent-rgb),0.15)}
.ml-badge:nth-child(1){animation-delay:0.1s}.ml-badge:nth-child(2){animation-delay:0.2s}.ml-badge:nth-child(3){animation-delay:0.3s}.ml-badge:nth-child(4){animation-delay:0.4s}.ml-badge:nth-child(5){animation-delay:0.5s}
@keyframes badgePop{from{opacity:0;transform:scale(0.5)}to{opacity:1;transform:scale(1)}}
.provider-card{background:var(--provider-card-bg);border-radius:16px;padding:24px;border:1px solid var(--provider-card-border);text-align:center;transition:transform 0.4s cubic-bezier(0.34,1.56,0.64,1),box-shadow 0.4s ease;cursor:default;box-shadow:0 4px 16px var(--provider-card-shadow);animation:cardSlideUp 0.6s ease-out both}
.provider-card:nth-child(1){animation-delay:0.1s}.provider-card:nth-child(2){animation-delay:0.2s}.provider-card:nth-child(3){animation-delay:0.3s}
.provider-card:hover{transform:translateY(-8px) scale(1.03);box-shadow:0 20px 60px var(--provider-card-shadow-hover)}
@keyframes cardSlideUp{from{opacity:0;transform:translateY(30px)}to{opacity:1;transform:translateY(0)}}
.provider-card .icon{font-size:3rem;margin-bottom:8px;display:inline-block;animation:iconBounce 2s ease-in-out infinite}
@keyframes iconBounce{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
.provider-card:nth-child(2) .icon{animation-delay:0.3s}.provider-card:nth-child(3) .icon{animation-delay:0.6s}
.provider-card .name{font-size:1.6rem;font-weight:700;margin-bottom:4px}.provider-card .sub{font-size:.8rem;color:var(--text-provider-sub)}
.feature-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:24px 0}
.feature-item{background:var(--feature-bg);border:1px solid var(--feature-border);border-radius:12px;padding:16px;text-align:center;transition:all 0.3s cubic-bezier(0.34,1.56,0.64,1);box-shadow:0 2px 8px rgba(0,0,0,0.03);animation:cardSlideUp 0.4s ease-out both}
.feature-item:hover{background:var(--feature-bg-hover);transform:translateY(-4px) scale(1.04);box-shadow:0 8px 24px rgba(var(--accent-rgb),0.1)}
.feature-item .emoji{font-size:1.8rem;margin-bottom:6px;display:inline-block;transition:transform 0.3s ease}
.feature-item:hover .emoji{animation:emojiWiggle 0.5s ease}
@keyframes emojiWiggle{0%,100%{transform:rotate(0deg)}25%{transform:rotate(-10deg)}75%{transform:rotate(10deg)}}
.feature-item .label{color:var(--text-feature-label);font-size:.85rem;font-weight:500}
.main-header{font-size:2.5rem;font-weight:800;color:var(--text-main-header);letter-spacing:-1px;animation:slideUpFade 0.5s ease-out both}
.divider{height:2px;background:linear-gradient(90deg,transparent,var(--divider-color),transparent);margin:8px 0 24px}
.metric-value{font-size:2rem;font-weight:800;color:var(--text-metric-value);display:inline-block}
.metric-label{font-size:.85rem;color:var(--text-metric-label);font-weight:600;text-transform:uppercase;letter-spacing:.5px}
.metric-subtext{font-size:.8rem;color:var(--text-metric-subtext)}
.rec-card{animation:slideUpFade 0.5s ease-out both;background:var(--card-bg-solid);border-radius:8px;padding:15px;margin-bottom:10px;border:1px solid var(--card-border);box-shadow:0 2px 8px rgba(0,0,0,0.03);transition:transform 0.3s cubic-bezier(0.34,1.56,0.64,1),box-shadow 0.3s ease}
.rec-card:hover{transform:translateY(-2px) scale(1.01);box-shadow:0 8px 24px rgba(0,0,0,0.06)}
@keyframes messageSlideIn{from{opacity:0;transform:translateY(10px) scale(0.97)}to{opacity:1;transform:translateY(0) scale(1)}}
.chat-user-msg,.chat-bot-msg{animation:messageSlideIn 0.35s ease-out both}
.stTabs [data-baseweb="tab-panel"]{animation:fadeIn 0.4s ease-out}
@keyframes fadeIn{from{opacity:0}to{opacity:1}}
section[data-testid="stSidebar"]{animation:slideInLeft 0.5s ease-out}
@keyframes slideInLeft{from{opacity:0;transform:translateX(-20px)}to{opacity:1;transform:translateX(0)}}
.stButton>button{transition:transform 0.2s cubic-bezier(0.34,1.56,0.64,1),box-shadow 0.2s ease}
.stButton>button:hover{transform:translateY(-2px) scale(1.02);box-shadow:0 8px 24px var(--button-shadow-hover)}
.stButton>button:active{transform:scale(0.97)}
.streamlit-expanderContent{animation:fadeIn 0.3s ease-out}
[data-testid="stDataFrame"] tbody tr{transition:background 0.2s ease}
[data-testid="stDataFrame"] tbody tr:hover{background:var(--table-row-hover)}
.stProgress>div>div{background:var(--progress-bg);background-size:200% 100%;animation:progressGradient 2s ease infinite}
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
        "animate_metrics": False,
        "uploaded_data": None,       # Raw uploaded DataFrame
        "upload_result": None,       # Result from parse_uploaded_data
        "uploaded_filename": None,   # Name of uploaded file
    })

# If not authenticated, show the login page and stop further execution
if not st.session_state.get("authenticated", False):
    render_login_page()
    st.stop()

# --- SIDEBAR ---
with st.sidebar:
    # App logo and title in the sidebar header
    st.markdown(f"<h2 style='color:#1565C0;'>☁️ Cloud Cost<br>Optimizer</h2>", unsafe_allow_html=True)
    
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
        f"<span style='font-size:0.85rem;color:var(--sidebar-org-color);font-weight:600;'>🏢 {org_name}</span><br>"
        f"<span style='display:inline-block;background:{r_color}18;color:{r_color};"
        f"padding:1px 8px;border-radius:10px;font-size:0.7rem;font-weight:600;'>{r_display}</span>"
        f"</div>", unsafe_allow_html=True
    )
    
    
    st.markdown("---")
    st.markdown("### 📂 Upload Your Data")

    # Upload file widget
    uploaded_file = st.file_uploader(
        "Upload CSV, Excel, JSON, or Parquet",
        type=["csv", "xlsx", "xls", "json", "parquet", "pq"],
        key="data_uploader"
    )
    # Download sample template link
    template_csv = generate_sample_template()
    st.download_button(
        "📄 Download Sample Template",
        data=template_csv,
        file_name="cloud_cost_template.csv",
        mime="text/csv",
        use_container_width=True,
        key="download_template"
    )
    
    if uploaded_file is not None:
        with st.spinner(f"📂 Processing {uploaded_file.name}..."):
            result = parse_uploaded_data(uploaded_file)
            st.session_state.upload_result = result
            st.session_state.uploaded_filename = uploaded_file.name
        
        if result["success"]:
            st.success(f"Loaded {len(result['df']):,} records from {uploaded_file.name}")
            # Show detected column mapping
            with st.expander("🔍 Column Mapping Detected", expanded=False):
                map_html = "<table style='width:100%;font-size:0.85rem;'>"
                map_html += "<tr><th>Expected Field</th><th>Mapped Column</th></tr>"
                for expected, actual in result["column_map"].items():
                    if actual:
                        map_html += f"<tr><td>{expected}</td><td style='color:#2E7D32;'>[OK] {actual}</td></tr>"
                for req in ["date", "provider", "cost"]:
                    if result["column_map"].get(req) is None:
                        map_html += f"<tr><td>{req}</td><td style='color:#D32F2F;'>[X] Not found</td></tr>"
                map_html += "</table>"
                st.markdown(map_html, unsafe_allow_html=True)
            
            # Show preview
            with st.expander("Preview (First 5 Rows)", expanded=False):
                st.dataframe(result["preview"], use_container_width=True)
            
            # Use this data button
            if st.button("📊 Use This Data for Dashboard", use_container_width=True, type="primary", key="use_uploaded"):
                # Store the uploaded cost data
                st.session_state.uploaded_data = result["df"]
                st.session_state.daily_costs = result["df"]
                
                # Build resource inventory from uploaded data or generate matching one
                df_uploaded = result["df"]
                resource_cols = ["cpu_utilization_pct", "memory_utilization_pct", "resource_id",
                                 "monthly_cost", "provider", "service", "region",
                                 "environment", "department"]
                has_resource_cols = all(c in df_uploaded.columns for c in ["cpu_utilization_pct", "memory_utilization_pct"])
                
                if has_resource_cols:
                    # Only select columns that actually exist in the uploaded data
                    existing_cols = [c for c in resource_cols if c in df_uploaded.columns]
                    resource_df = df_uploaded[existing_cols].copy()
                    # Deduplicate by resource_id if available
                    if "resource_id" in resource_df.columns:
                        resource_df = resource_df.drop_duplicates(subset=["resource_id"])
                    else:
                        resource_df = resource_df.drop_duplicates()
                    # Fill in any missing resource columns with defaults
                    for c in ["resource_id", "monthly_cost", "region", "environment", "department"]:
                        if c not in resource_df.columns:
                            if c == "resource_id":
                                resource_df[c] = [f"res-{i}" for i in range(len(resource_df))]
                            elif c == "monthly_cost":
                                resource_df[c] = df_uploaded.groupby("provider")["cost"].mean().mean() if "cost" in df_uploaded.columns else 100.0
                            elif c == "region":
                                resource_df[c] = "Unspecified"
                            elif c == "environment":
                                resource_df[c] = "Production"
                            elif c == "department":
                                resource_df[c] = "Engineering"
                else:
                    # Generate synthetic resource inventory matching the providers in uploaded data
                    resource_df = generate_resource_inventory()
                    uploaded_providers = df_uploaded["provider"].unique()
                    resource_df = resource_df[resource_df["provider"].isin(uploaded_providers)]
                
                st.session_state.resources = resource_df
                
                # Build analyzer and run analysis
                with st.spinner("🔄 Analyzing data..."):
                    st.session_state.analyzer = CostAnalyzer(result["df"], resource_df=resource_df)
                    st.session_state.forecast_data = st.session_state.analyzer.forecast_monthly_costs(periods=6)
                    st.session_state.anomaly_data = st.session_state.analyzer.detect_cost_anomalies_isolation_forest()
                    st.session_state.data_loaded = st.session_state.initialized = st.session_state.animate_metrics = True
                    st.session_state.uploaded_filename = uploaded_file.name
                st.rerun()
        else:
            st.error(f"Failed to load file: {uploaded_file.name}")
            for err in result["errors"]:
                st.error(f"  - {err}")
            if result["warnings"]:
                for w in result["warnings"]:
                    st.warning(f"  - {w}")

    st.markdown("---")

    # Display quick stats sidebar metrics once data is loaded
    if st.session_state.data_loaded:
        st.markdown("### Quick Stats")
        total = st.session_state.daily_costs["cost"].sum()
        monthly = st.session_state.daily_costs[
            st.session_state.daily_costs["date"] >= datetime.now() - timedelta(days=30)
        ]["cost"].sum()
        st.metric("Total Annual Spend", f"${total:,.0f}", f"${monthly:,.0f}/month")
        st.metric("Active Resources", f"{len(st.session_state.daily_costs):,}",
                  f"Across {st.session_state.daily_costs['provider'].nunique()} clouds")

    # Filters section: provider multi-select and date range picker
    st.markdown("---")
    st.markdown("### Filters")
    if st.session_state.data_loaded:
        # Use dynamic provider list from actual data
        available_providers = sorted(st.session_state.daily_costs["provider"].unique().tolist())
        sp = st.multiselect("Cloud Providers", options=available_providers, default=available_providers)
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

# If data hasn't been loaded yet, show the hero/landing page with upload prompt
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
    <p style='color:var(--text-secondary);font-size:.95rem;font-weight:400'>Upload your cloud cost data using the sidebar to get started</p>
    </div></div>""", unsafe_allow_html=True)

# If data IS loaded, render the full interactive dashboard
else:
    # Reference filtered data, resources, analyzer, and recommendations from session state
    df = st.session_state.filtered_df
    analyzer = st.session_state.analyzer

    # Dashboard header with timestamp and data range info
    st.markdown(f"<p class='main-header'>☁️ Cloud Cost Dashboard</p>", unsafe_allow_html=True)
    st.caption(f"Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | "
               f"Data Range: {df['date'].min().strftime('%b %d, %Y')} - "
               f"{df['date'].max().strftime('%b %d, %Y')} | Total Records: {len(df):,}")

    # Calculate total spend and average daily cost for metric cards
    total = df["cost"].sum()
    avg_daily = df.groupby("date")["cost"].sum().mean()

    # Five KPI metric cards: Total Spend, Monthly Run Rate, Cloud Services, Avg Daily, Records
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.markdown(f"<div class='metric-card'><div class='metric-label'>Total Spend</div>"
                    f"<div class='metric-value'>${total:,.0f}</div>"
                    f"<div class='metric-subtext'>↑ {total/365:,.0f}/day avg</div></div>",
                    unsafe_allow_html=True)
    with c2:
        st.markdown(f"<div class='metric-card'><div class='metric-label'>Monthly Run Rate</div>"
                    f"<div class='metric-value'>${avg_daily*30:,.0f}</div>"
                    f"<div class='metric-subtext'>${avg_daily:,.0f}/day avg</div></div>",
                    unsafe_allow_html=True)
    with c3:
        st.markdown(f"<div class='metric-card'><div class='metric-label'>Cloud Services</div>"
                    f"<div class='metric-value'>{df['service'].nunique()}</div>"
                    f"<div class='metric-subtext'>Across {df['provider'].nunique()} providers</div></div>",
                    unsafe_allow_html=True)
    with c4:
        st.markdown(f"<div class='metric-card'><div class='metric-label'>Avg Daily Cost</div>"
                    f"<div class='metric-value'>${avg_daily:,.0f}</div>"
                    f"<div class='metric-subtext'>Per day average</div></div>",
                    unsafe_allow_html=True)
    with c5:
        st.markdown(f"<div class='metric-card'><div class='metric-label'>Records</div>"
                    f"<div class='metric-value'>{len(df):,}</div>"
                    f"<div class='metric-subtext'>Data points</div></div>",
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
            st.plotly_chart(create_cost_trend(ctd, height=450), use_container_width=True, key="cost_trend")
            st.caption("📈 Daily Cost Trend · Line Chart")
            # Animated cumulative cost trend (play button to see daily evolution)
            with st.expander("🎬 Animated Cost Trend (Play to see daily evolution)"):
                st.plotly_chart(create_animated_cost_trend(ctd, height=500), use_container_width=True, key="animated_cost_trend")
                st.caption("🎬 Animated Cost Trend · Animated Bar Chart")
        with col2:
            # Donut chart showing cost distribution by provider
            st.plotly_chart(
                create_cost_breakdown_pie(df.groupby("provider")["cost"].sum().reset_index(), height=450),
                use_container_width=True, key="cost_breakdown_pie"
            )
            st.caption("🥧 Cost Distribution by Provider · Donut Chart")

        # Multi-cloud monthly comparison and environment breakdown
        col1, col2 = st.columns(2)
        with col1:
            st.plotly_chart(create_multi_cloud_comparison(df, height=400), use_container_width=True, key="multi_cloud_comparison")
            st.caption("📊 Multi-Cloud Monthly Comparison · Grouped Bar Chart")
        with col2:
            st.plotly_chart(create_environment_cost_chart(df, height=400), use_container_width=True, key="environment_cost")
            st.caption("🏗️ Cost by Environment · Stacked Bar Chart")

        # Top 10 most expensive services (horizontal bar) and service clustering
        col1, col2 = st.columns([3, 2])
        with col1:
            top_services = df.groupby(["provider", "service"])["cost"].sum().nlargest(10).reset_index()
            st.plotly_chart(
                create_bar_chart(top_services, x_col="service", y_col="cost",
                                 color_col="provider", title="Top 10 Expensive Services",
                                 height=400, o="h"),
                use_container_width=True, key="top_services_bar"
            )
            st.caption("🏆 Top 10 Expensive Services · Horizontal Bar Chart")
        with col2:
            cd = analyzer.cluster_services_for_optimization()
            if not cd.empty:
                st.plotly_chart(create_service_cluster_chart(cd, height=400), use_container_width=True, key="service_cluster")
                st.caption("🔬 Service Clustering · Scatter Plot")

        # Expandable raw data table and animated bar race
        with st.expander("📋 View Cost Data"):
            st.dataframe(
                df.groupby(["date", "provider", "service"]).agg(
                    total_cost=("cost", "sum"), usage=("usage_quantity", "sum")
                ).reset_index().sort_values("date", ascending=False).head(100),
                use_container_width=True, hide_index=True
            )
            with st.expander("🎬 Animated Bar Race (Month-by-month)"):
                st.plotly_chart(create_animated_bar_race(df, height=500), use_container_width=True, key="animated_bar_race")
                st.caption("🏁 Monthly Cost Bar Race · Animated Bar Race")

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
                                use_container_width=True, key="savings_waterfall_ai")
            st.caption("💰 Savings Waterfall · Waterfall Chart")
            # Resource utilization scatter plot (CPU vs Memory)
            st.markdown("### 📊 Utilization")
            st.plotly_chart(create_utilization_scatter(df, height=400), use_container_width=True, key="utilization_scatter")
            st.caption("📊 Resource Utilization · Scatter Plot")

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
        st.markdown("<h3 style='color:var(--text-primary);'>📡 Cost Anomaly Detection</h3>", unsafe_allow_html=True)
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
            st.plotly_chart(create_anomaly_chart(ad, height=500), use_container_width=True, key="anomaly_chart")
            st.caption("🚨 Cost Anomaly Detection · Combined Scatter & Line")
        else:
            st.warning("Load data first.")

    # === TAB 4: Forecasting ===
    with tab4:
        st.markdown("<h3 style='color:var(--text-primary);'>🔮 Cost Forecasting</h3>", unsafe_allow_html=True)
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
            st.plotly_chart(create_forecast_chart(dt, fc, height=500), use_container_width=True, key="forecast_chart")
            st.caption("🔮 Cost Forecast · Combined Line & Bar Chart")
            st.dataframe(fc, use_container_width=True, hide_index=True)
        else:
            st.warning("Forecast not available.")

    # === TAB 5: Optimization ===
    with tab5:
        st.markdown("<h3 style='color:var(--text-primary);'>💡 Optimization</h3>", unsafe_allow_html=True)
        # Analyze cost wastage from idle/over-provisioned resources
        wa = analyzer.get_wastage_analysis()
        if not wa.empty:
            c1, c2, c3 = st.columns(3)
            with c1:
                st.metric("Total Monthly Waste", f"${wa['monthly_wastage'].sum():,.0f}")
            with c2:
                st.metric("Annual Waste", f"${wa['annual_wastage'].sum():,.0f}")
            with c3:
                st.metric("Waste Resources", len(wa))
            with st.expander("View Waste Details"):
                st.dataframe(wa, use_container_width=True, hide_index=True)
        else:
            st.info("Upload cost data with resource utilization metrics to see optimization recommendations.")

        # Rightsizing recommendations
        rr = analyzer.get_rightsizing_recommendations()
        if not rr.empty:
            st.markdown("### 🎯 Rightsizing Recommendations")
            for i, (_, r) in enumerate(rr.head(10).iterrows()):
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
            st.info("Upload resource utilization data to get rightsizing recommendations.")

        # Savings potential
        sb = analyzer.estimate_savings_potential()
        if sb["breakdown"]:
            st.markdown("### 💰 Savings Breakdown")
            st.plotly_chart(create_savings_waterfall(sb["breakdown"], height=400),
                            use_container_width=True, key="savings_waterfall_optimization")
            st.caption("💰 Savings Waterfall · Waterfall Chart")
            st.metric("Total Monthly Savings Potential", f"${sb['monthly_savings']:,.0f}")
            st.metric("Total Annual Savings Potential", f"${sb['annual_savings']:,.0f}")

    # === TAB 6: Tag Compliance ===
    with tab6:
        st.markdown("<h3 style='color:var(--text-primary);'>🏷️ Tag Compliance</h3>", unsafe_allow_html=True)
        st.info("Upload cost data with tag metadata to view compliance analysis. "
                "Required columns include tags such as cost_center, environment, department, owner, or project.")
        # Try to derive tag compliance from uploaded data if it has tag-related columns
        tag_cols = [c for c in df.columns if c.startswith("tag_") or c in ("cost_center", "environment", "department", "owner", "project")]
        if tag_cols:
            st.success(f"Found {len(tag_cols)} tag-related columns in your data")
            with st.expander("Tag Columns Found"):
                st.write(tag_cols)
        else:
            st.caption("Tag columns not detected in the current dataset. Add tag metadata for compliance tracking.")

    # === TAB 7: AI Chatbot ===
    with tab7:
        st.markdown("<h3 style='color:var(--text-primary);'>🤖 AI Cloud Cost Assistant</h3>", unsafe_allow_html=True)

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

# Footer disclaimer
st.markdown("---")
st.caption(f"🔒 Multi-Tenant · RBAC | "
           f"Built with Streamlit, Plotly, scikit-learn, Llama 3.2 | "
           f"© 2026 Cloud Cost Optimizer | "
           f"👤 Logged in as {st.session_state.get('user_data', {}).get('name', 'User')} "
           f"@ {st.session_state.get('user_data', {}).get('org_name', '')}")