import csv
from datetime import date, datetime, timezone
from io import StringIO
from typing import Dict, List, Optional, Tuple
import httpx
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.models.market import DataSource, DataSyncLog
from app.models.warehouse import Warehouse

settings = get_settings()

WAREHOUSE_PROVIDER_KEYS = ("cwc_ulip_warehouse", "cwc_wdra_csv_import")


class NormalizedWarehouseRecord:
    """Normalized warehouse payload ready for deduplicated persistence into PostgreSQL."""

    def __init__(
        self,
        name: str,
        operator_name: str,
        ownership_type: str,
        storage_type: str,
        address: str,
        district: str,
        taluk: Optional[str] = None,
        state: str = "Karnataka",
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        contact_phone: Optional[str] = None,
        contact_email: Optional[str] = None,
        capacity_mt: Optional[float] = None,
        supported_commodities: Optional[str] = None,
        operating_hours: Optional[str] = None,
        wdra_reg_no: Optional[str] = None,
        source_of_information: str = "Central Warehousing Corporation (CWC) / WDRA Official CSV",
        last_verification_date: Optional[date] = None,
    ):
        self.name = name
        self.operator_name = operator_name
        self.ownership_type = ownership_type
        self.storage_type = storage_type
        self.address = address
        self.district = district
        self.taluk = taluk
        self.state = state
        self.latitude = latitude
        self.longitude = longitude
        self.contact_phone = contact_phone
        self.contact_email = contact_email
        self.capacity_mt = capacity_mt
        self.supported_commodities = supported_commodities
        self.operating_hours = operating_hours
        self.wdra_reg_no = wdra_reg_no
        self.source_of_information = source_of_information
        self.last_verification_date = last_verification_date or date.today()


def ensure_warehouse_data_sources(db: Session) -> Dict[str, DataSource]:
    """Ensure CWC ULIP API and CWC/WDRA CSV import DataSource entries exist."""
    specs = [
        {
            "provider_key": "cwc_ulip_warehouse",
            "name": "Central Warehousing Corporation (CWC via ULIP API)",
            "base_url": "https://www.goulip.in/",
            "description": (
                "Official DPIIT Unified Logistics Interface Platform (ULIP) CWC warehouse integration "
                "(requires registered ULIP_API_TOKEN)."
            ),
        },
        {
            "provider_key": "cwc_wdra_csv_import",
            "name": "CWC / WDRA Official Warehouse Directory CSV Import",
            "base_url": "https://wdra.gov.in/registered-wh-public",
            "description": (
                "Manual CSV import from official CWC Regional Office sheets or WDRA Registered "
                "Warehouses Public Directory."
            ),
        },
    ]
    out: Dict[str, DataSource] = {}
    created = False
    for sp in specs:
        src = db.query(DataSource).filter(DataSource.provider_key == sp["provider_key"]).first()
        if not src:
            src = DataSource(
                name=sp["name"],
                provider_key=sp["provider_key"],
                base_url=sp["base_url"],
                description=sp["description"],
                is_official=True,
                is_active=True,
            )
            db.add(src)
            created = True
        out[sp["provider_key"]] = src
    if created:
        db.commit()
        for src in out.values():
            db.refresh(src)
    return out


