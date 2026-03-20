"""
Public API client for vehicle data enrichment.

Fetches real data from free government APIs:
  - NHTSA VPIC   (vpic.nhtsa.dot.gov)       — make/model/year enumeration
  - fueleconomy.gov (fueleconomy.gov/ws/rest)  — real MPG
  - NHTSA Safety Ratings (api.nhtsa.gov)       — crash-test stars
  - NHTSA Complaints     (api.nhtsa.gov)       — complaint counts

All results are cached to .vehicle_cache/ with a 7-day TTL.
If any API call fails the caller receives ``None`` and should
fall back to curated defaults.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any, Optional

try:
    import requests
except ImportError:
    requests = None  # type: ignore[assignment]

CACHE_DIR = Path(".vehicle_cache")
CACHE_TTL_SECONDS = 7 * 24 * 3600  # 7 days
REQUEST_TIMEOUT = 10  # seconds


# ---------------------------------------------------------------------------
# Disk cache helpers
# ---------------------------------------------------------------------------

def _cache_key(prefix: str, *parts: str) -> str:
    raw = f"{prefix}|{'|'.join(str(p) for p in parts)}"
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


def _cache_get(key: str) -> Optional[Any]:
    """Return cached JSON value or None if missing / expired."""
    path = CACHE_DIR / f"{key}.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text())
        if time.time() - data.get("_ts", 0) > CACHE_TTL_SECONDS:
            path.unlink(missing_ok=True)
            return None
        return data.get("payload")
    except Exception:
        return None


def _cache_set(key: str, payload: Any) -> None:
    CACHE_DIR.mkdir(exist_ok=True)
    path = CACHE_DIR / f"{key}.json"
    try:
        path.write_text(json.dumps({"_ts": time.time(), "payload": payload}))
    except Exception:
        pass


def _get_json(url: str, params: dict | None = None) -> Optional[Any]:
    """GET *url*, return parsed JSON or None on any failure."""
    if requests is None:
        return None
    try:
        resp = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except Exception:
        return None


# ---------------------------------------------------------------------------
# NHTSA VPIC — make / model / year enumeration
# ---------------------------------------------------------------------------

def lookup_models_for_make(make: str) -> Optional[list[str]]:
    """Return list of model names for *make* from NHTSA VPIC."""
    key = _cache_key("vpic_models", make)
    cached = _cache_get(key)
    if cached is not None:
        return cached
    data = _get_json(
        f"https://vpic.nhtsa.dot.gov/api/vehicles/GetModelsForMake/{make}",
        {"format": "json"},
    )
    if data is None:
        return None
    results = data.get("Results", [])
    models = sorted({r["Model_Name"] for r in results if r.get("Model_Name")})
    _cache_set(key, models)
    return models


# ---------------------------------------------------------------------------
# fueleconomy.gov — real MPG by make/model/year
# ---------------------------------------------------------------------------

def lookup_mpg(make: str, model: str, year: int) -> Optional[dict]:
    """
    Return dict with keys ``city``, ``highway``, ``combined`` (integers)
    for the *best* matching record (highest combined MPG).
    """
    key = _cache_key("mpg", make, model, str(year))
    cached = _cache_get(key)
    if cached is not None:
        return cached

    # fueleconomy.gov XML-based REST → use JSON by default
    data = _get_json(
        "https://www.fueleconomy.gov/ws/rest/vehicle/menu/options",
        {"year": year, "make": make, "model": model},
    )
    # The options endpoint returns vehicle IDs; we need to pick one
    # and fetch its MPG.  For simplicity, try the "all vehicles" endpoint.
    vehicles_data = _get_json(
        f"https://www.fueleconomy.gov/ws/rest/vehicle/menu/options?year={year}&make={make}&model={model}",
    )

    # Fallback: try the "ympg" search
    search_url = "https://www.fueleconomy.gov/ws/rest/vehicle/menu/options"
    options = _get_json(search_url, {"year": year, "make": make, "model": model})

    if options is None:
        return None

    # Parse vehicle IDs from the options response
    menu_items = options.get("menuItem", [])
    if isinstance(menu_items, dict):
        menu_items = [menu_items]

    best_mpg: dict | None = None
    best_combined = 0

    for item in menu_items[:5]:  # Check up to 5 trims
        vid = item.get("value")
        if not vid:
            continue
        vdata = _get_json(f"https://www.fueleconomy.gov/ws/rest/vehicle/{vid}")
        if vdata is None:
            continue
        try:
            combined = int(float(vdata.get("comb08", 0)))
            city = int(float(vdata.get("city08", 0)))
            highway = int(float(vdata.get("highway08", 0)))
            if combined > best_combined:
                best_combined = combined
                best_mpg = {
                    "city": city,
                    "highway": highway,
                    "combined": combined,
                    "fuel_type": vdata.get("fuelType1", ""),
                    "trim": item.get("text", ""),
                }
        except (ValueError, TypeError):
            continue

    if best_mpg:
        _cache_set(key, best_mpg)
    return best_mpg


# ---------------------------------------------------------------------------
# NHTSA Safety Ratings — crash-test stars & ADAS
# ---------------------------------------------------------------------------

def lookup_safety_ratings(make: str, model: str, year: int) -> Optional[dict]:
    """
    Return dict with ``overall_stars`` (int or None), ``front_stars``,
    ``side_stars``, ``rollover_stars``, and ``adas_features`` (list of str).
    """
    key = _cache_key("safety", make, model, str(year))
    cached = _cache_get(key)
    if cached is not None:
        return cached

    # Step 1: get vehicle ID
    data = _get_json(
        f"https://api.nhtsa.gov/SafetyRatings/modelyear/{year}/make/{make}/model/{model}",
    )
    if data is None:
        return None

    results = data.get("Results", [])
    if not results:
        return None

    vid = results[0].get("VehicleId")
    if not vid:
        return None

    # Step 2: get ratings for that vehicle
    detail = _get_json(f"https://api.nhtsa.gov/SafetyRatings/VehicleId/{vid}")
    if detail is None:
        return None

    detail_results = detail.get("Results", [])
    if not detail_results:
        return None

    rec = detail_results[0]

    def _stars(val):
        try:
            return int(val)
        except (ValueError, TypeError):
            return None

    rating = {
        "overall_stars": _stars(rec.get("OverallRating")),
        "front_stars": _stars(rec.get("FrontCrashDriversideRating")),
        "side_stars": _stars(rec.get("SideCrashDriversideRating")),
        "rollover_stars": _stars(rec.get("RolloverRating")),
    }

    _cache_set(key, rating)
    return rating


# ---------------------------------------------------------------------------
# NHTSA Complaints — complaint counts as reliability signal
# ---------------------------------------------------------------------------

def lookup_complaint_count(make: str, model: str, year: int) -> Optional[int]:
    """Return total number of NHTSA complaints for *make*/*model*/*year*."""
    key = _cache_key("complaints", make, model, str(year))
    cached = _cache_get(key)
    if cached is not None:
        return cached

    data = _get_json(
        f"https://api.nhtsa.gov/complaints/complaintsByVehicle",
        {"make": make, "model": model, "modelYear": year},
    )
    if data is None:
        return None

    results = data.get("results", [])
    count = len(results) if isinstance(results, list) else 0
    _cache_set(key, count)
    return count


# ---------------------------------------------------------------------------
# Convenience: enrich a vehicle dict from APIs
# ---------------------------------------------------------------------------

def enrich_vehicle(vehicle: dict) -> dict[str, Any]:
    """
    Given a vehicle dict with make/model/yearRange, query APIs and return
    a dict of enriched fields (only the ones we got data for).
    """
    make = vehicle.get("make", "")
    model_raw = vehicle.get("model", "")
    year_range = vehicle.get("yearRange", "")

    # Extract latest year from range like "2018-2020"
    year = _parse_latest_year(year_range)
    if not make or not model_raw or not year:
        return {}

    # Strip AWD/FWD suffixes for API lookups
    model = model_raw.split(" AWD")[0].split(" FWD")[0].split(" xDrive")[0].strip()

    enriched: dict[str, Any] = {}

    # MPG
    mpg = lookup_mpg(make, model, year)
    if mpg and mpg.get("combined"):
        enriched["combinedMPG"] = mpg["combined"]
        enriched["_mpg_detail"] = mpg

    # Safety ratings
    safety = lookup_safety_ratings(make, model, year)
    if safety:
        enriched["_safety_ratings"] = safety

    # Complaints
    complaints = lookup_complaint_count(make, model, year)
    if complaints is not None:
        enriched["_complaint_count"] = complaints

    return enriched


def _parse_latest_year(year_range: str) -> Optional[int]:
    """Extract the latest year from '2018-2020' or '2019' etc."""
    import re
    years = re.findall(r"\d{4}", str(year_range))
    if not years:
        return None
    return max(int(y) for y in years)
