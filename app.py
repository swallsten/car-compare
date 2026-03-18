"""
Car Cost-of-Ownership Comparison Tool

Streamlit app that lets users compare total cost of ownership across
multiple vehicles and scenarios with live NPV recalculation.
"""

import io
import re
from collections import OrderedDict
import streamlit as st
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from vehicle_provider import get_provider
from cost_engine import (
    GeneralAssumptions,
    ScenarioAssumptions,
    compute_vehicle_cost,
    VehicleResult,
)

st.set_page_config(page_title="Car Cost Comparator", layout="wide")

# ---------------------------------------------------------------------------
# Vehicle data provider — build indexes for dropdown menus
# ---------------------------------------------------------------------------
provider = get_provider()
all_known = provider.list_vehicles()

# Build hierarchical index: make -> model -> [year ranges]
# and a flat lookup: (make, model, yearRange) -> vehicle dict
_catalog = OrderedDict()  # make -> {model -> [yearRange, ...]}
_vehicle_lookup = {}       # (make, model, yearRange) -> vehicle dict

for v in all_known:
    make, model, yr = v["make"], v["model"], v["yearRange"]
    _catalog.setdefault(make, OrderedDict()).setdefault(model, []).append(yr)
    _vehicle_lookup[(make, model, yr)] = v

ALL_MAKES = sorted(_catalog.keys())

VEHICLE_DEFAULTS = {
    "purchasePrice": 15000.0,
    "resalePercent": 0.70,
    "combinedMPG": 28,
    "annualMaintenance": 450.0,
    "insuranceAdjustment": 1.0,
    "safetyFeatures": "",
    "awdType": "",
    "winterCapability": "",
    "reliabilityRating": "",
    "transmissionType": "",
    "cvtRisk": "",
    "notes": "",
}

# ---------------------------------------------------------------------------
# Sidebar — General assumptions
# ---------------------------------------------------------------------------
st.sidebar.header("General Assumptions")
discount_rate = st.sidebar.number_input("Discount rate (annual)", value=0.05, step=0.01, format="%.2f")
miles_per_year = st.sidebar.number_input("Miles per year", value=9000, step=500)
insurance_base = st.sidebar.number_input("Insurance base ($/yr)", value=2400.0, step=100.0, format="%.0f")
adas_discount = st.sidebar.number_input("Insurance ADAS discount", value=0.05, step=0.01, format="%.2f")
ownership_years = st.sidebar.number_input("Ownership period (years)", value=3, min_value=1, max_value=10, step=1)

general = GeneralAssumptions(
    discount_rate=discount_rate,
    miles_per_year=int(miles_per_year),
    insurance_base=insurance_base,
    insurance_adas_discount=adas_discount,
    ownership_years=int(ownership_years),
)

st.sidebar.markdown("---")
st.sidebar.header("Scenarios")
num_scenarios = st.sidebar.radio("Number of scenarios", [1, 2, 3], index=1, horizontal=True)

st.sidebar.markdown("---")
st.sidebar.header("Vehicles")
num_vehicles = st.sidebar.number_input("Number of vehicles to compare", value=5, min_value=1, max_value=10, step=1)

# ---------------------------------------------------------------------------
# Title
# ---------------------------------------------------------------------------
st.title("Used Car Total Cost of Ownership Comparison")

# ---------------------------------------------------------------------------
# Vehicle input section — dropdown selectors + editable fields
# ---------------------------------------------------------------------------
st.header("Vehicles")
st.caption("Select from the database or choose \"(custom)\" to enter any vehicle manually. All fields are always editable.")

CUSTOM = "(custom)"
make_options = [CUSTOM] + ALL_MAKES

selected_vehicles = []
vehicle_tabs = st.tabs([f"Vehicle {i+1}" for i in range(num_vehicles)])

