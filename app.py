"""
Car Cost-of-Ownership Comparison Tool

Streamlit app — dashboard-first UI with:
  1. Probabilistic repair model (Monte Carlo)
  2. Variable depreciation by brand / vehicle age
  3. Real data enrichment from public APIs
  4. Structured safety-feature filtering
  5. Plotly charts for visual comparison
"""

import io
import re
from collections import OrderedDict

import numpy as np
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from vehicle_provider import (
    get_provider,
    STANDARD_SAFETY_FEATURES,
    SAFETY_KEYS,
    SAFETY_KEY_TO_LABEL,
    SAFETY_LABEL_TO_KEY,
)
from cost_engine import (
    GeneralAssumptions,
    ScenarioAssumptions,
    compute_vehicle_cost,
    VehicleResult,
    RELIABILITY_MULTIPLIERS,
    DEPRECIATION_MULTIPLIERS,
)
from api_client import enrich_vehicle

st.set_page_config(page_title="Car Cost Comparator", layout="wide")

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    .vehicle-card {
        background: #f0f2f6; border-radius: 8px; padding: 10px 14px;
        text-align: center; border: 1px solid #ddd;
    }
    .vehicle-card .make-model { font-weight: 700; font-size: 0.95rem; }
    .vehicle-card .year-price { font-size: 0.82rem; color: #555; }
    .winner-box {
        background: linear-gradient(135deg, #c6efce 0%, #e8f5e9 100%);
        border: 2px solid #27ae60; border-radius: 10px;
        padding: 16px 20px; margin-bottom: 12px;
    }
    .winner-box h3 { margin: 0 0 4px 0; color: #1b7a3d; }
    .winner-box p  { margin: 0; font-size: 1.1rem; }
    .warn-banner {
        background: #fff3cd; border: 1px solid #ffc107; border-radius: 6px;
        padding: 10px 14px; margin-bottom: 8px;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Vehicle data provider — build indexes
# ---------------------------------------------------------------------------
provider = get_provider()
all_known = provider.list_vehicles()

_catalog: OrderedDict = OrderedDict()
_vehicle_lookup: dict = {}
for v in all_known:
    make, model, yr = v["make"], v["model"], v["yearRange"]
    _catalog.setdefault(make, OrderedDict()).setdefault(model, []).append(yr)
    _vehicle_lookup[(make, model, yr)] = v
ALL_MAKES = sorted(_catalog.keys())

VEHICLE_DEFAULTS = {
    "purchasePrice": 15000.0, "combinedMPG": 28, "annualMaintenance": 450.0,
    "insuranceAdjustment": 1.0, "safetyFeatures": [], "awdType": "",
    "winterCapability": "", "reliabilityRating": "", "transmissionType": "",
    "cvtRisk": "", "notes": "",
}

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
st.sidebar.header("General Assumptions")
discount_rate = st.sidebar.number_input("Discount rate", value=0.05, step=0.01, format="%.2f")
miles_per_year = st.sidebar.number_input("Miles per year", value=9000, step=500)
insurance_base = st.sidebar.number_input("Insurance base ($/yr)", value=2400.0, step=100.0, format="%.0f")
adas_discount = st.sidebar.number_input("ADAS insurance discount", value=0.05, step=0.01, format="%.2f")
ownership_years = st.sidebar.number_input("Ownership years", value=3, min_value=1, max_value=10, step=1)
num_simulations = st.sidebar.number_input("MC simulations", value=2000, min_value=100, max_value=20000, step=500)

st.sidebar.markdown("---")
st.sidebar.header("Fuel Costs")
gas_price = st.sidebar.number_input("Gas price ($/gal)", value=3.50, step=0.10, format="%.2f")

general = GeneralAssumptions(
    discount_rate=discount_rate, miles_per_year=int(miles_per_year),
    insurance_base=insurance_base, insurance_adas_discount=adas_discount,
    ownership_years=int(ownership_years), num_simulations=int(num_simulations),
)

# Single default scenario (no winter/scenario-specific extras)
scenario = ScenarioAssumptions(
    name="Default",
    yr1_gas_price=gas_price,
    yr2_plus_gas_price=gas_price,
    winter_tires_cost=0.0,
    rustproofing_cost=0.0,
    yr1_extra_maintenance=0.0,
    mpg_winter_penalty=0.0,
)

st.sidebar.markdown("---")
st.sidebar.header("Required Safety Features")
required_safety: list[str] = []
for feat_label in STANDARD_SAFETY_FEATURES:
    feat_key = SAFETY_LABEL_TO_KEY[feat_label]
    if st.sidebar.checkbox(feat_label, value=False, key=f"req_sf_{feat_key}"):
        required_safety.append(feat_key)

# Rebuild catalog filtered by required safety features
if required_safety:
    _filtered_vehicles = [
        v for v in all_known
        if all(feat in v.get("safetyFeatures", []) for feat in required_safety)
    ]
    _catalog = OrderedDict()
    _vehicle_lookup = {}
    for v in _filtered_vehicles:
        make, model, yr = v["make"], v["model"], v["yearRange"]
        _catalog.setdefault(make, OrderedDict()).setdefault(model, []).append(yr)
        _vehicle_lookup[(make, model, yr)] = v
    ALL_MAKES = sorted(_catalog.keys())

st.sidebar.markdown("---")
st.sidebar.header("Vehicles")
num_vehicles = st.sidebar.number_input("Vehicles to compare", value=5, min_value=1, max_value=10, step=1)

# ---------------------------------------------------------------------------
# Title
# ---------------------------------------------------------------------------
st.title("Used Car Total Cost of Ownership Comparison")

# ---------------------------------------------------------------------------
# Vehicle input
# ---------------------------------------------------------------------------
st.header("Vehicle Selection")
if required_safety:
    feat_names = ", ".join(SAFETY_KEY_TO_LABEL[k] for k in required_safety)
    n_match = sum(len(yrs) for models in _catalog.values() for yrs in models.values())
    st.caption(f"Showing **{n_match}** vehicles with required safety: {feat_names}")
else:
    st.caption('Pick from the database or choose "(custom)". All fields remain editable.')

CUSTOM = "(custom)"
make_options = [CUSTOM] + ALL_MAKES

selected_vehicles: list[dict] = []
vehicle_reliability_overrides: list[float | None] = []
vehicle_depreciation_overrides: list[float | None] = []

vehicle_tabs = st.tabs([f"Vehicle {i+1}" for i in range(num_vehicles)])

for i in range(num_vehicles):
    with vehicle_tabs[i]:
        c1, c2, c3 = st.columns(3)
        with c1:
            chosen_make = st.selectbox("Make", options=make_options, index=0, key=f"vmake_{i}")

        if chosen_make != CUSTOM and chosen_make in _catalog:
            model_options = [CUSTOM] + list(_catalog[chosen_make].keys())
            with c2:
                chosen_model = st.selectbox("Model", options=model_options, index=0, key=f"vmodel_{i}")
        else:
            with c2:
                chosen_model = st.text_input("Model", value="", key=f"vmodel_{i}", placeholder="e.g. RAV4 AWD")

        if (chosen_make != CUSTOM and chosen_model != CUSTOM
                and chosen_make in _catalog and chosen_model in _catalog.get(chosen_make, {})):
            years_for_model = _catalog[chosen_make][chosen_model]
            with c3:
                chosen_year = st.selectbox("Year range", options=years_for_model, index=0, key=f"vyears_{i}")
        else:
            with c3:
                chosen_year = st.text_input("Year range", value="", key=f"vyears_{i}", placeholder="e.g. 2019-2024")

        make_str = chosen_make if chosen_make != CUSTOM else st.session_state.get(f"vmake_{i}", "")
        model_str = chosen_model if chosen_model != CUSTOM else st.session_state.get(f"vmodel_{i}", "")
        year_str = chosen_year if chosen_year else ""

        if (not make_str.strip() or make_str == CUSTOM) and not st.session_state.get(f"vmodel_{i}", "").strip():
            continue

        known = _vehicle_lookup.get((make_str, model_str, year_str))
        defaults = known if known else VEHICLE_DEFAULTS

        # ── Push defaults into session_state when vehicle selection changes ──
        # Streamlit widgets ignore their `value=` param once the key exists
        # in session_state, so we must explicitly set the values.
        _sel_key = f"_prev_sel_{i}"
        _cur_sel = (make_str, model_str, year_str)
        if st.session_state.get(_sel_key) != _cur_sel:
            st.session_state[f"vprice_{i}"] = float(defaults.get("purchasePrice", 15000))
            st.session_state[f"vmpg_{i}"] = int(defaults.get("combinedMPG", 28))
            st.session_state[f"vmaint_{i}"] = float(defaults.get("annualMaintenance", 450))
            st.session_state[f"vins_{i}"] = float(defaults.get("insuranceAdjustment", 1.0))
            brand_rel = RELIABILITY_MULTIPLIERS.get(make_str, 1.0)
            brand_dep = DEPRECIATION_MULTIPLIERS.get(make_str, 1.0)
            st.session_state[f"vrel_mult_{i}"] = brand_rel
            st.session_state[f"vdep_mult_{i}"] = brand_dep
            default_sf = defaults.get("safetyFeatures", [])
            if isinstance(default_sf, str): default_sf = []
            for feat_key in SAFETY_KEYS:
                st.session_state[f"sf_{i}_{feat_key}"] = feat_key in default_sf
            # Clear stale API enrichment data
            st.session_state.pop(f"api_data_{i}", None)
        st.session_state[_sel_key] = _cur_sel

        # API enrichment
        api_key = f"api_data_{i}"
        ac1, ac2 = st.columns([1, 3])
        with ac1:
            if st.button("🔍 Lookup from API", key=f"api_btn_{i}"):
                with st.spinner("Querying APIs…"):
                    enriched = enrich_vehicle({"make": make_str, "model": model_str, "yearRange": year_str})
                    st.session_state[api_key] = enriched
        with ac2:
            if api_key in st.session_state and st.session_state[api_key]:
                api_data = st.session_state[api_key]
                parts = []
                if "_mpg_detail" in api_data:
                    m = api_data["_mpg_detail"]
                    parts.append(f"MPG: {m.get('city')}/{m.get('highway')}/{m.get('combined')}")
                if "_safety_ratings" in api_data:
                    s = api_data["_safety_ratings"].get("overall_stars")
                    if s: parts.append(f"NHTSA: {s}★")
                if "_complaint_count" in api_data:
                    parts.append(f"Complaints: {api_data['_complaint_count']}")
                if parts:
                    st.success(" | ".join(parts))
                else:
                    st.info("No API data")

        # Apply API enrichment on top of DB defaults for display values
        effective_defaults = dict(defaults)
        if api_key in st.session_state and st.session_state[api_key]:
            for k, v in st.session_state[api_key].items():
                if not k.startswith("_"): effective_defaults[k] = v

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            purchase = st.number_input("Purchase ($)", value=float(effective_defaults["purchasePrice"]),
                                       step=500.0, format="%.0f", key=f"vprice_{i}")
        with c2:
            mpg = st.number_input("Combined MPG", value=int(effective_defaults["combinedMPG"]),
                                  step=1, key=f"vmpg_{i}")
        with c3:
            maint = st.number_input("Routine maint. ($/yr)", value=float(effective_defaults["annualMaintenance"]),
                                    step=25.0, format="%.0f", key=f"vmaint_{i}",
                                    help="Excludes unplanned repairs (Monte Carlo)")
        with c4:
            ins_adj = st.number_input("Insurance adj.", value=float(effective_defaults["insuranceAdjustment"]),
                                      step=0.05, format="%.2f", key=f"vins_{i}")

        # Safety checkboxes
        with st.expander("Safety Features", expanded=False):
            default_sf = effective_defaults.get("safetyFeatures", [])
            if isinstance(default_sf, str): default_sf = []
            vehicle_safety_keys: list[str] = []
            sf_cols = st.columns(2)
            for fi, feat_key in enumerate(SAFETY_KEYS):
                with sf_cols[fi % 2]:
                    if st.checkbox(SAFETY_KEY_TO_LABEL[feat_key], value=feat_key in default_sf, key=f"sf_{i}_{feat_key}"):
                        vehicle_safety_keys.append(feat_key)

        # Overrides
        with st.expander("Reliability & Depreciation Overrides", expanded=False):
            brand_rel = RELIABILITY_MULTIPLIERS.get(make_str, 1.0)
            brand_dep = DEPRECIATION_MULTIPLIERS.get(make_str, 1.0)
            oc1, oc2 = st.columns(2)
            with oc1:
                st.caption(f"Brand default: **{brand_rel:.2f}** (lower = more reliable)")
                rel_override = st.number_input("Reliability mult.", value=brand_rel,
                    min_value=0.1, max_value=3.0, step=0.05, format="%.2f", key=f"vrel_mult_{i}")
            with oc2:
                st.caption(f"Brand default: **{brand_dep:.2f}** (lower = holds value)")
                dep_override = st.number_input("Depreciation mult.", value=brand_dep,
                    min_value=0.1, max_value=3.0, step=0.05, format="%.2f", key=f"vdep_mult_{i}")

        with st.expander("Qualitative Factors", expanded=False):
            qc1, qc2 = st.columns(2)
            with qc1:
                awd = st.text_input("AWD type", value=effective_defaults.get("awdType", ""), key=f"vawd_{i}")
                reliability = st.text_input("Reliability", value=effective_defaults.get("reliabilityRating", ""), key=f"vrel_{i}")
                transmission = st.text_input("Transmission", value=effective_defaults.get("transmissionType", ""), key=f"vtrans_{i}")
            with qc2:
                winter_cap = st.text_input("Winter capability", value=effective_defaults.get("winterCapability", ""), key=f"vwinter_{i}")
                cvt_risk = st.text_input("CVT risk", value=effective_defaults.get("cvtRisk", ""), key=f"vcvt_{i}")
                notes = st.text_input("Notes", value=effective_defaults.get("notes", ""), key=f"vnotes_{i}")

        missing_required = [k for k in required_safety if k not in vehicle_safety_keys]
        if missing_required:
            st.warning(f"⚠️ Missing required: {', '.join(SAFETY_KEY_TO_LABEL[k] for k in missing_required)}")
        if known:
            st.success("Loaded from database")

        vehicle_dict = {
            "id": f"user_{i}", "make": make_str if make_str != CUSTOM else "",
            "model": model_str if model_str != CUSTOM else "",
            "yearRange": year_str, "purchasePrice": purchase, "combinedMPG": mpg,
            "annualMaintenance": maint, "insuranceAdjustment": ins_adj,
            "safetyFeatures": vehicle_safety_keys, "awdType": awd,
            "winterCapability": winter_cap, "reliabilityRating": reliability,
            "transmissionType": transmission, "cvtRisk": cvt_risk, "notes": notes,
        }
        selected_vehicles.append(vehicle_dict)
        vehicle_reliability_overrides.append(rel_override)
        vehicle_depreciation_overrides.append(dep_override)

if not selected_vehicles:
    st.info("👆 Select a Make, Model, and Year Range in the Vehicle tabs above to get started.")
    st.stop()

# ---------------------------------------------------------------------------
# Compute results
# ---------------------------------------------------------------------------
vehicle_results: list[VehicleResult] = []
for vi, v in enumerate(selected_vehicles):
    r = compute_vehicle_cost(v, general, scenario,
        reliability_override=vehicle_reliability_overrides[vi],
        depreciation_override=vehicle_depreciation_overrides[vi])
    vehicle_results.append(r)

num_v = len(selected_vehicles)

# Safety flags
safety_flags: list[bool] = []
for vi in range(num_v):
    missing = [k for k in required_safety if k not in vehicle_results[vi].safety_feature_keys]
    safety_flags.append(len(missing) == 0)

# Sort by NPV mean for rankings
ranked = sorted(range(num_v), key=lambda vi: vehicle_results[vi].npv_mean)
winner = vehicle_results[ranked[0]]

# ═══════════════════════════════════════════════════════════════════════════
# ═══  RESULTS DASHBOARD  ═════════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("---")
st.header("Results")

# --- Vehicle cards strip ---
card_cols = st.columns(min(num_v, 6))
for vi in range(num_v):
    with card_cols[vi % min(num_v, 6)]:
        r = vehicle_results[vi]
        flag = "✅" if safety_flags[vi] else "⚠️"
        if not required_safety:
            flag = ""
        st.markdown(f"""<div class="vehicle-card">
            <div class="make-model">{flag} {selected_vehicles[vi]['make']} {selected_vehicles[vi]['model']}</div>
            <div class="year-price">{selected_vehicles[vi]['yearRange']} · ${r.purchase_price:,.0f}</div>
        </div>""", unsafe_allow_html=True)

# ── WINNER CALLOUT ──
st.markdown(f"""<div class="winner-box">
    <h3>🏆 Lowest Cost: {winner.vehicle_label}</h3>
    <p><strong>${winner.npv_mean:,.0f}</strong> mean NPV
    &nbsp;·&nbsp; Range: ${winner.npv_p10:,.0f} – ${winner.npv_p90:,.0f} (P10–P90)</p>
</div>""", unsafe_allow_html=True)

# ── RANKED NPV BAR CHART ──
st.subheader("NPV Ranking")
bar_labels = [vehicle_results[vi].vehicle_label for vi in ranked]
bar_means = [vehicle_results[vi].npv_mean for vi in ranked]
bar_p10 = [vehicle_results[vi].npv_p10 for vi in ranked]
bar_p90 = [vehicle_results[vi].npv_p90 for vi in ranked]
bar_colors = ["#27ae60" if vi == ranked[0] else "#3498db" for vi in ranked]

fig_npv = go.Figure()
fig_npv.add_trace(go.Bar(
    y=bar_labels, x=bar_means, orientation='h',
    marker_color=bar_colors, name="Mean NPV",
    text=[f"${v:,.0f}" for v in bar_means], textposition='outside',
    error_x=dict(
        type='data', symmetric=False,
        array=[p90 - m for m, p90 in zip(bar_means, bar_p90)],
        arrayminus=[m - p10 for m, p10 in zip(bar_means, bar_p10)],
        color='#888', thickness=1.5,
    ),
))
fig_npv.update_layout(
    height=max(250, 50 * num_v), margin=dict(l=10, r=80, t=10, b=10),
    xaxis_title="Total Cost of Ownership (NPV $)",
    yaxis=dict(autorange="reversed"),
    showlegend=False,
)
st.plotly_chart(fig_npv, use_container_width=True)

# ── SAFETY CHECK (only if required features set) ──
if required_safety:
    failing = [vi for vi in range(num_v) if not safety_flags[vi]]
    if failing:
        fail_names = ", ".join(vehicle_results[vi].vehicle_label for vi in failing)
        st.markdown(f'<div class="warn-banner">⚠️ <strong>Missing required safety features:</strong> {fail_names}</div>',
                    unsafe_allow_html=True)

    st.subheader("Safety Feature Matrix")
    sf_records = []
    for feat_key in SAFETY_KEYS:
        row_data = {"Feature": SAFETY_KEY_TO_LABEL[feat_key]}
        for vi in range(num_v):
            has_it = feat_key in vehicle_results[vi].safety_feature_keys
            is_req = feat_key in required_safety
            if has_it:
                row_data[vehicle_results[vi].vehicle_label] = "✅"
            elif is_req:
                row_data[vehicle_results[vi].vehicle_label] = "❌"
            else:
                row_data[vehicle_results[vi].vehicle_label] = "—"
        sf_records.append(row_data)
    st.dataframe(pd.DataFrame(sf_records), use_container_width=True, hide_index=True)

# ── COST COMPARISON TABLE ──
st.subheader("Cost Comparison")
comp_rows = []
for vi in ranked:
    r = vehicle_results[vi]
    avg_fuel = sum(yc.fuel for yc in r.yearly_costs) / len(r.yearly_costs)
    avg_maint = sum(yc.maintenance for yc in r.yearly_costs) / len(r.yearly_costs)
    avg_ins = sum(yc.insurance for yc in r.yearly_costs) / len(r.yearly_costs)
    rs = r.repair_summary
    comp_rows.append({
        "Vehicle": r.vehicle_label,
        "NPV (mean)": r.npv_mean,
        "Risk Range (P10–P90)": f"${r.npv_p10:,.0f} – ${r.npv_p90:,.0f}",
        "Depreciation": r.net_depreciation,
        "Fuel/yr": round(avg_fuel),
        "Maint./yr": round(avg_maint),
        "Repairs (mean)": round(rs.mean_total) if rs else 0,
        "Insurance/yr": round(avg_ins),
    })
comp_df = pd.DataFrame(comp_rows)

def highlight_best_worst(s):
    if s.dtype == object:
        return [""] * len(s)
    best = s.min()
    worst = s.max()
    return [
        "background-color: #c6efce" if v == best else
        "background-color: #ffc7ce" if v == worst else ""
        for v in s
    ]

numeric_cols = ["NPV (mean)", "Depreciation", "Fuel/yr", "Maint./yr", "Repairs (mean)", "Insurance/yr"]
styled = comp_df.style.apply(highlight_best_worst, subset=numeric_cols)
styled = styled.format({
    "NPV (mean)": "${:,.0f}", "Depreciation": "${:,.0f}",
    "Fuel/yr": "${:,.0f}", "Maint./yr": "${:,.0f}",
    "Repairs (mean)": "${:,.0f}", "Insurance/yr": "${:,.0f}",
})
st.dataframe(styled, use_container_width=True, hide_index=True)

with st.expander("Full Percentile Detail"):
    pct_rows = []
    for vi in ranked:
        r = vehicle_results[vi]
        pct_rows.append({
            "Vehicle": r.vehicle_label,
            "P10 (opt)": f"${r.npv_p10:,.0f}",
            "P50 (med)": f"${r.npv_p50:,.0f}",
            "P90 (pess)": f"${r.npv_p90:,.0f}",
            "Mean": f"${r.npv_mean:,.0f}",
        })
    st.dataframe(pd.DataFrame(pct_rows), use_container_width=True, hide_index=True)

# ── COST BREAKDOWN STACKED BAR ──
st.subheader("Cost Breakdown")
breakdown_records = []
for vi in ranked:
    r = vehicle_results[vi]
    total_fuel = sum(yc.fuel for yc in r.yearly_costs)
    total_maint = sum(yc.maintenance for yc in r.yearly_costs)
    total_ins = sum(yc.insurance for yc in r.yearly_costs)
    rs = r.repair_summary
    breakdown_records.append({"Vehicle": r.vehicle_label, "Category": "Depreciation", "Cost": r.net_depreciation})
    breakdown_records.append({"Vehicle": r.vehicle_label, "Category": "Fuel", "Cost": total_fuel})
    breakdown_records.append({"Vehicle": r.vehicle_label, "Category": "Maintenance", "Cost": total_maint})
    breakdown_records.append({"Vehicle": r.vehicle_label, "Category": "Repairs (mean)", "Cost": rs.mean_total if rs else 0})
    breakdown_records.append({"Vehicle": r.vehicle_label, "Category": "Insurance", "Cost": total_ins})

bd_df = pd.DataFrame(breakdown_records)
cat_order = ["Depreciation", "Fuel", "Maintenance", "Repairs (mean)", "Insurance"]
fig_bd = px.bar(bd_df, x="Cost", y="Vehicle", color="Category", orientation='h',
                category_orders={"Category": cat_order},
                color_discrete_map={
                    "Depreciation": "#e74c3c", "Fuel": "#f39c12",
                    "Maintenance": "#3498db", "Repairs (mean)": "#9b59b6",
                    "Insurance": "#1abc9c",
                })
fig_bd.update_layout(
    height=max(250, 55 * num_v), margin=dict(l=10, r=10, t=10, b=10),
    xaxis_title="Cost ($)", yaxis=dict(autorange="reversed"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
)
st.plotly_chart(fig_bd, use_container_width=True)

# ── DEPRECIATION COMPARISON ──
st.subheader("Depreciation Curves")
dep_line_data = []
dep_table_rows = {"Year": ["Purchase"] + [f"End Yr {y+1}" for y in range(general.ownership_years)]}
for vi in ranked:
    r = vehicle_results[vi]
    ds = r.depreciation_schedule
    if not ds: continue
    label = r.vehicle_label
    dep_table_rows[label] = [f"${ds.purchase_price:,.0f}"] + [f"${v:,.0f}" for v in ds.yearly_values]
    dep_line_data.append({"Vehicle": label, "Year": 0, "Value": ds.purchase_price})
    for yr_idx, val in enumerate(ds.yearly_values):
        dep_line_data.append({"Vehicle": label, "Year": yr_idx + 1, "Value": val})

if dep_line_data:
    fig_dep = px.line(pd.DataFrame(dep_line_data), x="Year", y="Value",
                      color="Vehicle", markers=True)
    fig_dep.update_layout(
        height=350, margin=dict(l=10, r=10, t=10, b=10),
        yaxis_title="Vehicle Value ($)", xaxis_title="Ownership Year",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig_dep, use_container_width=True)
    st.dataframe(pd.DataFrame(dep_table_rows), use_container_width=True, hide_index=True)

# ── REPAIR RISK ──
st.subheader("Repair Risk")
repair_labels = []
repair_means = []
repair_p10s = []
repair_p90s = []
for vi in ranked:
    rs = vehicle_results[vi].repair_summary
    if not rs: continue
    repair_labels.append(vehicle_results[vi].vehicle_label)
    repair_means.append(rs.mean_total)
    repair_p10s.append(rs.p10_total)
    repair_p90s.append(rs.p90_total)

if repair_labels:
    fig_repair = go.Figure()
    fig_repair.add_trace(go.Bar(
        y=repair_labels, x=repair_means, orientation='h',
        marker_color='#9b59b6', name="Mean",
        text=[f"${v:,.0f}" for v in repair_means], textposition='outside',
        error_x=dict(
            type='data', symmetric=False,
            array=[p90 - m for m, p90 in zip(repair_means, repair_p90s)],
            arrayminus=[m - p10 for m, p10 in zip(repair_means, repair_p10s)],
            color='#888', thickness=1.5,
        ),
    ))
    fig_repair.update_layout(
        height=max(200, 45 * num_v), margin=dict(l=10, r=80, t=10, b=10),
        xaxis_title="Unplanned Repair Cost ($, over ownership period)",
        yaxis=dict(autorange="reversed"), showlegend=False,
    )
    st.plotly_chart(fig_repair, use_container_width=True)

    with st.expander("Repair Detail (year-by-year)"):
        for vi in ranked:
            r = vehicle_results[vi]
            rs = r.repair_summary
            if not rs: continue
            st.markdown(f"**{r.vehicle_label}** — P(0 repairs): {rs.prob_zero_repairs:.0%}")
            yr_rows = []
            for yd in rs.yearly_distributions:
                yr_rows.append({
                    "Year": yd["year"],
                    "Mean": f"${yd['mean']:,.0f}", "P10": f"${yd['p10']:,.0f}",
                    "P50": f"${yd['p50']:,.0f}", "P90": f"${yd['p90']:,.0f}",
                })
            st.dataframe(pd.DataFrame(yr_rows), use_container_width=True, hide_index=True)

# ── YEAR-BY-YEAR DETAIL ──
with st.expander("Year-by-Year Cost Detail"):
    for vi in ranked:
        r = vehicle_results[vi]
        st.markdown(f"**{r.vehicle_label}**")
        rows = []
        for yc in r.yearly_costs:
            row = {"Year": yc.year, "Fuel": f"${yc.fuel:,.0f}",
                   "Maint.": f"${yc.maintenance:,.0f}",
                   "Repair (mean)": f"${yc.repair_mean:,.0f}",
                   "Insurance": f"${yc.insurance:,.0f}",
                   "Total": f"${yc.total:,.0f}"}
            rows.append(row)
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        mc1, mc2, mc3 = st.columns(3)
        mc1.metric("Net Depreciation", f"${r.net_depreciation:,.0f}")
        mc2.metric("NPV Mean", f"${r.npv_mean:,.0f}")
        mc3.metric("NPV P90", f"${r.npv_p90:,.0f}")

# ── QUALITATIVE COMPARISON ──
st.subheader("Qualitative Comparison")
qual_rows = []
for vi in ranked:
    r = vehicle_results[vi]
    qual_rows.append({
        "Vehicle": r.vehicle_label, "AWD Type": r.awd_type,
        "Winter": r.winter_capability, "Reliability": r.reliability_rating,
        "Trans. / CVT Risk": r.cvt_risk, "Notes": r.notes,
    })
st.dataframe(pd.DataFrame(qual_rows), use_container_width=True, hide_index=True)

# ── Safety matrix (if not already shown via required features) ──
if not required_safety and num_v > 0:
    with st.expander("Safety Feature Matrix (all vehicles)"):
        sf_records = []
        for feat_key in SAFETY_KEYS:
            row_data = {"Feature": SAFETY_KEY_TO_LABEL[feat_key]}
            for vi in range(num_v):
                r = vehicle_results[vi]
                has_it = feat_key in r.safety_feature_keys
                row_data[r.vehicle_label] = "✅" if has_it else "—"
            sf_records.append(row_data)
        st.dataframe(pd.DataFrame(sf_records), use_container_width=True, hide_index=True)

# ═══════════════════════════════════════════════════════════════════════════
# XLSX Export
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("---")
st.header("Export")


def build_xlsx():
    wb = Workbook()
    hf = Font(bold=True, size=12)
    sf_font = Font(bold=True, size=11)
    cf = '$#,##0'
    pf = '0.0%'
    hfill = PatternFill('solid', fgColor='D9E1F2')
    gfill = PatternFill('solid', fgColor='C6EFCE')
    rfill = PatternFill('solid', fgColor='FFC7CE')
    tb = Border(bottom=Side(style='thin', color='AAAAAA'))

    def wh(ws, row, txt, col=1):
        ws.cell(row=row, column=col, value=txt).font = hf; return row + 1
    def ws_sec(ws, row, txt, col=1):
        ws.cell(row=row, column=col, value=txt).font = sf_font; return row + 1

    # --- Assumptions sheet ---
    ws = wb.active; ws.title = "Assumptions"
    ws.column_dimensions['A'].width = 38; ws.column_dimensions['B'].width = 14; ws.column_dimensions['C'].width = 48
    r = wh(ws, 1, "COST OF OWNERSHIP ASSUMPTIONS")
    ws.cell(row=r, column=1, value="Generated by Car Cost Comparator"); r += 2
    r = ws_sec(ws, r, "GENERAL")
    for label, val, note, fmt in [
        ("Discount rate", general.discount_rate, "For NPV", pf),
        ("Miles per year", general.miles_per_year, "", '#,##0'),
        ("Insurance base ($/yr)", general.insurance_base, "", cf),
        ("ADAS discount", general.insurance_adas_discount, "", pf),
        ("Ownership years", general.ownership_years, "", '0'),
        ("MC simulations", general.num_simulations, "Per vehicle", '#,##0'),
        ("Gas price ($/gal)", gas_price, "", '$#,##0.00'),
    ]:
        ws.cell(row=r, column=1, value=label)
        c = ws.cell(row=r, column=2, value=val); c.number_format = fmt
        if note: ws.cell(row=r, column=3, value=note)
        r += 1
    r += 1

    # --- Safety Features sheet ---
    ws_sft = wb.create_sheet("Safety Features"); ws_sft.column_dimensions['A'].width = 40
    r = wh(ws_sft, 1, "SAFETY FEATURE COMPARISON"); r += 1
    ws_sft.cell(row=r, column=1, value="Feature").font = Font(bold=True)
    for vi in range(num_v):
        c = ws_sft.cell(row=r, column=vi+2, value=vehicle_results[vi].vehicle_label)
        c.font = Font(bold=True); c.fill = hfill
        ws_sft.column_dimensions[get_column_letter(vi+2)].width = 22
    r += 1
    for feat_key in SAFETY_KEYS:
        ws_sft.cell(row=r, column=1, value=SAFETY_KEY_TO_LABEL[feat_key])
        for vi in range(num_v):
            has_it = feat_key in vehicle_results[vi].safety_feature_keys
            cell = ws_sft.cell(row=r, column=vi+2, value="✓" if has_it else "✗")
            cell.fill = gfill if has_it else rfill
        r += 1

    # --- Repair Risk sheet ---
    ws_rr = wb.create_sheet("Repair Risk"); ws_rr.column_dimensions['A'].width = 24
    r = wh(ws_rr, 1, "REPAIR RISK ANALYSIS (MONTE CARLO)"); r += 1
    ws_rr.cell(row=r, column=1, value="Vehicle").font = Font(bold=True)
    for ci, h in enumerate(["P(0 repairs)", "Mean", "P10", "P25", "P50", "P75", "P90"]):
        ws_rr.cell(row=r, column=ci+2, value=h).font = Font(bold=True)
        ws_rr.column_dimensions[get_column_letter(ci+2)].width = 14
    r += 1
    for vi in range(num_v):
        res = vehicle_results[vi]; rs = res.repair_summary
        if not rs: continue
        ws_rr.cell(row=r, column=1, value=res.vehicle_label)
        ws_rr.cell(row=r, column=2, value=rs.prob_zero_repairs).number_format = pf
        for ci, val in enumerate([rs.mean_total, rs.p10_total, rs.p25_total, rs.p50_total, rs.p75_total, rs.p90_total]):
            ws_rr.cell(row=r, column=ci+3, value=val).number_format = cf
        r += 1
    r += 2
    for vi in range(num_v):
        res = vehicle_results[vi]; rs = res.repair_summary
        if not rs: continue
        r = ws_sec(ws_rr, r, res.vehicle_label)
        ws_rr.cell(row=r, column=1, value="Year").font = Font(bold=True)
        for ci, h in enumerate(["Mean", "P10", "P25", "P50", "P75", "P90"]):
            ws_rr.cell(row=r, column=ci+2, value=h).font = Font(bold=True)
        r += 1
        for yd in rs.yearly_distributions:
            ws_rr.cell(row=r, column=1, value=yd["year"])
            for ci, key in enumerate(["mean", "p10", "p25", "p50", "p75", "p90"]):
                ws_rr.cell(row=r, column=ci+2, value=yd[key]).number_format = cf
            r += 1
        r += 1

    # --- Depreciation sheet ---
    ws_dp = wb.create_sheet("Depreciation"); ws_dp.column_dimensions['A'].width = 24
    r = wh(ws_dp, 1, "DEPRECIATION SCHEDULES"); r += 1
    ws_dp.cell(row=r, column=1, value="").font = Font(bold=True)
    for vi in range(num_v):
        c = ws_dp.cell(row=r, column=vi+2, value=vehicle_results[vi].vehicle_label)
        c.font = Font(bold=True); c.fill = hfill
        ws_dp.column_dimensions[get_column_letter(vi+2)].width = 22
    r += 1
    ws_dp.cell(row=r, column=1, value="Purchase Price")
    for vi in range(num_v):
        ds = vehicle_results[vi].depreciation_schedule
        if ds: ws_dp.cell(row=r, column=vi+2, value=ds.purchase_price).number_format = cf
    r += 1
    for yr_idx in range(general.ownership_years):
        ws_dp.cell(row=r, column=1, value=f"End of Year {yr_idx+1}")
        for vi in range(num_v):
            ds = vehicle_results[vi].depreciation_schedule
            if ds and yr_idx < len(ds.yearly_values):
                ws_dp.cell(row=r, column=vi+2, value=ds.yearly_values[yr_idx]).number_format = cf
        r += 1
    ws_dp.cell(row=r, column=1, value="Net Depreciation").font = Font(bold=True)
    for vi in range(num_v):
        ds = vehicle_results[vi].depreciation_schedule
        if ds:
            c = ws_dp.cell(row=r, column=vi+2, value=ds.net_depreciation)
            c.number_format = cf; c.font = Font(bold=True)

    # --- Cost Detail sheet ---
    ws_cd = wb.create_sheet("Cost Detail")
    ws_cd.column_dimensions['A'].width = 38
    for vi in range(num_v): ws_cd.column_dimensions[get_column_letter(vi+2)].width = 22
    r = wh(ws_cd, 1, "COST OF OWNERSHIP DETAIL"); r += 1
    for vi, res in enumerate(vehicle_results):
        c = ws_cd.cell(row=r, column=vi+2, value=res.vehicle_label); c.font = Font(bold=True); c.fill = hfill
    r += 1
    ws_cd.cell(row=r, column=1, value="Model Years")
    for vi, v in enumerate(selected_vehicles): ws_cd.cell(row=r, column=vi+2, value=v["yearRange"])
    r += 1
    r = ws_sec(ws_cd, r, "PURCHASE & DEPRECIATION")
    for label, attr in [("Purchase Price", "purchase_price"), ("Resale Value", "resale_value"), ("Net Depreciation", "net_depreciation")]:
        ws_cd.cell(row=r, column=1, value=label)
        for vi, res in enumerate(vehicle_results):
            ws_cd.cell(row=r, column=vi+2, value=getattr(res, attr)).number_format = cf
        r += 1
    r += 1
    for yr_idx in range(general.ownership_years):
        yr_num = yr_idx + 1
        r = ws_sec(ws_cd, r, f"YEAR {yr_num}")
        lines = [("Fuel", "fuel"), ("Routine Maint.", "maintenance"),
                 ("Repair (mean)", "repair_mean"), ("Repair (P90)", "repair_p90"), ("Insurance", "insurance")]
        lines.append(("TOTAL", "total"))
        for label, attr in lines:
            ws_cd.cell(row=r, column=1, value=label)
            is_tot = attr == "total"
            for vi, res in enumerate(vehicle_results):
                yc = res.yearly_costs[yr_idx]; val = getattr(yc, attr)
                c = ws_cd.cell(row=r, column=vi+2, value=val); c.number_format = cf
                if is_tot: c.font = Font(bold=True); c.border = tb
            r += 1
        r += 1
    r = ws_sec(ws_cd, r, "NPV SUMMARY")
    for label, attr in [("Undiscounted", "total_undiscounted"), ("NPV Mean", "npv_mean"),
                        ("NPV P10", "npv_p10"), ("NPV P50", "npv_p50"), ("NPV P90", "npv_p90")]:
        ws_cd.cell(row=r, column=1, value=label)
        for vi, res in enumerate(vehicle_results):
            c = ws_cd.cell(row=r, column=vi+2, value=getattr(res, attr)); c.number_format = cf; c.font = Font(bold=True)
        r += 1
    r += 2
    r = ws_sec(ws_cd, r, "QUALITATIVE")
    for label, attr in [("AWD Type", "awd_type"), ("Winter", "winter_capability"),
                        ("Reliability", "reliability_rating"), ("CVT Risk", "cvt_risk"), ("Notes", "notes")]:
        ws_cd.cell(row=r, column=1, value=label)
        for vi, res in enumerate(vehicle_results): ws_cd.cell(row=r, column=vi+2, value=getattr(res, attr))
        r += 1

    # --- Summary sheet ---
    ws_sum = wb.create_sheet("Summary"); ws_sum.column_dimensions['A'].width = 24
    r = wh(ws_sum, 1, "NPV COMPARISON SUMMARY"); r += 1
    col = 1
    ws_sum.cell(row=r, column=col, value="Vehicle").font = Font(bold=True); col += 1
    if required_safety: ws_sum.cell(row=r, column=col, value="Safety").font = Font(bold=True); col += 1
    for lbl in ["Mean", "P10", "P50", "P90"]:
        c = ws_sum.cell(row=r, column=col, value=lbl)
        c.font = Font(bold=True); c.fill = hfill
        ws_sum.column_dimensions[get_column_letter(col)].width = 18; col += 1
    r += 1
    for vi in range(num_v):
        col = 1
        ws_sum.cell(row=r, column=col, value=vehicle_results[vi].vehicle_label); col += 1
        if required_safety:
            ws_sum.cell(row=r, column=col, value="✓" if safety_flags[vi] else "⚠️"); col += 1
        res = vehicle_results[vi]
        for val in [res.npv_mean, res.npv_p10, res.npv_p50, res.npv_p90]:
            ws_sum.cell(row=r, column=col, value=val).number_format = cf; col += 1
        r += 1
    r += 1
    ws_sum.cell(row=r, column=1, value="Best")
    ws_sum.cell(row=r, column=2, value=winner.vehicle_label).font = Font(bold=True)
    col_offset = 3 if required_safety else 2
    c = ws_sum.cell(row=r, column=col_offset, value=winner.npv_mean); c.number_format = cf; c.font = Font(bold=True)

    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()


st.download_button(
    label="📥 Download Full Comparison (XLSX)",
    data=build_xlsx(),
    file_name="car_comparison.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)
