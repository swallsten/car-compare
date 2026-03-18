"""
Cost-of-ownership calculation engine.

Replicates the spreadsheet logic:
  - Year 1 costs (potentially different from years 2+)
  - Scenario-specific adjustments (winter tires, rustproofing, MPG penalty, extra maintenance)
  - NPV discounting
  - Total undiscounted and discounted costs including depreciation
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class GeneralAssumptions:
    discount_rate: float = 0.05
    miles_per_year: int = 9000
    insurance_base: float = 2400.0
    insurance_adas_discount: float = 0.05
    ownership_years: int = 3


@dataclass
class ScenarioAssumptions:
    name: str = "Scenario"
    yr1_gas_price: float = 3.80
    yr2_plus_gas_price: float = 3.50
    winter_tires_cost: float = 0.0       # one-time Year 1
    rustproofing_cost: float = 0.0       # one-time Year 1
    yr1_extra_maintenance: float = 0.0
    mpg_winter_penalty: float = 0.0      # e.g. 0.15 = 15% worse MPG in winter


@dataclass
class YearCost:
    year: int
    fuel: float
    maintenance: float
    insurance: float
    winter_tires: float = 0.0
    rustproofing: float = 0.0
    extra_maintenance: float = 0.0

    @property
    def total(self) -> float:
        return (self.fuel + self.maintenance + self.insurance +
                self.winter_tires + self.rustproofing + self.extra_maintenance)


@dataclass
class VehicleResult:
    vehicle_id: str
    vehicle_label: str
    purchase_price: float
    resale_value: float
    net_depreciation: float
    yearly_costs: list  # list[YearCost]
    total_undiscounted: float
    npv_total: float
    # Qualitative
    safety_features: str = ""
    awd_type: str = ""
    winter_capability: str = ""
    reliability_rating: str = ""
    cvt_risk: str = ""
    transmission_type: str = ""
    notes: str = ""


def compute_vehicle_cost(
    vehicle: dict,
    general: GeneralAssumptions,
    scenario: ScenarioAssumptions,
) -> VehicleResult:
    """Compute full cost of ownership for one vehicle under one scenario."""

    purchase = vehicle["purchasePrice"]
    resale_pct = vehicle["resalePercent"]
    resale = purchase * resale_pct
    depreciation = purchase - resale

    base_mpg = vehicle["combinedMPG"]
    base_maint = vehicle["annualMaintenance"]
    ins_adj = vehicle["insuranceAdjustment"]

    # Insurance: base * (1 - ADAS discount) * vehicle adjustment factor
    annual_insurance = general.insurance_base * (1 - general.insurance_adas_discount) * ins_adj

    yearly = []
    for yr in range(1, general.ownership_years + 1):
        if yr == 1:
            # Year 1: blend half miles at winter MPG + half at summer MPG
            # (matches spreadsheet: ~6mo winter driving)
            if scenario.mpg_winter_penalty > 0:
                winter_mpg = base_mpg * (1 - scenario.mpg_winter_penalty)
                half_miles = general.miles_per_year / 2
                fuel = (half_miles / winter_mpg + half_miles / base_mpg) * scenario.yr1_gas_price
            else:
                fuel = (general.miles_per_year / base_mpg) * scenario.yr1_gas_price
            yc = YearCost(
                year=yr,
                fuel=fuel,
                maintenance=base_maint,
                insurance=annual_insurance,
                winter_tires=scenario.winter_tires_cost,
                rustproofing=scenario.rustproofing_cost,
                extra_maintenance=scenario.yr1_extra_maintenance,
            )
        else:
            fuel = (general.miles_per_year / base_mpg) * scenario.yr2_plus_gas_price
            yc = YearCost(
                year=yr,
                fuel=fuel,
                maintenance=base_maint,
                insurance=annual_insurance,
            )
        yearly.append(yc)

    total_operating = sum(yc.total for yc in yearly)
    total_undiscounted = depreciation + total_operating

    # NPV: depreciation at time 0 (purchase up front), operating costs discounted at end of each year
    npv_operating = sum(yc.total / (1 + general.discount_rate) ** yc.year for yc in yearly)
    npv_total = depreciation + npv_operating

    label = f"{vehicle['make']} {vehicle['model']} ({vehicle['yearRange']})"

    return VehicleResult(
        vehicle_id=vehicle["id"],
        vehicle_label=label,
        purchase_price=purchase,
        resale_value=resale,
        net_depreciation=depreciation,
        yearly_costs=yearly,
        total_undiscounted=total_undiscounted,
        npv_total=npv_total,
        safety_features=vehicle.get("safetyFeatures", ""),
        awd_type=vehicle.get("awdType", ""),
        winter_capability=vehicle.get("winterCapability", ""),
        reliability_rating=vehicle.get("reliabilityRating", ""),
        cvt_risk=vehicle.get("cvtRisk", ""),
        transmission_type=vehicle.get("transmissionType", ""),
        notes=vehicle.get("notes", ""),
    )