for i in range(num_vehicles):
    with vehicle_tabs[i]:
        # --- Dropdown selectors ---
        c1, c2, c3 = st.columns(3)
        with c1:
            chosen_make = st.selectbox("Make", options=make_options,
                                       index=0 if i >= len(all_known) else make_options.index(all_known[i]["make"]) if i < len(all_known) and all_known[i]["make"] in make_options else 0,
                                       key=f"vmake_{i}")

        if chosen_make != CUSTOM and chosen_make in _catalog:
            models_for_make = list(_catalog[chosen_make].keys())
            model_options = [CUSTOM] + models_for_make
            # Default to first model if we have a seed vehicle at this index
            default_model_idx = 0
            if i < len(all_known) and all_known[i]["make"] == chosen_make:
                try:
                    default_model_idx = model_options.index(all_known[i]["model"])
                except ValueError:
                    default_model_idx = 0
            with c2:
                chosen_model = st.selectbox("Model", options=model_options,
                                            index=default_model_idx, key=f"vmodel_{i}")
        else:
            with c2:
                chosen_model = st.text_input("Model", value="", key=f"vmodel_{i}", placeholder="e.g. RAV4 AWD")

        if chosen_make != CUSTOM and chosen_model != CUSTOM and chosen_make in _catalog and chosen_model in _catalog.get(chosen_make, {}):
            years_for_model = _catalog[chosen_make][chosen_model]
            year_options = years_for_model
            default_year_idx = 0
            if i < len(all_known) and all_known[i]["make"] == chosen_make and all_known[i]["model"] == chosen_model:
                try:
                    default_year_idx = year_options.index(all_known[i]["yearRange"])
                except ValueError:
                    default_year_idx = 0
            with c3:
                chosen_year = st.selectbox("Year range", options=year_options,
                                           index=default_year_idx, key=f"vyears_{i}")
        else:
            with c3:
                chosen_year = st.text_input("Year range", value="", key=f"vyears_{i}", placeholder="e.g. 2017-2018")

        # Resolve make/model strings for custom entries
        make_str = chosen_make if chosen_make != CUSTOM else st.session_state.get(f"vmake_{i}", "")
        model_str = chosen_model if chosen_model != CUSTOM else st.session_state.get(f"vmodel_{i}", "")
        year_str = chosen_year if chosen_year else ""

        if not make_str.strip() or make_str == CUSTOM:
            if not st.session_state.get(f"vmodel_{i}", "").strip():
                continue

        # Look up from database
        known = _vehicle_lookup.get((make_str, model_str, year_str))
        defaults = known if known else VEHICLE_DEFAULTS

        # Quantitative inputs
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            purchase = st.number_input("Purchase price ($)", value=float(defaults["purchasePrice"]),
                                       step=500.0, format="%.0f", key=f"vprice_{i}")
        with c2:
            resale_pct = st.number_input("Resale (% of purchase)", value=float(defaults["resalePercent"]),
                                         step=0.05, format="%.2f", key=f"vresale_{i}")
        with c3:
            mpg = st.number_input("Combined MPG", value=int(defaults["combinedMPG"]),
                                  step=1, key=f"vmpg_{i}")
        with c4:
            maint = st.number_input("Annual maintenance ($)", value=float(defaults["annualMaintenance"]),
                                    step=25.0, format="%.0f", key=f"vmaint_{i}")

        c1, c2 = st.columns(2)
        with c1:
            ins_adj = st.number_input("Insurance adj. factor", value=float(defaults["insuranceAdjustment"]),
                                      step=0.05, format="%.2f", key=f"vins_{i}",
                                      help="1.0 = base rate. <1 = cheaper to insure.")
        with c2:
            if known:
                st.success("Loaded from database")
            else:
                st.info("Custom vehicle — enter values manually")

        # Qualitative inputs
        with st.expander("Qualitative factors", expanded=False):
            safety = st.text_input("Safety features", value=defaults.get("safetyFeatures", ""), key=f"vsafety_{i}")
            qc1, qc2 = st.columns(2)
            with qc1:
                awd = st.text_input("AWD type", value=defaults.get("awdType", ""), key=f"vawd_{i}")
                reliability = st.text_input("Reliability rating", value=defaults.get("reliabilityRating", ""), key=f"vrel_{i}")
                transmission = st.text_input("Transmission type", value=defaults.get("transmissionType", ""), key=f"vtrans_{i}")
            with qc2:
                winter_cap = st.text_input("Winter capability", value=defaults.get("winterCapability", ""), key=f"vwinter_{i}")
                cvt_risk = st.text_input("CVT risk", value=defaults.get("cvtRisk", ""), key=f"vcvt_{i}")
                notes = st.text_input("Notes", value=defaults.get("notes", ""), key=f"vnotes_{i}")

        # Build vehicle dict
        vehicle_dict = {
            "id": f"user_{i}",
            "make": make_str if make_str != CUSTOM else "",
            "model": model_str if model_str != CUSTOM else "",
            "yearRange": year_str,
            "purchasePrice": purchase,
            "resalePercent": resale_pct,
            "combinedMPG": mpg,
            "annualMaintenance": maint,
            "insuranceAdjustment": ins_adj,
            "safetyFeatures": safety,
            "awdType": awd,
            "winterCapability": winter_cap,
            "reliabilityRating": reliability,
            "transmissionType": transmission,
            "cvtRisk": cvt_risk,
            "notes": notes,
        }
        selected_vehicles.append(vehicle_dict)

