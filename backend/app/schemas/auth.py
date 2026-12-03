from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, EmailStr, Field


class FarmerRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    mobile_number: str = Field(..., min_length=10, max_length=20)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    state: str = Field(default="Karnataka", min_length=2, max_length=100)
    district: str = Field(..., min_length=2, max_length=100)
    village: str = Field(..., min_length=2, max_length=150)
    farm_location: str = Field(..., min_length=2, max_length=255)
    farm_size_acres: float = Field(..., gt=0, le=10000)
    preferred_language: Literal["en", "kn"] = "en"
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    primary_crops: Optional[str] = Field(default=None, max_length=255)


class BuyerRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    business_name: str = Field(..., min_length=2, max_length=200)
    mobile_number: str = Field(..., min_length=10, max_length=20)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    business_location: str = Field(..., min_length=2, max_length=255)
    state: str = Field(default="Karnataka", min_length=2, max_length=100)
    district: Optional[str] = Field(default=None, max_length=100)
    buyer_type: Literal["wholesaler", "retailer", "trader", "processor", "other"]
    gst_or_license_no: Optional[str] = Field(default=None, max_length=60)
    preferred_language: Literal["en", "kn"] = "en"
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=3, description="Email or mobile number")
    password: str = Field(..., min_length=1)


class RefreshRequest(BaseModel):
    refresh_token: str


class FarmerProfileOut(BaseModel):
    id: int
    state: str
    district: str
    village: str
    farm_location: str
    latitude: Optional[float]
    longitude: Optional[float]
    farm_size_acres: float
    primary_crops: Optional[str]
    verification_status: str

    model_config = {"from_attributes": True}


class BuyerProfileOut(BaseModel):
    id: int
    business_name: str
    business_location: str
    state: str
    district: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    buyer_type: str
    gst_or_license_no: Optional[str]
    verification_status: str

    model_config = {"from_attributes": True}


class UserOut(BaseModel):
    id: int
    email: EmailStr
    mobile_number: str
    full_name: str
    role: str
    is_active: bool
    is_verified: bool
    preferred_language: str
    created_at: datetime
    farmer_profile: Optional[FarmerProfileOut] = None
    buyer_profile: Optional[BuyerProfileOut] = None

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


class FarmerProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    preferred_language: Optional[Literal["en", "kn"]] = None
    state: Optional[str] = Field(default=None, min_length=2, max_length=100)
    district: Optional[str] = Field(default=None, min_length=2, max_length=100)
    village: Optional[str] = Field(default=None, min_length=2, max_length=150)
    farm_location: Optional[str] = Field(default=None, min_length=2, max_length=255)
    farm_size_acres: Optional[float] = Field(default=None, gt=0, le=10000)
    primary_crops: Optional[str] = Field(default=None, max_length=255)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)


class BuyerProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    preferred_language: Optional[Literal["en", "kn"]] = None
    business_name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    business_location: Optional[str] = Field(default=None, min_length=2, max_length=255)
    state: Optional[str] = Field(default=None, min_length=2, max_length=100)
    district: Optional[str] = Field(default=None, max_length=100)
    buyer_type: Optional[Literal["wholesaler", "retailer", "trader", "processor", "other"]] = None
    gst_or_license_no: Optional[str] = Field(default=None, max_length=60)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
