from datetime import date, datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class NotificationOut(BaseModel):
    id: int
    user_id: int
    title: str
    message: str
    notification_type: str
    related_entity_type: Optional[str]
    related_entity_id: Optional[int]
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class PriceAlertCreate(BaseModel):
    crop_id: int
    market_id: Optional[int] = None
    target_price_per_quintal: float = Field(..., gt=0)
    condition: Literal["above", "below"] = "above"
    alert_basis: Literal["actual_mandi_price", "forecast_price"] = "actual_mandi_price"


class PriceAlertOut(BaseModel):
    id: int
    user_id: int
    crop_id: int
    crop_name: Optional[str] = None
    market_id: Optional[int]
    market_name: Optional[str] = None
    target_price_per_quintal: float
    condition: str
    alert_basis: str
    is_active: bool
    last_triggered_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class GroupSellingCreate(BaseModel):
    crop_id: int
    title: str = Field(..., min_length=3, max_length=200)
    district: str = Field(..., min_length=2, max_length=100)
    target_quantity_quintals: float = Field(..., gt=0)
    initial_contribution_quintals: float = Field(..., gt=0)
    asking_price_per_quintal: float = Field(..., gt=0)
    harvest_window_end: Optional[date] = None
    description: Optional[str] = None


class GroupSellingJoin(BaseModel):
    contributed_quantity_quintals: float = Field(..., gt=0)
    notes: Optional[str] = Field(default=None, max_length=255)


class GroupMemberOut(BaseModel):
    id: int
    farmer_id: int
    farmer_name: Optional[str] = None
    contributed_quantity_quintals: float
    notes: Optional[str]
    joined_at: datetime

    model_config = {"from_attributes": True}


class GroupSellingOut(BaseModel):
    id: int
    creator_farmer_id: int
    creator_name: Optional[str] = None
    crop_id: int
    crop_name: Optional[str] = None
    title: str
    district: str
    target_quantity_quintals: float
    current_quantity_quintals: float
    asking_price_per_quintal: float
    harvest_window_end: Optional[date]
    description: Optional[str]
    status: str
    members: List[GroupMemberOut] = []
    created_at: datetime

    model_config = {"from_attributes": True}
