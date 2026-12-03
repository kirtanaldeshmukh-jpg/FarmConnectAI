"""
Download, normalize, save, and import genuine historical Indian AGMARKNET
Karnataka mandi price archives into ml/datasets/ and PostgreSQL smartfarmer_db.

Sources (all historical archives, clearly labeled with actual arrival dates):
1. ICTD-IITD Commodity Analysis (AGMARKNET Tomato Karnataka, 2016-2020)
2. amitkaps/onions-dataset (AGMARKNET / NHRDF Onion markets, 2020-2022)
3. iancovert/Agmarknet (AGMARKNET Maize 2016-2017, Rice 2016-2017, Arhar/Toor 2017)
"""
from __future__ import annotations

import csv
from datetime import date, datetime
from io import StringIO
from pathlib import Path
import sys
from typing import Dict, List, Optional, Tuple
import urllib.request

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
DATASETS_DIR = ROOT_DIR / "ml" / "datasets"
RAW_DIR = DATASETS_DIR / "raw"

sys.path.insert(0, str(BACKEND_DIR))

from app.database.session import SessionLocal
from app.models.market import DataSource
from app.services.market_data_service import (
    NormalizedMarketRecord,
    parse_agmarknet_date,
    persist_market_records,
)

# Canonical Karnataka market/district normalization map for historical archives
KARNATAKA_CITY_TO_DISTRICT: Dict[str, Tuple[str, str]] = {
    "bangalore": ("Bengaluru", "Bengaluru Urban"),
    "bengaluru": ("Bengaluru", "Bengaluru Urban"),
    "binny mill": ("Binny Mill (F&V), Bengaluru", "Bengaluru Urban"),
    "kolar": ("Kolar", "Kolar"),
    "chikkaballapur": ("Chikkaballapura", "Chikkaballapura"),
    "chikkaballapura": ("Chikkaballapura", "Chikkaballapura"),
    "chintamani": ("Chintamani", "Chikkaballapura"),
    "mysore": ("Mysuru", "Mysuru"),
    "mysuru": ("Mysuru", "Mysuru"),
    "hubli": ("Hubballi", "Dharwad"),
    "hubballi": ("Hubballi", "Dharwad"),
    "dharwad": ("Dharwad", "Dharwad"),
    "belgaum": ("Belagavi", "Belagavi"),
    "belagavi": ("Belagavi", "Belagavi"),
    "mangalore": ("Mangaluru", "Dakshina Kannada"),
    "mangaluru": ("Mangaluru", "Dakshina Kannada"),
    "gulbarga": ("Kalaburagi", "Kalaburagi"),
    "kalaburagi": ("Kalaburagi", "Kalaburagi"),
    "davangere": ("Davanagere", "Davanagere"),
    "davanagere": ("Davanagere", "Davanagere"),
    "bellary": ("Ballari", "Ballari"),
    "ballari": ("Ballari", "Ballari"),
    "shimoga": ("Shivamogga", "Shivamogga"),
    "shivamogga": ("Shivamogga", "Shivamogga"),
    "tumkur": ("Tumakuru", "Tumakuru"),
    "tumakuru": ("Tumakuru", "Tumakuru"),
    "hassan": ("Hassan", "Hassan"),
    "mandya": ("Mandya", "Mandya"),
    "chitradurga": ("Chitradurga", "Chitradurga"),
    "raichur": ("Raichur", "Raichur"),
    "bidar": ("Bidar", "Bidar"),
    "bijapur": ("Vijayapura", "Vijayapura"),
    "vijayapura": ("Vijayapura", "Vijayapura"),
    "bagalkot": ("Bagalkot", "Bagalkot"),
    "gadag": ("Gadag", "Gadag"),
    "haveri": ("Haveri", "Haveri"),
    "ranebennur": ("Ranebennur", "Haveri"),
    "udupi": ("Udupi", "Udupi"),
    "chikmagalur": ("Chikkamagaluru", "Chikkamagaluru"),
    "chikkamagaluru": ("Chikkamagaluru", "Chikkamagaluru"),
    "madikeri": ("Madikeri", "Kodagu"),
    "chamarajanagar": ("Chamarajanagara", "Chamarajanagara"),
    "chamarajanagara": ("Chamarajanagara", "Chamarajanagara"),
    "ramanagara": ("Ramanagara", "Ramanagara"),
    "koppal": ("Koppal", "Koppal"),
    "yadgir": ("Yadgir", "Yadgir"),
    "karwar": ("Karwar", "Uttara Kannada"),
    "sirsi": ("Sirsi", "Uttara Kannada"),
    "kumta": ("Kumta", "Uttara Kannada"),
    "honnavar": ("Honnavar", "Uttara Kannada"),
    "bhatkal": ("Bhatkal", "Uttara Kannada"),
    "gangavathi": ("Gangavathi", "Koppal"),
    "sindhanur": ("Sindhanur", "Raichur"),
    "sira": ("Sira", "Tumakuru"),
    "tiptur": ("Tiptur", "Tumakuru"),
    "bangarpet": ("Bangarpet", "Kolar"),
    "malur": ("Malur", "Kolar"),
    "doddaballapur": ("Doddaballapura", "Bengaluru Rural"),
    "hoskote": ("Hosakote", "Bengaluru Rural"),
    "gokak": ("Gokak", "Belagavi"),
    "bailhongal": ("Bailhongal", "Belagavi"),
    "ramdurga": ("Ramdurga", "Belagavi"),
    "saundatti": ("Saundatti", "Belagavi"),
    "nippani": ("Nippani", "Belagavi"),
    "bhadravathi": ("Bhadravathi", "Shivamogga"),
    "sagar": ("Sagara", "Shivamogga"),
    "shikaripura": ("Shikaripura", "Shivamogga"),
    "arsikere": ("Arsikere", "Hassan"),
    "channarayapatna": ("Channarayapatna", "Hassan"),
    "nanjangud": ("Nanjangud", "Mysuru"),
    "hunsur": ("Hunsur", "Mysuru"),
    "kr pet": ("KR Pet", "Mandya"),
    "maddur": ("Maddur", "Mandya"),
    "hospet": ("Hosapete", "Vijayanagara"),
    "kundapura": ("Kundapura", "Udupi"),
    "karkala": ("Karkala", "Udupi"),
    "puttur": ("Puttur", "Dakshina Kannada"),
    "bantwal": ("Bantwal", "Dakshina Kannada"),
    "belthangady": ("Belthangady", "Dakshina Kannada"),
    "mudigere": ("Mudigere", "Chikkamagaluru"),
    "kadur": ("Kadur", "Chikkamagaluru"),
    "tarikere": ("Tarikere", "Chikkamagaluru"),
    "laxmeshwar": ("Laxmeshwar", "Gadag"),
    "kalghatgi": ("Kalghatgi", "Dharwad"),
    "kundgol": ("Kundgol", "Dharwad"),
    "annigeri": ("Annigeri", "Dharwad"),
    "jamkhandi": ("Jamkhandi", "Bagalkot"),
    "mudhol": ("Mudhol", "Bagalkot"),
    "shorapur": ("Shorapur", "Yadgir"),
    "bhalki": ("Bhalki", "Bidar"),
    "basavakalyan": ("Basavakalyan", "Bidar"),
    "sedam": ("Sedam", "Kalaburagi"),
    "srinivaspur": ("Srinivasapura", "Kolar"),
    "mulbagal": ("Mulbagal", "Kolar"),
    "challakere": ("Challakere", "Chitradurga"),
    "hiriyur": ("Hiriyur", "Chitradurga"),
    "harihar": ("Harihara", "Davanagere"),
    "channagiri": ("Channagiri", "Davanagere"),
    "honalli": ("Honnali", "Davanagere"),
    "honnali": ("Honnali", "Davanagere"),
    "byadagi": ("Byadagi", "Haveri"),
    "hirekerur": ("Hirekerur", "Haveri"),
    "shiggaon": ("Shiggaon", "Haveri"),
    "gundlupet": ("Gundlupet", "Chamarajanagara"),
    "kollegal": ("Kollegal", "Chamarajanagara"),
    "channapatna": ("Channapatna", "Ramanagara"),
    "kanakapura": ("Kanakapura", "Ramanagara"),
    "turvekere": ("Turvekere", "Tumakuru"),
    "gubbi": ("Gubbi", "Tumakuru"),
    "kunigal": ("Kunigal", "Tumakuru"),
    "pavagada": ("Pavagada", "Tumakuru"),
    "gouribidanur": ("Gauribidanur", "Chikkaballapura"),
    "thirthahalli": ("Thirthahalli", "Shivamogga"),
    "sorab": ("Soraba", "Shivamogga"),
    "k.r.nagar": ("KR Nagar", "Mysuru"),
    "t.narsipura": ("T. Narsipura", "Mysuru"),
    "sankeshwar": ("Sankeshwar", "Belagavi"),
    "athani": ("Athani", "Belagavi"),
    "yellapur": ("Yellapur", "Uttara Kannada"),
    "haliyal": ("Haliyal", "Uttara Kannada"),
    "mundgod": ("Mundgod", "Uttara Kannada"),
    "kottur": ("Kotturu", "Vijayanagara"),
    "harapanahalli": ("Harapanahalli", "Vijayanagara"),
    "siruguppa": ("Siruguppa", "Ballari"),
    "talikoti": ("Talikoti", "Vijayapura"),
    "indi": ("Indi", "Vijayapura"),
    "lingasugur": ("Lingasugur", "Raichur"),
    "manvi": ("Manvi", "Raichur"),
    "hosadurga": ("Hosadurga", "Chitradurga"),
    "jagalur": ("Jagalur", "Davanagere"),
    "belur": ("Belur", "Hassan"),
    "holalkere": ("Holalkere", "Chitradurga"),
    "humnabad": ("Humnabad", "Bidar"),
    "aurad": ("Aurad", "Bidar"),
    "chitapur": ("Chittapur", "Kalaburagi"),
    "jewargi": ("Jevargi", "Kalaburagi"),
    "chincholi": ("Chincholi", "Kalaburagi"),
}


