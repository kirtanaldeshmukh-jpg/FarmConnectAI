from datetime import datetime, timezone
import re
from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import asc, desc, func, or_
from sqlalchemy.orm import Session, joinedload
from app.core.deps import get_current_user, require_buyer, require_farmer
from app.database.session import get_db
from app.models.catalogue import Crop
from app.models.engagement import Notification
from app.models.market import MarketPrice
from app.models.marketplace import (
    CropListing,
    Enquiry,
    ListingImage,
    Negotiation,
    Order,
    OrderItem,
    Review,
    TraceabilityRecord,
)
from app.models.user import User
from app.schemas.marketplace import (
    EnquiryCreate,
    EnquiryOut,
    ListingCreate,
    ListingImageOut,
    ListingOut,
    ListingUpdate,
    NegotiationCreate,
    NegotiationOut,
    OrderCreateFromEnquiry,
    OrderItemOut,
    OrderOut,
    OrderStatusUpdate,
    ReviewCreate,
    ReviewOut,
    TraceabilityOut,
)
from app.services.audit_service import log_admin_action
from app.services.crop_aliases import resolve_canonical_crop_name
from app.services.email_service import email_user_by_id
from app.services.image_service import save_uploaded_image
from app.services.traceability_service import generate_listing_traceability

router = APIRouter(prefix="/marketplace", tags=["Direct Farmer-Buyer Marketplace"])


def _create_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    notification_type: str,
    related_entity_type: str,
    related_entity_id: int,
) -> None:
    db.add(
        Notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type,
            related_entity_type=related_entity_type,
            related_entity_id=related_entity_id,
        )
    )
    email_user_by_id(db, user_id, f"[KrishiSetu Karnataka] {title}", message)


def _serialize_listing(listing: CropListing, db: Session) -> ListingOut:
    farmer = db.query(User).options(joinedload(User.farmer_profile)).filter(User.id == listing.farmer_id).first()
    crop = db.query(Crop).options(joinedload(Crop.category), joinedload(Crop.images)).filter(Crop.id == listing.crop_id).first()

    primary_img = next((img.image_url for img in listing.images if img.is_primary), None)
    if not primary_img and listing.images:
        primary_img = listing.images[0].image_url
    if not primary_img and crop and crop.images:
        primary_img = next((img.image_url for img in crop.images if img.is_primary), crop.images[0].image_url)

    latest_mandi = (
        db.query(MarketPrice.modal_price, MarketPrice.arrival_date, MarketPrice.source_name)
        .filter(MarketPrice.crop_id == listing.crop_id, MarketPrice.price_type == "mandi_modal")
        .order_by(desc(MarketPrice.arrival_date))
        .first()
    )
    desc_low = (listing.description or "").lower()
    is_sample_lot = ("sample demo" in desc_low) or ("demo marketplace listing" in desc_low)

    return ListingOut(
        id=listing.id,
        farmer_id=listing.farmer_id,
        farmer_name=farmer.full_name if farmer else None,
        farmer_district=farmer.farmer_profile.district if farmer and farmer.farmer_profile else listing.district,
        farmer_verified=bool(farmer and farmer.is_verified),
        crop_id=listing.crop_id,
        crop_name=crop.name if crop else None,
        category_name=crop.category.name if crop and crop.category else None,
        variety=listing.variety or (crop.variety if crop else None),
        quantity_quintals=listing.quantity_quintals,
        available_quantity_quintals=listing.available_quantity_quintals,
        expected_price_per_quintal=listing.expected_price_per_quintal,
        quality_grade=listing.quality_grade,
        harvest_date=listing.harvest_date,
        state=listing.state,
        district=listing.district,
        location_text=listing.location_text,
        latitude=listing.latitude,
        longitude=listing.longitude,
        description=listing.description,
        status=listing.status,
        images=[ListingImageOut.model_validate(i) for i in listing.images],
        primary_image_url=primary_img or "/uploads/crops/fallback-crop.svg",
        traceability=TraceabilityOut.model_validate(listing.traceability) if listing.traceability else None,
        latest_mandi_modal_price=latest_mandi[0] if latest_mandi else None,
        latest_mandi_modal_date=latest_mandi[1] if latest_mandi else None,
        latest_mandi_source=latest_mandi[2] if latest_mandi else None,
        is_sample=is_sample_lot,
        created_at=listing.created_at,
    )


