"""Map raw Hugging Face rows to canonical Restaurant models."""

import hashlib
import re
from typing import Any

from app.config import settings
from app.models.domain import BudgetBand, Restaurant

# Canonical city names (values returned by extract_city)
CITY_ALIASES: dict[str, str] = {
    "bangalore": "Bangalore",
    "bengaluru": "Bangalore",
    "bengalore": "Bangalore",
    "banglore": "Bangalore",
    "bangalore.": "Bangalore",
    "delhi": "Delhi",
    "new delhi": "Delhi",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "chennai": "Chennai",
    "hyderabad": "Hyderabad",
    "kolkata": "Kolkata",
    "calcutta": "Kolkata",
    "pune": "Pune",
    "gurgaon": "Gurgaon",
    "gurugram": "Gurgaon",
    "noida": "Noida",
}

CANONICAL_CITIES: frozenset[str] = frozenset(CITY_ALIASES.values())

CITY_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in sorted(CITY_ALIASES, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

# Bangalore pincodes and locality hints (dataset is predominantly Bangalore)
BANGALORE_PINCODE = re.compile(r"\b560\d{3}\b")
BANGALORE_LOCALITIES = frozenset(
    {
        "banashankari",
        "basavanagudi",
        "bellandur",
        "bannerghatta",
        "btm",
        "domlur",
        "electronic city",
        "hebbal",
        "hsr",
        "indiranagar",
        "jayanagar",
        "jp nagar",
        "koramangala",
        "malleshwaram",
        "marathahalli",
        "rajajinagar",
        "richmond town",
        "sadashivanagar",
        "sarjapur",
        "ulsoor",
        "vv puram",
        "whitefield",
        "yelahanka",
        "mg road",
        "church street",
    }
)

# Tokens that must never be treated as a city when taken from address tail
INVALID_CITY_TOKENS = frozenset(
    {
        "st",
        "rd",
        "road",
        "near",
        "opposite",
        "beside",
        "behind",
        "next",
        "floor",
        "block",
        "stage",
        "phase",
        "delivery",
        "adjacent",
        "inside",
        "above",
        "below",
        "between",
        "outer",
        "inner",
        "main",
        "cross",
        "layout",
        "nagar",
        "for",
        "and",
        "the",
        "no",
        "off",
    }
)


def make_restaurant_id(name: str, address: str) -> str:
    key = f"{name.strip().lower()}|{address.strip().lower()}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def parse_rating(raw: Any) -> float | None:
    if raw is None:
        return None
    text = str(raw).strip()
    if not text or text.upper() in {"NEW", "-", "NAN", "NONE"}:
        return None
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    if not match:
        return None
    value = float(match.group(1))
    if value > 5:
        value = value / 5 if value <= 25 else 5.0
    return max(0.0, min(5.0, value))


def parse_cost(raw: Any) -> float | None:
    if raw is None:
        return None
    text = str(raw).strip()
    if not text or text in {"-", "NaN"}:
        return None
    digits = re.sub(r"[^\d.]", "", text.replace(",", ""))
    if not digits:
        return None
    try:
        return float(digits)
    except ValueError:
        return None


def derive_budget_band(
    cost: float | None,
    low_max: float | None = None,
    medium_max: float | None = None,
) -> BudgetBand:
    if cost is None:
        return BudgetBand.UNKNOWN
    low_max = low_max if low_max is not None else settings.budget_low_max
    medium_max = medium_max if medium_max is not None else settings.budget_medium_max
    if cost <= low_max:
        return BudgetBand.LOW
    if cost <= medium_max:
        return BudgetBand.MEDIUM
    return BudgetBand.HIGH


def split_cuisines(raw: Any) -> list[str]:
    if raw is None:
        return []
    text = str(raw).strip()
    if not text:
        return []
    return [c.strip() for c in text.split(",") if c.strip()]


def _canonicalize_city_match(match: str) -> str:
    return CITY_ALIASES.get(match.lower(), match.title())


def _has_bangalore_locality(text: str) -> bool:
    lower = text.lower()
    if BANGALORE_PINCODE.search(text):
        return True
    return any(loc in lower for loc in BANGALORE_LOCALITIES)


def _has_other_indian_city(text: str) -> bool:
    """True if address mentions a canonical city other than Bangalore."""
    lower = text.lower()
    for alias, canonical in CITY_ALIASES.items():
        if canonical == "Bangalore":
            continue
        if re.search(rf"\b{re.escape(alias)}\b", lower):
            return True
    return False


def extract_city(address: str | None, area: str | None = None) -> str | None:
    """
    Extract a canonical city from address (and optional area/locality field).

    Never returns locality names (e.g. Koramangala) as cities — those belong in `area`.
    """
    if not address or not str(address).strip():
        return None

    text = str(address)
    matches = CITY_PATTERN.findall(text)
    if matches:
        return _canonicalize_city_match(matches[-1])

    if _has_bangalore_locality(text) or (area and _has_bangalore_locality(str(area))):
        if not _has_other_indian_city(text):
            return "Bangalore"

    return None


def normalize_row(row: dict[str, Any]) -> Restaurant | None:
    name = (row.get("name") or "").strip()
    address = (row.get("address") or "").strip()
    if not name or not address:
        return None

    rating = parse_rating(row.get("rate"))
    if rating is None:
        return None

    area = (row.get("location") or "").strip() or None
    city = extract_city(address, area=area)
    if not city or city not in CANONICAL_CITIES:
        return None

    cost = parse_cost(row.get("approx_cost(for two people)"))
    cuisines = split_cuisines(row.get("cuisines"))
    votes_raw = row.get("votes")
    votes = int(votes_raw) if votes_raw is not None and str(votes_raw).isdigit() else None

    return Restaurant(
        id=make_restaurant_id(name, address),
        name=name,
        city=city,
        area=area,
        address=address,
        cuisines=cuisines,
        rating=rating,
        estimated_cost=cost,
        budget_band=derive_budget_band(cost),
        votes=votes,
        restaurant_type=(row.get("rest_type") or "").strip() or None,
        metadata={
            "url": row.get("url"),
            "online_order": row.get("online_order"),
            "book_table": row.get("book_table"),
            "listed_in_type": row.get("listed_in(type)"),
            "listed_in_city": row.get("listed_in(city)"),
        },
    )


def normalize_rows(rows: list[dict[str, Any]]) -> tuple[list[Restaurant], dict[str, int]]:
    """
    Normalize and deduplicate rows, keeping the highest-rated duplicate.

    Dedupe key: (name, address) per implementation plan (name + location).
    """
    stats: dict[str, int] = {
        "input_rows": len(rows),
        "skipped_invalid": 0,
        "skipped_no_rating": 0,
        "skipped_no_city": 0,
        "skipped_missing_name_address": 0,
        "deduped": 0,
    }
    by_key: dict[tuple[str, str], Restaurant] = {}

    for row in rows:
        name = (row.get("name") or "").strip()
        address = (row.get("address") or "").strip()
        if not name or not address:
            stats["skipped_invalid"] += 1
            stats["skipped_missing_name_address"] += 1
            continue

        if parse_rating(row.get("rate")) is None:
            stats["skipped_invalid"] += 1
            stats["skipped_no_rating"] += 1
            continue

        area = (row.get("location") or "").strip() or None
        city = extract_city(address, area=area)
        if not city:
            stats["skipped_invalid"] += 1
            stats["skipped_no_city"] += 1
            continue

        restaurant = normalize_row(row)
        if restaurant is None:
            stats["skipped_invalid"] += 1
            continue

        key = (restaurant.name.lower(), (restaurant.address or "").lower())
        existing = by_key.get(key)
        if existing is None or restaurant.rating > existing.rating:
            if existing is not None:
                stats["deduped"] += 1
            by_key[key] = restaurant
        else:
            stats["deduped"] += 1

    restaurants = list(by_key.values())
    stats["output_rows"] = len(restaurants)
    return restaurants, stats
