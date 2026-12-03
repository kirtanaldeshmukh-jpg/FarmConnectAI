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


class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    provider_key: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    base_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_official: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_successful_sync_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    sync_logs: Mapped[List["DataSyncLog"]] = relationship(
        back_populates="data_source", cascade="all, delete-orphan"
    )
    market_prices: Mapped[List["MarketPrice"]] = relationship(back_populates="data_source")


class DataSyncLog(Base):
    __tablename__ = "data_sync_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    data_source_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("data_sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sync_type: Mapped[str] = mapped_column(String(30), default="manual", nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    records_fetched: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    records_inserted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    records_skipped_duplicate: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    records_failed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "sync_type IN ('manual', 'scheduled', 'csv_import')", name="ck_sync_type"
        ),
        CheckConstraint(
            "status IN ('running', 'success', 'partial', 'failed', 'unavailable')",
            name="ck_sync_status",
        ),
    )

    data_source: Mapped["DataSource"] = relationship(back_populates="sync_logs")


class Market(Base):
    __tablename__ = "markets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(100), default="Karnataka", nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    taluk_or_city: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    market_type: Mapped[str] = mapped_column(String(40), default="APMC Mandi", nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    enam_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("name", "district", "state", name="uq_market_name_district_state"),
    )

    prices: Mapped[List["MarketPrice"]] = relationship(back_populates="market")


class MarketPrice(Base):
    __tablename__ = "market_prices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    crop_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("crops.id", ondelete="SET NULL"), nullable=True, index=True
    )
    market_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("markets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    data_source_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    commodity_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    variety: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    grade: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    state: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    market_name: Mapped[str] = mapped_column(String(150), nullable=False)
    arrival_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    min_price: Mapped[float] = mapped_column(Float, nullable=False)
    max_price: Mapped[float] = mapped_column(Float, nullable=False)
    modal_price: Mapped[float] = mapped_column(Float, nullable=False)
    price_unit: Mapped[str] = mapped_column(String(40), default="INR/quintal", nullable=False)
    arrival_quantity_tonnes: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    price_type: Mapped[str] = mapped_column(String(30), default="mandi_modal", nullable=False)
    source_name: Mapped[str] = mapped_column(String(150), nullable=False)
    source_record_id: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    is_official: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint("min_price >= 0 AND max_price >= 0 AND modal_price >= 0", name="ck_market_price_nonneg"),
        CheckConstraint("price_type IN ('mandi_modal', 'msp')", name="ck_market_price_type"),
        UniqueConstraint(
            "commodity_name",
            "variety",
            "market_id",
            "arrival_date",
            "price_type",
            name="uq_market_price_record",
        ),
        Index("ix_market_prices_crop_date", "commodity_name", "arrival_date"),
        Index("ix_market_prices_state_district_date", "state", "district", "arrival_date"),
    )

    market: Mapped["Market"] = relationship(back_populates="prices")
    data_source: Mapped["DataSource"] = relationship(back_populates="market_prices")
