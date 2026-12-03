from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import desc, func
from sqlalchemy.orm import Session, joinedload
from app.core.deps import require_admin
from app.database.session import get_db
from app.models.audit import AdminAuditLog
from app.models.catalogue import Crop, CropCategory
from app.models.market import DataSource, DataSyncLog, Market, MarketPrice
from app.models.marketplace import CropListing, Enquiry, Order
from app.models.ml_models import ModelVersion
from app.models.user import BuyerProfile, FarmerProfile, User
from app.models.warehouse import Warehouse, WarehouseEnquiry
from app.schemas.auth import UserOut
from app.services.audit_service import log_admin_action

router = APIRouter(prefix="/admin", tags=["Admin Management"])


class UserVerificationUpdate(BaseModel):
    verification_status: str
    is_active: Optional[bool] = None


@router.get("/stats")
def get_platform_stats(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    total_farmers = db.query(func.count(User.id)).filter(User.role == "farmer").scalar() or 0
    total_buyers = db.query(func.count(User.id)).filter(User.role == "buyer").scalar() or 0
    total_crops = db.query(func.count(Crop.id)).scalar() or 0
    total_categories = db.query(func.count(CropCategory.id)).scalar() or 0
    active_listings = (
        db.query(func.count(CropListing.id))
        .filter(CropListing.status.in_(["active", "partially_sold"]))
        .scalar()
        or 0
    )
    total_orders = db.query(func.count(Order.id)).scalar() or 0
    completed_orders = (
        db.query(func.count(Order.id)).filter(Order.status == "completed").scalar() or 0
    )
    total_gmv = (
        db.query(func.coalesce(func.sum(Order.total_amount_inr), 0.0))
        .filter(Order.status != "cancelled")
        .scalar()
        or 0.0
    )
    total_market_prices = db.query(func.count(MarketPrice.id)).scalar() or 0
    total_markets = db.query(func.count(Market.id)).scalar() or 0
    active_models = (
        db.query(func.count(ModelVersion.id)).filter(ModelVersion.is_active.is_(True)).scalar() or 0
    )
    latest_sync = db.query(DataSyncLog).order_by(desc(DataSyncLog.started_at)).first()

    return {
        "total_farmers": total_farmers,
        "total_buyers": total_buyers,
        "total_crops": total_crops,
        "total_categories": total_categories,
        "active_listings": active_listings,
        "total_orders": total_orders,
        "completed_orders": completed_orders,
        "total_order_volume_inr": round(float(total_gmv), 2),
        "total_market_prices": total_market_prices,
        "total_markets": total_markets,
        "active_ml_models": active_models,
        "latest_sync_status": latest_sync.status if latest_sync else "never_run",
        "latest_sync_at": latest_sync.started_at if latest_sync else None,
    }


@router.get("/users", response_model=List[UserOut])
def list_users(
    role: Optional[str] = Query(default=None),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    q = db.query(User).options(joinedload(User.farmer_profile), joinedload(User.buyer_profile))
    if role:
        q = q.filter(User.role == role)
    users = q.order_by(desc(User.created_at)).all()
    return [UserOut.model_validate(u) for u in users]


@router.put("/users/{user_id}/verify", response_model=UserOut)
def verify_or_update_user(
    user_id: int,
    payload: UserVerificationUpdate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if payload.verification_status not in ("pending", "verified", "rejected"):
        raise HTTPException(status_code=400, detail="verification_status must be pending, verified, or rejected")

    user = (
        db.query(User)
        .options(joinedload(User.farmer_profile), joinedload(User.buyer_profile))
        .filter(User.id == user_id)
        .first()
    )
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_verified = payload.verification_status == "verified"
    if payload.is_active is not None:
        user.is_active = payload.is_active

    if user.farmer_profile:
        user.farmer_profile.verification_status = payload.verification_status
    if user.buyer_profile:
        user.buyer_profile.verification_status = payload.verification_status

    log_admin_action(
        db,
        admin_user,
        action="verify_or_update_user",
        entity_type="user",
        entity_id=user.id,
        details=f"status={payload.verification_status}, active={user.is_active}",
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/audit-logs")
def list_admin_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    logs = db.query(AdminAuditLog).order_by(desc(AdminAuditLog.created_at)).limit(limit).all()
    return [
        {
            "id": l.id,
            "admin_id": l.admin_id,
            "admin_email": l.admin_email,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "details": l.details,
            "created_at": l.created_at,
        }
        for l in logs
    ]


@router.get("/reports")
def get_admin_reports(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    district_listings = (
        db.query(CropListing.district, func.count(CropListing.id), func.sum(CropListing.quantity_quintals))
        .group_by(CropListing.district)
        .all()
    )
    category_counts = (
        db.query(CropCategory.name, func.count(Crop.id))
        .join(Crop, Crop.category_id == CropCategory.id)
        .group_by(CropCategory.name)
        .all()
    )
    enquiries_by_status = (
        db.query(Enquiry.status, func.count(Enquiry.id)).group_by(Enquiry.status).all()
    )
    orders_by_status = (
        db.query(Order.status, func.count(Order.id), func.coalesce(func.sum(Order.total_amount_inr), 0.0))
        .group_by(Order.status)
        .all()
    )

    return {
        "listings_by_district": [
            {"district": d, "listing_count": c, "total_quintals": round(float(q or 0), 2)}
            for d, c, q in district_listings
        ],
        "crops_by_category": [{"category": n, "crop_count": c} for n, c in category_counts],
        "enquiries_by_status": [{"status": s, "count": c} for s, c in enquiries_by_status],
        "orders_by_status": [
            {"status": s, "count": c, "total_inr": round(float(t or 0), 2)}
            for s, c, t in orders_by_status
        ],
    }