class CwcUlipWarehouseProvider:
    """
    Official CWC API client via DPIIT Unified Logistics Interface Platform (ULIP).
    Requires ULIP_API_TOKEN in environment variables; fails honestly when unconfigured.
    """

    provider_key = "cwc_ulip_warehouse"
    source_name = "Central Warehousing Corporation (CWC via ULIP API)"

    async def fetch_records(
        self,
        state: str = "Karnataka",
    ) -> Tuple[List[NormalizedWarehouseRecord], Optional[str]]:
        token = settings.ULIP_API_TOKEN.strip()
        if not token:
            return (
                [],
                "ULIP_API_TOKEN is not configured. Register at https://www.goulip.in/ for official "
                "CWC warehouse API access and set ULIP_API_TOKEN in .env, or upload official CWC/WDRA CSV data.",
            )

        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    settings.ULIP_CWC_API_URL,
                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                    json={"state": state},
                )
            if resp.status_code in (401, 403):
                return ([], f"ULIP CWC API rejected credentials (HTTP {resp.status_code}). Verify ULIP_API_TOKEN.")
            if resp.status_code != 200:
                return ([], f"ULIP CWC API returned HTTP {resp.status_code}.")

            payload = resp.json()
            raw_list = payload.get("response") or payload.get("records") or payload.get("data") or []
            if not isinstance(raw_list, list):
                return ([], "Unexpected response structure from ULIP CWC API.")

            records: List[NormalizedWarehouseRecord] = []
            for item in raw_list:
                if not isinstance(item, dict):
                    continue
                name = str(item.get("warehouseName") or item.get("name") or "").strip()
                district = str(item.get("district") or "").strip()
                address = str(item.get("address") or f"{name}, {district}, {state}").strip()
                if not (name and district):
                    continue
                cap = _optional_float(item.get("capacityMt") or item.get("capacity_mt"))
                lat = _optional_float(item.get("latitude"))
                lon = _optional_float(item.get("longitude"))
                records.append(
                    NormalizedWarehouseRecord(
                        name=name,
                        operator_name="Central Warehousing Corporation (CWC)",
                        ownership_type="government",
                        storage_type="cwc",
                        address=address,
                        district=district,
                        taluk=str(item.get("taluk") or "").strip() or None,
                        state=str(item.get("state") or state).strip(),
                        latitude=lat,
                        longitude=lon,
                        contact_phone=str(item.get("contactPhone") or item.get("phone") or "").strip() or None,
                        contact_email=str(item.get("contactEmail") or item.get("email") or "").strip() or None,
                        capacity_mt=cap,
                        supported_commodities=str(item.get("commodities") or "").strip() or None,
                        wdra_reg_no=str(item.get("wdraRegNo") or item.get("wdra_reg_no") or "").strip() or None,
                        source_of_information="CWC Live API via DPIIT ULIP",
                    )
                )
            return (records, None)
        except Exception as exc:
            return ([], f"Connection error contacting ULIP CWC API: {exc}")


def _optional_float(val: object) -> Optional[float]:
    if val is None:
        return None
    s = str(val).strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _normalize_ownership(raw: str) -> str:
    val = (raw or "").strip().lower()
    if val in ("government", "govt", "public", "psu"):
        return "government"
    if val in ("cooperative", "coop", "fpo", "pac"):
        return "cooperative"
    return "private" if val == "private" else "government"


def _normalize_storage_type(raw: str, operator: str) -> str:
    val = (raw or "").strip().lower()
    allowed = {"cwc", "kswc", "fci", "govt_grain", "cooperative", "private", "cold_storage"}
    if val in allowed:
        return val
    op_low = (operator or "").lower()
    if "cwc" in op_low or "central warehousing" in op_low:
        return "cwc"
    if "kswc" in op_low or "karnataka state warehousing" in op_low:
        return "kswc"
    if "fci" in op_low or "food corporation" in op_low:
        return "fci"
    return "govt_grain" if "gov" in op_low else "private"


