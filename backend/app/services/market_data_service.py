from abc import ABC, abstractmethod
import csv
from datetime import date, datetime, timezone
from io import StringIO
import math
from typing import Any, Dict, List, Optional, Tuple
import httpx
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.models.catalogue import Crop
from app.models.engagement import Notification, PriceAlert
from app.models.market import DataSource, DataSyncLog, Market, MarketPrice
from app.services.crop_aliases import get_commodity_match_terms, resolve_canonical_crop_name
from app.services.email_service import email_user_by_id

settings = get_settings()

# Approximate coordinates for major Karnataka APMC markets for OpenStreetMap & distance calculation
KARNATAKA_MARKET_COORDS: Dict[str, Tuple[float, float]] = {
    "bengaluru": (12.9716, 77.5946),
    "bangalore": (12.9716, 77.5946),
    "binny mill (f&v), bangalore": (12.9685, 77.5673),
    "mysuru": (12.2958, 76.6394),
    "mysore": (12.2958, 76.6394),
    "hubballi": (15.3647, 75.1240),
    "hubli": (15.3647, 75.1240),
    "dharwad": (15.4589, 75.0078),
    "belagavi": (15.8497, 74.4977),
    "belgaum": (15.8497, 74.4977),
    "mangaluru": (12.9141, 74.8560),
    "mangalore": (12.9141, 74.8560),
    "kalaburagi": (17.3297, 76.8343),
    "gulbarga": (17.3297, 76.8343),
    "davanagere": (14.4644, 75.9218),
    "ballari": (15.1394, 76.9214),
    "bellary": (15.1394, 76.9214),
    "shivamogga": (13.9299, 75.5681),
    "shimoga": (13.9299, 75.5681),
    "tumakuru": (13.3379, 77.1173),
    "tumkur": (13.3379, 77.1173),
    "kolar": (13.1362, 78.1291),
    "chikkaballapura": (13.4355, 77.7315),
    "chickkaballapura": (13.4300, 77.7200),
    "chintamani": (13.4019, 78.0551),
    "mandya": (12.5218, 76.8951),
    "hassan": (13.0033, 76.1004),
    "chitradurga": (14.2251, 76.3980),
    "raichur": (16.2120, 77.3439),
    "bidar": (17.9104, 77.5199),
    "vijayapura": (16.8302, 75.7100),
    "bijapur": (16.8302, 75.7100),
    "bagalkot": (16.1691, 75.6615),
    "bagalakot": (16.1725, 75.6557),
    "gadag": (15.4315, 75.6355),
    "haveri": (14.7951, 75.3991),
    "udupi": (13.3409, 74.7421),
    "chikkamagaluru": (13.3161, 75.7720),
    "chikkamagalore": (13.3153, 75.7754),
    "kodagu": (12.3375, 75.8069),
    "madikeri": (12.4244, 75.7382),
    "chamrajnagar": (11.9261, 76.9437),
    "chamaraj nagar": (11.9261, 76.9437),
    "ramanagara": (12.7150, 77.2813),
    "koppal": (15.3505, 76.1548),
    "yadgir": (16.7702, 77.1376),
    "channapatana": (12.6530, 77.2050),
    "channapatna": (12.6530, 77.2050),
    "doddaballa pur": (13.2957, 77.5432),
    "doddaballapura": (13.2957, 77.5432),
    "mulabagilu": (13.1667, 78.3941),
    "mulbagal": (13.1667, 78.3941),
    "srinivasapur": (13.3378, 78.2122),
    "bagepalli": (13.7846, 77.7982),
    "hosapete": (15.2689, 76.3909),
    "hospet": (15.2689, 76.3909),
    "vijayanagara": (15.2689, 76.3909),
    "nagamangala": (12.8200, 76.7600),
    "gowribidanoor": (13.6112, 77.5170),
    "gauribidanur": (13.6112, 77.5170),
    "gundlupet": (11.8083, 76.6927),
    "kollegal": (12.1537, 77.1111),
    "k.r. pet": (12.6596, 76.4892),
    "kr pet": (12.6596, 76.4892),
    "arasikere": (13.3139, 76.2561),
    "arsikere": (13.3139, 76.2561),
    "somvarpet": (12.5943, 75.8505),
    "t. narasipura": (12.2116, 76.9056),
    "holenarsipura": (12.7833, 76.2414),
    "sakaleshpura": (12.9442, 75.7866),
    "dharwar": (15.4589, 75.0078),
    "harappana halli": (14.8000, 75.9800),
    "harihara": (14.5130, 75.8065),
    "honnali": (14.2342, 75.6470),
    "kadur": (13.5533, 76.0111),
    "moodigere": (13.1369, 75.6403),
    "mundgod": (14.9718, 75.0353),
    "tarikere": (13.7087, 75.8159),
    "channagiri": (14.0226, 75.9255),
    "haliyala": (15.3292, 74.7568),
    "sirsi": (14.6196, 74.8354),
    "siddapur": (14.3442, 74.8920),
    "karwar": (14.8185, 74.1416),
}


