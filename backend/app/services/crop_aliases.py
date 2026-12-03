"""
Canonical crop synonym and alias resolution for Indian AGMARKNET commodities,
Market Advisor, Catalogue, Marketplace search, and ML prediction endpoints.

Preserves source distinctions (e.g. Paddy vs Rice, Desi Chana vs Kabuli Chana)
while resolving common farmer/buyer spelling variants, whitespace differences,
and regional market aliases cleanly.
"""
import re
from typing import Dict, List, Optional, Set


CANONICAL_SYNONYM_GROUPS: Dict[str, List[str]] = {
    "Rice": ["rice", "paddy", "paddy(dhan)(common)", "paddy(dhan)(basmati)", "dhan", "bhatta"],
    "Wheat": ["wheat", "gehu", "godhi"],
    "Maize": ["maize", "corn", "makka", "mekkejola"],
    "Ragi": ["ragi", "finger millet", "ragi (finger millet)"],
    "Jowar": ["jowar", "jowar(sorghum)", "sorghum", "jola"],
    "Bajra": ["bajra", "bajra(pearl millet/cumbu)", "pearl millet", "cumbu", "sajje"],
    "Toor Dal": [
        "toor dal",
        "toordal",
        "tur",
        "tur dal",
        "red gram",
        "redgram",
        "arhar",
        "arhar (tur-red gram)",
        "arhar (tur/red gram)(whole)",
        "togari",
        "pigeon pea",
    ],
    "Green Gram": [
        "green gram",
        "greengram",
        "moong",
        "mung",
        "green gram (moong)",
        "green gram (moong)(whole)",
        "hesaru",
    ],
    "Black Gram": [
        "black gram",
        "blackgram",
        "urad",
        "urd",
        "urd beans",
        "black gram (urd beans)",
        "black gram (urd beans)(whole)",
        "uddu",
    ],
    "Bengal Gram": [
        "bengal gram",
        "bengalgram",
        "chana",
        "gram",
        "bengal gram(gram)(whole)",
        "desi chana",
        "kadale",
    ],
    "Chickpeas": [
        "chickpeas",
        "kabuli chana",
        "kabuli chana (chickpeas-white)",
        "kabuli chana(chickpeas-white)",
        "white gram",
    ],
    "Lentils": ["lentils", "lentil", "masur", "lentil (masur)", "lentil (masur)(whole)", "masoor"],
    "Peas": ["peas", "green peas", "peas wet", "matar", "batani"],
    "Field Peas": ["field peas", "white peas", "peas(dry)", "dry peas"],
    "Groundnut": ["groundnut", "peanut", "moongphali", "sheng", "kadlekai"],
    "Soybean": ["soybean", "soyabean", "soya bean", "soya"],
    "Sunflower": ["sunflower", "suryakanthi"],
    "Sesame": ["sesame", "sesamum", "sesamum(sesame,gingelly,til)", "til", "gingelly", "ellu"],
    "Cotton": ["cotton", "kapas", "hatti"],
    "Mustard": ["mustard", "sarson", "sasuve"],
    "Tomato": ["tomato", "tomatoes"],
    "Onion": ["onion", "onions", "eerulli"],
    "Potato": ["potato", "potatoes", "aloo", "alugadde"],
    "Dry Chilli": ["dry chilli", "dry chillies", "red chilli", "red chillies", "chilli", "mirchi"],
    "Green Chilli": ["green chilli", "green chillies", "hasiru menasinakayi"],
    "Brinjal": ["brinjal", "eggplant", "baingan", "badanekayi"],
    "Cabbage": ["cabbage", "patta gobhi", "elekosu"],
    "Cauliflower": ["cauliflower", "phool gobhi", "hukosu"],
    "Beans": ["beans", "french beans", "french beans (frasbean)", "hurali"],
    "Okra": ["okra", "bhindi", "ladies finger", "bhindi(ladies finger)", "bendekai"],
    "Turmeric": ["turmeric", "haldi", "arishina"],
    "Ginger": ["ginger", "ginger(green)", "adrak", "shunti"],
    "Garlic": ["garlic", "lahsun", "bellulli"],
    "Coriander": ["coriander", "coriander(leaves)", "dhania", "kothambari"],
    "Cumin": ["cumin", "cummin seed(jeera)", "jeera", "jeerige"],
    "Mango": ["mango", "aam", "mavu"],
    "Banana": ["banana", "balehannu"],
    "Grapes": ["grapes", "drakshi"],
    "Pomegranate": ["pomegranate", "anar", "dalimbe"],
    "Papaya": ["papaya", "parangi"],
    "Guava": ["guava", "seebe", "amrud"],
    "Orange": ["orange", "santra", "kittale"],
    "Watermelon": ["watermelon", "water melon", "kallangadi"],
}


