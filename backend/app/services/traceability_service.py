from pathlib import Path
import uuid
import qrcode
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.models.catalogue import Crop
from app.models.marketplace import CropListing, TraceabilityRecord
from app.models.user import User

settings = get_settings()


def generate_listing_traceability(
    db: Session,
    listing: CropListing,
    farmer: User,
    crop: Crop,
) -> TraceabilityRecord:
    """Create or update a QR traceability record and PNG image for a crop listing."""
    qr_dir = settings.upload_path / "qr"
    qr_dir.mkdir(parents=True, exist_ok=True)

    existing = (
        db.query(TraceabilityRecord)
        .filter(TraceabilityRecord.listing_id == listing.id)
        .first()
    )
    trace_code = existing.trace_code if existing else f"KS-TRACE-{listing.id}-{uuid.uuid4().hex[:8].upper()}"

    qr_payload = (
        f"KrishiSetu Produce Traceability\n"
        f"Trace Code: {trace_code}\n"
        f"Listing ID: {listing.id}\n"
        f"Farmer: {farmer.full_name}\n"
        f"Crop: {crop.name} ({listing.variety or crop.variety or 'Standard'})\n"
        f"Grade: {listing.quality_grade}\n"
        f"Quantity: {listing.quantity_quintals} quintals\n"
        f"Harvest Date: {listing.harvest_date.isoformat()}\n"
        f"Origin: {listing.location_text}, {listing.district}, {listing.state}"
    )

    qr_filename = f"trace_{listing.id}_{trace_code}.png"
    qr_file_path = qr_dir / qr_filename
    img = qrcode.make(qr_payload)
    img.save(qr_file_path)
    qr_url = f"/uploads/qr/{qr_filename}"

    if existing:
        existing.qr_image_url = qr_url
        existing.farmer_name = farmer.full_name
        existing.crop_name = crop.name
        existing.variety = listing.variety or crop.variety
        existing.harvest_date = listing.harvest_date
        existing.quantity_quintals = listing.quantity_quintals
        existing.quality_grade = listing.quality_grade
        existing.origin_location = f"{listing.location_text}, {listing.district}, {listing.state}"
        db.flush()
        return existing

    record = TraceabilityRecord(
        listing_id=listing.id,
        trace_code=trace_code,
        qr_image_url=qr_url,
        farmer_name=farmer.full_name,
        crop_name=crop.name,
        variety=listing.variety or crop.variety,
        harvest_date=listing.harvest_date,
        quantity_quintals=listing.quantity_quintals,
        quality_grade=listing.quality_grade,
        origin_location=f"{listing.location_text}, {listing.district}, {listing.state}",
    )
    db.add(record)
    db.flush()
    return record