def infer_market_coords(market_name: str, district: str) -> Tuple[Optional[float], Optional[float]]:
    for key in (market_name.lower().strip(), district.lower().strip()):
        if key in KARNATAKA_MARKET_COORDS:
            return KARNATAKA_MARKET_COORDS[key]
        for k, coords in KARNATAKA_MARKET_COORDS.items():
            if k in key or key in k:
                return coords
    return (None, None)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def parse_agmarknet_date(raw_date: str) -> Optional[date]:
    raw = (raw_date or "").strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d-%b-%Y", "%d/%b/%Y", "%d %b %Y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def classify_price_freshness(
    arrival_date: Optional[date],
    reference_date: Optional[date] = None,
) -> Tuple[str, str, Optional[int]]:
    """
    Classify market price reporting freshness against Asia/Kolkata current date:
    - <= 7 days: ("recent_report", "Recent report", age)
    - 8..30 days: ("delayed_report", "Delayed report", age)
    - > 30 days: ("old_report", "Old report", age)
    - None: ("no_data", "No data available", None)
    """
    if arrival_date is None:
        return ("no_data", "No data available", None)
    if reference_date is None:
        from zoneinfo import ZoneInfo

        reference_date = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    age_days = max(0, (reference_date - arrival_date).days)
    if age_days <= 7:
        return ("recent_report", "Recent report", age_days)
    if age_days <= 30:
        return ("delayed_report", "Delayed report", age_days)
    return ("old_report", "Old report", age_days)


class NormalizedMarketRecord:
    def __init__(
        self,
        commodity_name: str,
        variety: Optional[str],
        grade: Optional[str],
        state: str,
        district: str,
        market_name: str,
        arrival_date: date,
        min_price: float,
        max_price: float,
        modal_price: float,
        price_unit: str = "INR/quintal",
        arrival_quantity_tonnes: Optional[float] = None,
        price_type: str = "mandi_modal",
        source_name: str = "data.gov.in / AGMARKNET",
        source_record_id: Optional[str] = None,
        is_official: bool = True,
    ):
        self.commodity_name = commodity_name
        self.variety = variety or "FAQ"
        self.grade = grade
        self.state = state
        self.district = district
        self.market_name = market_name
        self.arrival_date = arrival_date
        self.min_price = min_price
        self.max_price = max_price
        self.modal_price = modal_price
        self.price_unit = price_unit
        self.arrival_quantity_tonnes = arrival_quantity_tonnes
        self.price_type = price_type
        self.source_name = source_name
        self.source_record_id = source_record_id
        self.is_official = is_official


class MarketDataProvider(ABC):
    provider_key: str
    source_name: str

    @abstractmethod
    async def fetch_records(
        self,
        state: str = "Karnataka",
        commodity: Optional[str] = None,
        limit: int = 100,
    ) -> Tuple[List[NormalizedMarketRecord], Optional[str]]:
        """Returns (records, error_message_if_unavailable)."""


