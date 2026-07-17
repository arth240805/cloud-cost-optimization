from pydantic import BaseModel
from typing import Optional, List


class AnomalyResult(BaseModel):
    date: str
    total_cost: float
    expected_cost: float
    deviation_pct: float
    is_anomaly: bool


class AnomalySummary(BaseModel):
    total_anomalies: int
    anomaly_rate: float
    avg_deviation: float
    largest_anomaly: float
    anomalies: List[AnomalyResult]


class ForecastPoint(BaseModel):
    date: str
    predicted_cost: float
    lower_bound: Optional[float] = None
    upper_bound: Optional[float] = None


class ForecastSummary(BaseModel):
    next_month: float
    six_month_total: float
    avg_monthly: float
    forecast: List[ForecastPoint]


class RecommendationItem(BaseModel):
    title: str
    category: str
    risk_level: str
    description: str
    potential_monthly_savings: float
    potential_annual_savings: float
    implementation_effort: str
    impact_score: float
    affected_resources_count: int
    provider: str
    status: str
    ai_confidence: float


class RightsizingRecommendation(BaseModel):
    resource_id: str
    provider: str
    service: str
    priority: str
    recommended_action: str
    estimated_monthly_savings: float


class WasteItem(BaseModel):
    resource_id: str
    provider: str
    service: str
    issue: str
    monthly_wastage: float
    annual_wastage: float
    cpu_avg: float


class WasteSummary(BaseModel):
    total_monthly_waste: float
    total_annual_waste: float
    idle_resources: int
    over_provisioned: int
    items: List[WasteItem]


class SavingsBreakdown(BaseModel):
    category: str
    monthly_savings: float


class SavingsPotential(BaseModel):
    monthly_savings: float
    annual_savings: float
    breakdown: List[SavingsBreakdown]


class TagComplianceItem(BaseModel):
    resource_id: str
    provider: str
    service: str
    total_tags_required: int
    tags_compliant: int
    compliance_pct: float
    missing_tags: str
    environment: str
    department: str


class ClusterResult(BaseModel):
    service: str
    provider: str
    total_cost: float
    avg_cost: float
    usage: float
    cluster: int


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    response: str