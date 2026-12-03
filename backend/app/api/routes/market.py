from datetime import date, datetime
from typing import List, Optional
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import PlainTextResponse
from sqlalchemy import asc, desc, func, or_
from sqlalchemy.orm import Session
from app.core.deps import require_admin
from app.database.session import get_db
from app.models.catalogue import Crop, CropCategory
from app.models.market import DataSource, DataSyncLog, Market, MarketPrice
from app.models.user import User
from app.schemas.market import (
    DataSourceOut,
    DataSyncLogOut,
    DynamicCommodityOut,
    MarketOut,
    MarketPriceOut,
    MarketRecommendationItem,
    MarketRecommendationRequest,
    MarketRecommendationResponse,
    SyncTriggerRequest,
    TransportCalcRequest,
    TransportCalcResponse,
    UnmappedMarketPriceItem,
)
from app.services.audit_service import log_admin_action
from app.services.crop_aliases import (
    get_commodity_match_terms,
    normalize_compact,
    resolve_canonical_crop_name,
    sqlalchemy_commodity_filter,
    sqlalchemy_district_filter,
)
from app.services.market_data_service import (
    DataGovAgmarknetProvider,
    classify_price_freshness,
    get_market_provider,
    haversine_km,
    parse_agmarknet_csv_content,
    persist_market_records,
)

router = APIRouter(prefix="/markets", tags=["Government Market Prices & Intelligence"])