def _serialize_enquiry(enq: Enquiry, db: Session) -> EnquiryOut:
    buyer = db.query(User).options(joinedload(User.buyer_profile)).filter(User.id == enq.buyer_id).first()
    farmer = db.query(User).filter(User.id == enq.farmer_id).first()
    crop_name = (
        db.query(Crop.name)
        .join(CropListing, CropListing.crop_id == Crop.id)
        .filter(CropListing.id == enq.listing_id)
        .scalar()
    )
    sender_ids = {n.sender_id for n in enq.negotiations}
    sender_map = {
        u.id: u.full_name for u in db.query(User).filter(User.id.in_(sender_ids)).all()
    } if sender_ids else {}

    return EnquiryOut(
        id=enq.id,
        listing_id=enq.listing_id,
        crop_name=crop_name,
        buyer_id=enq.buyer_id,
        buyer_name=buyer.full_name if buyer else None,
        buyer_business_name=buyer.buyer_profile.business_name if buyer and buyer.buyer_profile else None,
        farmer_id=enq.farmer_id,
        farmer_name=farmer.full_name if farmer else None,
        requested_quantity_quintals=enq.requested_quantity_quintals,
        proposed_price_per_quintal=enq.proposed_price_per_quintal,
        message=enq.message,
        status=enq.status,
        negotiations=[
            NegotiationOut(
                id=n.id,
                enquiry_id=n.enquiry_id,
                sender_id=n.sender_id,
                sender_name=sender_map.get(n.sender_id),
                sender_role=n.sender_role,
                offer_price_per_quintal=n.offer_price_per_quintal,
                quantity_quintals=n.quantity_quintals,
                action_type=n.action_type,
                message=n.message,
                created_at=n.created_at,
            )
            for n in enq.negotiations
        ],
        created_at=enq.created_at,
        updated_at=enq.updated_at,
    )


def _serialize_order(order: Order, db: Session) -> OrderOut:
    buyer = db.query(User).filter(User.id == order.buyer_id).first()
    farmer = db.query(User).filter(User.id == order.farmer_id).first()
    crop_ids = [i.crop_id for i in order.items]
    crop_map = {c.id: c.name for c in db.query(Crop).filter(Crop.id.in_(crop_ids)).all()} if crop_ids else {}
    return OrderOut(
        id=order.id,
        order_number=order.order_number,
        enquiry_id=order.enquiry_id,
        buyer_id=order.buyer_id,
        buyer_name=buyer.full_name if buyer else None,
        farmer_id=order.farmer_id,
        farmer_name=farmer.full_name if farmer else None,
        total_amount_inr=order.total_amount_inr,
        delivery_location=order.delivery_location,
        transport_notes=order.transport_notes,
        status=order.status,
        buyer_confirmed_at=order.buyer_confirmed_at,
        farmer_confirmed_at=order.farmer_confirmed_at,
        completed_at=order.completed_at,
        items=[
            OrderItemOut(
                id=i.id,
                listing_id=i.listing_id,
                crop_id=i.crop_id,
                crop_name=crop_map.get(i.crop_id),
                quantity_quintals=i.quantity_quintals,
                agreed_price_per_quintal=i.agreed_price_per_quintal,
                subtotal_inr=i.subtotal_inr,
            )
            for i in order.items
        ],
        created_at=order.created_at,
    )


