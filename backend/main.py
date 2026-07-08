# Import system modules for path management and FastAPI for REST API creation
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from typing import Optional
from fastapi import FastAPI, Query, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import hashlib

# Import project data generators and the CostAnalyzer for analysis
from app.data_generator import generate_daily_costs, generate_resource_inventory, generate_optimization_recommendations, generate_tag_compliance_data
from app.cost_analyzer import CostAnalyzer
from database.repository import CostRepository
from database.connection import init_db
from database.seed import seed_database

# Initialize database and seed if needed
init_db()
repo = CostRepository()
if repo.session.query(type(repo).__module__ + ".Organization").count() == 0:
    seed_database()

# Initialize the analyzer with 365 days of synthetic data and resource inventory
_a = CostAnalyzer(generate_daily_costs(365), generate_resource_inventory())
_c = _a.daily_costs  # Daily cost records
_r = _a.resources     # Resource inventory

# Create FastAPI application with CORS enabled for all origins
app = FastAPI(title="Cloud Cost Optimizer API", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
print(f"[API] Ready - {len(_c)} cost records, {len(_r)} resources")


# Helper: get user from auth header
def _get_user_from_header(authorization: str = Header(None)):
    """Extract user from Basic auth header. Returns (user, org_id) or raises 401."""
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header required")
    try:
        # Basic auth: base64 encoded email:password
        import base64
        scheme, _, credentials = authorization.partition(" ")
        if scheme.lower() != "basic":
            raise ValueError("Only Basic auth supported")
        decoded = base64.b64decode(credentials).decode("utf-8")
        email, _, password = decoded.partition(":")
        user = repo.get_user_by_email(email)
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        pw_hash = hashlib.sha256(password.encode()).hexdigest()
        if user.password_hash != pw_hash:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        if not user.is_active:
            raise HTTPException(status_code=403, detail="Account deactivated")
        return user, user.org_id
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid authorization header")


# GET /costs/summary - Return high-level cost summary metrics
@app.get("/costs/summary")
def get_summary(authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    s = _a.estimate_savings_potential()
    ad = _a.detect_cost_anomalies_isolation_forest()
    return {
        "organization": user.org.name if hasattr(user, 'org') else "",
        "user": user.name,
        "role": user.role,
        "total_annual": round(_c["cost"].sum(), 2),
        "monthly_run_rate": round(_c[_c["date"] >= _c["date"].max() - pd.Timedelta(days=30)]["cost"].sum(), 2),
        "avg_daily": round(_c.groupby("date")["cost"].sum().mean(), 2),
        "num_services": int(_c["service"].nunique()),
        "num_providers": int(_c["provider"].nunique()),
        "num_resources": len(_r),
        "savings_annual": s["annual_savings"],
        "savings_monthly": s["monthly_savings"],
        "anomaly_count": int(ad["is_anomaly"].sum())
    }


# GET /costs/trend - Return daily cost trend data with optional provider filter and date range
@app.get("/costs/trend")
def get_trend(provider: Optional[str] = None, days: int = Query(365, le=365), authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    df = _c.copy()
    if provider:
        df = df[df["provider"] == provider]
    cut = df["date"].max() - pd.Timedelta(days=days)
    return df[df["date"] >= cut].groupby(["date", "provider"])["cost"].sum().reset_index().to_dict("records")


# GET /costs/by-provider - Return total cost aggregated by cloud provider
@app.get("/costs/by-provider")
def by_provider(authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    return _c.groupby("provider").agg(
        total_cost=("cost", "sum"), records=("cost", "count")
    ).reset_index().to_dict("records")


# GET /costs/top-services - Return the top N most expensive services across all providers
@app.get("/costs/top-services")
def top_services(limit: int = 10, authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    return _c.groupby(["provider", "service"])["cost"].sum().nlargest(limit).reset_index().to_dict("records")


# GET /costs/{provider}/breakdown - Return detailed cost breakdown for a specific provider
@app.get("/costs/{provider}/breakdown")
def provider_breakdown(provider: str, days: int = 30, authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    cut = _c["date"].max() - pd.Timedelta(days=days)
    df = _c[(_c["provider"] == provider) & (_c["date"] >= cut)]
    return {
        "provider": provider,
        "total": round(df["cost"].sum(), 2),
        "by_service": df.groupby("service")["cost"].sum().round(2).to_dict(),
        "by_env": df.groupby("environment")["cost"].sum().round(2).to_dict()
    }


# GET /resources - List all resources with optional status filter
@app.get("/resources")
def list_resources(status: Optional[str] = None, authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    df = _r.copy()
    if status:
        df = df[df["status"] == status]
    return df.to_dict("records")


# GET /resources/idle - Return resources with CPU utilization below the specified threshold
@app.get("/resources/idle")
def idle_resources(cpu: float = 5.0, authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    return _r[_r["cpu_utilization_pct"] < cpu].sort_values("monthly_cost", ascending=False).to_dict("records")


# GET /resources/wastage - Return cost wastage analysis (idle + over-provisioned resources)
@app.get("/resources/wastage")
def wastage(authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    return _a.get_wastage_analysis().to_dict("records")


# GET /resources/rightsizing - Return rightsizing recommendations
@app.get("/resources/rightsizing")
def rightsizing(authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    return _a.get_rightsizing_recommendations().to_dict("records")


# GET /resources/utilization - Return average CPU and memory utilization stats
@app.get("/resources/utilization")
def utilization(authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    return {
        "avg_cpu": round(_r["cpu_utilization_pct"].mean(), 1),
        "avg_memory": round(_r["memory_utilization_pct"].mean(), 1),
        "by_provider": _r.groupby("provider").agg(
            avg_cpu=("cpu_utilization_pct", "mean"),
            avg_mem=("memory_utilization_pct", "mean"),
            count=("resource_id", "count")
        ).round(1).to_dict("index")
    }


# GET /anomalies - Return anomaly detection results with summary stats
@app.get("/anomalies")
def get_anomalies(authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    df = _a.detect_cost_anomalies_isolation_forest()
    return {
        "total": len(df),
        "count": int(df["is_anomaly"].sum()),
        "rate": round(float(df["is_anomaly"].sum() / len(df) * 100), 1),
        "records": df.to_dict("records")
    }


# GET /forecast - Return monthly cost forecast for the specified number of months
@app.get("/forecast")
def get_forecast(months: int = 6, authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    df = _a.forecast_monthly_costs(periods=months)
    return {
        "total": round(df["predicted_cost"].sum(), 2),
        "avg": round(df["predicted_cost"].mean(), 2),
        "records": df.to_dict("records")
    }


# GET /recommendations - Return optimization recommendations with optional category/status filters
@app.get("/recommendations")
def list_recs(category: Optional[str] = None, status: Optional[str] = None, authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    df = generate_optimization_recommendations()
    if category:
        df = df[df["category"] == category]
    if status:
        df = df[df["status"] == status]
    return df.sort_values("impact_score", ascending=False).to_dict("records")


# GET /recommendations/savings-summary - Return aggregated savings potential summary
@app.get("/recommendations/savings-summary")
def savings_summary(authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    recs = generate_optimization_recommendations()
    return {
        "total_monthly": round(recs["potential_monthly_savings"].sum(), 2),
        "total_annual": round(recs["potential_annual_savings"].sum(), 2),
        "avg_confidence": round(recs["ai_confidence"].mean(), 3),
        "by_category": recs.groupby("category").agg(
            monthly=("potential_monthly_savings", "sum"), count=("title", "count")
        ).round(2).to_dict("index")
    }


# GET /tag-compliance - Return tag compliance data with overall percentage and provider breakdown
@app.get("/tag-compliance")
def tag_compliance(authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    df = generate_tag_compliance_data()
    return {
        "overall_pct": round(df["compliance_pct"].mean(), 1),
        "by_provider": _a.get_tag_compliance_summary(df).to_dict("records"),
        "records": df.to_dict("records")
    }


# GET /dashboard - Return a comprehensive dashboard payload with all data in one request
@app.get("/dashboard")
def full_dashboard(authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    s = _a.estimate_savings_potential()
    tags = generate_tag_compliance_data()
    ad = _a.detect_cost_anomalies_isolation_forest()
    fc = _a.forecast_monthly_costs()
    return {
        "organization": user.org.name if hasattr(user, 'org') else "",
        "user": user.name,
        "role": user.role,
        "daily_costs": _c.head(200).to_dict("records"),
        "resources": _r.to_dict("records"),
        "recommendations": generate_optimization_recommendations().to_dict("records"),
        "tag_compliance": tags.to_dict("records"),
        "anomaly_data": ad.to_dict("records"),
        "forecast_data": fc.to_dict("records"),
        "summary": {
            "total_annual": round(_c["cost"].sum(), 2),
            "monthly_run_rate": round(_c[_c["date"] >= _c["date"].max() - pd.Timedelta(days=30)]["cost"].sum(), 2),
            "avg_daily": round(_c.groupby("date")["cost"].sum().mean(), 2),
            "num_services": int(_c["service"].nunique()),
            "num_providers": int(_c["provider"].nunique()),
            "num_resources": len(_r),
            "savings_annual": s["annual_savings"],
            "savings_monthly": s["monthly_savings"],
            "anomaly_count": int(ad["is_anomaly"].sum())
        }
    }


# ==================== MULTI-TENANCY API ENDPOINTS ====================

# GET /auth/login - Authenticate and return user info
@app.get("/auth/login")
def api_login(email: str = Query(...), password: str = Query(...)):
    """Authenticate user and return user info + token."""
    user = repo.get_user_by_email(email)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    pw_hash = hashlib.sha256(password.encode()).hexdigest()
    if user.password_hash != pw_hash:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account deactivated")

    repo.record_login(user.id)
    org = repo.get_organization(user.org_id)
    team = repo.session.query(type(repo).__module__ + ".Team").filter(
        type(repo).__module__ + ".Team.id" == user.team_id
    ).first() if user.team_id else None

    return {
        "user_id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "organization": org.name if org else "",
        "org_id": user.org_id,
        "team": team.name if team else "",
        "avatar": user.avatar or "👤",
        "department": user.department or "",
    }


# GET /organizations - List organizations (super admin only)
@app.get("/organizations")
def list_organizations(authorization: str = Header(None)):
    user, org_id = _get_user_from_header(authorization)
    if user.role != "super_admin":
        raise HTTPException(status_code=403, detail="Super admin access required")
    orgs = repo.list_organizations()
    return [
        {
            "id": o.id, "name": o.name, "slug": o.slug,
            "is_active": o.is_active,
            "created_at": o.created_at.isoformat() if o.created_at else None
        }
        for o in orgs
    ]


# GET /organizations/{org_id}/users - List users in an organization
@app.get("/organizations/{org_id}/users")
def list_org_users(org_id: int, authorization: str = Header(None)):
    user, current_org_id = _get_user_from_header(authorization)
    # Only allow if user is in the same org or is super admin
    if user.role != "super_admin" and current_org_id != org_id:
        raise HTTPException(status_code=403, detail="Access denied")
    users = repo.get_org_users(org_id)
    return [
        {
            "id": u.id, "name": u.name, "email": u.email,
            "role": u.role, "department": u.department,
            "is_active": u.is_active, "last_login": u.last_login.isoformat() if u.last_login else None
        }
        for u in users
    ]


# GET /organizations/{org_id}/teams - List teams in an organization
@app.get("/organizations/{org_id}/teams")
def list_org_teams(org_id: int, authorization: str = Header(None)):
    user, current_org_id = _get_user_from_header(authorization)
    if user.role != "super_admin" and current_org_id != org_id:
        raise HTTPException(status_code=403, detail="Access denied")
    teams = repo.get_teams(org_id)
    return [
        {
            "id": t.id, "name": t.name, "description": t.description,
            "member_count": len(repo.get_team_users(t.id))
        }
        for t in teams
    ]


# GET /health - Simple health check endpoint
@app.get("/health")
def health():
    return {"status": "ok", "cost_records": len(_c), "version": "2.0.0"}