"""
Analytics API routes.
Handles anomaly detection, forecasting, recommendations, clustering, and AI chatbot.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pandas as pd
import numpy as np
from fastapi import APIRouter, Depends, HTTPException
from typing import Optional

from backend.dependencies import get_repository, get_current_user, get_data_cache
from backend.schemas.analytics import (
    AnomalySummary,
    AnomalyResult,
    ForecastSummary,
    ForecastPoint,
    RecommendationItem,
    RightsizingRecommendation,
    WasteSummary,
    WasteItem,
    SavingsPotential,
    SavingsBreakdown,
    TagComplianceItem,
    ClusterResult,
    ChatRequest,
    ChatResponse,
)
from database.models import User
from database.repository import CostRepository

from app.data_generator import (
    generate_daily_costs,
    generate_resource_inventory,
    generate_optimization_recommendations,
    generate_tag_compliance_data,
)
from app.cost_analyzer import CostAnalyzer

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


def _get_analyzer(cache: dict) -> CostAnalyzer:
    """Get or create a CostAnalyzer from cached data."""
    from app.cost_analyzer import CostAnalyzer
    
    if not cache.get("data_loaded"):
        cache["daily_costs"] = generate_daily_costs(days=180)
        cache["resources"] = generate_resource_inventory()
        cache["data_loaded"] = True
    
    return CostAnalyzer(cache["daily_costs"])


@router.get("/anomalies", response_model=AnomalySummary)
def get_anomalies(
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Detect cost anomalies using Isolation Forest."""
    analyzer = _get_analyzer(cache)
    ad = analyzer.detect_cost_anomalies_isolation_forest()
    
    if ad is None or ad.empty:
        return AnomalySummary(
            total_anomalies=0,
            anomaly_rate=0.0,
            avg_deviation=0.0,
            largest_anomaly=0.0,
            anomalies=[],
        )
    
    anomalies = ad[ad["is_anomaly"]]
    
    results = []
    for _, row in ad.iterrows():
        results.append(AnomalyResult(
            date=str(row["date"]) if hasattr(row["date"], "strftime") else str(row["date"]),
            total_cost=float(row["total_cost"]),
            expected_cost=float(row.get("expected_cost", row["total_cost"])),
            deviation_pct=float(row.get("deviation_pct", 0)),
            is_anomaly=bool(row["is_anomaly"]),
        ))
    
    return AnomalySummary(
        total_anomalies=int(anomalies.shape[0]),
        anomaly_rate=round(float(anomalies.shape[0] / len(ad) * 100), 1) if len(ad) > 0 else 0.0,
        avg_deviation=round(float(anomalies["deviation_pct"].mean()), 1) if len(anomalies) > 0 else 0.0,
        largest_anomaly=round(float(anomalies["total_cost"].max()), 2) if len(anomalies) > 0 else 0.0,
        anomalies=results,
    )