if not selected_vehicles:
    st.warning("Configure at least one vehicle above.")
    st.stop()

# ---------------------------------------------------------------------------
# Scenario inputs
# ---------------------------------------------------------------------------
st.markdown("---")
st.header("Scenarios")

DEFAULT_SCENARIOS = [
    {"name": "A: Stays North for Winter", "yr1_gas": 3.80, "yr2_gas": 3.50,
     "winter_tires": 800.0, "rustproofing": 250.0, "extra_maint": 150.0, "mpg_penalty": 0.15},
    {"name": "B: Returns to MD in Fall", "yr1_gas": 3.60, "yr2_gas": 3.50,
     "winter_tires": 0.0, "rustproofing": 0.0, "extra_maint": 0.0, "mpg_penalty": 0.0},
    {"name": "C: Custom Scenario", "yr1_gas": 3.50, "yr2_gas": 3.50,
     "winter_tires": 0.0, "rustproofing": 0.0, "extra_maint": 0.0, "mpg_penalty": 0.0},
]


def scenario_inputs(idx):
    defaults = DEFAULT_SCENARIOS[idx]
    st.subheader(f"Scenario {idx + 1}")
    name = st.text_input("Scenario name", value=defaults["name"], key=f"sname_{idx}")
    c1, c2 = st.columns(2)
    with c1:
        yr1_gas = st.number_input("Yr 1 gas price ($/gal)", value=defaults["yr1_gas"], step=0.10, format="%.2f", key=f"yr1gas_{idx}")
        winter_tires = st.number_input("Winter tires (one-time, Yr 1)", value=defaults["winter_tires"], step=50.0, format="%.0f", key=f"wtires_{idx}")
        extra_maint = st.number_input("Yr 1 extra maintenance", value=defaults["extra_maint"], step=25.0, format="%.0f", key=f"xmaint_{idx}")
    with c2:
        yr2_gas = st.number_input("Yr 2+ gas price ($/gal)", value=defaults["yr2_gas"], step=0.10, format="%.2f", key=f"yr2gas_{idx}")
        rustproofing = st.number_input("Rustproofing (one-time, Yr 1)", value=defaults["rustproofing"], step=25.0, format="%.0f", key=f"rust_{idx}")
        mpg_penalty = st.number_input("MPG winter penalty (%)", value=defaults["mpg_penalty"], step=0.05, format="%.2f", key=f"mpgpen_{idx}")
    return ScenarioAssumptions(
        name=name, yr1_gas_price=yr1_gas, yr2_plus_gas_price=yr2_gas,
        winter_tires_cost=winter_tires, rustproofing_cost=rustproofing,
        yr1_extra_maintenance=extra_maint, mpg_winter_penalty=mpg_penalty,
    )


