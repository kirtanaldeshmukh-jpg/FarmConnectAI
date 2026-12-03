from datetime import date, datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class ListingCreate(BaseModel):
    crop_id: int
    variety: Optional[str] = Field(default=None, max_length=120)
    quantity_quintals: float = Field(..., gt=0, le=100000)
    expected_price_per_quintal: float = Field(..., gt=0, le=1000000)
    quality_grade: str = Field(default="Grade A", max_length=30)
    harvest_date: date
    state: str = Field(default="Karnataka", max_length=100)
    district: str = Field(..., min_length=2, max_length=100)
    location_text: str = Field(..., min_length=2, max_length=255)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    description: Optional[str] = None


class ListingUpdate(BaseModel):
    variety: Optional[str] = Field(default=None, max_length=120)
    quantity_quintals: Optional[float] = Field(default=None, gt=0)
    available_quantity_quintals: Optional[float] = Field(default=None, ge=0)
    expected_price_per_quintal: Optional[float] = Field(default=None, gt=0)
    quality_grade: Optional[str] = Field(default=None, max_length=30)
    harvest_date: Optional[date] = None
    location_text: Optional[str] = None
    description: Optional[str] = None
    status: Optional[Literal["active", "partially_sold", "sold", "closed", "removed"]] = None


class ListingImageOut(BaseModel):
    id: int
    image_url: str
    is_primary: bool

    model_config = {"from_attributes": True}


class TraceabilityOut(BaseModel):
    trace_code: str
    qr_image_url: Optional[str]
    farmer_name: str
    crop_name: str
    variety: Optional[str]
    harvest_date: date
    quantity_quintals: float
    quality_grade: str
    origin_location: str

    model_config = {"from_attributes": True}


class ListingOut(BaseModel):
    id: int
    farmer_id: int
    farmer_name: Optional[str] = None
    farmer_district: Optional[str] = None
    farmer_verified: bool = False
    crop_id: int
    crop_name: Optional[str] = None
    category_name: Optional[str] = None
    variety: Optional[str]
    quantity_quintals: float
    available_quantity_quintals: float
    expected_price_per_quintal: float
    quality_grade: str
    harvest_date: date
    state: str
    district: str
    location_text: str
    latitude: Optional[float]
    longitude: Optional[float]
    description: Optional[str]
    status: str
    images: List[ListingImageOut] = []
    primary_image_url: Optional[str] = None
    traceability: Optional[TraceabilityOut] = None
    latest_mandi_modal_price: Optional[float] = None
    latest_mandi_modal_date: Optional[date] = None
    latest_mandi_source: Optional[str] = None
    is_sample: bool = False
    created_at: datetime

    model_config = {"from_attributes": True}


class EnquiryCreate(BaseModel):
    listing_id: int
    requested_quantity_quintals: float = Field(..., gt=0)
    proposed_price_per_quintal: float = Field(..., gt=0)
    message: str = Field(..., min_length=2, max_length=2000)


class NegotiationCreate(BaseModel):
    offer_price_per_quintal: float = Field(..., gt=0)
    quantity_quintals: float = Field(..., gt=0)
    action_type: Literal["offer", "counteroffer", "accept", "reject", "message"]
    message: Optional[str] = Field(default=None, max_length=1500)


class NegotiationOut(BaseModel):
    id: int
    enquiry_id: int
    sender_id: int
    sender_name: Optional[str] = None
    sender_role: str
    offer_price_per_quintal: float
    quantity_quintals: float
    action_type: str
    message: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class EnquiryOut(BaseModel):
    id: int
    listing_id: int
    crop_name: Optional[str] = None
    buyer_id: int
    buyer_name: Optional[str] = None
    buyer_business_name: Optional[str] = None
    farmer_id: int
    farmer_name: Optional[str] = None
    requested_quantity_quintals: float
    proposed_price_per_quintal: float
    message: str
    status: str
    negotiations: List[NegotiationOut] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrderCreateFromEnquiry(BaseModel):
    enquiry_id: int
    delivery_location: str = Field(..., min_length=3, max_length=255)
    transport_notes: Optional[str] = None


class OrderStatusUpdate(BaseModel):
    status: Literal[
        "confirmed",
        "in_transit",
        "delivered",
        "completed",
        "cancelled",
    ]


class OrderItemOut(BaseModel):
    id: int
    listing_id: Optional[int]
    crop_id: int
    crop_name: Optional[str] = None
    quantity_quintals: float
    agreed_price_per_quintal: float
    subtotal_inr: float

    model_config = {"from_attributes": True}


class OrderOut(BaseModel):
    id: int
    order_number: str
    enquiry_id: Optional[int]
    buyer_id: int
    buyer_name: Optional[str] = None
    farmer_id: int
    farmer_name: Optional[str] = None
    total_amount_inr: float
    delivery_location: str
    transport_notes: Optional[str]
    status: str
    buyer_confirmed_at: Optional[datetime]
    farmer_confirmed_at: Optional[datetime]
    completed_at: Optional[datetime]
    items: List[OrderItemOut] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class ReviewCreate(BaseModel):
    order_id: int
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = Field(default=None, max_length=1000)


class ReviewOut(BaseModel):
    id: int
    order_id: int
    reviewer_id: int
    reviewer_name: Optional[str] = None
    reviewee_id: int
    rating: int
    comment: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