@router.get("/listings", response_model=List[ListingOut])
def list_listings(
    search: Optional[str] = Query(default=None),
    crop_id: Optional[int] = Query(default=None),
    category_id: Optional[int] = Query(default=None),
    district: Optional[str] = Query(default=None),
    min_quantity: Optional[float] = Query(default=None, ge=0),
    min_price: Optional[float] = Query(default=None, ge=0),
    max_price: Optional[float] = Query(default=None, ge=0),
    sort_by: Optional[str] = Query(default="newest"),
    farmer_id: Optional[int] = Query(default=None),
    status_filter: Optional[str] = Query(default="active"),
    db: Session = Depends(get_db),
):
    q = db.query(CropListing).options(
        joinedload(CropListing.images), joinedload(CropListing.traceability)
    )
    if status_filter and status_filter != "all":
        if status_filter == "active":
            q = q.filter(CropListing.status.in_(["active", "partially_sold"]))
        else:
            q = q.filter(CropListing.status == status_filter)
    if crop_id is not None:
        q = q.filter(CropListing.crop_id == crop_id)
    if category_id is not None:
        q = q.join(Crop, Crop.id == CropListing.crop_id).filter(Crop.category_id == category_id)
    if district:
        q = q.filter(CropListing.district.ilike(f"%{district.strip()}%"))
    if min_quantity is not None:
        q = q.filter(CropListing.available_quantity_quintals >= min_quantity)
    if min_price is not None:
        q = q.filter(CropListing.expected_price_per_quintal >= min_price)
    if max_price is not None:
        q = q.filter(CropListing.expected_price_per_quintal <= max_price)
    if farmer_id is not None:
        q = q.filter(CropListing.farmer_id == farmer_id)
    if search and search.strip():
        clean_search = search.strip()
        compact_search = re.sub(r"[\s\-_]+", "", clean_search.lower())
        term = f"%{clean_search}%"
        compact_term = f"%{compact_search}%"
        canon_name = resolve_canonical_crop_name(clean_search)
        crop_filters = [
            Crop.name.ilike(term),
            Crop.name_kn.ilike(term),
            Crop.agmarknet_commodity_name.ilike(term),
            func.replace(func.replace(func.lower(Crop.name), " ", ""), "-", "").ilike(compact_term),
        ]
        if canon_name:
            crop_filters.append(func.lower(Crop.name) == canon_name.lower())
        crop_ids_match = [c.id for c in db.query(Crop.id).filter(or_(*crop_filters)).all()]
        q = q.filter(
            or_(
                CropListing.variety.ilike(term),
                CropListing.district.ilike(term),
                CropListing.location_text.ilike(term),
                CropListing.description.ilike(term),
                func.replace(func.lower(CropListing.district), " ", "").ilike(compact_term),
                CropListing.crop_id.in_(crop_ids_match) if crop_ids_match else False,
            )
        )

    sort_map = {
        "newest": (desc(CropListing.created_at), desc(CropListing.id)),
        "price_asc": (asc(CropListing.expected_price_per_quintal), desc(CropListing.id)),
        "price_desc": (desc(CropListing.expected_price_per_quintal), desc(CropListing.id)),
        "qty_desc": (desc(CropListing.available_quantity_quintals), desc(CropListing.id)),
        "qty_asc": (asc(CropListing.available_quantity_quintals), desc(CropListing.id)),
    }
    listings = q.order_by(*sort_map.get(sort_by or "newest", sort_map["newest"])).all()
    return [_serialize_listing(l, db) for l in listings]