@router.get("/forecast", response_model=ForecastSummary)
def get_forecast(
    periods: int = 6,
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Get cost forecast for future periods."""
    analyzer = _get_analyzer(cache)
    fc = analyzer.forecast_monthly_costs(periods=periods)
    
    if fc is None or fc.empty:
        return ForecastSummary(
            next_month=0.0,
            six_month_total=0.0,
            avg_monthly=0.0,
            forecast=[],
        )
    
    forecast_points = []
    for _, row in fc.iterrows():
        forecast_points.append(ForecastPoint(
            date=str(row["date"]) if hasattr(row["date"], "strftime") else str(row["date"]),
            predicted_cost=float(row["predicted_cost"]),
            lower_bound=float(row.get("lower_bound", 0)) if "lower_bound" in row else None,
            upper_bound=float(row.get("upper_bound", 0)) if "upper_bound" in row else None,
        ))
    
    return ForecastSummary(
        next_month=round(float(fc.iloc[0]["predicted_cost"]), 2),
        six_month_total=round(float(fc["predicted_cost"].sum()), 2),
        avg_monthly=round(float(fc["predicted_cost"].mean()), 2),
        forecast=forecast_points,
    )


@router.get("/recommendations")
def get_recommendations(
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Get optimization recommendations."""
    _get_analyzer(cache)  # Ensure data is loaded
    
    if cache.get("recommendations") is None:
        cache["recommendations"] = generate_optimization_recommendations()
    
    df = cache["recommendations"]
    return df.to_dict("records")


@router.get("/rightsizing")
def get_rightsizing(
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Get rightsizing recommendations."""
    analyzer = _get_analyzer(cache)
    rr = analyzer.get_rightsizing_recommendations()
    
    if rr is None or rr.empty:
        return []
    
    return rr.to_dict("records")


@router.get("/wastage", response_model=WasteSummary)
def get_wastage(
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Get wastage analysis."""
    analyzer = _get_analyzer(cache)
    wa = analyzer.get_wastage_analysis()
    
    if wa is None or wa.empty:
        return WasteSummary(
            total_monthly_waste=0.0,
            total_annual_waste=0.0,
            idle_resources=0,
            over_provisioned=0,
            items=[],
        )
    
    items = []
    for _, row in wa.iterrows():
        items.append(WasteItem(
            resource_id=str(row.get("resource_id", "")),
            provider=str(row.get("provider", "")),
            service=str(row.get("service", "")),
            issue=str(row.get("issue", "")),
            monthly_wastage=float(row.get("monthly_wastage", 0)),
            annual_wastage=float(row.get("annual_wastage", 0)),
            cpu_avg=float(row.get("cpu_avg", 0)),
        ))
    
    return WasteSummary(
        total_monthly_waste=round(float(wa["monthly_wastage"].sum()), 2),
        total_annual_waste=round(float(wa["annual_wastage"].sum()), 2),
        idle_resources=int(len(wa[wa["issue"].str.contains("Idle", na=False)])),
        over_provisioned=int(len(wa[wa["issue"].str.contains("Over-provisioned", na=False)])),
        items=items,
    )


@router.get("/savings-potential", response_model=SavingsPotential)
def get_savings_potential(
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Get savings potential breakdown."""
    analyzer = _get_analyzer(cache)
    sb = analyzer.estimate_savings_potential()
    
    breakdown = []
    for item in sb.get("breakdown", []):
        breakdown.append(SavingsBreakdown(
            category=item.get("category", ""),
            monthly_savings=float(item.get("monthly_savings", 0)),
        ))
    
    return SavingsPotential(
        monthly_savings=round(float(sb.get("monthly_savings", 0)), 2),
        annual_savings=round(float(sb.get("annual_savings", 0)), 2),
        breakdown=breakdown,
    )


@router.get("/tag-compliance")
def get_tag_compliance(
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Get tag compliance data."""
    _get_analyzer(cache)
    
    if cache.get("tag_compliance") is None:
        cache["tag_compliance"] = generate_tag_compliance_data()
    
    df = cache["tag_compliance"]
    return df.to_dict("records")


@router.get("/clusters")
def get_clusters(
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Get service clustering results."""
    analyzer = _get_analyzer(cache)
    cd = analyzer.cluster_services_for_optimization()
    
    if cd is None or cd.empty:
        return []
    
    return cd.to_dict("records")


@router.get("/utilization")
def get_utilization(
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Get resource utilization data."""
    _get_analyzer(cache)
    resources = cache.get("resources")
    
    if resources is None:
        resources = generate_resource_inventory()
        cache["resources"] = resources
    
    return resources.to_dict("records")


@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    cache: dict = Depends(get_data_cache),
    user: User = Depends(get_current_user),
):
    """Send a message to the AI chatbot."""
    _get_analyzer(cache)
    
    try:
        import warnings
        warnings.filterwarnings('ignore')
        from AI.chatbot import get_chatbot
        from AI.integration import initialize_integration
        
        initialize_integration()
        bot = get_chatbot()
        bot.initialize()
        
        response = bot.chat(request.message)
        return ChatResponse(response=response.get("response", str(response)))
    except Exception:
        # Fallback
        try:
            from AI.nlp_processor import get_nlp_processor
            get_nlp_processor().parse_query(request.message)
            from AI.rag_chain import FallbackLLM
            response_text = FallbackLLM().invoke(request.message)
            return ChatResponse(response=response_text)
        except Exception as e:
            return ChatResponse(response=f"I'm having trouble processing your request. Error: {str(e)}")