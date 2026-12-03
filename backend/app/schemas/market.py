from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class MarketOut(BaseModel):
    id: int
    name: str
    state: str
    district: str
    taluk_or_city: Optional[str]
    market_type: str
    latitude: Optional[float]
    longitude: Optional[float]
    enam_enabled: bool

    model_config = {"from_attributes": True}


class MarketPriceOut(BaseModel):
    id: int
    crop_id: Optional[int]
    market_id: int
    commodity_name: str
    variety: Optional[str]
    grade: Optional[str]
    state: str
    district: str
    market_name: str
    arrival_date: date
    min_price: float
    max_price: float
    modal_price: float
    price_unit: str
    arrival_quantity_tonnes: Optional[float]
    price_type: str
    source_name: str
    source_record_id: Optional[str]
    is_official: bool
    freshness_status: str = "old_report"
    freshness_label: str = "Old report"
    price_age_days: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


class DataSourceOut(BaseModel):
    id: int
    name: str
    provider_key: str
    base_url: Optional[str]
    description: Optional[str]
    is_official: bool
    is_active: bool
    last_successful_sync_at: Optional[datetime]

    model_config = {"from_attributes": True}


class DataSyncLogOut(BaseModel):
    id: int
    data_source_id: int
    source_name: Optional[str] = None
    sync_type: str
    status: str
    records_fetched: int
    records_inserted: int
    records_skipped_duplicate: int
    records_failed: int
    error_message: Optional[str]
    started_at: datetime
    completed_at: Optional[datetime]

    model_config = {"from_attributes": True}


class SyncTriggerRequest(BaseModel):
    provider_key: str = Field(default="data_gov_agmarknet", max_length=60)
    state: str = Field(default="Karnataka", max_length=100)
    commodity: Optional[str] = Field(default=None, max_length=120)
    limit: int = Field(default=100, ge=1, le=1000)


class MarketRecommendationRequest(BaseModel):
    crop_id: Optional[int] = None
    commodity_name: Optional[str] = Field(default=None, max_length=150)
    quantity_quintals: float = Field(..., gt=0)
    farmer_expected_price: Optional[float] = Field(default=None, gt=0)
    origin_latitude: float = Field(..., ge=-90, le=90)
    origin_longitude: float = Field(..., ge=-180, le=180)
    transport_cost_per_km_per_quintal: float = Field(default=2.5, ge=0)
    loading_handling_cost_inr: float = Field(default=500.0, ge=0)
    other_expenses_inr: float = Field(default=0.0, ge=0)
    state: str = "Karnataka"


class MarketRecommendationItem(BaseModel):
    market_id: int
    market_name: str
    district: str
    state: str
    latitude: Optional[float]
    longitude: Optional[float]
    distance_km: float
    latest_modal_price: float
    latest_price_date: date
    price_age_days: int = 0
    is_historical: bool = False
    source_name: str
    expected_gross_revenue_inr: float
    estimated_transport_cost_inr: float
    loading_handling_cost_inr: float
    other_expenses_inr: float
    estimated_net_revenue_inr: float
    recommendation_reason: str
    is_recommended: bool = False


class UnmappedMarketPriceItem(BaseModel):
    market_id: int
    market_name: str
    district: str
    state: str
    latest_modal_price: float
    latest_price_date: date
    price_age_days: int = 0
    is_historical: bool = False
    source_name: str
    note: str


class DynamicCommodityOut(BaseModel):
    commodity_name: str
    crop_id: Optional[int] = None
    crop_name: Optional[str] = None
    category_name: Optional[str] = None
    record_count: int
    earliest_arrival_date: Optional[date] = None
    latest_arrival_date: Optional[date] = None


class MarketRecommendationResponse(BaseModel):
    crop_name: str
    quantity_quintals: float
    price_basis_note: str
    cost_estimation_note: str
    price_freshness_status: str = "historical_archive_only"
    newest_price_date: Optional[date] = None
    oldest_price_date: Optional[date] = None
    freshness_warning: Optional[str] = None
    skipped_missing_coordinates_count: int = 0
    excluded_stale_markets_count: int = 0
    recommendations: List[MarketRecommendationItem]
    unmapped_markets: List[UnmappedMarketPriceItem] = []


class TransportCalcRequest(BaseModel):
    distance_km: float = Field(..., gt=0, le=5000)
    vehicle_type: str = Field(..., max_length=60)
    quantity_quintals: float = Field(..., gt=0, le=5000)
    cost_per_km_inr: float = Field(..., gt=0, le=500)
    loading_unloading_inr: float = Field(default=0.0, ge=0)
    toll_and_other_inr: float = Field(default=0.0, ge=0)


class TransportCalcResponse(BaseModel):
    distance_km: float
    vehicle_type: str
    quantity_quintals: float
    freight_cost_inr: float
    loading_unloading_inr: float
    toll_and_other_inr: float
    total_transport_cost_inr: float
    cost_per_quintal_inr: float
    note: str
