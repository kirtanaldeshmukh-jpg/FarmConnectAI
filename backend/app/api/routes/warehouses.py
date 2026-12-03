from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import PlainTextResponse
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session
from app.core.deps import get_current_user, require_admin
from app.database.session import get_db
from app.models.engagement import Notification
from app.models.market import DataSource
from app.models.user import User
from app.models.warehouse import Warehouse, WarehouseEnquiry
from app.schemas.market import DataSourceOut, DataSyncLogOut
from app.schemas.warehouse import (
    WarehouseCreate,
    WarehouseEnquiryCreate,
    WarehouseEnquiryOut,
    WarehouseEnquiryStatusUpdate,
    WarehouseOut,
    WarehouseUpdate,
)
from app.services.audit_service import log_admin_action
from app.services.crop_aliases import sqlalchemy_district_filter
from app.services.email_service import email_user_by_id
from app.services.market_data_service import haversine_km
from app.services.warehouse_data_service import (
    CwcUlipWarehouseProvider,
    WAREHOUSE_PROVIDER_KEYS,
    ensure_warehouse_data_sources,
    parse_cwc_wdra_csv_content,
    persist_warehouse_records,
)

router = APIRouter(prefix="/warehouses", tags=["Godowns & Agricultural Warehouses"])


def _serialize_warehouse(
    w: Warehouse,
    origin_lat: Optional[float] = None,
    origin_lon: Optional[float] = None,
) -> WarehouseOut:
    out = WarehouseOut.model_validate(w)
    if (
        origin_lat is not None
        and origin_lon is not None
        and w.latitude is not None
        and w.longitude is not None
    ):
        out.distance_km = haversine_km(origin_lat, origin_lon, w.latitude, w.longitude)
    return out


def _serialize_enquiry(e: WarehouseEnquiry, db: Session) -> WarehouseEnquiryOut:
    wh = db.query(Warehouse).filter(Warehouse.id == e.warehouse_id).first()
    usr = db.query(User).filter(User.id == e.user_id).first()
    return WarehouseEnquiryOut(
        id=e.id,
        warehouse_id=e.warehouse_id,
        warehouse_name=wh.name if wh else None,
        warehouse_district=wh.district if wh else None,
        user_id=e.user_id,
        requester_name=usr.full_name if usr else None,
        commodity_name=e.commodity_name,
        quantity_mt=e.quantity_mt,
        expected_storage_days=e.expected_storage_days,
        preferred_start_date=e.preferred_start_date,
        purpose=e.purpose,
        message=e.message,
        status=e.status,
        operator_notes=e.operator_notes,
        created_at=e.created_at,
    )


@router.get("/", response_model=List[WarehouseOut])
def list_warehouses(
    district: Optional[str] = Query(default=None),
    taluk: Optional[str] = Query(default=None),
    storage_type: Optional[str] = Query(default=None),
    ownership_type: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    origin_lat: Optional[float] = Query(default=None, ge=-90, le=90),
    origin_lon: Optional[float] = Query(default=None, ge=-180, le=180),
    include_inactive: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    q = db.query(Warehouse)
    if not include_inactive:
        q = q.filter(Warehouse.is_active.is_(True))
    if district:
        q = q.filter(sqlalchemy_district_filter(Warehouse.district, district))
    if taluk:
        q = q.filter(
            or_(
                Warehouse.taluk.ilike(f"%{taluk.strip()}%"),
                Warehouse.address.ilike(f"%{taluk.strip()}%"),
                Warehouse.name.ilike(f"%{taluk.strip()}%"),
            )
        )
    if storage_type:
        q = q.filter(Warehouse.storage_type == storage_type.strip().lower())
    if ownership_type:
        q = q.filter(Warehouse.ownership_type == ownership_type.strip().lower())
    if search and search.strip():
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Warehouse.name.ilike(term),
                Warehouse.operator_name.ilike(term),
                Warehouse.address.ilike(term),
                Warehouse.district.ilike(term),
                Warehouse.taluk.ilike(term),
                Warehouse.supported_commodities.ilike(term),
            )
        )

    rows = q.order_by(Warehouse.district.asc(), Warehouse.name.asc()).all()
    items = [_serialize_warehouse(w, origin_lat, origin_lon) for w in rows]
    if origin_lat is not None and origin_lon is not None:
        items.sort(key=lambda x: (x.distance_km is None, x.distance_km if x.distance_km is not None else 999999.0, x.name))
    return items


