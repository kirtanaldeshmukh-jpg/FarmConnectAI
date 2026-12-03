from datetime import date, datetime
from typing import List, Optional
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.session import Base


class CropListing(Base):
    __tablename__ = "crop_listings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    farmer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    crop_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("crops.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    variety: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    quantity_quintals: Mapped[float] = mapped_column(Float, nullable=False)
    available_quantity_quintals: Mapped[float] = mapped_column(Float, nullable=False)
    expected_price_per_quintal: Mapped[float] = mapped_column(Float, nullable=False)
    quality_grade: Mapped[str] = mapped_column(String(30), default="Standard", nullable=False)
    harvest_date: Mapped[date] = mapped_column(Date, nullable=False)
    state: Mapped[str] = mapped_column(String(100), default="Karnataka", nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    location_text: Mapped[str] = mapped_column(String(255), nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint("quantity_quintals > 0", name="ck_listing_qty_positive"),
        CheckConstraint("available_quantity_quintals >= 0", name="ck_listing_avail_nonneg"),
        CheckConstraint("expected_price_per_quintal > 0", name="ck_listing_price_positive"),
        CheckConstraint(
            "status IN ('active', 'partially_sold', 'sold', 'closed', 'removed')",
            name="ck_listing_status",
        ),
    )

    images: Mapped[List["ListingImage"]] = relationship(
        back_populates="listing", cascade="all, delete-orphan"
    )
    enquiries: Mapped[List["Enquiry"]] = relationship(
        back_populates="listing", cascade="all, delete-orphan"
    )
    traceability: Mapped[Optional["TraceabilityRecord"]] = relationship(
        back_populates="listing", uselist=False, cascade="all, delete-orphan"
    )


class ListingImage(Base):
    __tablename__ = "listing_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    listing_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("crop_listings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    image_url: Mapped[str] = mapped_column(String(500), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    listing: Mapped["CropListing"] = relationship(back_populates="images")


class Enquiry(Base):
    __tablename__ = "enquiries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    listing_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("crop_listings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    buyer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    farmer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requested_quantity_quintals: Mapped[float] = mapped_column(Float, nullable=False)
    proposed_price_per_quintal: Mapped[float] = mapped_column(Float, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="open", nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint("requested_quantity_quintals > 0", name="ck_enquiry_qty_positive"),
        CheckConstraint("proposed_price_per_quintal > 0", name="ck_enquiry_price_positive"),
        CheckConstraint(
            "status IN ('open', 'negotiating', 'accepted', 'rejected', 'converted_to_order', 'closed')",
            name="ck_enquiry_status",
        ),
    )

    listing: Mapped["CropListing"] = relationship(back_populates="enquiries")
    negotiations: Mapped[List["Negotiation"]] = relationship(
        back_populates="enquiry", cascade="all, delete-orphan", order_by="Negotiation.created_at"
    )


class Negotiation(Base):
    __tablename__ = "negotiations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    enquiry_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("enquiries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sender_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    sender_role: Mapped[str] = mapped_column(String(20), nullable=False)
    offer_price_per_quintal: Mapped[float] = mapped_column(Float, nullable=False)
    quantity_quintals: Mapped[float] = mapped_column(Float, nullable=False)
    action_type: Mapped[str] = mapped_column(String(30), default="counteroffer", nullable=False)
    message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "action_type IN ('offer', 'counteroffer', 'accept', 'reject', 'message')",
            name="ck_negotiation_action",
        ),
    )

    enquiry: Mapped["Enquiry"] = relationship(back_populates="negotiations")


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    enquiry_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("enquiries.id", ondelete="SET NULL"), nullable=True
    )
    buyer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    farmer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    total_amount_inr: Mapped[float] = mapped_column(Float, nullable=False)
    delivery_location: Mapped[str] = mapped_column(String(255), nullable=False)
    transport_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="pending_farmer_confirmation", nullable=False, index=True)
    buyer_confirmed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    farmer_confirmed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint("total_amount_inr >= 0", name="ck_order_total_nonneg"),
        CheckConstraint(
            "status IN ('pending_farmer_confirmation', 'confirmed', 'in_transit', 'delivered', 'completed', 'cancelled')",
            name="ck_order_status",
        ),
    )

    items: Mapped[List["OrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    listing_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("crop_listings.id", ondelete="SET NULL"), nullable=True
    )
    crop_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("crops.id", ondelete="RESTRICT"), nullable=False
    )
    quantity_quintals: Mapped[float] = mapped_column(Float, nullable=False)
    agreed_price_per_quintal: Mapped[float] = mapped_column(Float, nullable=False)
    subtotal_inr: Mapped[float] = mapped_column(Float, nullable=False)

    order: Mapped["Order"] = relationship(back_populates="items")


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reviewer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    reviewee_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (CheckConstraint("rating BETWEEN 1 AND 5", name="ck_review_rating"),)


class TraceabilityRecord(Base):
    __tablename__ = "traceability_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    listing_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("crop_listings.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    trace_code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    qr_image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    farmer_name: Mapped[str] = mapped_column(String(150), nullable=False)
    crop_name: Mapped[str] = mapped_column(String(120), nullable=False)
    variety: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    harvest_date: Mapped[date] = mapped_column(Date, nullable=False)
    quantity_quintals: Mapped[float] = mapped_column(Float, nullable=False)
    quality_grade: Mapped[str] = mapped_column(String(30), nullable=False)
    origin_location: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    listing: Mapped["CropListing"] = relationship(back_populates="traceability")
