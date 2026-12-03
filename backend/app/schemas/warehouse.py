from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field

OwnershipType = Literal["government", "cooperative", "private"]
StorageType = Literal["cwc", "kswc", "fci", "govt_grain", "cooperative", "private", "cold_storage"]
VerificationStatus = Literal["verified", "unverified", "needs_update"]


class WarehouseCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=200)
    operator_name: str = Field(..., min_length=2, max_length=150)
    ownership_type: OwnershipType
    storage_type: StorageType
    address: str = Field(..., min_length=5, max_length=500)
    district: str = Field(..., min_length=2, max_length=100)
    taluk: Optional[str] = Field(default=None, max_length=120)
    state: str = Field(default="Karnataka", max_length=100)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    contact_phone: Optional[str] = Field(default=None, max_length=60)
    contact_email: Optional[str] = Field(default=None, max_length=150)
    capacity_mt: Optional[float] = Field(default=None, ge=0)
    supported_commodities: Optional[str] = Field(default=None, max_length=400)
    operating_hours: Optional[str] = Field(default=None, max_length=120)
    wdra_reg_no: Optional[str] = Field(default=None, max_length=80)
    source_of_information: str = Field(..., min_length=3, max_length=300)
    last_verification_date: Optional[date] = None
    public_booking_confirmed: bool = False
    verification_status: VerificationStatus = "verified"


class WarehouseUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=3, max_length=200)
    operator_name: Optional[str] = Field(default=None, max_length=150)
    ownership_type: Optional[OwnershipType] = None
    storage_type: Optional[StorageType] = None
    address: Optional[str] = Field(default=None, max_length=500)
    district: Optional[str] = Field(default=None, max_length=100)
    taluk: Optional[str] = Field(default=None, max_length=120)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    contact_phone: Optional[str] = Field(default=None, max_length=60)
    contact_email: Optional[str] = Field(default=None, max_length=150)
    capacity_mt: Optional[float] = Field(default=None, ge=0)
    supported_commodities: Optional[str] = Field(default=None, max_length=400)
    operating_hours: Optional[str] = Field(default=None, max_length=120)
    wdra_reg_no: Optional[str] = Field(default=None, max_length=80)
    source_of_information: Optional[str] = Field(default=None, max_length=300)
    last_verification_date: Optional[date] = None
    public_booking_confirmed: Optional[bool] = None
    verification_status: Optional[VerificationStatus] = None
    is_active: Optional[bool] = None


class WarehouseOut(BaseModel):
    id: int
    name: str
    operator_name: str
    ownership_type: str
    storage_type: str
    address: str
    district: str
    taluk: Optional[str]
    state: str
    latitude: Optional[float]
    longitude: Optional[float]
    contact_phone: Optional[str]
    contact_email: Optional[str]
    capacity_mt: Optional[float]
    supported_commodities: Optional[str]
    operating_hours: Optional[str]
    wdra_reg_no: Optional[str]
    source_of_information: str
    last_verification_date: Optional[date]
    public_booking_confirmed: bool
    verification_status: str
    is_active: bool
    distance_km: Optional[float] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class WarehouseEnquiryCreate(BaseModel):
    commodity_name: str = Field(..., min_length=2, max_length=150)
    quantity_mt: float = Field(..., gt=0, le=100000)
    expected_storage_days: int = Field(default=30, ge=1, le=730)
    preferred_start_date: date
    purpose: Literal["enquiry", "booking_request"] = "enquiry"
    message: str = Field(..., min_length=3, max_length=2000)


class WarehouseEnquiryStatusUpdate(BaseModel):
    status: Literal["pending_operator_confirmation", "operator_confirmed", "rejected", "cancelled"]
    operator_notes: Optional[str] = Field(default=None, max_length=1000)


class WarehouseEnquiryOut(BaseModel):
    id: int
    warehouse_id: int
    warehouse_name: Optional[str] = None
    warehouse_district: Optional[str] = None
    user_id: int
    requester_name: Optional[str] = None
    commodity_name: str
    quantity_mt: float
    expected_storage_days: int
    preferred_start_date: date
    purpose: str
    message: str
    status: str
    operator_notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
