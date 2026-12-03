from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from typing import List, Optional
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import desc, func
from sqlalchemy.orm import Session
from app.core.deps import require_admin
from app.database.session import get_db
from app.ml.pipeline import (
    FEATURE_COLUMNS,
    MIN_ROWS_FOR_30D,
    MIN_ROWS_FOR_7D,
    generate_recursive_forecast,
    train_and_evaluate_models,
)
from app.models.catalogue import Crop
from app.models.market import Market, MarketPrice
from app.models.marketplace import CropListing, Enquiry
from app.models.ml_models import ModelVersion, Prediction
from app.models.user import User
from app.schemas.ml import (
    CropIdentificationOut,
    DemandInsightOut,
    ModelMetricsOut,
    PredictionPointOut,
    PredictionResponse,
    QualityGradeOut,
    TrainModelRequest,
)
from app.services.audit_service import log_admin_action
from app.services.crop_aliases import sqlalchemy_commodity_filter
from app.services.vision_service import grade_produce_image, identify_crop_from_image
from app.services.weather_service import fetch_weather_insights

router = APIRouter(prefix="/ml", tags=["Machine Learning & AI Insights"])

MODELS_DIR = Path(__file__).resolve().parents[4] / "ml" / "saved_models"
MAX_FORECAST_DATA_AGE_DAYS = 90


@router.get("/models", response_model=List[ModelMetricsOut])
def list_trained_models(db: Session = Depends(get_db)):
    return (
        db.query(ModelVersion)
        .order_by(desc(ModelVersion.trained_at), desc(ModelVersion.id))
        .all()
    )


