"""
Cost-of-ownership computation engine.

Enhancements over the original flat model:
  1. Monte Carlo probabilistic repair simulation (Weibull hazard + log-normal cost)
  2. Variable piecewise depreciation by brand and vehicle age
  3. Routine maintenance grows ~3 %/yr after vehicle age 3
  4. Full-NPV-per-trial approach (statistically correct percentiles)
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import List, Optional

import numpy as np

# ═══════════════════════════════════════════════════════════════════════════
# Dataclasses
# ═══════════════════════════════════════════════════════════════════════════

@dataclass
class GeneralAssumptions:
    discount_rate: float = 0.05
    miles_per_year: int = 9000
    insurance_base: float = 2400.0
    insurance_adas_discount: float = 0.05
    ownership_years: int = 3
    num_simulations: int = 2000
    current_year: int = 2026


@dataclass
class ScenarioAssumptions:
    name: str = "Default"
    yr1_gas_price: float = 3.50
    yr2_plus_gas_price: float = 3.50
    winter_tires_cost: float = 0.0
    rustproofing_cost: float = 0.0
    yr1_extra_maintenance: float = 0.0
    mpg_winter_penalty: float = 0.0


@dataclass
class YearlyCost:
    year: int
    fuel: float = 0.0
    maintenance: float = 0.0       # routine (deterministic)
    repair_mean: float = 0.0       # MC mean unplanned repair
    repair_p10: float = 0.0
    repair_p50: float = 0.0
    repair_p90: float = 0.0
    insurance: float = 0.0
    winter_tires: float = 0.0
    rustproofing: float = 0.0
    extra_maintenance: float = 0.0
    total: float = 0.0             # deterministic + MC-mean repair


@dataclass
class DepreciationSchedule:
    purchase_price: float
    yearly_values: list[float]      # value at END of each ownership year
    net_depreciation: float         # purchase_price - final value


@dataclass
class RepairSimSummary:
    """Per-vehicle aggregate repair Monte Carlo results."""
    prob_zero_repairs: float
    mean_total: float
    p10_total: float
    p25_total: float
    p50_total: float
    p75_total: float
    p90_total: float
    yearly_distributions: list[dict]  # per-year {mean, p10, p25, p50, p75, p90}


@dataclass
class VehicleResult:
    vehicle_label: str
    purchase_price: float
    resale_value: float
    net_depreciation: float
    yearly_costs: list[YearlyCost]
    total_undiscounted: float
    npv_total: float
    # New fields
    npv_mean: float = 0.0
    npv_p10: float = 0.0
    npv_p50: float = 0.0
    npv_p90: float = 0.0
    depreciation_schedule: Optional[DepreciationSchedule] = None
    repair_summary: Optional[RepairSimSummary] = None
    # Qualitative (carried through for display)
    safety_features: str = ""
    safety_feature_keys: list = field(default_factory=list)
    awd_type: str = ""
    winter_capability: str = ""
    reliability_rating: str = ""
    cvt_risk: str = ""
    notes: str = ""


# ═══════════════════════════════════════════════════════════════════════════
# Brand multipliers
# ═══════════════════════════════════════════════════════════════════════════

RELIABILITY_MULTIPLIERS: dict[str, float] = {
    # Tier 1 — very reliable
    "Toyota": 0.55, "Lexus": 0.55, "Honda": 0.60, "Acura": 0.65, "Mazda": 0.70,
    # Tier 2 — above average
    "Subaru": 0.80, "Hyundai": 0.80, "Kia": 0.80,
    # Tier 3 — average
    "Ford": 1.00, "Chevrolet": 1.00, "Nissan": 1.05, "Volkswagen": 1.05,
    # Tier 4 — below average
    "Dodge": 1.15, "Chrysler": 1.20, "Jeep": 1.15, "Volvo": 1.15,
    # Tier 5 — expensive to repair
    "BMW": 1.30, "Mercedes": 1.35, "Mercedes-Benz": 1.35,
    "Audi": 1.30, "Land Rover": 1.50, "Porsche": 1.20,
    "Infiniti": 0.90, "Buick": 0.95, "GMC": 1.00,
    "Ram": 1.15, "Genesis": 0.85, "Lincoln": 1.10, "Cadillac": 1.20,
    "Mini": 1.25, "Mitsubishi": 0.95, "Fiat": 1.35,
}

DEPRECIATION_MULTIPLIERS: dict[str, float] = {
    # Holds value well
    "Toyota": 0.75, "Lexus": 0.78, "Porsche": 0.70, "Honda": 0.80,
    "Subaru": 0.85, "Mazda": 0.88, "Acura": 0.85,
    # Average
    "Ford": 1.00, "Chevrolet": 1.00, "Hyundai": 0.95, "Kia": 0.95,
    "Nissan": 1.05, "Volkswagen": 1.05, "Volvo": 1.05,
    # Depreciates faster
    "BMW": 1.25, "Mercedes": 1.30, "Mercedes-Benz": 1.30,
    "Audi": 1.25, "Land Rover": 1.40, "Jaguar": 1.45,
    "Dodge": 1.10, "Chrysler": 1.15, "Jeep": 1.05, "Ram": 1.10,
    "Infiniti": 1.20, "Lincoln": 1.15, "Cadillac": 1.20,
    "Buick": 1.10, "GMC": 1.00, "Genesis": 1.15,
    "Mini": 1.20, "Mitsubishi": 1.10, "Fiat": 1.35,
}

# Base annual depreciation rate by vehicle-age bracket
# (fraction of *current* value lost per year)
DEPRECIATION_BRACKETS: list[tuple[int, int, float]] = [
    (0, 1, 0.22),
    (1, 2, 0.15),
    (2, 3, 0.13),
    (3, 5, 0.11),
    (5, 7, 0.09),
    (7, 10, 0.07),
    (10, 15, 0.05),
    (15, 100, 0.03),
]


def _get_annual_dep_rate(age: int) -> float:
    """Return base annual depreciation rate for a vehicle of *age* years old."""
    for lo, hi, rate in DEPRECIATION_BRACKETS:
        if lo <= age < hi:
            return rate
    return 0.03


# ═══════════════════════════════════════════════════════════════════════════
# Variable depreciation (Enhancement #2)
# ═══════════════════════════════════════════════════════════════════════════

def compute_depreciation_schedule(
    purchase_price: float,
    age_at_purchase: int,
    ownership_years: int,
    dep_multiplier: float = 1.0,
    floor_fraction: float = 0.05,
) -> DepreciationSchedule:
    """
    Compute year-by-year vehicle value using piecewise depreciation curves.

    Parameters
    ----------
    purchase_price : float
        What the buyer pays at year 0.
    age_at_purchase : int
        Vehicle age in years when purchased (e.g. a 2020 car in 2026 = 6).
    ownership_years : int
        How many years the buyer will own it.
    dep_multiplier : float
        Brand-specific multiplier (lower = holds value better).
    floor_fraction : float
        Minimum value as fraction of purchase price (default 5 %).
    """
    floor_value = purchase_price * floor_fraction
    value = purchase_price
    yearly_values: list[float] = []

    for yr in range(ownership_years):
        age = age_at_purchase + yr
        base_rate = _get_annual_dep_rate(age)
        effective_rate = min(base_rate * dep_multiplier, 0.50)  # cap at 50 %
        value = max(value * (1 - effective_rate), floor_value)
        yearly_values.append(round(value, 2))

    net_dep = purchase_price - yearly_values[-1] if yearly_values else 0.0
    return DepreciationSchedule(
        purchase_price=purchase_price,
        yearly_values=yearly_values,
        net_depreciation=round(net_dep, 2),
    )


# ═══════════════════════════════════════════════════════════════════════════
# Monte Carlo repair simulation (Enhancement #1)
# ═══════════════════════════════════════════════════════════════════════════

# Default Weibull / log-normal parameters
MC_WEIBULL_SHAPE = 1.8
MC_WEIBULL_SCALE = 10.0
MC_BASE_PROB = 0.12
MC_LOGNORM_MU = 6.5       # ln($) → median ~$665
MC_LOGNORM_SIGMA = 0.8
MC_SECOND_REPAIR_PROB = 0.15


def _deterministic_seed(label: str) -> int:
    """Hash a vehicle label to get a stable RNG seed."""
    return int(hashlib.md5(label.encode()).hexdigest()[:8], 16)


def run_repair_monte_carlo(
    vehicle_label: str,
    age_at_purchase: int,
    ownership_years: int,
    reliability_multiplier: float,
    num_simulations: int = 2000,
) -> tuple[np.ndarray, RepairSimSummary]:
    """
    Run Monte Carlo simulation for unplanned repairs.

    Returns
    -------
    yearly_repair_costs : np.ndarray  shape (num_simulations, ownership_years)
        Repair costs drawn for each trial × year.
    summary : RepairSimSummary
        Aggregate statistics.
    """
    rng = np.random.default_rng(_deterministic_seed(vehicle_label))

    cost_mult = np.sqrt(reliability_multiplier)

    yearly_costs = np.zeros((num_simulations, ownership_years))

    for yr_idx in range(ownership_years):
        vehicle_age = age_at_purchase + yr_idx + 1  # age at *end* of year

        # Weibull-style hazard: P(repair) = base * (age/scale)^shape * reliability
        hazard = MC_BASE_PROB * (vehicle_age / MC_WEIBULL_SCALE) ** MC_WEIBULL_SHAPE * reliability_multiplier
        hazard = min(hazard, 0.95)  # cap

        # Draw whether first repair occurs
        first_repair = rng.random(num_simulations) < hazard

        # Draw repair cost from log-normal (only for those that got a repair)
        repair_cost = np.where(
            first_repair,
            rng.lognormal(MC_LOGNORM_MU, MC_LOGNORM_SIGMA, num_simulations) * cost_mult,
            0.0,
        )

        # Second repair probability (conditional on first occurring)
        second_repair = first_repair & (rng.random(num_simulations) < MC_SECOND_REPAIR_PROB)
        repair_cost += np.where(
            second_repair,
            rng.lognormal(MC_LOGNORM_MU, MC_LOGNORM_SIGMA, num_simulations) * cost_mult,
            0.0,
        )

        yearly_costs[:, yr_idx] = repair_cost

    # --- Aggregate statistics ---
    total_per_trial = yearly_costs.sum(axis=1)
    prob_zero = float(np.mean(total_per_trial == 0))

    yearly_dists = []
    for yr_idx in range(ownership_years):
        col = yearly_costs[:, yr_idx]
        yearly_dists.append({
            "year": yr_idx + 1,
            "mean": float(np.mean(col)),
            "p10": float(np.percentile(col, 10)),
            "p25": float(np.percentile(col, 25)),
            "p50": float(np.percentile(col, 50)),
            "p75": float(np.percentile(col, 75)),
            "p90": float(np.percentile(col, 90)),
        })

    summary = RepairSimSummary(
        prob_zero_repairs=prob_zero,
        mean_total=float(np.mean(total_per_trial)),
        p10_total=float(np.percentile(total_per_trial, 10)),
        p25_total=float(np.percentile(total_per_trial, 25)),
        p50_total=float(np.percentile(total_per_trial, 50)),
        p75_total=float(np.percentile(total_per_trial, 75)),
        p90_total=float(np.percentile(total_per_trial, 90)),
        yearly_distributions=yearly_dists,
    )

    return yearly_costs, summary


# ═══════════════════════════════════════════════════════════════════════════
# Age-growing routine maintenance
# ═══════════════════════════════════════════════════════════════════════════

MAINT_GROWTH_RATE = 0.03   # 3 % per year after vehicle age 3
MAINT_GROWTH_START_AGE = 3


def _annual_routine_maintenance(base: float, vehicle_age: int) -> float:
    """Grow routine maintenance ~3 %/yr once the car is older than 3."""
    if vehicle_age <= MAINT_GROWTH_START_AGE:
        return base
    extra_years = vehicle_age - MAINT_GROWTH_START_AGE
    return base * (1 + MAINT_GROWTH_RATE) ** extra_years


# ═══════════════════════════════════════════════════════════════════════════
# Helper — parse year range
# ═══════════════════════════════════════════════════════════════════════════

def _parse_latest_year(year_range: str, current_year: int = 2026) -> int:
    """Return the newest year in a range like '2018-2020', or estimate."""
    years = re.findall(r"\d{4}", str(year_range))
    if years:
        return max(int(y) for y in years)
    return current_year - 5  # fallback guess


# ═══════════════════════════════════════════════════════════════════════════
# Main entry point
# ═══════════════════════════════════════════════════════════════════════════

def compute_vehicle_cost(
    vehicle: dict,
    general: GeneralAssumptions,
    scenario: ScenarioAssumptions,
    reliability_override: float | None = None,
    depreciation_override: float | None = None,
) -> VehicleResult:
    """
    Compute total cost of ownership for one vehicle under one scenario.

    Now includes:
      - Variable piecewise depreciation
      - Monte Carlo unplanned repairs
      - Age-growing routine maintenance
      - Full-NPV-per-trial for correct percentiles
    """
    make = vehicle.get("make", "")
    model = vehicle.get("model", "")
    year_range = vehicle.get("yearRange", "")
    label = f"{make} {model} ({year_range})".strip()

    purchase_price = float(vehicle.get("purchasePrice", 15000))
    combined_mpg = max(int(vehicle.get("combinedMPG", 28)), 1)
    base_maintenance = float(vehicle.get("annualMaintenance", 450))
    ins_adj = float(vehicle.get("insuranceAdjustment", 1.0))

    # Safety features — accept list or legacy string
    raw_sf = vehicle.get("safetyFeatures", [])
    if isinstance(raw_sf, list):
        safety_keys = list(raw_sf)
        safety_str = ", ".join(raw_sf)
    else:
        safety_keys = []
        safety_str = str(raw_sf)

    has_adas = len(safety_keys) >= 3  # enough features for ADAS discount

    # --- Brand multipliers (with user overrides) ---
    rel_mult = reliability_override if reliability_override is not None else RELIABILITY_MULTIPLIERS.get(make, 1.0)
    dep_mult = depreciation_override if depreciation_override is not None else DEPRECIATION_MULTIPLIERS.get(make, 1.0)

    # --- Vehicle age ---
    latest_year = _parse_latest_year(year_range, general.current_year)
    age_at_purchase = max(general.current_year - latest_year, 0)

    # --- Depreciation schedule (Enhancement #2) ---
    dep_sched = compute_depreciation_schedule(
        purchase_price=purchase_price,
        age_at_purchase=age_at_purchase,
        ownership_years=general.ownership_years,
        dep_multiplier=dep_mult,
    )
    resale_value = dep_sched.yearly_values[-1] if dep_sched.yearly_values else purchase_price
    net_depreciation = dep_sched.net_depreciation

    # --- Monte Carlo repairs (Enhancement #1) ---
    mc_yearly, repair_summary = run_repair_monte_carlo(
        vehicle_label=label,
        age_at_purchase=age_at_purchase,
        ownership_years=general.ownership_years,
        reliability_multiplier=rel_mult,
        num_simulations=general.num_simulations,
    )

    # --- Year-by-year deterministic costs ---
    yearly_costs: list[YearlyCost] = []
    total_undiscounted = 0.0

    for yr_idx in range(general.ownership_years):
        yr_num = yr_idx + 1
        vehicle_age = age_at_purchase + yr_num

        # Fuel
        gas_price = scenario.yr1_gas_price if yr_num == 1 else scenario.yr2_plus_gas_price
        effective_mpg = combined_mpg * (1 - scenario.mpg_winter_penalty)
        effective_mpg = max(effective_mpg, 5)
        fuel = general.miles_per_year / effective_mpg * gas_price

        # Routine maintenance (grows with age)
        maint = _annual_routine_maintenance(base_maintenance, vehicle_age)

        # Insurance
        insurance = general.insurance_base * ins_adj
        if has_adas:
            insurance *= (1 - general.insurance_adas_discount)

        # Scenario extras (year 1 only)
        wt = scenario.winter_tires_cost if yr_num == 1 else 0.0
        rp = scenario.rustproofing_cost if yr_num == 1 else 0.0
        xm = scenario.yr1_extra_maintenance if yr_num == 1 else 0.0

        # MC repair mean for this year (for the "expected" row)
        yr_repair_mean = float(np.mean(mc_yearly[:, yr_idx]))
        yr_repair_p10 = float(np.percentile(mc_yearly[:, yr_idx], 10))
        yr_repair_p50 = float(np.percentile(mc_yearly[:, yr_idx], 50))
        yr_repair_p90 = float(np.percentile(mc_yearly[:, yr_idx], 90))

        yr_total = fuel + maint + yr_repair_mean + insurance + wt + rp + xm

        yc = YearlyCost(
            year=yr_num,
            fuel=round(fuel, 2),
            maintenance=round(maint, 2),
            repair_mean=round(yr_repair_mean, 2),
            repair_p10=round(yr_repair_p10, 2),
            repair_p50=round(yr_repair_p50, 2),
            repair_p90=round(yr_repair_p90, 2),
            insurance=round(insurance, 2),
            winter_tires=round(wt, 2),
            rustproofing=round(rp, 2),
            extra_maintenance=round(xm, 2),
            total=round(yr_total, 2),
        )
        yearly_costs.append(yc)
        total_undiscounted += yr_total

    total_undiscounted += net_depreciation

    # --- Full-NPV-per-trial (statistically correct) ---
    # Build deterministic annual cost array (no MC repairs)
    det_annual = np.zeros(general.ownership_years)
    for yr_idx, yc in enumerate(yearly_costs):
        det_annual[yr_idx] = (yc.fuel + yc.maintenance + yc.insurance
                              + yc.winter_tires + yc.rustproofing + yc.extra_maintenance)

    discount_factors = np.array([
        1 / (1 + general.discount_rate) ** (yr + 1)
        for yr in range(general.ownership_years)
    ])

    # Depreciation NPV: net_depreciation discounted at end of ownership
    dep_npv = net_depreciation / (1 + general.discount_rate) ** general.ownership_years

    # Each trial's NPV = sum of discounted (deterministic + that trial's repair) + dep
    # mc_yearly shape: (num_sims, ownership_years)
    trial_annual_costs = det_annual[np.newaxis, :] + mc_yearly  # broadcast
    trial_npvs = (trial_annual_costs * discount_factors[np.newaxis, :]).sum(axis=1) + dep_npv

    npv_mean = float(np.mean(trial_npvs))
    npv_p10 = float(np.percentile(trial_npvs, 10))
    npv_p50 = float(np.percentile(trial_npvs, 50))
    npv_p90 = float(np.percentile(trial_npvs, 90))

    # "Central" NPV uses mean MC repairs (same as before but via the distribution)
    npv_total = npv_mean

    return VehicleResult(
        vehicle_label=label,
        purchase_price=purchase_price,
        resale_value=round(resale_value, 2),
        net_depreciation=round(net_depreciation, 2),
        yearly_costs=yearly_costs,
        total_undiscounted=round(total_undiscounted, 2),
        npv_total=round(npv_total, 2),
        npv_mean=round(npv_mean, 2),
        npv_p10=round(npv_p10, 2),
        npv_p50=round(npv_p50, 2),
        npv_p90=round(npv_p90, 2),
        depreciation_schedule=dep_sched,
        repair_summary=repair_summary,
        safety_features=safety_str,
        safety_feature_keys=safety_keys,
        awd_type=vehicle.get("awdType", ""),
        winter_capability=vehicle.get("winterCapability", ""),
        reliability_rating=vehicle.get("reliabilityRating", ""),
        cvt_risk=vehicle.get("cvtRisk", ""),
        notes=vehicle.get("notes", ""),
    )
