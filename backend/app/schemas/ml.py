from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class TrainModelRequest(BaseModel):
    commodity_name: str = Field(..., min_length=2, max_length=150)
    market_name: Optional[str] = Field(default=None, max_length=150)
    horizon_days: int = Field(default=7, ge=1, le=30)


class ModelMetricsOut(BaseModel):
    id: int
    commodity_name: str
    market_name: Optional[str]
    model_name: str
    version_tag: str
    mae: Optional[float]
    rmse: Optional[float]
    mape: Optional[float]
    smape: Optional[float]
    training_rows: int
    validation_rows: int
    train_start_date: Optional[date]
    train_end_date: Optional[date]
    validation_method: str
    is_active: bool
    trained_at: datetime

    model_config = {"from_attributes": True}


class PredictionPointOut(BaseModel):
    target_date: date
    horizon_days: int
    predicted_price: float
    lower_bound: Optional[float]
    upper_bound: Optional[float]


class PredictionResponse(BaseModel):
    status: str
    commodity_name: str
    market_name: str
    last_actual_date: Optional[date] = None
    last_actual_price: Optional[float] = None
    price_unit: str = "INR/quintal"
    model_used: Optional[str] = None
    model_version: Optional[str] = None
    evaluation_metrics: Optional[dict] = None
    prediction_generated_at: Optional[datetime] = None
    forecasts: List[PredictionPointOut] = []
    uncertainty_note: str
    weather_context: Optional[dict] = None
    insufficient_data_reason: Optional[str] = None


class CropIdentificationOut(BaseModel):
    top_candidates: List[dict]
    model_note: str
    requires_user_confirmation: bool = True


class QualityGradeOut(BaseModel):
    suggested_grade: str
    confidence: float
    visual_metrics: dict
    prototype_disclaimer: str
    manual_override_allowed: bool = True


class DemandInsightOut(BaseModel):
    crop_id: int
    crop_name: str
    active_listings_count: int
    total_listed_quantity_quintals: float
    enquiry_count_last_30_days: int
    requested_quantity_last_30_days: float
    demand_to_supply_ratio: Optional[float]
    demand_signal: str
    limitation_note: str
