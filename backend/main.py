"""
FastAPI Backend Application
===========================
Main entry point for the Cloud Cost Optimization API.
Provides REST endpoints for auth, cost data, analytics, and administration.

Run with: uvicorn backend.main:app --reload --port 8000
"""
import sys
import os

# Add project root to path so we can import existing modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api import auth_router, costs_router, analytics_router, admin_router

# Create FastAPI application
app = FastAPI(
    title="Cloud Cost Optimization API",
    description="REST API for multi-cloud cost analysis, forecasting, anomaly detection, and optimization.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware - allow Streamlit frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8501",
        "http://127.0.0.1:8501",
        "http://localhost:8502",
        "http://127.0.0.1:8502",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(auth_router)
app.include_router(costs_router)
app.include_router(analytics_router)
app.include_router(admin_router)


@app.get("/")
def root():
    """API root with available endpoints."""
    return {
        "name": "Cloud Cost Optimization API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "endpoints": {
            "auth": {
                "login": "POST /api/auth/login",
                "register": "POST /api/auth/register",
                "profile": "GET /api/auth/me",
            },
            "costs": {
                "summary": "GET /api/costs/summary",
                "trends": "GET /api/costs/trends",
                "breakdown": "GET /api/costs/breakdown",
                "top_services": "GET /api/costs/top-services",
                "upload": "POST /api/costs/upload",
            },
            "analytics": {
                "anomalies": "GET /api/analytics/anomalies",
                "forecast": "GET /api/analytics/forecast",
                "recommendations": "GET /api/analytics/recommendations",
                "rightsizing": "GET /api/analytics/rightsizing",
                "wastage": "GET /api/analytics/wastage",
                "clusters": "GET /api/analytics/clusters",
                "chat": "POST /api/analytics/chat",
            },
            "admin": {
                "stats": "GET /api/admin/stats",
                "organizations": "GET /api/admin/organizations",
                "teams": "GET /api/admin/teams",
                "users": "GET /api/admin/users",
            },
        },
    }


@app.on_event("startup")
def startup_event():
    """Initialize the database on server startup."""
    from database.connection import init_db
    from database.seed import seed_database
    from database.repository import CostRepository
    from database.models import Organization
    
    init_db()
    repo = CostRepository()
    if repo.session.query(Organization).count() == 0:
        seed_database()
    repo.close()
    print("[Backend] Database initialized and seeded.")