@router.get("/", response_model=List[MarketOut])
def list_markets(
    state: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(Market)
    if state:
        q = q.filter(Market.state.ilike(f"%{state.strip()}%"))
    if district:
        q = q.filter(sqlalchemy_district_filter(Market.district, district))
    return q.order_by(asc(Market.state), asc(Market.district), asc(Market.name)).all()


def _commodity_filter_clause(commodity: str, agmarknet_name: Optional[str] = None):
    terms = get_commodity_match_terms(commodity, agmarknet_name)
    exact_terms = [t for t in terms if len(t) >= 2]
    compact_expr = func.replace(
        func.replace(func.replace(func.lower(MarketPrice.commodity_name), " ", ""), "-", ""),
        "/",
        "",
    )
    clauses = [
        func.lower(MarketPrice.commodity_name).in_(exact_terms),
        compact_expr.in_(exact_terms),
        MarketPrice.commodity_name.ilike(f"%{commodity.strip()}%"),
    ]
    return or_(*clauses)


@router.get("/commodities", response_model=List[DynamicCommodityOut])
def list_available_commodities(db: Session = Depends(get_db)):
    """Dynamically list all commodities present in stored government/historical market prices."""
    rows = (
        db.query(
            MarketPrice.commodity_name,
            func.count(MarketPrice.id),
            func.min(MarketPrice.arrival_date),
            func.max(MarketPrice.arrival_date),
            func.max(MarketPrice.crop_id),
        )
        .filter(MarketPrice.price_type == "mandi_modal")
        .group_by(MarketPrice.commodity_name)
        .order_by(asc(MarketPrice.commodity_name))
        .all()
    )
    crops_by_id = {c.id: c for c in db.query(Crop).all()}
    cats_by_id = {ct.id: ct.name for ct in db.query(CropCategory).all()}
    out: List[DynamicCommodityOut] = []
    for comm_name, cnt, min_d, max_d, cid in rows:
        crop = crops_by_id.get(cid) if cid else None
        if not crop:
            canon = resolve_canonical_crop_name(comm_name)
            if canon:
                crop = next((c for c in crops_by_id.values() if c.name.lower() == canon.lower()), None)
        out.append(
            DynamicCommodityOut(
                commodity_name=comm_name,
                crop_id=crop.id if crop else cid,
                crop_name=crop.name if crop else comm_name,
                category_name=cats_by_id.get(crop.category_id) if crop else None,
                record_count=int(cnt),
                earliest_arrival_date=min_d,
                latest_arrival_date=max_d,
            )
        )
    return out


@router.get("/prices", response_model=dict)
def list_market_prices(
    commodity: Optional[str] = Query(default=None),
    crop_id: Optional[int] = Query(default=None),
    state: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    market_id: Optional[int] = Query(default=None),
    price_type: str = Query(default="mandi_modal", pattern="^(mandi_modal|msp|all)$"),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    q = db.query(MarketPrice)
    if commodity:
        q = q.filter(_commodity_filter_clause(commodity))
    if crop_id is not None:
        q = q.filter(MarketPrice.crop_id == crop_id)
    if state:
        q = q.filter(MarketPrice.state.ilike(f"%{state.strip()}%"))
    if district:
        q = q.filter(sqlalchemy_district_filter(MarketPrice.district, district))
    if market_id is not None:
        q = q.filter(MarketPrice.market_id == market_id)
    if price_type != "all":
        q = q.filter(MarketPrice.price_type == price_type)
    if date_from:
        q = q.filter(MarketPrice.arrival_date >= date_from)
    if date_to:
        q = q.filter(MarketPrice.arrival_date <= date_to)

    rows = q.order_by(desc(MarketPrice.arrival_date), desc(MarketPrice.id)).limit(limit).all()

    last_sync_at = (
        db.query(func.max(DataSource.last_successful_sync_at))
        .filter(
            DataSource.is_active.is_(True),
            ~DataSource.provider_key.in_(("cwc_ulip_warehouse", "cwc_wdra_csv_import")),
        )
        .scalar()
    )
    last_live_api_sync_at = (
        db.query(func.max(DataSource.last_successful_sync_at))
        .filter(
            DataSource.is_active.is_(True),
            DataSource.provider_key.in_(("data_gov_agmarknet", "ceda_agmarknet")),
        )
        .scalar()
    )
    last_archive_import_at = (
        db.query(func.max(DataSource.last_successful_sync_at))
        .filter(
            DataSource.is_active.is_(True),
            DataSource.provider_key.in_(("official_csv_import", "agmarknet_historical_archive")),
        )
        .scalar()
    )
    latest_arrival = db.query(func.max(MarketPrice.arrival_date)).scalar()

    today_ist = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    if not rows:
        return {
            "available": False,
            "overall_freshness_status": "no_data",
            "overall_freshness_label": "No data available",
            "message": (
                "No government-reported market price records matched your filter. "
                "Synchronize from data.gov.in or import official AGMARKNET CSV data in the Admin panel."
            ),
            "last_successful_sync_at": last_sync_at,
            "last_live_api_sync_at": last_live_api_sync_at,
            "last_archive_import_at": last_archive_import_at,
            "latest_arrival_date": latest_arrival,
            "price_freshness_note": "Government mandi prices are periodic reported prices, not second-by-second live ticks.",
            "records": [],
        }

    serialized_rows: List[MarketPriceOut] = []
    for r in rows:
        f_status, f_label, f_age = classify_price_freshness(r.arrival_date, today_ist)
        item = MarketPriceOut.model_validate(r)
        item.freshness_status = f_status
        item.freshness_label = f_label
        item.price_age_days = f_age or 0
        serialized_rows.append(item)

    newest_in_rows = max(r.arrival_date for r in rows)
    ov_status, ov_label, _ = classify_price_freshness(newest_in_rows, today_ist)

    return {
        "available": True,
        "count": len(serialized_rows),
        "overall_freshness_status": ov_status,
        "overall_freshness_label": ov_label,
        "last_successful_sync_at": last_sync_at,
        "last_live_api_sync_at": last_live_api_sync_at,
        "last_archive_import_at": last_archive_import_at,
        "latest_arrival_date": latest_arrival,
        "price_freshness_note": (
            f"Freshness status: {ov_label} (newest matched report: {newest_in_rows.isoformat()}). "
            "Always verify arrival_date; old historical archives are never current market prices."
        ),
        "records": serialized_rows,
    }


@router.get("/prices/history", response_model=List[MarketPriceOut])
def get_price_history(
    commodity: str = Query(..., min_length=2),
    market_id: Optional[int] = Query(default=None),
    district: Optional[str] = Query(default=None),
    limit: int = Query(default=365, ge=10, le=2000),
    db: Session = Depends(get_db),
):
    q = db.query(MarketPrice).filter(
        _commodity_filter_clause(commodity),
        MarketPrice.price_type == "mandi_modal",
    )
    if market_id is not None:
        q = q.filter(MarketPrice.market_id == market_id)
    if district:
        q = q.filter(sqlalchemy_district_filter(MarketPrice.district, district))

    rows = q.order_by(desc(MarketPrice.arrival_date)).limit(limit).all()
    rows.reverse()
    today_ist = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    out: List[MarketPriceOut] = []
    for r in rows:
        f_status, f_label, f_age = classify_price_freshness(r.arrival_date, today_ist)
        item = MarketPriceOut.model_validate(r)
        item.freshness_status = f_status
        item.freshness_label = f_label
        item.price_age_days = f_age or 0
        out.append(item)
    return out


@router.get("/sources", response_model=List[DataSourceOut])
def list_data_sources(db: Session = Depends(get_db)):
    return (
        db.query(DataSource)
        .filter(~DataSource.provider_key.in_(("cwc_ulip_warehouse", "cwc_wdra_csv_import")))
        .order_by(DataSource.id)
        .all()
    )


@router.get("/sync-logs", response_model=List[DataSyncLogOut])
def list_sync_logs(
    limit: int = Query(default=30, ge=1, le=200),
    db: Session = Depends(get_db),
):
    logs = db.query(DataSyncLog).order_by(desc(DataSyncLog.started_at)).limit(limit).all()
    source_map = {s.id: s.name for s in db.query(DataSource).all()}
    return [
        DataSyncLogOut(
            id=l.id,
            data_source_id=l.data_source_id,
            source_name=source_map.get(l.data_source_id),
            sync_type=l.sync_type,
            status=l.status,
            records_fetched=l.records_fetched,
            records_inserted=l.records_inserted,
            records_skipped_duplicate=l.records_skipped_duplicate,
            records_failed=l.records_failed,
            error_message=l.error_message,
            started_at=l.started_at,
            completed_at=l.completed_at,
        )
        for l in logs
    ]


@router.get("/sync/csv-template", response_class=PlainTextResponse)
def download_official_csv_template():
    """Returns a header-only CSV template matching official AGMARKNET / data.gov.in exports."""
    return (
        "State,District,Market,Commodity,Variety,Grade,Arrival_Date,Min_Price,Max_Price,Modal_Price,Arrivals_Tonnes,Price_Type\n"
    )


@router.post("/sync/trigger", response_model=DataSyncLogOut)
async def trigger_market_sync(
    payload: SyncTriggerRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    provider = get_market_provider(payload.provider_key)
    source = db.query(DataSource).filter(DataSource.provider_key == provider.provider_key).first()
    if not source:
        source = DataSource(
            name=provider.source_name,
            provider_key=provider.provider_key,
            base_url="https://api.data.gov.in/" if provider.provider_key == "data_gov_agmarknet" else "https://api.ceda.ashoka.edu.in/",
            description="Official / authorized agricultural market price API provider.",
            is_official=True,
            is_active=True,
        )
        db.add(source)
        db.commit()
        db.refresh(source)

    records, err = await provider.fetch_records(
        state=payload.state, commodity=payload.commodity, limit=payload.limit
    )
    log = persist_market_records(
        db=db,
        data_source=source,
        records=records,
        sync_type="manual",
        error_message=err,
    )
    log_admin_action(
        db,
        admin_user,
        action="trigger_market_sync",
        entity_type="data_sync",
        entity_id=log.id,
        details=f"provider={provider.provider_key}, status={log.status}, inserted={log.records_inserted}",
    )
    db.commit()
    return DataSyncLogOut(
        id=log.id,
        data_source_id=log.data_source_id,
        source_name=source.name,
        sync_type=log.sync_type,
        status=log.status,
        records_fetched=log.records_fetched,
        records_inserted=log.records_inserted,
        records_skipped_duplicate=log.records_skipped_duplicate,
        records_failed=log.records_failed,
        error_message=log.error_message,
        started_at=log.started_at,
        completed_at=log.completed_at,
    )


@router.post("/sync/import-csv", response_model=DataSyncLogOut)
async def import_official_csv(
    file: UploadFile = File(...),
    source_label: str = Form(default="AGMARKNET Official CSV Import"),
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    raw = await file.read()
    try:
        csv_text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        csv_text = raw.decode("latin-1")

    records, failed_rows = parse_agmarknet_csv_content(csv_text, source_label=source_label)
    if not records and failed_rows == 0:
        raise HTTPException(status_code=400, detail="Uploaded CSV file is empty or missing required headers")

    source = db.query(DataSource).filter(DataSource.provider_key == "official_csv_import").first()
    if not source:
        source = DataSource(
            name="AGMARKNET / Official CSV Import",
            provider_key="official_csv_import",
            base_url="https://agmarknet.gov.in/",
            description="Official AGMARKNET / data.gov.in CSV market price import.",
            is_official=True,
            is_active=True,
        )
        db.add(source)
        db.commit()
        db.refresh(source)

    log = persist_market_records(
        db=db,
        data_source=source,
        records=records,
        sync_type="csv_import",
        initial_failed=failed_rows,
    )
    log_admin_action(
        db,
        admin_user,
        action="import_market_csv",
        entity_type="data_sync",
        entity_id=log.id,
        details=f"source={source_label}, inserted={log.records_inserted}, skipped={log.records_skipped_duplicate}",
    )
    db.commit()
    return DataSyncLogOut(
        id=log.id,
        data_source_id=log.data_source_id,
        source_name=source.name,
        sync_type=log.sync_type,
        status=log.status,
        records_fetched=log.records_fetched,
        records_inserted=log.records_inserted,
        records_skipped_duplicate=log.records_skipped_duplicate,
        records_failed=log.records_failed,
        error_message=log.error_message,
        started_at=log.started_at,
        completed_at=log.completed_at,
    )


@router.post("/recommend", response_model=MarketRecommendationResponse)
def recommend_best_markets(
    payload: MarketRecommendationRequest,
    db: Session = Depends(get_db),
):
    crop: Optional[Crop] = None
    if payload.crop_id is not None:
        crop = db.query(Crop).filter(Crop.id == payload.crop_id).first()
        if not crop:
            raise HTTPException(status_code=404, detail="Crop not found")
    elif payload.commodity_name and payload.commodity_name.strip():
        canon = resolve_canonical_crop_name(payload.commodity_name.strip())
        crop = (
            db.query(Crop)
            .filter(sqlalchemy_commodity_filter(Crop.name, payload.commodity_name.strip(), canon))
            .first()
        )
    else:
        raise HTTPException(status_code=422, detail="Either crop_id or commodity_name is required")

    if crop:
        commodity = (crop.agmarknet_commodity_name or crop.name).strip()
        crop_comm_filter = (MarketPrice.crop_id == crop.id) | sqlalchemy_commodity_filter(
            MarketPrice.commodity_name, crop.name, crop.agmarknet_commodity_name
        )
    else:
        commodity = resolve_canonical_crop_name(payload.commodity_name.strip())
        crop_comm_filter = sqlalchemy_commodity_filter(
            MarketPrice.commodity_name, payload.commodity_name.strip(), commodity
        )

    display_name = crop.name if crop else commodity
    markets = db.query(Market).filter(Market.state.ilike(f"%{payload.state.strip()}%")).all()
    today_ist = datetime.now(ZoneInfo("Asia/Kolkata")).date()

    # Determine newest available price date for this crop across all state markets
    newest_crop_date = (
        db.query(func.max(MarketPrice.arrival_date))
        .filter(MarketPrice.price_type == "mandi_modal", crop_comm_filter)
        .scalar()
    )
    has_recent_crop_data = newest_crop_date is not None and (today_ist - newest_crop_date).days <= 30

    items: List[MarketRecommendationItem] = []
    unmapped_items: List[UnmappedMarketPriceItem] = []
    excluded_stale_markets = 0
    for m in markets:
        latest_price = (
            db.query(MarketPrice)
            .filter(
                MarketPrice.market_id == m.id,
                MarketPrice.price_type == "mandi_modal",
                crop_comm_filter,
            )
            .order_by(desc(MarketPrice.arrival_date))
            .first()
        )
        if not latest_price:
            continue

        price_age_days = max(0, (today_ist - latest_price.arrival_date).days)
        is_historical = price_age_days > 30
        if has_recent_crop_data and price_age_days > 90:
            excluded_stale_markets += 1
            continue

        if m.latitude is None or m.longitude is None:
            unmapped_items.append(
                UnmappedMarketPriceItem(
                    market_id=m.id,
                    market_name=m.name,
                    district=m.district,
                    state=m.state,
                    latest_modal_price=latest_price.modal_price,
                    latest_price_date=latest_price.arrival_date,
                    price_age_days=price_age_days,
                    is_historical=is_historical,
                    source_name=latest_price.source_name,
                    note="Verified APMC coordinates not available; shown for modal price visibility without invented distance.",
                )
            )
            continue

        dist_km = haversine_km(payload.origin_latitude, payload.origin_longitude, m.latitude, m.longitude)
        eval_price = latest_price.modal_price if payload.farmer_expected_price is None else (
            0.5 * latest_price.modal_price + 0.5 * payload.farmer_expected_price
        )
        gross_rev = round(eval_price * payload.quantity_quintals, 2)
        est_transport = round(dist_km * payload.transport_cost_per_km_per_quintal * payload.quantity_quintals, 2)
        net_rev = round(
            gross_rev - est_transport - payload.loading_handling_cost_inr - payload.other_expenses_inr,
            2,
        )

        freshness_prefix = f"[Historical: {latest_price.arrival_date.isoformat()}] " if is_historical else ""
        reason = (
            f"{freshness_prefix}Modal price INR {latest_price.modal_price:,.0f}/qtl ({latest_price.arrival_date.isoformat()}, "
            f"{latest_price.source_name}) at {dist_km} km; est. gross INR {gross_rev:,.0f} - transport INR {est_transport:,.0f} "
            f"- handling/other INR {(payload.loading_handling_cost_inr + payload.other_expenses_inr):,.0f} = net INR {net_rev:,.0f}."
        )
        items.append(
            MarketRecommendationItem(
                market_id=m.id,
                market_name=m.name,
                district=m.district,
                state=m.state,
                latitude=m.latitude,
                longitude=m.longitude,
                distance_km=dist_km,
                latest_modal_price=latest_price.modal_price,
                latest_price_date=latest_price.arrival_date,
                price_age_days=price_age_days,
                is_historical=is_historical,
                source_name=latest_price.source_name,
                expected_gross_revenue_inr=gross_rev,
                estimated_transport_cost_inr=est_transport,
                loading_handling_cost_inr=payload.loading_handling_cost_inr,
                other_expenses_inr=payload.other_expenses_inr,
                estimated_net_revenue_inr=net_rev,
                recommendation_reason=reason,
                is_recommended=False,
            )
        )

    items.sort(key=lambda x: x.estimated_net_revenue_inr, reverse=True)
    if items:
        items[0].is_recommended = True
        items[0].recommendation_reason = (
            "Highest estimated net revenue (not just highest modal price): " + items[0].recommendation_reason
        )

    all_dates = [it.latest_price_date for it in items] + [um.latest_price_date for um in unmapped_items]
    newest_used = max(all_dates, default=newest_crop_date)
    oldest_used = min(all_dates, default=newest_crop_date)
    any_hist = any(it.is_historical for it in items) or any(um.is_historical for um in unmapped_items)
    all_hist = bool(all_dates) and all(it.is_historical for it in items) and all(um.is_historical for um in unmapped_items)

    freshness_status = "no_data"
    freshness_warning: Optional[str] = None
    if items or unmapped_items:
        if all_hist:
            freshness_status = "historical_archive_only"
            max_age = max(
                [it.price_age_days for it in items] + [um.price_age_days for um in unmapped_items],
                default=0,
            )
            freshness_warning = (
                f"Historical Data Notice: No current/recent (<30 days) government mandi prices exist for {display_name}. "
                f"Recommendations below use the newest available verified historical records ({oldest_used} to {newest_used}, "
                f"up to {max_age} days old). Configure DATA_GOV_API_KEY or upload a recent AGMARKNET CSV in Admin Dashboard for current rates."
            )
        elif any_hist:
            freshness_status = "mixed"
            freshness_warning = (
                f"Mixed Freshness Notice: Some markets reflect historical records older than 30 days ({oldest_used} to {newest_used}). "
                "Check individual market reporting dates before dispatch."
            )
        else:
            freshness_status = "recent"

    skipped_missing_coords = len(unmapped_items)
    unmapped_items.sort(key=lambda u: u.latest_modal_price, reverse=True)
    extra_notes: List[str] = []
    if excluded_stale_markets > 0:
        extra_notes.append(
            f"{excluded_stale_markets} market(s) with only stale (>90 days old) prices were excluded because recent prices are available."
        )
    if skipped_missing_coords > 0:
        extra_notes.append(
            f"{skipped_missing_coords} additional market(s) had reported prices for {display_name} "
            "but lacked verified APMC coordinates; they are listed separately without invented distance."
        )
    if payload.transport_cost_per_km_per_quintal == 0:
        extra_notes.append("Freight per km/quintal was set to INR 0; enter carrier rates for realistic net return.")

    cost_note = (
        "Distance uses straight-line (Haversine) km to APMC coordinates; transport, loading, and other expenses "
        "are user-parameterized estimates rather than binding carrier quotations."
    )
    if extra_notes:
        cost_note = f"{cost_note} {' '.join(extra_notes)}"

    return MarketRecommendationResponse(
        crop_name=display_name,
        quantity_quintals=payload.quantity_quintals,
        price_basis_note=(
            "Prioritizes latest stored official government mandi modal prices across all Karnataka districts "
            "(with farmer expected price blended 50/50 if entered)."
        ),
        cost_estimation_note=cost_note,
        price_freshness_status=freshness_status,
        newest_price_date=newest_used,
        oldest_price_date=oldest_used,
        freshness_warning=freshness_warning,
        skipped_missing_coordinates_count=skipped_missing_coords,
        excluded_stale_markets_count=excluded_stale_markets,
        recommendations=items,
        unmapped_markets=unmapped_items,
    )


@router.post("/transport-calculator", response_model=TransportCalcResponse)
def calculate_transport_cost(payload: TransportCalcRequest):
    freight = round(payload.distance_km * payload.cost_per_km_inr, 2)
    total = round(freight + payload.loading_unloading_inr + payload.toll_and_other_inr, 2)
    per_qtl = round(total / payload.quantity_quintals, 2)
    return TransportCalcResponse(
        distance_km=payload.distance_km,
        vehicle_type=payload.vehicle_type,
        quantity_quintals=payload.quantity_quintals,
        freight_cost_inr=freight,
        loading_unloading_inr=payload.loading_unloading_inr,
        toll_and_other_inr=payload.toll_and_other_inr,
        total_transport_cost_inr=total,
        cost_per_quintal_inr=per_qtl,
        note="Estimated transport expense based on user-entered distance and per-km vehicle rate.",
    )
