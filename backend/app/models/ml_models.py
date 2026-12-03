from datetime import date, datetime
from typing import Optional
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.session import Base


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    crop_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("crops.id", ondelete="SET NULL"), nullable=True, index=True
    )
    commodity_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    market_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    version_tag: Mapped[str] = mapped_column(String(60), nullable=False)
    artifact_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mae: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    rmse: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    mape: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    smape: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    training_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    validation_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    train_start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    train_end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    validation_method: Mapped[str] = mapped_column(
        String(100), default="time_ordered_walk_forward", nullable=False
    )
    feature_columns: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    trained_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="model_version", cascade="all, delete-orphan"
    )


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    crop_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("crops.id", ondelete="SET NULL"), nullable=True, index=True
    )
    market_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("markets.id", ondelete="SET NULL"), nullable=True, index=True
    )
    model_version_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("model_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    commodity_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    market_name: Mapped[str] = mapped_column(String(150), nullable=False)
    last_actual_date: Mapped[date] = mapped_column(Date, nullable=False)
    last_actual_price: Mapped[float] = mapped_column(Float, nullable=False)
    target_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    horizon_days: Mapped[int] = mapped_column(Integer, nullable=False)
    predicted_price: Mapped[float] = mapped_column(Float, nullable=False)
    lower_bound: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    upper_bound: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    price_unit: Mapped[str] = mapped_column(String(40), default="INR/quintal", nullable=False)
    uncertainty_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    model_version: Mapped["ModelVersion"] = relationship(back_populates="predictions")