class DataGovAgmarknetProvider(MarketDataProvider):
    """
    Official Open Government Data (OGD) Platform India API provider for AGMARKNET daily prices.
    Resource endpoint: https://api.data.gov.in/resource/{DATA_GOV_RESOURCE_ID}
    Requires a free API key from https://data.gov.in/ configured in DATA_GOV_API_KEY.
    """

    provider_key = "data_gov_agmarknet"
    source_name = "AGMARKNET via data.gov.in"

    async def fetch_records(
        self,
        state: str = "Karnataka",
        commodity: Optional[str] = None,
        limit: int = 100,
    ) -> Tuple[List[NormalizedMarketRecord], Optional[str]]:
        api_key = settings.DATA_GOV_API_KEY.strip()
        if not api_key:
            return (
                [],
                "DATA_GOV_API_KEY is not configured. Obtain a free API key from https://data.gov.in/ "
                "and set DATA_GOV_API_KEY in .env, or import official AGMARKNET CSV files via Admin -> Market Data.",
            )

        url = f"https://api.data.gov.in/resource/{settings.DATA_GOV_RESOURCE_ID}"
        params: Dict[str, Any] = {
            "api-key": api_key,
            "format": "json",
            "limit": limit,
        }
        if state:
            params["filters[state]"] = state
        if commodity:
            params["filters[commodity]"] = commodity

        last_err: Optional[str] = None
        for attempt in range(3):
            try:
                async with httpx.AsyncClient(timeout=20.0) as client:
                    resp = await client.get(url, params=params)
                if resp.status_code in (401, 403):
                    return (
                        [],
                        f"data.gov.in rejected the API key (HTTP {resp.status_code}). Verify DATA_GOV_API_KEY.",
                    )
                if resp.status_code != 200:
                    last_err = f"data.gov.in returned HTTP {resp.status_code}"
                    continue

                payload = resp.json()
                raw_records = payload.get("records", [])
                normalized: List[NormalizedMarketRecord] = []
                for idx, row in enumerate(raw_records):
                    parsed_date = parse_agmarknet_date(
                        row.get("arrival_date") or row.get("Arrival_Date") or ""
                    )
                    if not parsed_date:
                        continue
                    try:
                        min_p = float(row.get("min_price") or row.get("Min_x0020_Price") or 0)
                        max_p = float(row.get("max_price") or row.get("Max_x0020_Price") or 0)
                        modal_p = float(row.get("modal_price") or row.get("Modal_x0020_Price") or 0)
                    except (TypeError, ValueError):
                        continue
                    if modal_p <= 0:
                        continue

                    normalized.append(
                        NormalizedMarketRecord(
                            commodity_name=str(row.get("commodity") or row.get("Commodity") or "").strip(),
                            variety=str(row.get("variety") or row.get("Variety") or "FAQ").strip(),
                            grade=str(row.get("grade") or row.get("Grade") or "").strip() or None,
                            state=str(row.get("state") or row.get("State") or state).strip(),
                            district=str(row.get("district") or row.get("District") or "").strip(),
                            market_name=str(row.get("market") or row.get("Market") or "").strip(),
                            arrival_date=parsed_date,
                            min_price=min_p,
                            max_price=max_p,
                            modal_price=modal_p,
                            price_unit="INR/quintal",
                            source_name=self.source_name,
                            source_record_id=f"dgov-{parsed_date.isoformat()}-{idx}",
                            is_official=True,
                        )
                    )
                return (normalized, None)
            except Exception as exc:
                last_err = f"Connection error contacting data.gov.in (attempt {attempt + 1}/3): {exc}"

        return ([], last_err or "Unknown error fetching data.gov.in market records")


class CedaAgmarknetProvider(MarketDataProvider):
    """
    Secondary modular MarketDataProvider targeting Ashoka University's CEDA AGMARKNET API
    (https://api.ceda.ashoka.edu.in/v1/agmarknet/prices). Requires CEDA_API_KEY.
    """

    provider_key = "ceda_agmarknet"
    source_name = "AGMARKNET via CEDA Ashoka API"

    async def fetch_records(
        self,
        state: str = "Karnataka",
        commodity: Optional[str] = None,
        limit: int = 100,
    ) -> Tuple[List[NormalizedMarketRecord], Optional[str]]:
        api_key = settings.CEDA_API_KEY.strip()
        if not api_key:
            return (
                [],
                "CEDA_API_KEY is not configured. Register at https://ceda.ashoka.edu.in/ and set CEDA_API_KEY "
                "in .env, or use data.gov.in / Official CSV Import.",
            )
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.get(
                    "https://api.ceda.ashoka.edu.in/v1/agmarknet/commodities",
                    headers={"Authorization": f"Bearer {api_key}"},
                )
            if resp.status_code in (401, 403):
                return (
                    [],
                    f"CEDA API rejected the API key (HTTP {resp.status_code}). Verify CEDA_API_KEY.",
                )
            return ([], f"CEDA API returned HTTP {resp.status_code}; configure commodity/geography IDs for full sync.")
        except Exception as exc:
            return ([], f"Connection error contacting CEDA API: {exc}")


def get_market_provider(provider_key: str) -> MarketDataProvider:
    providers: Dict[str, MarketDataProvider] = {
        DataGovAgmarknetProvider.provider_key: DataGovAgmarknetProvider(),
        CedaAgmarknetProvider.provider_key: CedaAgmarknetProvider(),
    }
    return providers.get(provider_key, DataGovAgmarknetProvider())