scenario_cols = st.columns(num_scenarios)
scenarios = []
for i in range(num_scenarios):
    with scenario_cols[i]:
        scenarios.append(scenario_inputs(i))

# ---------------------------------------------------------------------------
# Compute results
# ---------------------------------------------------------------------------
results = []
for sc in scenarios:
    sc_results = [compute_vehicle_cost(v, general, sc) for v in selected_vehicles]
    results.append(sc_results)

# ---------------------------------------------------------------------------
# Display — NPV Comparison
# ---------------------------------------------------------------------------
st.markdown("---")
st.header("NPV Comparison")

npv_data = {"Vehicle": [r.vehicle_label for r in results[0]]}
for si, sc in enumerate(scenarios):
    npv_data[sc.name] = [f"${r.npv_total:,.0f}" for r in results[si]]
npv_df = pd.DataFrame(npv_data)
st.dataframe(npv_df, use_container_width=True, hide_index=True)

for si, sc in enumerate(scenarios):
    best = min(results[si], key=lambda r: r.npv_total)
    st.caption(f"**{sc.name}** lowest NPV: {best.vehicle_label} (${best.npv_total:,.0f})")

# ---------------------------------------------------------------------------
# Display — Year-by-Year Detail per Scenario
# ---------------------------------------------------------------------------
st.markdown("---")
st.header("Year-by-Year Cost Detail")

for si, sc in enumerate(scenarios):
    with st.expander(f"Scenario: {sc.name}", expanded=(si == 0)):
        for r in results[si]:
            st.subheader(r.vehicle_label)
            p1, p2, p3 = st.columns(3)
            p1.metric("Purchase Price", f"${r.purchase_price:,.0f}")
            p2.metric("Resale Value", f"${r.resale_value:,.0f}")
            p3.metric("Net Depreciation", f"${r.net_depreciation:,.0f}")

            rows = []
            for yc in r.yearly_costs:
                row = {"Year": yc.year, "Fuel": f"${yc.fuel:,.0f}",
                       "Maintenance": f"${yc.maintenance:,.0f}", "Insurance": f"${yc.insurance:,.0f}"}
                if yc.winter_tires > 0:
                    row["Winter Tires"] = f"${yc.winter_tires:,.0f}"
                if yc.rustproofing > 0:
                    row["Rustproofing"] = f"${yc.rustproofing:,.0f}"
                if yc.extra_maintenance > 0:
                    row["Extra Maint."] = f"${yc.extra_maintenance:,.0f}"
                row["Total"] = f"${yc.total:,.0f}"
                rows.append(row)
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

            c1, c2 = st.columns(2)
            c1.metric("Total Undiscounted Cost", f"${r.total_undiscounted:,.0f}")
            c2.metric("NPV of Total Cost", f"${r.npv_total:,.0f}")
            st.markdown("---")

# ---------------------------------------------------------------------------
# Display — Qualitative Comparison
# ---------------------------------------------------------------------------
st.header("Qualitative Comparison")
qual_rows = []
for v in results[0]:
    qual_rows.append({
        "Vehicle": v.vehicle_label,
        "Safety Features": v.safety_features,
        "AWD Type": v.awd_type,
        "Winter Capability": v.winter_capability,
        "Reliability": v.reliability_rating,
        "Transmission / CVT Risk": v.cvt_risk,
        "Notes": v.notes,
    })
