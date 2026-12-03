from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload
from app.core.deps import get_current_user, require_farmer
from app.database.session import get_db
from app.models.catalogue import Crop
from app.models.engagement import GroupSelling, GroupSellingMember, Notification, PriceAlert
from app.models.market import Market
from app.models.user import User
from app.schemas.engagement import (
    GroupMemberOut,
    GroupSellingCreate,
    GroupSellingJoin,
    GroupSellingOut,
    NotificationOut,
    PriceAlertCreate,
    PriceAlertOut,
)

router = APIRouter(prefix="/engagement", tags=["Alerts, Notifications & Group Selling"])


@router.get("/notifications", response_model=List[NotificationOut])
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(desc(Notification.created_at))
        .limit(50)
        .all()
    )


@router.post("/notifications/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return notif


@router.post("/notifications/read-all")
def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(Notification).filter(
        Notification.user_id == current_user.id, Notification.is_read.is_(False)
    ).update({"is_read": True})
    db.commit()
    return {"status": "ok"}


@router.get("/price-alerts", response_model=List[PriceAlertOut])
def list_price_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alerts = (
        db.query(PriceAlert)
        .filter(PriceAlert.user_id == current_user.id)
        .order_by(desc(PriceAlert.created_at))
        .all()
    )
    crop_map = {c.id: c.name for c in db.query(Crop).all()}
    market_map = {m.id: m.name for m in db.query(Market).all()}
    return [
        PriceAlertOut(
            id=a.id,
            user_id=a.user_id,
            crop_id=a.crop_id,
            crop_name=crop_map.get(a.crop_id),
            market_id=a.market_id,
            market_name=market_map.get(a.market_id) if a.market_id else "Any Karnataka Market",
            target_price_per_quintal=a.target_price_per_quintal,
            condition=a.condition,
            alert_basis=a.alert_basis,
            is_active=a.is_active,
            last_triggered_at=a.last_triggered_at,
            created_at=a.created_at,
        )
        for a in alerts
    ]


@router.post("/price-alerts", response_model=PriceAlertOut, status_code=status.HTTP_201_CREATED)
def create_price_alert(
    payload: PriceAlertCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    crop = db.query(Crop).filter(Crop.id == payload.crop_id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")
    market_name = "Any Karnataka Market"
    if payload.market_id is not None:
        mkt = db.query(Market).filter(Market.id == payload.market_id).first()
        if not mkt:
            raise HTTPException(status_code=404, detail="Market not found")
        market_name = mkt.name

    alert = PriceAlert(
        user_id=current_user.id,
        crop_id=payload.crop_id,
        market_id=payload.market_id,
        target_price_per_quintal=payload.target_price_per_quintal,
        condition=payload.condition,
        alert_basis=payload.alert_basis,
        is_active=True,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return PriceAlertOut(
        id=alert.id,
        user_id=alert.user_id,
        crop_id=alert.crop_id,
        crop_name=crop.name,
        market_id=alert.market_id,
        market_name=market_name,
        target_price_per_quintal=alert.target_price_per_quintal,
        condition=alert.condition,
        alert_basis=alert.alert_basis,
        is_active=alert.is_active,
        last_triggered_at=alert.last_triggered_at,
        created_at=alert.created_at,
    )


@router.delete("/price-alerts/{alert_id}")
def delete_price_alert(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alert = (
        db.query(PriceAlert)
        .filter(PriceAlert.id == alert_id, PriceAlert.user_id == current_user.id)
        .first()
    )
    if not alert:
        raise HTTPException(status_code=404, detail="Price alert not found")
    db.delete(alert)
    db.commit()
    return {"status": "deleted"}


def _serialize_group(g: GroupSelling, db: Session) -> GroupSellingOut:
    user_ids = {g.creator_farmer_id} | {m.farmer_id for m in g.members}
    user_map = {u.id: u.full_name for u in db.query(User).filter(User.id.in_(user_ids)).all()}
    crop_name = db.query(Crop.name).filter(Crop.id == g.crop_id).scalar()
    return GroupSellingOut(
        id=g.id,
        creator_farmer_id=g.creator_farmer_id,
        creator_name=user_map.get(g.creator_farmer_id),
        crop_id=g.crop_id,
        crop_name=crop_name,
        title=g.title,
        district=g.district,
        target_quantity_quintals=g.target_quantity_quintals,
        current_quantity_quintals=g.current_quantity_quintals,
        asking_price_per_quintal=g.asking_price_per_quintal,
        harvest_window_end=g.harvest_window_end,
        description=g.description,
        status=g.status,
        members=[
            GroupMemberOut(
                id=m.id,
                farmer_id=m.farmer_id,
                farmer_name=user_map.get(m.farmer_id),
                contributed_quantity_quintals=m.contributed_quantity_quintals,
                notes=m.notes,
                joined_at=m.joined_at,
            )
            for m in g.members
        ],
        created_at=g.created_at,
    )


@router.get("/group-selling", response_model=List[GroupSellingOut])
def list_group_selling(db: Session = Depends(get_db)):
    groups = (
        db.query(GroupSelling)
        .options(joinedload(GroupSelling.members))
        .order_by(desc(GroupSelling.created_at))
        .all()
    )
    return [_serialize_group(g, db) for g in groups]


@router.post("/group-selling", response_model=GroupSellingOut, status_code=status.HTTP_201_CREATED)
def create_group_selling(
    payload: GroupSellingCreate,
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    crop = db.query(Crop).filter(Crop.id == payload.crop_id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")

    initial_qty = payload.initial_contribution_quintals
    status_val = "ready_for_bulk_buyers" if initial_qty >= payload.target_quantity_quintals else "open"

    group = GroupSelling(
        creator_farmer_id=current_user.id,
        crop_id=payload.crop_id,
        title=payload.title.strip(),
        district=payload.district.strip(),
        target_quantity_quintals=payload.target_quantity_quintals,
        current_quantity_quintals=initial_qty,
        asking_price_per_quintal=payload.asking_price_per_quintal,
        harvest_window_end=payload.harvest_window_end,
        description=payload.description,
        status=status_val,
    )
    db.add(group)
    db.flush()

    db.add(
        GroupSellingMember(
            group_id=group.id,
            farmer_id=current_user.id,
            contributed_quantity_quintals=initial_qty,
            notes="Group pool organizer",
        )
    )
    db.commit()
    group = (
        db.query(GroupSelling)
        .options(joinedload(GroupSelling.members))
        .filter(GroupSelling.id == group.id)
        .first()
    )
    return _serialize_group(group, db)


@router.post("/group-selling/{group_id}/join", response_model=GroupSellingOut)
def join_group_selling(
    group_id: int,
    payload: GroupSellingJoin,
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    group = (
        db.query(GroupSelling)
        .options(joinedload(GroupSelling.members))
        .filter(GroupSelling.id == group_id)
        .first()
    )
    if not group:
        raise HTTPException(status_code=404, detail="Group selling pool not found")
    if group.status == "closed":
        raise HTTPException(status_code=400, detail="This group selling pool is closed")

    existing = (
        db.query(GroupSellingMember)
        .filter(GroupSellingMember.group_id == group_id, GroupSellingMember.farmer_id == current_user.id)
        .first()
    )
    if existing:
        existing.contributed_quantity_quintals = round(
            existing.contributed_quantity_quintals + payload.contributed_quantity_quintals, 2
        )
        if payload.notes:
            existing.notes = payload.notes
    else:
        db.add(
            GroupSellingMember(
                group_id=group_id,
                farmer_id=current_user.id,
                contributed_quantity_quintals=payload.contributed_quantity_quintals,
                notes=payload.notes,
            )
        )

    group.current_quantity_quintals = round(
        group.current_quantity_quintals + payload.contributed_quantity_quintals, 2
    )
    if group.current_quantity_quintals >= group.target_quantity_quintals:
        group.status = "ready_for_bulk_buyers"

    db.commit()
    group = (
        db.query(GroupSelling)
        .options(joinedload(GroupSelling.members))
        .filter(GroupSelling.id == group_id)
        .first()
    )
    return _serialize_group(group, db)