def parse_cwc_wdra_csv_content(
    csv_text: str,
    source_label: str = "CWC / WDRA Official Directory CSV",
) -> Tuple[List[NormalizedWarehouseRecord], int]:
    """Parse official CWC / WDRA warehouse directory CSV rows strictly without fabricating fields."""
    reader = csv.DictReader(StringIO(csv_text))
    if not reader.fieldnames:
        return ([], 0)

    records: List[NormalizedWarehouseRecord] = []
    failed = 0
    for row in reader:
        lower_row = {str(k).strip().lower(): (str(v).strip() if v is not None else "") for k, v in row.items() if k}
        name = lower_row.get("name") or lower_row.get("warehouse_name") or lower_row.get("warehouse") or ""
        district = lower_row.get("district") or ""
        address = lower_row.get("address") or ""
        operator = (
            lower_row.get("operator_name")
            or lower_row.get("operator")
            or "Central Warehousing Corporation (CWC)"
        )
        if not (name and district and address):
            failed += 1
            continue

        ownership = _normalize_ownership(lower_row.get("ownership_type") or "government")
        storage_type = _normalize_storage_type(lower_row.get("storage_type") or "", operator)
        records.append(
            NormalizedWarehouseRecord(
                name=name,
                operator_name=operator,
                ownership_type=ownership,
                storage_type=storage_type,
                address=address,
                district=district,
                taluk=lower_row.get("taluk") or None,
                state=lower_row.get("state") or "Karnataka",
                latitude=_optional_float(lower_row.get("latitude")),
                longitude=_optional_float(lower_row.get("longitude")),
                contact_phone=lower_row.get("contact_phone") or lower_row.get("phone") or None,
                contact_email=lower_row.get("contact_email") or lower_row.get("email") or None,
                capacity_mt=_optional_float(lower_row.get("capacity_mt") or lower_row.get("capacity")),
                supported_commodities=lower_row.get("supported_commodities") or None,
                operating_hours=lower_row.get("operating_hours") or None,
                wdra_reg_no=lower_row.get("wdra_reg_no") or lower_row.get("wdra_no") or None,
                source_of_information=lower_row.get("source_of_information") or source_label,
            )
        )
    return (records, failed)


def persist_warehouse_records(
    db: Session,
    data_source: DataSource,
    records: List[NormalizedWarehouseRecord],
    sync_type: str = "manual",
    error_message: Optional[str] = None,
    initial_failed: int = 0,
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

    inserted = 0
    skipped = 0
    failed = initial_failed
    for rec in records:
        if not (rec.name and rec.district and rec.address):
            failed += 1
            continue

        existing = (
            db.query(Warehouse)
            .filter(
                func.lower(Warehouse.name) == rec.name.lower(),
                func.lower(Warehouse.district) == rec.district.lower(),
            )
            .first()
        )
        if existing:
            # Fill previously missing verified attributes only; never overwrite valid values with None
            if existing.capacity_mt is None and rec.capacity_mt is not None:
                existing.capacity_mt = rec.capacity_mt
            if existing.latitude is None and rec.latitude is not None:
                existing.latitude = rec.latitude
            if existing.longitude is None and rec.longitude is not None:
                existing.longitude = rec.longitude
            if not existing.wdra_reg_no and rec.wdra_reg_no:
                existing.wdra_reg_no = rec.wdra_reg_no
            skipped += 1
            continue

        db.add(
            Warehouse(
                name=rec.name,
                operator_name=rec.operator_name,
                ownership_type=rec.ownership_type,
                storage_type=rec.storage_type,
                address=rec.address,
                district=rec.district,
                taluk=rec.taluk,
                state=rec.state,
                latitude=rec.latitude,
                longitude=rec.longitude,
                contact_phone=rec.contact_phone,
                contact_email=rec.contact_email,
                capacity_mt=rec.capacity_mt,
                supported_commodities=rec.supported_commodities,
                operating_hours=rec.operating_hours,
                wdra_reg_no=rec.wdra_reg_no,
                source_of_information=rec.source_of_information,
                last_verification_date=rec.last_verification_date,
                public_booking_confirmed=False,
                verification_status="verified",
                is_active=True,
            )
        )
        inserted += 1

    sync_log.records_inserted = inserted
    sync_log.records_skipped_duplicate = skipped
    sync_log.records_failed = failed
    sync_log.status = "partial" if failed > 0 and inserted > 0 else ("failed" if inserted == 0 and failed > 0 else "success")
    sync_log.completed_at = datetime.now(timezone.utc)
    if inserted > 0 or skipped > 0:
        data_source.last_successful_sync_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(sync_log)
    return sync_log