@router.get("/enquiries", response_model=List[WarehouseEnquiryOut])
def list_warehouse_enquiries(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(WarehouseEnquiry)
    if current_user.role != "admin":
        q = q.filter(WarehouseEnquiry.user_id == current_user.id)
    rows = q.order_by(desc(WarehouseEnquiry.created_at)).all()
    return [_serialize_enquiry(e, db) for e in rows]


@router.get("/sources", response_model=List[DataSourceOut])
def list_warehouse_data_sources(db: Session = Depends(get_db)):
    ensure_warehouse_data_sources(db)
    return (
        db.query(DataSource)
        .filter(DataSource.provider_key.in_(WAREHOUSE_PROVIDER_KEYS))
        .order_by(DataSource.id)
        .all()
    )


@router.get("/sync/csv-template", response_class=PlainTextResponse)
def download_warehouse_csv_template():
    """Returns a header-only CSV template for CWC / WDRA official warehouse directory imports."""
    return (
        "Name,Operator_Name,Ownership_Type,Storage_Type,District,Taluk,State,Address,"
        "Capacity_MT,WDRA_Reg_No,Contact_Phone,Contact_Email,Supported_Commodities,Latitude,Longitude,Source_Of_Information\n"
    )


@router.post("/sync/trigger", response_model=DataSyncLogOut)
async def trigger_cwc_warehouse_sync(
    state: str = Query(default="Karnataka"),
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    sources = ensure_warehouse_data_sources(db)
    source = sources["cwc_ulip_warehouse"]
    provider = CwcUlipWarehouseProvider()
    records, err = await provider.fetch_records(state=state)
    log = persist_warehouse_records(
        db=db,
        data_source=source,
        records=records,
        sync_type="manual",
        error_message=err,
    )
    log_admin_action(
        db,
        admin_user,
        action="trigger_warehouse_sync",
        entity_type="warehouse_sync",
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
async def import_official_warehouse_csv(
    file: UploadFile = File(...),
    source_label: str = Form(default="CWC / WDRA Official Directory CSV"),
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    raw = await file.read()
    try:
        csv_text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        csv_text = raw.decode("latin-1")

    records, failed_rows = parse_cwc_wdra_csv_content(csv_text, source_label=source_label)
    if not records and failed_rows == 0:
        raise HTTPException(status_code=400, detail="Uploaded warehouse CSV is empty or missing headers")

    sources = ensure_warehouse_data_sources(db)
    source = sources["cwc_wdra_csv_import"]
    log = persist_warehouse_records(
        db=db,
        data_source=source,
        records=records,
        sync_type="csv_import",
        initial_failed=failed_rows,
    )
    log_admin_action(
        db,
        admin_user,
        action="import_warehouse_csv",
        entity_type="warehouse_sync",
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


@router.get("/{warehouse_id}", response_model=WarehouseOut)
def get_warehouse_detail(warehouse_id: int, db: Session = Depends(get_db)):
    w = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
    if not w:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    return WarehouseOut.model_validate(w)


@router.post("/{warehouse_id}/enquiries", response_model=WarehouseEnquiryOut, status_code=status.HTTP_201_CREATED)
def submit_warehouse_enquiry(
    warehouse_id: int,
    payload: WarehouseEnquiryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wh = db.query(Warehouse).filter(Warehouse.id == warehouse_id, Warehouse.is_active.is_(True)).first()
    if not wh:
        raise HTTPException(status_code=404, detail="Active warehouse not found")
    if payload.purpose == "booking_request" and not wh.public_booking_confirmed:
        # Honest fallback: accept as enquiry / pending confirmation without claiming instant booking
        purpose_saved = "booking_request"
        note = "Public online booking not yet confirmed by operator; logged as pending operator confirmation."
    else:
        purpose_saved = payload.purpose
        note = None

    enq = WarehouseEnquiry(
        warehouse_id=wh.id,
        user_id=current_user.id,
        commodity_name=payload.commodity_name.strip(),
        quantity_mt=payload.quantity_mt,
        expected_storage_days=payload.expected_storage_days,
        preferred_start_date=payload.preferred_start_date,
        purpose=purpose_saved,
        message=payload.message.strip(),
        status="pending_operator_confirmation",
        operator_notes=note,
    )
    db.add(enq)
    db.flush()
    db.add(
        Notification(
            user_id=current_user.id,
            title=f"Storage {purpose_saved.replace('_', ' ').title()} Submitted: {wh.name}",
            message=(
                f"Submitted for {payload.quantity_mt} MT of {payload.commodity_name}. "
                "Status is pending warehouse operator confirmation."
            ),
            notification_type="warehouse_enquiry",
            related_entity_type="warehouse_enquiry",
            related_entity_id=enq.id,
        )
    )
    db.commit()
    db.refresh(enq)
    return _serialize_enquiry(enq, db)


@router.put("/enquiries/{enquiry_id}/status", response_model=WarehouseEnquiryOut)
def update_warehouse_enquiry_status(
    enquiry_id: int,
    payload: WarehouseEnquiryStatusUpdate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    enq = db.query(WarehouseEnquiry).filter(WarehouseEnquiry.id == enquiry_id).first()
    if not enq:
        raise HTTPException(status_code=404, detail="Warehouse enquiry not found")

    enq.status = payload.status
    if payload.operator_notes is not None:
        enq.operator_notes = payload.operator_notes.strip()

    wh = db.query(Warehouse).filter(Warehouse.id == enq.warehouse_id).first()
    title = f"Warehouse Enquiry Update: {wh.name if wh else enq.warehouse_id}"
    msg = f"Your storage request status is now '{enq.status.replace('_', ' ')}'."
    db.add(
        Notification(
            user_id=enq.user_id,
            title=title,
            message=msg,
            notification_type="warehouse_enquiry",
            related_entity_type="warehouse_enquiry",
            related_entity_id=enq.id,
        )
    )
    email_user_by_id(db, enq.user_id, f"[KrishiSetu Karnataka] {title}", msg)
    log_admin_action(
        db,
        admin_user,
        action="update_warehouse_enquiry_status",
        entity_type="warehouse_enquiry",
        entity_id=enq.id,
        details=f"status={enq.status}",
    )
    db.commit()
    db.refresh(enq)
    return _serialize_enquiry(enq, db)


@router.post("/", response_model=WarehouseOut, status_code=status.HTTP_201_CREATED)
def create_warehouse(
    payload: WarehouseCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    wh = Warehouse(**payload.model_dump(), is_active=True)
    db.add(wh)
    db.flush()
    log_admin_action(
        db,
        admin_user,
        action="create_warehouse",
        entity_type="warehouse",
        entity_id=wh.id,
        details=f"{wh.name} ({wh.district})",
    )
    db.commit()
    db.refresh(wh)
    return WarehouseOut.model_validate(wh)


@router.put("/{warehouse_id}", response_model=WarehouseOut)
def update_warehouse(
    warehouse_id: int,
    payload: WarehouseUpdate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    wh = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
    if not wh:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(wh, k, v)
    log_admin_action(
        db,
        admin_user,
        action="update_warehouse",
        entity_type="warehouse",
        entity_id=wh.id,
        details=f"updated fields={list(updates.keys())}",
    )
    db.commit()
    db.refresh(wh)
    return WarehouseOut.model_validate(wh)