def parse_agmarknet_csv_content(
    csv_text: str,
    source_label: str = "AGMARKNET Official CSV Export",
) -> Tuple[List[NormalizedMarketRecord], int]:
    """Parse an official AGMARKNET / data.gov.in CSV export into normalized records."""
    reader = csv.DictReader(StringIO(csv_text))
    records: List[NormalizedMarketRecord] = []
    failed = 0

    for idx, row in enumerate(reader):
        # Support multiple official AGMARKNET / Kaggle-AGMARKNET column conventions
        norm_row = {k.strip().lower().replace(" ", "_"): (v or "").strip() for k, v in row.items() if k}
        commodity = norm_row.get("commodity") or norm_row.get("commodity_name") or ""
        state = norm_row.get("state") or "Karnataka"
        district = norm_row.get("district") or norm_row.get("district_name") or ""
        market = norm_row.get("market") or norm_row.get("market_name") or ""
        raw_date = norm_row.get("arrival_date") or norm_row.get("price_date") or norm_row.get("date") or ""
        parsed_date = parse_agmarknet_date(raw_date)

        if not (commodity and district and market and parsed_date):
            failed += 1
            continue

        try:
            min_p = float(norm_row.get("min_price") or norm_row.get("min_x0020_price") or 0)
            max_p = float(norm_row.get("max_price") or norm_row.get("max_x0020_price") or 0)
            modal_p = float(norm_row.get("modal_price") or norm_row.get("modal_x0020_price") or 0)
            arrivals = norm_row.get("arrivals_tonnes") or norm_row.get("arrival_quantity_tonnes") or ""
            arr_qty = float(arrivals) if arrivals else None
        except ValueError:
            failed += 1
            continue

        if modal_p <= 0 or min_p < 0 or max_p < 0:
            failed += 1
            continue

        price_type = norm_row.get("price_type") or "mandi_modal"
        if price_type not in ("mandi_modal", "msp"):
            price_type = "mandi_modal"

        records.append(
            NormalizedMarketRecord(
                commodity_name=commodity,
                variety=norm_row.get("variety") or "FAQ",
                grade=norm_row.get("grade") or None,
                state=state,
                district=district,
                market_name=market,
                arrival_date=parsed_date,
                min_price=min_p,
                max_price=max_p,
                modal_price=modal_p,
                price_unit=norm_row.get("price_unit") or "INR/quintal",
                arrival_quantity_tonnes=arr_qty,
                price_type=price_type,
                source_name=source_label,
                source_record_id=norm_row.get("source_record_id") or f"csv-{parsed_date.isoformat()}-{idx}",
                is_official=True,
            )
        )

    return (records, failed)


def _match_crop_id(db: Session, commodity_name: str) -> Optional[int]:
    clean = commodity_name.strip().lower()
    crop = (
        db.query(Crop)
        .filter(
            (func.lower(Crop.agmarknet_commodity_name) == clean)
            | (func.lower(Crop.name) == clean)
        )
        .first()
    )
    if crop:
        return crop.id
    canon = resolve_canonical_crop_name(commodity_name)
    if canon:
        crop = db.query(Crop).filter(func.lower(Crop.name) == canon.lower()).first()
        if crop:
            return crop.id
    return None