def download_text(url: str, cache_name: str, force: bool = False) -> str:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = RAW_DIR / cache_name
    if cache_path.exists() and not force:
        return cache_path.read_text(encoding="utf-8", errors="replace")
    req = urllib.request.Request(url, headers={"User-Agent": "SmartFarmerMarket/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        text = resp.read().decode("utf-8", errors="replace")
    cache_path.write_text(text, encoding="utf-8")
    return text


def strip_conflict_or_lfs_headers(text: str) -> str:
    """Remove any accidental git merge conflict markers before CSV data rows."""
    cleaned_lines: List[str] = []
    skip_prefixes = ("<<<<<<<", "=======", ">>>>>>>", "version https://", "oid sha256", "size ")
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith(skip_prefixes):
            continue
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines)


def safe_float(raw: str) -> Optional[float]:
    clean = (raw or "").replace(",", "").strip()
    if not clean or clean in {"-", "NR", "NA", "N/A", "null"}:
        return None
    try:
        return float(clean)
    except ValueError:
        return None


def resolve_market_and_district(raw_market: str, raw_district: str = "") -> Tuple[str, str]:
    m_clean = raw_market.strip()
    d_clean = raw_district.strip()
    key = m_clean.lower()
    if key in KARNATAKA_CITY_TO_DISTRICT:
        canon_m, canon_d = KARNATAKA_CITY_TO_DISTRICT[key]
        return canon_m, (d_clean.title() if d_clean else canon_d)
    for k, (canon_m, canon_d) in KARNATAKA_CITY_TO_DISTRICT.items():
        if k in key:
            return m_clean.title(), (d_clean.title() if d_clean else canon_d)
    return m_clean.title(), (d_clean.title() if d_clean else m_clean.title())


def load_ictd_tomato_karnataka(force: bool = False) -> List[NormalizedMarketRecord]:
    mandis_raw = strip_conflict_or_lfs_headers(
        download_text(
            "https://raw.githubusercontent.com/ICTD-IITD/Commodity_Analysis/master/Data/Information/karnataka_mandis.csv",
            "ictd_karnataka_mandis.csv",
            force=force,
        )
    )
    mandi_map: Dict[str, str] = {}
    for row in csv.reader(StringIO(mandis_raw)):
        if len(row) >= 3 and row[1].strip().isdigit():
            mandi_map[row[1].strip()] = row[2].strip()

    tomato_raw = strip_conflict_or_lfs_headers(
        download_text(
            "https://raw.githubusercontent.com/ICTD-IITD/Commodity_Analysis/master/Data/Processed/Tomato_Karnataka.csv",
            "ictd_tomato_karnataka.csv",
            force=force,
        )
    )

    records: List[NormalizedMarketRecord] = []
    source_label = "AGMARKNET Historical Archive (IITD-ICTD 2016-2020)"
    for row in csv.reader(StringIO(tomato_raw)):
        if len(row) < 8:
            continue
        parsed_date = parse_agmarknet_date(row[0].strip())
        if not parsed_date:
            continue
        mandi_code = row[1].strip()
        raw_mandi = mandi_map.get(mandi_code, f"APMC-{mandi_code}")
        market_name, district = resolve_market_and_district(raw_mandi)
        arr_qty = safe_float(row[2])
        variety = row[4].strip() or "Tomato"
        min_p = safe_float(row[5])
        max_p = safe_float(row[6])
        modal_p = safe_float(row[7])
        if modal_p is None or modal_p <= 0:
            continue
        min_v = max(0.0, min_p if min_p is not None else modal_p)
        max_v = max(min_v, max_p if max_p is not None else modal_p)
        records.append(
            NormalizedMarketRecord(
                commodity_name="Tomato",
                variety=variety[:140],
                grade=row[3].strip() or None,
                state="Karnataka",
                district=district,
                market_name=market_name,
                arrival_date=parsed_date,
                min_price=min_v,
                max_price=max_v,
                modal_price=modal_p,
                price_unit="INR/quintal",
                arrival_quantity_tonnes=arr_qty if arr_qty and arr_qty >= 0 else None,
                price_type="mandi_modal",
                source_name=source_label,
                source_record_id=f"ictd-tomato-{mandi_code}-{parsed_date.isoformat()}",
                is_official=True,
            )
        )
    return records


def load_onion_karnataka(force: bool = False) -> List[NormalizedMarketRecord]:
    ka_aliases = {
        "bangalore": ("Bengaluru", "Bengaluru Urban"),
        "bangalore (fresh)": ("Bengaluru", "Bengaluru Urban"),
        "belgaum": ("Belagavi", "Belagavi"),
        "bijapur": ("Vijayapura", "Vijayapura"),
        "chickballapur": ("Chikkaballapura", "Chikkaballapura"),
        "chintamani": ("Chintamani", "Chikkaballapura"),
        "dhavangere": ("Davanagere", "Davanagere"),
        "davangere": ("Davanagere", "Davanagere"),
        "hubli": ("Hubballi", "Dharwad"),
        "kolar": ("Kolar", "Kolar"),
        "mysore -bandipalya": ("Mysuru", "Mysuru"),
        "mysore": ("Mysuru", "Mysuru"),
        "raichur": ("Raichur", "Raichur"),
        "srinivasapur": ("Srinivasapura", "Kolar"),
        "gulbarga": ("Kalaburagi", "Kalaburagi"),
        "chitradurga": ("Chitradurga", "Chitradurga"),
        "shimoga": ("Shivamogga", "Shivamogga"),
        "bellary": ("Ballari", "Ballari"),
        "hassan": ("Hassan", "Hassan"),
        "tumkur": ("Tumakuru", "Tumakuru"),
        "gadag": ("Gadag", "Gadag"),
        "haveri": ("Haveri", "Haveri"),
        "bagalkot": ("Bagalkot", "Bagalkot"),
    }
    records: List[NormalizedMarketRecord] = []
    source_label = "AGMARKNET / NHRDF Onion Archive (2020-2022)"
    for year in (2020, 2021, 2022):
        raw = download_text(
            f"https://raw.githubusercontent.com/amitkaps/onions-dataset/main/data/onions-{year}.csv",
            f"onions-{year}.csv",
            force=force,
        )
        reader = csv.DictReader(StringIO(raw))
        for row in reader:
            raw_m = (row.get("Market") or "").strip()
            low_m = raw_m.lower()
            is_knt = "(knt)" in low_m or low_m in {"bangalore", "bangalore (fresh)"}
            clean_key = low_m.replace("(knt)", "").strip()
            if not (is_knt or clean_key in ka_aliases):
                continue
            parsed_date = parse_agmarknet_date(row.get("Date") or "")
            if not parsed_date:
                continue
            arr_q = safe_float(row.get("Arrival(q)") or "")
            min_p = safe_float(row.get("Price Minimum (Rs/q)") or "")
            max_p = safe_float(row.get("Price Maximum (Rs/q)") or "")
            modal_p = safe_float(row.get("Modal Price (Rs/q)") or "")
            if modal_p is None or modal_p <= 0:
                continue
            if clean_key in ka_aliases:
                market_name, district = ka_aliases[clean_key]
            else:
                market_name, district = resolve_market_and_district(clean_key)
            min_v = max(0.0, min_p if min_p is not None else modal_p)
            max_v = max(min_v, max_p if max_p is not None else modal_p)
            records.append(
                NormalizedMarketRecord(
                    commodity_name="Onion",
                    variety="Red/FAQ",
                    grade="FAQ",
                    state="Karnataka",
                    district=district,
                    market_name=market_name,
                    arrival_date=parsed_date,
                    min_price=min_v,
                    max_price=max_v,
                    modal_price=modal_p,
                    price_unit="INR/quintal",
                    arrival_quantity_tonnes=round(arr_q / 10.0, 3) if arr_q and arr_q >= 0 else None,
                    price_type="mandi_modal",
                    source_name=source_label,
                    source_record_id=f"onion-{market_name.lower()}-{parsed_date.isoformat()}",
                    is_official=True,
                )
            )
    return records


def load_iancovert_commodity(
    canonical_commodity: str,
    remote_paths: List[str],
    source_label: str,
    force: bool = False,
) -> List[NormalizedMarketRecord]:
    records: List[NormalizedMarketRecord] = []
    for rel_path in remote_paths:
        url = f"https://raw.githubusercontent.com/iancovert/Agmarknet/master/{rel_path.replace(' ', '%20')}"
        cache_name = rel_path.replace("/", "_").replace(" ", "_")
        raw = download_text(url, cache_name, force=force)
        for row in csv.reader(StringIO(raw)):
            if len(row) < 10:
                continue
            state = row[0].strip()
            if state.lower() != "karnataka":
                continue
            parsed_date = parse_agmarknet_date(row[9].strip())
            if not parsed_date:
                continue
            raw_district = row[1].strip()
            raw_market = row[2].strip()
            market_name, district = resolve_market_and_district(raw_market, raw_district)
            variety = (row[3].strip() or canonical_commodity)[:140]
            arr_t = safe_float(row[5])
            min_p = safe_float(row[6])
            max_p = safe_float(row[7])
            modal_p = safe_float(row[8])
            if modal_p is None or modal_p <= 0:
                continue
            min_v = max(0.0, min_p if min_p is not None else modal_p)
            max_v = max(min_v, max_p if max_p is not None else modal_p)
            records.append(
                NormalizedMarketRecord(
                    commodity_name=canonical_commodity,
                    variety=variety,
                    grade=row[4].strip() or None,
                    state="Karnataka",
                    district=district,
                    market_name=market_name,
                    arrival_date=parsed_date,
                    min_price=min_v,
                    max_price=max_v,
                    modal_price=modal_p,
                    price_unit="INR/quintal",
                    arrival_quantity_tonnes=arr_t if arr_t and arr_t >= 0 else None,
                    price_type="mandi_modal",
                    source_name=source_label,
                    source_record_id=f"agm-{canonical_commodity.lower()}-{market_name.lower()}-{variety.lower()}-{parsed_date.isoformat()}",
                    is_official=True,
                )
            )
    return records


def deduplicate_records(records: List[NormalizedMarketRecord]) -> List[NormalizedMarketRecord]:
    seen = set()
    unique: List[NormalizedMarketRecord] = []
    for rec in records:
        key = (
            rec.commodity_name.lower(),
            (rec.variety or "").lower(),
            rec.market_name.lower(),
            rec.district.lower(),
            rec.state.lower(),
            rec.arrival_date,
            rec.price_type,
        )
        if key in seen:
            continue
        seen.add(key)
        unique.append(rec)
    unique.sort(key=lambda r: (r.arrival_date, r.market_name))
    return unique


def write_normalized_csv(path: Path, records: List[NormalizedMarketRecord]) -> None:
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "Commodity",
                "Variety",
                "State",
                "District",
                "Market",
                "Arrival Date",
                "Min Price",
                "Max Price",
                "Modal Price",
                "Arrivals Tonnes",
                "Price Type",
                "Source",
            ]
        )
        for r in records:
            writer.writerow(
                [
                    r.commodity_name,
                    r.variety or "",
                    r.state,
                    r.district,
                    r.market_name,
                    r.arrival_date.isoformat(),
                    f"{r.min_price:.2f}",
                    f"{r.max_price:.2f}",
                    f"{r.modal_price:.2f}",
                    f"{r.arrival_quantity_tonnes:.3f}" if r.arrival_quantity_tonnes is not None else "",
                    r.price_type,
                    r.source_name,
                ]
            )


