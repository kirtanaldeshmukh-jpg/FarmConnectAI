from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import asc, desc, func, or_
from sqlalchemy.orm import Session, joinedload
from app.core.deps import require_admin
from app.database.session import get_db
from app.models.catalogue import Crop, CropCategory, CropImage
from app.models.market import MarketPrice
from app.models.user import User
from app.schemas.catalogue import (
    CategoryCreate,
    CategoryOut,
    CropCreate,
    CropImageOut,
    CropOut,
    CropUpdate,
    LatestPriceSummary,
)
from app.services.crop_aliases import sqlalchemy_commodity_filter
from app.services.image_service import save_uploaded_image
from app.services.market_data_service import classify_price_freshness

router = APIRouter(prefix="/catalogue", tags=["Crop Catalogue"])


def _serialize_crop(crop: Crop, db: Session) -> CropOut:
    primary_img = next((img.image_url for img in crop.images if img.is_primary), None)
    if not primary_img and crop.images:
        primary_img = crop.images[0].image_url

    latest_price_row = (
        db.query(MarketPrice)
        .filter(
            or_(
                MarketPrice.crop_id == crop.id,
                sqlalchemy_commodity_filter(MarketPrice.commodity_name, crop.name, crop.agmarknet_commodity_name),
            ),
            MarketPrice.price_type == "mandi_modal",
        )
        .order_by(desc(MarketPrice.arrival_date), desc(MarketPrice.id))
        .first()
    )

    latest_summary = None
    if latest_price_row:
        f_status, f_label, f_age = classify_price_freshness(latest_price_row.arrival_date)
        latest_summary = LatestPriceSummary(
            market_name=latest_price_row.market_name,
            district=latest_price_row.district,
            state=latest_price_row.state,
            arrival_date=latest_price_row.arrival_date,
            min_price=latest_price_row.min_price,
            max_price=latest_price_row.max_price,
            modal_price=latest_price_row.modal_price,
            price_unit=latest_price_row.price_unit,
            source_name=latest_price_row.source_name,
            commodity_name=latest_price_row.commodity_name,
            freshness_status=f_status,
            freshness_label=f_label,
            price_age_days=f_age or 0,
        )

    return CropOut(
        id=crop.id,
        category_id=crop.category_id,
        category_name=crop.category.name if crop.category else None,
        name=crop.name,
        name_kn=crop.name_kn,
        slug=crop.slug,
        agmarknet_commodity_name=crop.agmarknet_commodity_name,
        variety=crop.variety,
        description=crop.description,
        standard_unit=crop.standard_unit,
        season=crop.season,
        harvest_months=crop.harvest_months,
        is_active=crop.is_active,
        primary_image_url=primary_img or "/uploads/crops/fallback-crop.svg",
        images=[CropImageOut.model_validate(img) for img in crop.images],
        latest_market_price=latest_summary,
        created_at=crop.created_at,
    )