@router.get("/listings/my", response_model=List[ListingOut])
def get_my_listings(
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    listings = (
        db.query(CropListing)
        .options(joinedload(CropListing.images), joinedload(CropListing.traceability))
        .filter(CropListing.farmer_id == current_user.id)
        .order_by(desc(CropListing.created_at))
        .all()
    )
    return [_serialize_listing(l, db) for l in listings]


@router.get("/listings/{listing_id}", response_model=ListingOut)
def get_listing_detail(listing_id: int, db: Session = Depends(get_db)):
    listing = (
        db.query(CropListing)
        .options(joinedload(CropListing.images), joinedload(CropListing.traceability))
        .filter(CropListing.id == listing_id)
        .first()
    )
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    return _serialize_listing(listing, db)


@router.post("/listings", response_model=ListingOut, status_code=status.HTTP_201_CREATED)
def create_listing(
    payload: ListingCreate,
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    crop = db.query(Crop).filter(Crop.id == payload.crop_id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found in catalogue")

    lat = payload.latitude
    lon = payload.longitude
    if (lat is None or lon is None) and current_user.farmer_profile:
        lat = current_user.farmer_profile.latitude
        lon = current_user.farmer_profile.longitude

    listing = CropListing(
        farmer_id=current_user.id,
        crop_id=payload.crop_id,
        variety=payload.variety or crop.variety,
        quantity_quintals=payload.quantity_quintals,
        available_quantity_quintals=payload.quantity_quintals,
        expected_price_per_quintal=payload.expected_price_per_quintal,
        quality_grade=payload.quality_grade,
        harvest_date=payload.harvest_date,
        state=payload.state.strip(),
        district=payload.district.strip(),
        location_text=payload.location_text.strip(),
        latitude=lat,
        longitude=lon,
        description=payload.description,
        status="active",
    )
    db.add(listing)
    db.flush()
    generate_listing_traceability(db, listing, current_user, crop)
    db.commit()

    listing = (
        db.query(CropListing)
        .options(joinedload(CropListing.images), joinedload(CropListing.traceability))
        .filter(CropListing.id == listing.id)
        .first()
    )
    return _serialize_listing(listing, db)


@router.put("/listings/{listing_id}", response_model=ListingOut)
def update_listing(
    listing_id: int,
    payload: ListingUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = db.query(CropListing).filter(CropListing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    if listing.farmer_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to modify this listing")

    old_qty = listing.quantity_quintals
    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(listing, k, v)
    if (
        "quantity_quintals" in updates
        and "available_quantity_quintals" not in updates
        and listing.available_quantity_quintals == old_qty
    ):
        listing.available_quantity_quintals = updates["quantity_quintals"]
    db.commit()

    listing = (
        db.query(CropListing)
        .options(joinedload(CropListing.images), joinedload(CropListing.traceability))
        .filter(CropListing.id == listing.id)
        .first()
    )
    return _serialize_listing(listing, db)


@router.delete("/listings/{listing_id}")
def delete_listing(
    listing_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = db.query(CropListing).filter(CropListing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    if listing.farmer_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to delete this listing")

    linked_order = db.query(OrderItem.id).filter(OrderItem.listing_id == listing_id).first()
    if linked_order:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete a listing linked to existing orders; deactivate/close it instead.",
        )

    db.delete(listing)
    db.commit()
    return {"message": "Listing deleted successfully", "id": listing_id}


@router.post("/listings/{listing_id}/images", response_model=ListingImageOut, status_code=status.HTTP_201_CREATED)
async def upload_listing_image(
    listing_id: int,
    file: UploadFile = File(...),
    is_primary: bool = True,
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    listing = db.query(CropListing).filter(CropListing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    if listing.farmer_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only upload images to your own listings")

    url = await save_uploaded_image(file, subfolder="listings")
    if is_primary:
        db.query(ListingImage).filter(ListingImage.listing_id == listing_id).update({"is_primary": False})

    img = ListingImage(listing_id=listing_id, image_url=url, is_primary=is_primary)
    db.add(img)
    db.commit()
    db.refresh(img)
    return ListingImageOut.model_validate(img)


@router.get("/trace/{trace_code}", response_model=TraceabilityOut)
def get_traceability_by_code(trace_code: str, db: Session = Depends(get_db)):
    rec = db.query(TraceabilityRecord).filter(TraceabilityRecord.trace_code == trace_code).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Traceability record not found")
    return TraceabilityOut.model_validate(rec)


@router.post("/enquiries", response_model=EnquiryOut, status_code=status.HTTP_201_CREATED)
def create_enquiry(
    payload: EnquiryCreate,
    current_user: User = Depends(require_buyer),
    db: Session = Depends(get_db),
):
    listing = db.query(CropListing).filter(CropListing.id == payload.listing_id).first()
    if not listing or listing.status not in ("active", "partially_sold"):
        raise HTTPException(status_code=404, detail="Active listing not found")
    if payload.requested_quantity_quintals > listing.available_quantity_quintals:
        raise HTTPException(
            status_code=400,
            detail=f"Requested quantity exceeds available quantity ({listing.available_quantity_quintals} quintals)",
        )

    enquiry = Enquiry(
        listing_id=listing.id,
        buyer_id=current_user.id,
        farmer_id=listing.farmer_id,
        requested_quantity_quintals=payload.requested_quantity_quintals,
        proposed_price_per_quintal=payload.proposed_price_per_quintal,
        message=payload.message.strip(),
        status="open",
    )
    db.add(enquiry)
    db.flush()

    initial_neg = Negotiation(
        enquiry_id=enquiry.id,
        sender_id=current_user.id,
        sender_role="buyer",
        offer_price_per_quintal=payload.proposed_price_per_quintal,
        quantity_quintals=payload.requested_quantity_quintals,
        action_type="offer",
        message=payload.message.strip(),
    )
    db.add(initial_neg)

    crop_name = db.query(Crop.name).filter(Crop.id == listing.crop_id).scalar() or "Crop"
    _create_notification(
        db=db,
        user_id=listing.farmer_id,
        title=f"New Buyer Enquiry for {crop_name}",
        message=(
            f"{current_user.full_name} offered INR {payload.proposed_price_per_quintal:.2f}/quintal "
            f"for {payload.requested_quantity_quintals} quintals."
        ),
        notification_type="enquiry",
        related_entity_type="enquiry",
        related_entity_id=enquiry.id,
    )
    db.commit()

    enquiry = (
        db.query(Enquiry)
        .options(joinedload(Enquiry.negotiations))
        .filter(Enquiry.id == enquiry.id)
        .first()
    )
    return _serialize_enquiry(enquiry, db)


@router.get("/enquiries", response_model=List[EnquiryOut])
def list_my_enquiries(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Enquiry).options(joinedload(Enquiry.negotiations))
    if current_user.role == "farmer":
        q = q.filter(Enquiry.farmer_id == current_user.id)
    elif current_user.role == "buyer":
        q = q.filter(Enquiry.buyer_id == current_user.id)
    # Admin can inspect all enquiries for monitoring
    enquiries = q.order_by(desc(Enquiry.updated_at)).all()
    return [_serialize_enquiry(e, db) for e in enquiries]


@router.post("/enquiries/{enquiry_id}/negotiate", response_model=EnquiryOut)
def negotiate_enquiry(
    enquiry_id: int,
    payload: NegotiationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    enquiry = (
        db.query(Enquiry)
        .options(joinedload(Enquiry.negotiations))
        .filter(Enquiry.id == enquiry_id)
        .first()
    )
    if not enquiry:
        raise HTTPException(status_code=404, detail="Enquiry not found")
    if current_user.id not in (enquiry.buyer_id, enquiry.farmer_id):
        raise HTTPException(status_code=403, detail="You are not a participant in this enquiry")
    if enquiry.status in ("rejected", "converted_to_order", "closed"):
        raise HTTPException(status_code=400, detail=f"Cannot negotiate an enquiry in status '{enquiry.status}'")

    neg = Negotiation(
        enquiry_id=enquiry.id,
        sender_id=current_user.id,
        sender_role=current_user.role,
        offer_price_per_quintal=payload.offer_price_per_quintal,
        quantity_quintals=payload.quantity_quintals,
        action_type=payload.action_type,
        message=payload.message,
    )
    db.add(neg)

    if payload.action_type == "accept":
        enquiry.status = "accepted"
        enquiry.proposed_price_per_quintal = payload.offer_price_per_quintal
        enquiry.requested_quantity_quintals = payload.quantity_quintals
    elif payload.action_type == "reject":
        enquiry.status = "rejected"
    elif payload.action_type in ("offer", "counteroffer"):
        enquiry.status = "negotiating"
        enquiry.proposed_price_per_quintal = payload.offer_price_per_quintal
        enquiry.requested_quantity_quintals = payload.quantity_quintals

    recipient_id = enquiry.buyer_id if current_user.id == enquiry.farmer_id else enquiry.farmer_id
    _create_notification(
        db=db,
        user_id=recipient_id,
        title=f"Enquiry Update ({payload.action_type.title()})",
        message=(
            f"{current_user.full_name} sent {payload.action_type} at "
            f"INR {payload.offer_price_per_quintal:.2f}/quintal for {payload.quantity_quintals} quintals."
        ),
        notification_type="negotiation",
        related_entity_type="enquiry",
        related_entity_id=enquiry.id,
    )

    db.commit()
    enquiry = (
        db.query(Enquiry)
        .options(joinedload(Enquiry.negotiations))
        .filter(Enquiry.id == enquiry.id)
        .first()
    )
    return _serialize_enquiry(enquiry, db)


@router.post("/orders", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def create_order_from_enquiry(
    payload: OrderCreateFromEnquiry,
    current_user: User = Depends(require_buyer),
    db: Session = Depends(get_db),
):
    enquiry = db.query(Enquiry).filter(Enquiry.id == payload.enquiry_id).first()
    if not enquiry:
        raise HTTPException(status_code=404, detail="Enquiry not found")
    if enquiry.buyer_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only place orders for your own enquiries")
    if enquiry.status != "accepted":
        raise HTTPException(
            status_code=400,
            detail="Enquiry must be accepted before creating a purchase order",
        )

    listing = db.query(CropListing).filter(CropListing.id == enquiry.listing_id).first()
    if not listing or listing.available_quantity_quintals < enquiry.requested_quantity_quintals:
        raise HTTPException(
            status_code=400,
            detail="Insufficient available quantity on listing to fulfill this order",
        )

    subtotal = round(enquiry.requested_quantity_quintals * enquiry.proposed_price_per_quintal, 2)
    order_number = f"KS-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

    order = Order(
        order_number=order_number,
        enquiry_id=enquiry.id,
        buyer_id=enquiry.buyer_id,
        farmer_id=enquiry.farmer_id,
        total_amount_inr=subtotal,
        delivery_location=payload.delivery_location.strip(),
        transport_notes=payload.transport_notes,
        status="pending_farmer_confirmation",
        buyer_confirmed_at=datetime.now(timezone.utc),
    )
    db.add(order)
    db.flush()

    db.add(
        OrderItem(
            order_id=order.id,
            listing_id=listing.id,
            crop_id=listing.crop_id,
            quantity_quintals=enquiry.requested_quantity_quintals,
            agreed_price_per_quintal=enquiry.proposed_price_per_quintal,
            subtotal_inr=subtotal,
        )
    )

    enquiry.status = "converted_to_order"
    _create_notification(
        db=db,
        user_id=enquiry.farmer_id,
        title=f"New Order Pending Confirmation: {order_number}",
        message=(
            f"{current_user.full_name} confirmed purchase order {order_number} "
            f"(INR {subtotal:,.2f}). Please review and confirm dispatch."
        ),
        notification_type="order",
        related_entity_type="order",
        related_entity_id=order.id,
    )
    db.commit()

    order = db.query(Order).options(joinedload(Order.items)).filter(Order.id == order.id).first()
    return _serialize_order(order, db)


@router.get("/orders", response_model=List[OrderOut])
def list_orders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Order).options(joinedload(Order.items))
    if current_user.role == "farmer":
        q = q.filter(Order.farmer_id == current_user.id)
    elif current_user.role == "buyer":
        q = q.filter(Order.buyer_id == current_user.id)
    orders = q.order_by(desc(Order.created_at)).all()
    return [_serialize_order(o, db) for o in orders]


@router.put("/orders/{order_id}/status", response_model=OrderOut)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(Order).options(joinedload(Order.items)).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if current_user.id not in (order.farmer_id, order.buyer_id) and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to update this order")

    new_status = payload.status
    now = datetime.now(timezone.utc)

    if new_status == "confirmed":
        if current_user.id != order.farmer_id and current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Only the farmer can confirm this order")
        if order.status != "pending_farmer_confirmation":
            raise HTTPException(status_code=400, detail="Order is not awaiting farmer confirmation")
        # Deduct available inventory upon farmer confirmation
        for item in order.items:
            if item.listing_id:
                listing = db.query(CropListing).filter(CropListing.id == item.listing_id).first()
                if listing:
                    if listing.available_quantity_quintals < item.quantity_quintals:
                        raise HTTPException(status_code=400, detail="Insufficient remaining stock on listing")
                    listing.available_quantity_quintals = round(
                        listing.available_quantity_quintals - item.quantity_quintals, 3
                    )
                    listing.status = "sold" if listing.available_quantity_quintals <= 0 else "partially_sold"
        order.farmer_confirmed_at = now
        order.status = "confirmed"

    elif new_status in ("in_transit", "delivered"):
        if current_user.id != order.farmer_id and current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Only the farmer or admin can update dispatch status")
        if order.status not in ("confirmed", "in_transit"):
            raise HTTPException(status_code=400, detail=f"Invalid transition from {order.status} to {new_status}")
        order.status = new_status

    elif new_status == "completed":
        if current_user.id != order.buyer_id and current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Buyer confirmation is required to mark order completed")
        if order.status not in ("confirmed", "in_transit", "delivered"):
            raise HTTPException(status_code=400, detail="Order must be confirmed/delivered before completion")
        order.status = "completed"
        order.completed_at = now

    elif new_status == "cancelled":
        if order.status == "completed":
            raise HTTPException(status_code=400, detail="Completed orders cannot be cancelled")
        # Restore stock if order had already been confirmed
        if order.status in ("confirmed", "in_transit"):
            for item in order.items:
                if item.listing_id:
                    listing = db.query(CropListing).filter(CropListing.id == item.listing_id).first()
                    if listing:
                        listing.available_quantity_quintals = round(
                            listing.available_quantity_quintals + item.quantity_quintals, 3
                        )
                        listing.status = "active"
        order.status = "cancelled"

    notify_user = order.buyer_id if current_user.id == order.farmer_id else order.farmer_id
    _create_notification(
        db=db,
        user_id=notify_user,
        title=f"Order {order.order_number} Status: {order.status.replace('_', ' ').title()}",
        message=f"Order {order.order_number} was updated to '{order.status}' by {current_user.full_name}.",
        notification_type="order",
        related_entity_type="order",
        related_entity_id=order.id,
    )

    db.commit()
    db.refresh(order)
    return _serialize_order(order, db)


@router.post("/reviews", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def create_review(
    payload: ReviewCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(Order).filter(Order.id == payload.order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if current_user.id not in (order.buyer_id, order.farmer_id):
        raise HTTPException(status_code=403, detail="Only transaction participants can leave a review")
    if order.status != "completed":
        raise HTTPException(status_code=400, detail="Reviews can only be posted after order completion")

    reviewee_id = order.farmer_id if current_user.id == order.buyer_id else order.buyer_id
    existing = (
        db.query(Review)
        .filter(Review.order_id == order.id, Review.reviewer_id == current_user.id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="You have already reviewed this order")

    rev = Review(
        order_id=order.id,
        reviewer_id=current_user.id,
        reviewee_id=reviewee_id,
        rating=payload.rating,
        comment=payload.comment,
    )
    db.add(rev)
    db.commit()
    db.refresh(rev)
    return ReviewOut(
        id=rev.id,
        order_id=rev.order_id,
        reviewer_id=rev.reviewer_id,
        reviewer_name=current_user.full_name,
        reviewee_id=rev.reviewee_id,
        rating=rev.rating,
        comment=rev.comment,
        created_at=rev.created_at,
    )