def normalize_compact(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (text or "").strip().lower())


_ALIAS_TO_CANONICAL: Dict[str, str] = {}
for canon, aliases in CANONICAL_SYNONYM_GROUPS.items():
    _ALIAS_TO_CANONICAL[normalize_compact(canon)] = canon
    for al in aliases:
        _ALIAS_TO_CANONICAL[normalize_compact(al)] = canon


def resolve_canonical_crop_name(name: str) -> Optional[str]:
    comp = normalize_compact(name)
    if not comp:
        return None
    if comp in _ALIAS_TO_CANONICAL:
        return _ALIAS_TO_CANONICAL[comp]
    for al_comp, canon in _ALIAS_TO_CANONICAL.items():
        if len(al_comp) >= 4 and (al_comp in comp or comp in al_comp):
            return canon
    return None


def get_commodity_match_terms(
    crop_name: str,
    agmarknet_name: Optional[str] = None,
) -> Set[str]:
    """Return lowercase exact terms and compact normalized terms matching a crop cleanly."""
    terms: Set[str] = set()
    for candidate in (crop_name, agmarknet_name or ""):
        clean = candidate.strip().lower()
        if clean:
            terms.add(clean)
            terms.add(normalize_compact(clean))

    canon = resolve_canonical_crop_name(crop_name) or (
        resolve_canonical_crop_name(agmarknet_name or "") if agmarknet_name else None
    )
    if canon:
        terms.add(canon.lower())
        terms.add(normalize_compact(canon))
        for al in CANONICAL_SYNONYM_GROUPS.get(canon, []):
            terms.add(al.lower())
            terms.add(normalize_compact(al))
    return terms


def sqlalchemy_commodity_filter(column, commodity: str, agmarknet_name: Optional[str] = None):
    """Build a SQLAlchemy filter clause matching exact names, compact tokens, or aliases."""
    from sqlalchemy import func, or_

    terms = [t for t in get_commodity_match_terms(commodity, agmarknet_name) if len(t) >= 2]
    compact_expr = func.replace(
        func.replace(func.replace(func.lower(column), " ", ""), "-", ""),
        "/",
        "",
    )
    return or_(
        func.lower(column).in_(terms),
        compact_expr.in_(terms),
        column.ilike(f"%{commodity.strip()}%"),
    )


KARNATAKA_DISTRICT_SYNONYMS: List[List[str]] = [
    ["kalaburagi", "gulbarga", "gulburga"],
    ["bengaluru", "bengaluru urban", "bengaluru rural", "bangalore", "bangalore urban", "bangalore rural"],
    ["mysuru", "mysore"],
    ["belagavi", "belgaum"],
    ["ballari", "bellary"],
    ["hubballi", "hubli", "dharwad", "dharwar"],
    ["shivamogga", "shimoga"],
    ["tumakuru", "tumkur"],
    ["vijayapura", "bijapur"],
    ["chikkamagaluru", "chikkamagalore", "chikmagalur"],
    ["davanagere", "davangere"],
    ["chamarajanagara", "chamarajanagar", "chamrajnagar"],
    ["chikkaballapura", "chikkaballapur", "chickkaballapura"],
    ["bagalkot", "bagalakot"],
    ["kodagu", "madikeri"],
]


def sqlalchemy_district_filter(column, district: str):
    """Match official modern and historical Karnataka district spellings uniformly."""
    from sqlalchemy import or_

    q = (district or "").strip().lower()
    if not q:
        return column.isnot(None)
    matched_terms: List[str] = [q]
    for grp in KARNATAKA_DISTRICT_SYNONYMS:
        if any(q == alias or q in alias or alias in q for alias in grp):
            matched_terms.extend(grp)
    unique_terms = list(dict.fromkeys(matched_terms))
    return or_(*[column.ilike(f"%{t}%") for t in unique_terms])