@router.get("/categories", response_model=List[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    categories = db.query(CropCategory).order_by(CropCategory.display_order, CropCategory.name).all()
    counts = dict(
        db.query(Crop.category_id, func.count(Crop.id))
        .filter(Crop.is_active.is_(True))
        .group_by(Crop.category_id)
        .all()
    )
    return [
        CategoryOut(
            id=c.id,
            name=c.name,
            name_kn=c.name_kn,
            slug=c.slug,
            description=c.description,
            display_order=c.display_order,
            crop_count=counts.get(c.id, 0),
        )
        for c in categories
    ]


@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    existing = db.query(CropCategory).filter(
        or_(CropCategory.name == payload.name, CropCategory.slug == payload.slug)
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Category with this name or slug already exists")

    cat = CropCategory(**payload.model_dump())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return CategoryOut(
        id=cat.id,
        name=cat.name,
        name_kn=cat.name_kn,
        slug=cat.slug,
        description=cat.description,
        display_order=cat.display_order,
        crop_count=0,
    )


@router.get("/crops", response_model=List[CropOut])
def list_crops(
    search: Optional[str] = Query(default=None),
    category_id: Optional[int] = Query(default=None),
    category_slug: Optional[str] = Query(default=None),
    sort: str = Query(default="name_asc", pattern="^(name_asc|name_desc|newest)$"),
    include_inactive: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    query = db.query(Crop).options(joinedload(Crop.category), joinedload(Crop.images))
    if not include_inactive:
        query = query.filter(Crop.is_active.is_(True))
    if category_id is not None:
        query = query.filter(Crop.category_id == category_id)
    if category_slug:
        query = query.join(CropCategory).filter(CropCategory.slug == category_slug)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Crop.name.ilike(term),
                Crop.name_kn.ilike(term),
                Crop.variety.ilike(term),
                Crop.description.ilike(term),
            )
        )

    if sort == "name_asc":
        query = query.order_by(asc(Crop.name))
    elif sort == "name_desc":
        query = query.order_by(desc(Crop.name))
    else:
        query = query.order_by(desc(Crop.created_at))

    crops = query.all()
    return [_serialize_crop(crop, db) for crop in crops]


@router.get("/crops/{crop_id}", response_model=CropOut)
def get_crop_detail(crop_id: int, db: Session = Depends(get_db)):
    crop = (
        db.query(Crop)
        .options(joinedload(Crop.category), joinedload(Crop.images))
        .filter(Crop.id == crop_id)
        .first()
    )
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")
    return _serialize_crop(crop, db)


@router.post("/crops", response_model=CropOut, status_code=status.HTTP_201_CREATED)
def create_crop(
    payload: CropCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    cat = db.query(CropCategory).filter(CropCategory.id == payload.category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Crop category not found")
    existing = db.query(Crop).filter(or_(Crop.name == payload.name, Crop.slug == payload.slug)).first()
    if existing:
        raise HTTPException(status_code=409, detail="Crop with this name or slug already exists")

    crop = Crop(**payload.model_dump())
    db.add(crop)
    db.commit()
    db.refresh(crop)
    crop = (
        db.query(Crop)
        .options(joinedload(Crop.category), joinedload(Crop.images))
        .filter(Crop.id == crop.id)
        .first()
    )
    return _serialize_crop(crop, db)


@router.put("/crops/{crop_id}", response_model=CropOut)
def update_crop(
    crop_id: int,
    payload: CropUpdate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    crop = db.query(Crop).filter(Crop.id == crop_id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(crop, k, v)
    db.commit()
    crop = (
        db.query(Crop)
        .options(joinedload(Crop.category), joinedload(Crop.images))
        .filter(Crop.id == crop.id)
        .first()
    )
    return _serialize_crop(crop, db)


@router.post("/crops/{crop_id}/images", response_model=CropImageOut, status_code=status.HTTP_201_CREATED)
async def upload_crop_image(
    crop_id: int,
    file: UploadFile = File(...),
    alt_text: Optional[str] = Form(default=None),
    source_attribution: Optional[str] = Form(default="Uploaded by platform administrator"),
    license_info: Optional[str] = Form(default="Authorized Platform Asset"),
    is_primary: bool = Form(default=True),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    crop = db.query(Crop).filter(Crop.id == crop_id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")

    image_url = await save_uploaded_image(file, subfolder="crops")

    if is_primary:
        db.query(CropImage).filter(CropImage.crop_id == crop_id).update({"is_primary": False})

    crop_img = CropImage(
        crop_id=crop_id,
        image_url=image_url,
        alt_text=alt_text or f"{crop.name} photograph",
        source_attribution=source_attribution,
        license_info=license_info,
        is_primary=is_primary,
    )
    db.add(crop_img)
    db.commit()
    db.refresh(crop_img)
    return CropImageOut.model_validate(crop_img)
