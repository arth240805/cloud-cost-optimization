"""
Cost data API routes.
Handles data generation, upload, filtering, and cost summaries.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from typing import Optional, List
from io import StringIO, BytesIO
import json

from backend.dependencies import get_repository, get_current_user, get_data_cache
from backend.schemas.costs import (
    CostSummary,
    CostTrendPoint,
    ProviderBreakdown,
    TopService,
    UploadResponse,
    FilterParams,
)
from database.models import User
from database.repository import CostRepository

from app.data_generator import generate_daily_costs, generate_resource_inventory
from app.data_loader import parse_uploaded_data, generate_sample_template
from app.cost_analyzer import CostAnalyzer

router = APIRouter(prefix="/api/costs", tags=["Cost Data"])


def _load_data_if_needed(cache: dict):
    """Generate synthetic data if no data has been loaded yet."""
    if not cache.get("data_loaded"):
        cache["daily_costs"] = generate_daily_costs(days=180)
        cache["resources"] = generate_resource_inventory()
        cache["recommendations"] = None  # Will be generated on demand
        cache["tag_compliance"] = None
        cache["data_loaded"] = True
    return cache


@router.get("/summary", response_model=CostSummary)
def get_cost_summary(
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Get overall cost summary metrics."""
    _load_data_if_needed(cache)
    df = cache["daily_costs"]
    
    total = float(df["cost"].sum())
    avg_daily = float(df.groupby("date")["cost"].sum().mean())
    
    return CostSummary(
        total_spend=round(total, 2),
        monthly_run_rate=round(avg_daily * 30, 2),
        avg_daily_cost=round(avg_daily, 2),
        service_count=int(df["service"].nunique()),
        provider_count=int(df["provider"].nunique()),
        record_count=len(df),
    )


@router.get("/trends")
def get_cost_trends(
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Get daily cost trend data grouped by provider."""
    _load_data_if_needed(cache)
    df = cache["daily_costs"]
    
    trend = df.groupby(["date", "provider"])["cost"].sum().reset_index()
    trend["date"] = trend["date"].astype(str)
    
    return {
        "data": trend.to_dict("records"),
        "providers": sorted(df["provider"].unique().tolist()),
    }


@router.get("/breakdown")
def get_cost_breakdown(
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Get cost breakdown by provider."""
    _load_data_if_needed(cache)
    df = cache["daily_costs"]
    
    breakdown = df.groupby("provider")["cost"].sum().reset_index()
    total = breakdown["cost"].sum()
    breakdown["percentage"] = (breakdown["cost"] / total * 100).round(1)
    
    return breakdown.to_dict("records")


@router.get("/top-services")
def get_top_services(
    n: int = 10,
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Get top N most expensive services."""
    _load_data_if_needed(cache)
    df = cache["daily_costs"]
    
    top = df.groupby(["provider", "service"])["cost"].sum().nlargest(n).reset_index()
    return top.to_dict("records")


@router.get("/environment-breakdown")
def get_environment_breakdown(
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Get cost breakdown by environment."""
    _load_data_if_needed(cache)
    df = cache["daily_costs"]
    
    env_costs = df.groupby(["date", "environment"])["cost"].sum().reset_index()
    env_costs["date"] = env_costs["date"].astype(str)
    return env_costs.to_dict("records")


@router.get("/multi-cloud-comparison")
def get_multi_cloud_comparison(
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Get monthly cost comparison across providers."""
    _load_data_if_needed(cache)
    df = cache["daily_costs"].copy()
    
    df["month"] = df["date"].dt.to_period("M").astype(str)
    monthly = df.groupby(["month", "provider"])["cost"].sum().reset_index()
    return monthly.to_dict("records")


@router.get("/raw")
def get_raw_data(
    limit: int = 100,
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Get raw cost data records."""
    _load_data_if_needed(cache)
    df = cache["daily_costs"].copy()
    df["date"] = df["date"].astype(str)
    return df.head(limit).to_dict("records")


@router.post("/upload", response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Upload and parse a cost data file (CSV, Excel, JSON, Parquet)."""
    try:
        result = parse_uploaded_data(file)
        
        if result["success"]:
            cache["daily_costs"] = result["df"]
            cache["data_loaded"] = True
            
            return UploadResponse(
                success=True,
                message=f"Loaded {len(result['df']):,} records successfully.",
                records_count=len(result["df"]),
                column_map=result.get("column_map"),
                preview=result.get("preview"),
            )
        else:
            return UploadResponse(
                success=False,
                message="Failed to parse file.",
                errors=result.get("errors"),
                warnings=result.get("warnings"),
            )
    except Exception as e:
        return UploadResponse(
            success=False,
            message=str(e),
            errors=[str(e)],
        )


@router.get("/template")
def download_template():
    """Download a sample CSV template."""
    csv_data = generate_sample_template()
    from fastapi.responses import Response
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=cloud_cost_template.csv"},
    )