def persist_market_records(
    db: Session,
    data_source: DataSource,
    records: List[NormalizedMarketRecord],
    sync_type: str,
    initial_failed: int = 0,
    error_message: Optional[str] = None,
) -> DataSyncLog:
    status_str = "success"
    if error_message and not records:
        status_str = "unavailable" if "not configured" in error_message.lower() else "failed"

    sync_log = DataSyncLog(
        data_source_id=data_source.id,
        sync_type=sync_type,
        status=status_str,
        records_fetched=len(records),
        records_inserted=0,
        records_skipped_duplicate=0,
        records_failed=initial_failed,
        error_message=error_message,
        started_at=datetime.now(timezone.utc),
    )
    db.add(sync_log)
    db.flush()

    if not records:
        sync_log.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(sync_log)
        return sync_log

    # Cache markets and crop mappings to keep batch ingestion fast
    market_cache: Dict[Tuple[str, str, str], Market] = {
        (m.name.lower(), m.district.lower(), m.state.lower()): m for m in db.query(Market).all()
    }
    crop_cache: Dict[str, Optional[int]] = {}

    inserted = 0
    skipped = 0
    failed = initial_failed

    for rec in records:
        if not (rec.commodity_name and rec.market_name and rec.district):
            failed += 1
            continue

        m_key = (rec.market_name.lower(), rec.district.lower(), rec.state.lower())
        market = market_cache.get(m_key)
        if not market:
            lat, lon = infer_market_coords(rec.market_name, rec.district)
            market = Market(
                name=rec.market_name,
                district=rec.district,
                state=rec.state,
                market_type="APMC Mandi",
                latitude=lat,
                longitude=lon,
                enam_enabled=True if lat is not None else False,
            )
            db.add(market)
            db.flush()
            market_cache[m_key] = market

        existing = (
            db.query(MarketPrice.id)
            .filter(
                MarketPrice.commodity_name == rec.commodity_name,
                MarketPrice.variety == rec.variety,
                MarketPrice.market_id == market.id,
                MarketPrice.arrival_date == rec.arrival_date,
                MarketPrice.price_type == rec.price_type,
            )
            .first()
        )
        if existing:
            skipped += 1
            continue

        c_key = rec.commodity_name.lower()
        if c_key not in crop_cache:
            crop_cache[c_key] = _match_crop_id(db, rec.commodity_name)

        mp = MarketPrice(
            crop_id=crop_cache[c_key],
            market_id=market.id,
            data_source_id=data_source.id,
            commodity_name=rec.commodity_name,
            variety=rec.variety,
            grade=rec.grade,
            state=rec.state,
            district=rec.district,
            market_name=rec.market_name,
            arrival_date=rec.arrival_date,
            min_price=rec.min_price,
            max_price=rec.max_price,
            modal_price=rec.modal_price,
            price_unit=rec.price_unit,
            arrival_quantity_tonnes=rec.arrival_quantity_tonnes,
            price_type=rec.price_type,
            source_name=rec.source_name,
            source_record_id=rec.source_record_id,
            is_official=rec.is_official,
        )
        db.add(mp)
        inserted += 1

    sync_log.records_inserted = inserted
    sync_log.records_skipped_duplicate = skipped
    sync_log.records_failed = failed
    sync_log.status = "partial" if failed > 0 and inserted > 0 else ("failed" if inserted == 0 and failed > 0 else "success")
    sync_log.completed_at = datetime.now(timezone.utc)
    if inserted > 0 or skipped > 0:
        data_source.last_successful_sync_at = datetime.now(timezone.utc)

    db.commit()
    evaluate_price_alerts(db)
    db.refresh(sync_log)
    return sync_log


def evaluate_price_alerts(db: Session) -> int:
    """Check active actual-price alerts against latest market prices and create notifications."""
    alerts = (
        db.query(PriceAlert)
        .filter(PriceAlert.is_active.is_(True), PriceAlert.alert_basis == "actual_mandi_price")
        .all()
    )
    triggered_count = 0
    for alert in alerts:
        q = db.query(MarketPrice).filter(
            MarketPrice.crop_id == alert.crop_id,
            MarketPrice.price_type == "mandi_modal",
        )
        if alert.market_id:
            q = q.filter(MarketPrice.market_id == alert.market_id)
        latest = q.order_by(MarketPrice.arrival_date.desc(), MarketPrice.id.desc()).first()
        if not latest:
            continue

        matched = (
            (alert.condition == "above" and latest.modal_price >= alert.target_price_per_quintal)
            or (alert.condition == "below" and latest.modal_price <= alert.target_price_per_quintal)
        )
        if matched:
            already_recent = (
                alert.last_triggered_at is not None
                and alert.last_triggered_at.date() >= latest.arrival_date
            )
            if not already_recent:
                notif = Notification(
                    user_id=alert.user_id,
                    title=f"Price Alert Triggered: {latest.commodity_name}",
                    message=(
                        f"Actual government-reported modal price at {latest.market_name} ({latest.district}) "
                        f"on {latest.arrival_date.isoformat()} reached INR {latest.modal_price:.2f}/quintal "
                        f"(target: {alert.condition} INR {alert.target_price_per_quintal:.2f}/quintal)."
                    ),
                    notification_type="price_alert_actual",
                    related_entity_type="price_alert",
                    related_entity_id=alert.id,
                )
                db.add(notif)
                email_user_by_id(db, alert.user_id, f"[KrishiSetu Karnataka] {notif.title}", notif.message)
                alert.last_triggered_at = datetime.now(timezone.utc)
                triggered_count += 1
    if triggered_count:
        db.commit()
    return triggered_count
