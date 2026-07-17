from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class CostRecord(BaseModel):
    date: str
    provider: str
    service: str
    region: str
    environment: str
    department: str
    cost: float
    usage_quantity: float
    usage_unit: str


class UploadResponse(BaseModel):
    success: bool
    message: str
    records_count: Optional[int] = None
    column_map: Optional[dict] = None
    preview: Optional[list] = None
    errors: Optional[list] = None
    warnings: Optional[list] = None


class CostSummary(BaseModel):
    total_spend: float
    monthly_run_rate: float
    avg_daily_cost: float
    service_count: int
    provider_count: int
    record_count: int


class CostTrendPoint(BaseModel):
    date: str
    provider: str
    cost: float


class ProviderBreakdown(BaseModel):
    provider: str
    cost: float
    percentage: float


class TopService(BaseModel):
    provider: str
    service: str
    cost: float


class FilterParams(BaseModel):
    providers: Optional[List[str]] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None