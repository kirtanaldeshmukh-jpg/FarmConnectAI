from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    name_kn: Optional[str] = Field(default=None, max_length=150)
    slug: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None
    display_order: int = 0


class CategoryOut(BaseModel):
    id: int
    name: str
    name_kn: Optional[str]
    slug: str
    description: Optional[str]
    display_order: int
    crop_count: int = 0

    model_config = {"from_attributes": True}


class CropImageOut(BaseModel):
    id: int
    crop_id: int
    image_url: str
    alt_text: Optional[str]
    source_attribution: Optional[str]
    license_info: Optional[str]
    is_primary: bool

    model_config = {"from_attributes": True}


class CropCreate(BaseModel):
    category_id: int
    name: str = Field(..., min_length=2, max_length=120)
    name_kn: Optional[str] = Field(default=None, max_length=150)
    slug: str = Field(..., min_length=2, max_length=120)
    agmarknet_commodity_name: Optional[str] = Field(default=None, max_length=120)
    variety: Optional[str] = Field(default=None, max_length=150)
    description: str = Field(..., min_length=5)
    standard_unit: str = Field(default="INR/quintal", max_length=40)
    season: Optional[str] = Field(default=None, max_length=100)
    harvest_months: Optional[str] = Field(default=None, max_length=120)


class CropUpdate(BaseModel):
    category_id: Optional[int] = None
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    name_kn: Optional[str] = Field(default=None, max_length=150)
    agmarknet_commodity_name: Optional[str] = Field(default=None, max_length=120)
    variety: Optional[str] = Field(default=None, max_length=150)
    description: Optional[str] = None
    standard_unit: Optional[str] = Field(default=None, max_length=40)
    season: Optional[str] = Field(default=None, max_length=100)
    harvest_months: Optional[str] = Field(default=None, max_length=120)
    is_active: Optional[bool] = None


class LatestPriceSummary(BaseModel):
    market_name: str
    district: str
    state: str
    arrival_date: date
    min_price: float
    max_price: float
    modal_price: float
    price_unit: str
    source_name: str
    commodity_name: Optional[str] = None
    freshness_status: str = "old_report"
    freshness_label: str = "Old report"
    price_age_days: int = 0


class CropOut(BaseModel):
    id: int
    category_id: int
    category_name: Optional[str] = None
    name: str
    name_kn: Optional[str]
    slug: str
    agmarknet_commodity_name: Optional[str]
    variety: Optional[str]
    description: str
    standard_unit: str
    season: Optional[str]
    harvest_months: Optional[str]
    is_active: bool
    primary_image_url: Optional[str] = None
    images: List[CropImageOut] = []
    latest_market_price: Optional[LatestPriceSummary] = None
    created_at: datetime

    model_config = {"from_attributes": True}