@router.post("/train", response_model=ModelMetricsOut)
def train_price_prediction_model(
    payload: TrainModelRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    q = db.query(MarketPrice).filter(
        sqlalchemy_commodity_filter(MarketPrice.commodity_name, payload.commodity_name.strip()),
        MarketPrice.price_type == "mandi_modal",
    )
    market_label = payload.market_name or "All Karnataka Markets"
    if payload.market_name:
        q = q.filter(func.lower(MarketPrice.market_name) == payload.market_name.strip().lower())

    rows_orm = q.order_by(MarketPrice.arrival_date.asc()).all()
    rows = [
        {
            "arrival_date": r.arrival_date,
            "modal_price": r.modal_price,
            "arrival_quantity_tonnes": r.arrival_quantity_tonnes or 0.0,
        }
        for r in rows_orm
    ]

    try:
        res = train_and_evaluate_models(
            rows=rows,
            commodity_name=payload.commodity_name.strip(),
            market_name=market_label,
            models_dir=MODELS_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # Deactivate older versions for the same commodity + market
    db.query(ModelVersion).filter(
        func.lower(ModelVersion.commodity_name) == res.commodity_name.lower(),
        func.lower(ModelVersion.market_name) == res.market_name.lower(),
    ).update({"is_active": False})

    crop = (
        db.query(Crop)
        .filter(
            (func.lower(Crop.agmarknet_commodity_name) == res.commodity_name.lower())
            | (func.lower(Crop.name) == res.commodity_name.lower())
        )
        .first()
    )

    mv = ModelVersion(
        crop_id=crop.id if crop else None,
        commodity_name=res.commodity_name,
        market_name=res.market_name,
        model_name=res.best_model_name,
        version_tag=res.version_tag,
        artifact_path=res.artifact_path,
        mae=res.mae,
        rmse=res.rmse,
        mape=res.mape,
        smape=res.smape,
        training_rows=res.training_rows,
        validation_rows=res.validation_rows,
        train_start_date=res.train_start_date,
        train_end_date=res.train_end_date,
        validation_method="time_ordered_80_20_chronological",
        feature_columns=json.dumps(FEATURE_COLUMNS),
        notes=json.dumps(
            {
                "all_model_comparison": res.all_model_metrics,
                "detected_iqr_outliers": res.outlier_count,
            }
        ),
        is_active=True,
    )
    db.add(mv)
    log_admin_action(
        db,
        admin_user,
        action="train_ml_model",
        entity_type="model_version",
        entity_id=mv.version_tag,
        details=f"commodity={mv.commodity_name}, best={mv.model_name}, rmse={mv.rmse}",
    )
    db.commit()
    db.refresh(mv)
    return ModelMetricsOut.model_validate(mv)


@router.get("/predict", response_model=PredictionResponse)
async def predict_crop_price(
    commodity: str = Query(..., min_length=2),
    market_name: Optional[str] = Query(default=None),
    horizon_days: int = Query(default=7, ge=1, le=30),
    district: str = Query(default="Bengaluru"),
    db: Session = Depends(get_db),
):
    clean_comm = commodity.strip()
    weather = await fetch_weather_insights(district=district)

    # Fetch chronological market prices
    q = db.query(MarketPrice).filter(
        sqlalchemy_commodity_filter(MarketPrice.commodity_name, clean_comm),
        MarketPrice.price_type == "mandi_modal",
    )
    if market_name:
        q = q.filter(func.lower(MarketPrice.market_name) == market_name.strip().lower())

    rows_orm = q.order_by(MarketPrice.arrival_date.asc()).all()
    if len(rows_orm) < MIN_ROWS_FOR_7D:
        return PredictionResponse(
            status="insufficient_data",
            commodity_name=clean_comm,
            market_name=market_name or "All Karnataka Markets",
            uncertainty_note=(
                f"Cannot generate reliable ML forecast: only {len(rows_orm)} historical records exist "
                f"(minimum {MIN_ROWS_FOR_7D} daily records required for 7-day forecasting)."
            ),
            insufficient_data_reason=(
                f"Found {len(rows_orm)} historical observations for {clean_comm}. "
                "Synchronize or import additional historical AGMARKNET records before forecasting."
            ),
            weather_context=weather,
        )

    if horizon_days > 7 and len(rows_orm) < MIN_ROWS_FOR_30D:
        return PredictionResponse(
            status="insufficient_data_for_horizon",
            commodity_name=clean_comm,
            market_name=market_name or "All Karnataka Markets",
            last_actual_date=rows_orm[-1].arrival_date,
            last_actual_price=rows_orm[-1].modal_price,
            uncertainty_note=(
                f"30-day horizon requires at least {MIN_ROWS_FOR_30D} historical records; "
                f"found {len(rows_orm)}. Request horizon_days <= 7 instead."
            ),
            insufficient_data_reason=(
                f"Dataset has {len(rows_orm)} rows; sufficient for 7-day forecast, insufficient for {horizon_days}-day forecast."
            ),
            weather_context=weather,
        )

    # Locate active trained model for this commodity(+market) or fallback to commodity-wide model
    target_market = market_name or "All Karnataka Markets"
    mv = (
        db.query(ModelVersion)
        .filter(
            func.lower(ModelVersion.commodity_name) == clean_comm.lower(),
            func.lower(ModelVersion.market_name) == target_market.lower(),
            ModelVersion.is_active.is_(True),
        )
        .order_by(desc(ModelVersion.trained_at))
        .first()
    )
    if not mv:
        mv = (
            db.query(ModelVersion)
            .filter(
                func.lower(ModelVersion.commodity_name) == clean_comm.lower(),
                ModelVersion.is_active.is_(True),
            )
            .order_by(desc(ModelVersion.trained_at))
            .first()
        )

    if not mv or not Path(mv.artifact_path).exists():
        return PredictionResponse(
            status="model_not_trained",
            commodity_name=clean_comm,
            market_name=target_market,
            last_actual_date=rows_orm[-1].arrival_date,
            last_actual_price=rows_orm[-1].modal_price,
            uncertainty_note=(
                "No trained ML model artifact was found for this commodity yet. "
                "An administrator must train and validate the model before generating forecasts."
            ),
            insufficient_data_reason="Model has not been trained for this commodity/market.",
            weather_context=weather,
        )

    last_actual_date = rows_orm[-1].arrival_date
    last_actual_price = round(float(rows_orm[-1].modal_price), 2)
    today_ist = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    data_age_days = max(0, (today_ist - last_actual_date).days)

    comparison_notes = {}
    if mv.notes:
        try:
            comparison_notes = json.loads(mv.notes)
        except Exception:
            comparison_notes = {}

    eval_metrics_dict = {
        "mae": mv.mae,
        "rmse": mv.rmse,
        "mape": mv.mape,
        "smape": mv.smape,
        "validation_method": mv.validation_method,
        "training_rows": mv.training_rows,
        "validation_rows": mv.validation_rows,
        "train_start_date": mv.train_start_date.isoformat() if mv.train_start_date else None,
        "train_end_date": mv.train_end_date.isoformat() if mv.train_end_date else None,
        "model_comparison": comparison_notes.get("all_model_comparison"),
    }

    if data_age_days > MAX_FORECAST_DATA_AGE_DAYS:
        return PredictionResponse(
            status="stale_historical_data",
            commodity_name=clean_comm,
            market_name=target_market,
            last_actual_date=last_actual_date,
            last_actual_price=last_actual_price,
            model_used=mv.model_name,
            model_version=mv.version_tag,
            evaluation_metrics=eval_metrics_dict,
            forecasts=[],
            uncertainty_note=(
                f"Forecast unavailable — updated historical data required. Latest verified market observation "
                f"for {clean_comm} is dated {last_actual_date.isoformat()} ({data_age_days} days old, exceeding the "
                f"{MAX_FORECAST_DATA_AGE_DAYS}-day recency window). Historical validation metrics below reflect past "
                f"archive splits only; no future or 2017 target dates are generated."
            ),
            insufficient_data_reason="Forecast unavailable — updated historical data required.",
            weather_context=weather,
        )

    recent_rows = [
        {
            "arrival_date": r.arrival_date,
            "modal_price": r.modal_price,
            "arrival_quantity_tonnes": r.arrival_quantity_tonnes or 0.0,
        }
        for r in rows_orm[-90:]
    ]
    forecast_points = generate_recursive_forecast(
        artifact_path=mv.artifact_path,
        recent_rows=recent_rows,
        horizon_days=horizon_days,
        anchor_date=today_ist,
    )

    # Store generated forecast snapshot
    crop = (
        db.query(Crop)
        .filter(
            (func.lower(Crop.agmarknet_commodity_name) == clean_comm.lower())
            | (func.lower(Crop.name) == clean_comm.lower())
        )
        .first()
    )
    market = (
        db.query(Market).filter(func.lower(Market.name) == target_market.lower()).first()
        if market_name
        else None
    )

    uncertainty_msg = (
        f"Forecast evaluated via chronological holdout (RMSE: INR {mv.rmse:.2f}/qtl, "
        f"MAE: INR {mv.mae:.2f}/qtl, sMAPE: {mv.smape:.2f}%). Agricultural prices remain sensitive to "
        "sudden rainfall, mandi arrivals, and policy shocks; uncertainty bands widen with forecast horizon."
    )

    for pt in forecast_points:
        db.add(
            Prediction(
                crop_id=crop.id if crop else None,
                market_id=market.id if market else None,
                model_version_id=mv.id,
                commodity_name=clean_comm,
                market_name=target_market,
                last_actual_date=last_actual_date,
                last_actual_price=last_actual_price,
                target_date=pt["target_date"],
                horizon_days=pt["horizon_days"],
                predicted_price=pt["predicted_price"],
                lower_bound=pt["lower_bound"],
                upper_bound=pt["upper_bound"],
                uncertainty_note=uncertainty_msg,
            )
        )
    db.commit()

    comparison_notes = {}
    if mv.notes:
        try:
            comparison_notes = json.loads(mv.notes)
        except json.JSONDecodeError:
            comparison_notes = {}

    return PredictionResponse(
        status="ok",
        commodity_name=clean_comm,
        market_name=target_market,
        last_actual_date=last_actual_date,
        last_actual_price=last_actual_price,
        price_unit="INR/quintal",
        model_used=mv.model_name,
        model_version=mv.version_tag,
        evaluation_metrics={
            "mae": mv.mae,
            "rmse": mv.rmse,
            "mape": mv.mape,
            "smape": mv.smape,
            "training_rows": mv.training_rows,
            "validation_rows": mv.validation_rows,
            "train_start_date": mv.train_start_date.isoformat() if mv.train_start_date else None,
            "train_end_date": mv.train_end_date.isoformat() if mv.train_end_date else None,
            "validation_method": mv.validation_method,
            "detected_iqr_outliers": comparison_notes.get("detected_iqr_outliers", 0),
            "model_comparison": comparison_notes.get("all_model_comparison"),
        },
        prediction_generated_at=datetime.now(timezone.utc),
        forecasts=[PredictionPointOut(**pt) for pt in forecast_points],
        uncertainty_note=uncertainty_msg,
        weather_context=weather,
    )


@router.post("/identify-crop", response_model=CropIdentificationOut)
async def ai_identify_crop(file: UploadFile = File(...)):
    raw = await file.read()
    try:
        result = identify_crop_from_image(raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return CropIdentificationOut(**result)


@router.post("/grade-quality", response_model=QualityGradeOut)
async def ai_grade_quality(file: UploadFile = File(...)):
    raw = await file.read()
    try:
        result = grade_produce_image(raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return QualityGradeOut(**result)


@router.get("/demand-insights", response_model=List[DemandInsightOut])
def get_demand_insights(db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(days=30)
    crops = db.query(Crop).filter(Crop.is_active.is_(True)).order_by(Crop.name).all()
    insights: List[DemandInsightOut] = []

    for crop in crops:
        active_listings = (
            db.query(CropListing)
            .filter(
                CropListing.crop_id == crop.id,
                CropListing.status.in_(["active", "partially_sold"]),
            )
            .all()
        )
        enquiries = (
            db.query(Enquiry)
            .join(CropListing, CropListing.id == Enquiry.listing_id)
            .filter(CropListing.crop_id == crop.id, Enquiry.created_at >= since)
            .all()
        )
        if not active_listings and not enquiries:
            continue

        total_supply = round(sum(l.available_quantity_quintals for l in active_listings), 2)
        total_req = round(sum(e.requested_quantity_quintals for e in enquiries), 2)
        ratio = round(total_req / total_supply, 2) if total_supply > 0 else None

        if ratio is None:
            signal = "Unmet Enquiry Demand" if total_req > 0 else "No Activity"
        elif ratio >= 1.2:
            signal = "High Platform Demand"
        elif ratio >= 0.5:
            signal = "Balanced Platform Activity"
        else:
            signal = "Supply Exceeds Current Enquiries"

        insights.append(
            DemandInsightOut(
                crop_id=crop.id,
                crop_name=crop.name,
                active_listings_count=len(active_listings),
                total_listed_quantity_quintals=total_supply,
                enquiry_count_last_30_days=len(enquiries),
                requested_quantity_last_30_days=total_req,
                demand_to_supply_ratio=ratio,
                demand_signal=signal,
                limitation_note=(
                    "Derived strictly from on-platform listings and buyer enquiries over the last 30 days; "
                    "does not represent total statewide APMC or macro-market demand."
                ),
            )
        )

    insights.sort(key=lambda x: x.enquiry_count_last_30_days, reverse=True)
    return insights


@router.get("/weather")
async def get_weather(
    district: str = Query(default="Bengaluru"),
    latitude: Optional[float] = Query(default=None),
    longitude: Optional[float] = Query(default=None),
):
    return await fetch_weather_insights(latitude=latitude, longitude=longitude, district=district)
