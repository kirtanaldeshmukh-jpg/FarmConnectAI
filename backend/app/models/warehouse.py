from datetime import date, datetime
from typing import List, Optional
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.session import Base


class Warehouse(Base):
    __tablename__ = "warehouses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    operator_name: Mapped[str] = mapped_column(String(150), nullable=False)
    ownership_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    storage_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    address: Mapped[str] = mapped_column(String(500), nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    taluk: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    state: Mapped[str] = mapped_column(String(100), default="Karnataka", nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    contact_email: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    capacity_mt: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    supported_commodities: Mapped[Optional[str]] = mapped_column(String(400), nullable=True)
    operating_hours: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    wdra_reg_no: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    source_of_information: Mapped[str] = mapped_column(String(300), nullable=False)
    last_verification_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    public_booking_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verification_status: Mapped[str] = mapped_column(String(30), default="verified", nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "ownership_type IN ('government', 'cooperative', 'private')",
            name="ck_warehouse_ownership",
        ),
        CheckConstraint(
            "storage_type IN ('cwc', 'kswc', 'fci', 'govt_grain', 'cooperative', 'private', 'cold_storage')",
            name="ck_warehouse_storage_type",
        ),
        CheckConstraint(
            "verification_status IN ('verified', 'unverified', 'needs_update')",
            name="ck_warehouse_verification_status",
        ),
        CheckConstraint("capacity_mt IS NULL OR capacity_mt >= 0", name="ck_warehouse_capacity_nonneg"),
        UniqueConstraint("name", "district", "state", name="uq_warehouse_name_district_state"),
        Index("ix_warehouses_district_taluk", "district", "taluk"),
    )

    enquiries: Mapped[List["WarehouseEnquiry"]] = relationship(
        back_populates="warehouse", cascade="all, delete-orphan"
    )


class WarehouseEnquiry(Base):
    __tablename__ = "warehouse_enquiries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    warehouse_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("warehouses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    commodity_name: Mapped[str] = mapped_column(String(150), nullable=False)
    quantity_mt: Mapped[float] = mapped_column(Float, nullable=False)
    expected_storage_days: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    preferred_start_date: Mapped[date] = mapped_column(Date, nullable=False)
    purpose: Mapped[str] = mapped_column(String(30), default="enquiry", nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(40), default="pending_operator_confirmation", nullable=False, index=True
    )
    operator_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint("quantity_mt > 0", name="ck_wh_enq_qty_pos"),
        CheckConstraint("expected_storage_days > 0", name="ck_wh_enq_days_pos"),
        CheckConstraint("purpose IN ('enquiry', 'booking_request')", name="ck_wh_enq_purpose"),
        CheckConstraint(
            "status IN ('pending_operator_confirmation', 'operator_confirmed', 'rejected', 'cancelled')",
            name="ck_wh_enq_status",
        ),
    )

    warehouse: Mapped["Warehouse"] = relationship(back_populates="enquiries")