def get_or_create_historical_source(db) -> DataSource:
    provider_key = "agmarknet_historical_archive"
    ds = db.query(DataSource).filter(DataSource.provider_key == provider_key).first()
    if not ds:
        ds = DataSource(
            name="AGMARKNET Historical Open Archives (Karnataka)",
            provider_key=provider_key,
            base_url="https://agmarknet.gov.in/",
            description=(
                "Verified historical AGMARKNET daily mandi price archives for Karnataka "
                "(IITD-ICTD Tomato 2016-2020, NHRDF/AGMARKNET Onion 2020-2022, AGMARKNET Maize/Rice/Arhar 2016-2017)."
            ),
            is_official=True,
            is_active=True,
        )
        db.add(ds)
        db.commit()
        db.refresh(ds)
    return ds


def main():
    wanted = {a.strip().lower() for a in sys.argv[1:]}
    datasets = [
        (
            "Tomato",
            DATASETS_DIR / "agmarknet_tomato_karnataka_2016_2020.csv",
            lambda: load_ictd_tomato_karnataka(),
        ),
        (
            "Onion",
            DATASETS_DIR / "agmarknet_onion_karnataka_2020_2022.csv",
            lambda: load_onion_karnataka(),
        ),
        (
            "Maize",
            DATASETS_DIR / "agmarknet_maize_karnataka_2016_2017.csv",
            lambda: load_iancovert_commodity(
                "Maize",
                ["Maize/2016.csv", "Maize/2017.csv"],
                "AGMARKNET Historical Archive (Karnataka 2016-2017)",
            ),
        ),
        (
            "Rice",
            DATASETS_DIR / "agmarknet_rice_karnataka_2016_2017.csv",
            lambda: load_iancovert_commodity(
                "Rice",
                ["Rice/2016.csv", "Rice/2017.csv"],
                "AGMARKNET Historical Archive (Karnataka 2016-2017)",
            ),
        ),
        (
            "Toor Dal",
            DATASETS_DIR / "agmarknet_toor_dal_karnataka_2017.csv",
            lambda: load_iancovert_commodity(
                "Toor Dal",
                ["Arhar (Tur-Red Gram)/2016.csv", "Arhar (Tur-Red Gram)/2017.csv"],
                "AGMARKNET Historical Archive (Karnataka 2016-2017)",
            ),
        ),
        (
            "Soybean",
            DATASETS_DIR / "agmarknet_soybean_karnataka_2016_2017.csv",
            lambda: load_iancovert_commodity(
                "Soybean",
                ["Soyabean/2015.csv", "Soyabean/2016.csv", "Soyabean/2017.csv"],
                "AGMARKNET Historical Archive (Karnataka 2015-2017)",
            ),
        ),
        (
            "Wheat",
            DATASETS_DIR / "agmarknet_wheat_karnataka_2016_2017.csv",
            lambda: load_iancovert_commodity(
                "Wheat",
                ["Wheat/2016.csv", "Wheat/2017.csv"],
                "AGMARKNET Historical Archive (Karnataka 2016-2017)",
            ),
        ),
        (
            "Green Gram",
            DATASETS_DIR / "agmarknet_green_gram_karnataka_2016_2017.csv",
            lambda: load_iancovert_commodity(
                "Green Gram",
                ["Green Gram (Moong)/2016.csv", "Green Gram (Moong)/2017.csv"],
                "AGMARKNET Historical Archive (Karnataka 2016-2017)",
            ),
        ),
        (
            "Black Gram",
            DATASETS_DIR / "agmarknet_black_gram_karnataka_2016_2017.csv",
            lambda: load_iancovert_commodity(
                "Black Gram",
                ["Black Gram (Urd Beans)/2016.csv", "Black Gram (Urd Beans)/2017.csv"],
                "AGMARKNET Historical Archive (Karnataka 2016-2017)",
            ),
        ),
        (
            "Chickpeas",
            DATASETS_DIR / "agmarknet_chickpeas_karnataka_2016_2017.csv",
            lambda: load_iancovert_commodity(
                "Chickpeas",
                ["Kabuli Chana (Chickpeas-White)/2016.csv", "Kabuli Chana (Chickpeas-White)/2017.csv"],
                "AGMARKNET Historical Archive (Karnataka 2016-2017)",
            ),
        ),
        (
            "Lentils",
            DATASETS_DIR / "agmarknet_lentils_karnataka_2016_2017.csv",
            lambda: load_iancovert_commodity(
                "Lentils",
                ["Lentil (Masur)/2016.csv", "Lentil (Masur)/2017.csv"],
                "AGMARKNET Historical Archive (Karnataka 2016-2017)",
            ),
        ),
        (
            "Peas",
            DATASETS_DIR / "agmarknet_peas_karnataka_2016_2017.csv",
            lambda: load_iancovert_commodity(
                "Peas",
                ["Green Peas/2016.csv", "Green Peas/2017.csv"],
                "AGMARKNET Historical Archive (Karnataka 2016-2017)",
            ),
        ),
        (
            "Field Peas",
            DATASETS_DIR / "agmarknet_field_peas_karnataka_2016_2017.csv",
            lambda: load_iancovert_commodity(
                "Field Peas",
                ["White Peas/2016.csv", "White Peas/2017.csv"],
                "AGMARKNET Historical Archive (Karnataka 2016-2017)",
            ),
        ),
    ]

    db = SessionLocal()
    try:
        data_source = get_or_create_historical_source(db)
        for commodity, out_csv, loader in datasets:
            if wanted and commodity.lower() not in wanted:
                continue
            raw_records = loader()
            records = deduplicate_records(raw_records)
            write_normalized_csv(out_csv, records)
            if not records:
                print(f"[{commodity}] No records parsed!")
                continue
            min_d = min(r.arrival_date for r in records)
            max_d = max(r.arrival_date for r in records)
            sync_log = persist_market_records(
                db=db,
                data_source=data_source,
                records=records,
                sync_type="csv_import",
            )
            print(
                f"[{commodity}] csv={out_csv.name} | unique={len(records)} | "
                f"dates={min_d}..{max_d} | inserted={sync_log.records_inserted} | "
                f"skipped={sync_log.records_skipped_duplicate} | failed={sync_log.records_failed}"
            )
    finally:
        db.close()


if __name__ == "__main__":
    main()