st.dataframe(pd.DataFrame(qual_rows), use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------------
# XLSX Export
# ---------------------------------------------------------------------------
st.markdown("---")
st.header("Export")


def build_xlsx():
    wb = Workbook()
    header_font = Font(bold=True, size=12)
    section_font = Font(bold=True, size=11)
    currency_fmt = '$#,##0'
    pct_fmt = '0.0%'
    header_fill = PatternFill('solid', fgColor='D9E1F2')
    thin_border = Border(bottom=Side(style='thin', color='AAAAAA'))

    def write_header(ws, row, text, col=1):
        ws.cell(row=row, column=col, value=text).font = header_font
        return row + 1

    def write_section(ws, row, text, col=1):
        ws.cell(row=row, column=col, value=text).font = section_font
        return row + 1

    # --- Assumptions sheet ---
    ws = wb.active
    ws.title = "Assumptions"
    ws.column_dimensions['A'].width = 38
    ws.column_dimensions['B'].width = 14
    ws.column_dimensions['C'].width = 48

    r = write_header(ws, 1, "COST OF OWNERSHIP ASSUMPTIONS")
    ws.cell(row=r, column=1, value="Generated by Car Cost Comparator"); r += 2
    r = write_section(ws, r, "GENERAL")
    for label, val, note, fmt in [
        ("Discount rate (annual)", general.discount_rate, "For NPV", pct_fmt),
        ("Miles per year", general.miles_per_year, "", '#,##0'),
        ("Insurance base ($/yr)", general.insurance_base, "", currency_fmt),
        ("Insurance ADAS discount", general.insurance_adas_discount, "", pct_fmt),
        ("Ownership period (years)", general.ownership_years, "", '0'),
    ]:
        ws.cell(row=r, column=1, value=label)
        c = ws.cell(row=r, column=2, value=val)
        c.number_format = fmt
        if note:
            ws.cell(row=r, column=3, value=note)
        r += 1
    r += 1

    for si, sc in enumerate(scenarios):
        r = write_section(ws, r, f"SCENARIO {chr(65+si)}: {sc.name}")
        for label, val, fmt in [
            ("Yr 1 gas price ($/gal)", sc.yr1_gas_price, '$#,##0.00'),
            ("Yr 2+ gas price ($/gal)", sc.yr2_plus_gas_price, '$#,##0.00'),
            ("Winter tires (one-time)", sc.winter_tires_cost, currency_fmt),
            ("Rustproofing (one-time)", sc.rustproofing_cost, currency_fmt),
            ("Yr 1 extra maintenance", sc.yr1_extra_maintenance, currency_fmt),
            ("MPG winter penalty", sc.mpg_winter_penalty, pct_fmt),
        ]:
            ws.cell(row=r, column=1, value=label)
            ws.cell(row=r, column=2, value=val).number_format = fmt
            r += 1
        r += 1

    # --- Scenario sheets ---
    num_v = len(selected_vehicles)
    for si, sc in enumerate(scenarios):
        safe_name = re.sub(r'[\\/*?\[\]:]', '-', f"{chr(65+si)} - {sc.name}")[:31]
        ws = wb.create_sheet(safe_name)
        ws.column_dimensions['A'].width = 38
        for vi in range(num_v):
            ws.column_dimensions[get_column_letter(vi + 2)].width = 22

        r = write_header(ws, 1, f"SCENARIO {chr(65+si)}: {sc.name}")
        r += 1

        for vi, res in enumerate(results[si]):
            c = ws.cell(row=r, column=vi + 2, value=res.vehicle_label)
            c.font = Font(bold=True)
            c.fill = header_fill
        r += 1
        ws.cell(row=r, column=1, value="Model Years")
        for vi, v in enumerate(selected_vehicles):
            ws.cell(row=r, column=vi + 2, value=v["yearRange"])
        r += 1

        r = write_section(ws, r, "PURCHASE & RESALE")
        for label, attr, fmt in [
            ("Purchase Price", "purchase_price", currency_fmt),
            ("Resale Value", "resale_value", currency_fmt),
            ("Net Depreciation", "net_depreciation", currency_fmt),
        ]:
            ws.cell(row=r, column=1, value=label)
            for vi, res in enumerate(results[si]):
                ws.cell(row=r, column=vi + 2, value=getattr(res, attr)).number_format = fmt
            r += 1
        r += 1

        for yr_idx in range(general.ownership_years):
            yr_num = yr_idx + 1
            r = write_section(ws, r, f"YEAR {yr_num}")
            cost_lines = [("Fuel Cost", "fuel"), ("Maintenance", "maintenance"), ("Insurance", "insurance")]
            if yr_num == 1:
                cost_lines += [("Winter Tires", "winter_tires"), ("Rustproofing", "rustproofing"),
                               ("Extra Maintenance", "extra_maintenance")]
            cost_lines.append(("TOTAL YEAR COST", "total"))
            for label, attr in cost_lines:
                ws.cell(row=r, column=1, value=label)
                is_total = attr == "total"
                for vi, res in enumerate(results[si]):
                    yc = res.yearly_costs[yr_idx]
                    val = yc.total if attr == "total" else getattr(yc, attr)
                    c = ws.cell(row=r, column=vi + 2, value=val)
                    c.number_format = currency_fmt
                    if is_total:
                        c.font = Font(bold=True)
                        c.border = thin_border
                r += 1
            r += 1

        r = write_section(ws, r, "NPV SUMMARY")
        for label, attr in [("Total Undiscounted Cost", "total_undiscounted"), ("NPV of Total Cost", "npv_total")]:
            ws.cell(row=r, column=1, value=label)
            for vi, res in enumerate(results[si]):
                c = ws.cell(row=r, column=vi + 2, value=getattr(res, attr))
                c.number_format = currency_fmt
                c.font = Font(bold=True)
            r += 1
        r += 2

        r = write_section(ws, r, "QUALITATIVE FACTORS")
        for label, attr in [("Active Safety Features", "safety_features"), ("AWD Type", "awd_type"),
                            ("Winter Capability", "winter_capability"), ("Reliability Rating", "reliability_rating"),
                            ("CVT Transmission Risk", "cvt_risk"), ("Notes", "notes")]:
            ws.cell(row=r, column=1, value=label)
            for vi, res in enumerate(results[si]):
                ws.cell(row=r, column=vi + 2, value=getattr(res, attr))
            r += 1

    # --- Summary sheet ---
    ws = wb.create_sheet("Summary")
    ws.column_dimensions['A'].width = 24
    ws.column_dimensions['B'].width = 20
    for si in range(num_scenarios):
        ws.column_dimensions[get_column_letter(si + 3)].width = 22

    r = write_header(ws, 1, "NPV COMPARISON SUMMARY")
    r += 1
    ws.cell(row=r, column=1, value="Vehicle").font = Font(bold=True)
    for si, sc in enumerate(scenarios):
        c = ws.cell(row=r, column=si + 2, value=sc.name)
        c.font = Font(bold=True)
        c.fill = header_fill
    r += 1

    for vi in range(num_v):
        ws.cell(row=r, column=1, value=results[0][vi].vehicle_label)
        for si in range(num_scenarios):
            ws.cell(row=r, column=si + 2, value=results[si][vi].npv_total).number_format = currency_fmt
        r += 1

    r += 1
    for si, sc in enumerate(scenarios):
        best = min(results[si], key=lambda res: res.npv_total)
        ws.cell(row=r, column=1, value=f"Best ({sc.name})")
        ws.cell(row=r, column=2, value=best.vehicle_label).font = Font(bold=True)
        c = ws.cell(row=r, column=3, value=best.npv_total)
        c.number_format = currency_fmt
        c.font = Font(bold=True)
        r += 1

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


st.download_button(
    label="Download Comparison (XLSX)",
    data=build_xlsx(),
    file_name="car_comparison.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.ml.sheet",
)
