"""
Vehicle data provider — curated seed vehicles with structured safety features.

Provides dropdown data for the Streamlit UI.  The curated list serves as
seed data; real MPG / safety data can be fetched from public APIs via
api_client.py to enrich these records.

SAFETY FEATURE ACCURACY POLICY
-------------------------------
A feature is listed ONLY if it was STANDARD on the BASE trim for that
model-year range.  If it was optional or limited to higher trims, it is
NOT listed.  Being conservatively wrong (omitting a feature the car had
as an option) is much safer than falsely claiming it was standard.

Key dates (standard on base trim):
  Toyota TSS 2.0  — RAV4 2018+, Camry 2018+, Corolla 2020+, Highlander 2018+
  Honda Sensing    — CR-V EX+ 2017 / all 2020+, Accord 2018+, Civic 2019+
  Subaru EyeSight  — Forester 2019+, Outback 2020+, Crosstrek 2021+
  Mazda i-Activsense — CX-5 2018+, Mazda3 2019+, CX-30 2020+, CX-50 2023+
  Hyundai SmartSense — Tucson 2022+, Santa Fe 2022+, Elantra 2021+
  Kia Drive Wise     — Sportage 2023+, Seltos 2021+, Forte 2022+
  Volvo City Safety  — XC60 2009+ (low-speed AEB std); ALL models 2014+ (FCW+AEB+Ped std)
  BMW Active Guard   — X3 2018+, 3 Series 2019+ (low-speed AEB); full ADAS 2022+
  Mercedes Active Brake Assist — GLC 2016+ (AEB std); full ADAS 2021+
  Ford Co-Pilot360   — Escape 2020+, Explorer 2020+
  Nissan Safety Shield 360 — Rogue 2021+, Sentra 2021+
  VW AEB standard    — Tiguan 2022+, Jetta 2022+
  Chevy safety       — Equinox 2022+ (AEB std), earlier had backup cam only
  Jeep               — varies; Cherokee 2022+ got AEB std
  Audi               — pre-sense (AEB) standard ~2018+ on Q5/A4
"""

from __future__ import annotations
from typing import List, Dict, Any

# ---------------------------------------------------------------------------
# Standard ADAS / safety feature checklist
# ---------------------------------------------------------------------------
STANDARD_SAFETY_FEATURES: list[str] = [
    "Forward Collision Warning (FCW)",
    "Automatic Emergency Braking (AEB)",
    "Lane Departure Warning (LDW)",
    "Lane Keeping Assist (LKA)",
    "Blind Spot Warning (BSW)",
    "Rear Cross Traffic Alert (RCTA)",
    "Backup Camera",
    "Adaptive Cruise Control (ACC)",
    "Pedestrian Detection",
    "Rear Automatic Emergency Braking (Rear AEB)",
]

SAFETY_KEYS: list[str] = [
    "fcw", "aeb", "ldw", "lka", "bsw", "rcta",
    "backup_cam", "acc", "ped_detect", "rear_aeb",
]

SAFETY_KEY_TO_LABEL: dict[str, str] = dict(zip(SAFETY_KEYS, STANDARD_SAFETY_FEATURES))
SAFETY_LABEL_TO_KEY: dict[str, str] = dict(zip(STANDARD_SAFETY_FEATURES, SAFETY_KEYS))

# ---------------------------------------------------------------------------
# Helper — common feature sets
# ---------------------------------------------------------------------------
_BACKUP_ONLY = ["backup_cam"]
_TSS2 = ["fcw", "aeb", "ldw", "lka", "backup_cam", "acc", "ped_detect"]
_TSS2_FULL = ["fcw", "aeb", "ldw", "lka", "bsw", "rcta", "backup_cam", "acc", "ped_detect"]
_HONDA_SENSING = ["fcw", "aeb", "ldw", "lka", "backup_cam", "acc"]
_HONDA_SENSING_FULL = ["fcw", "aeb", "ldw", "lka", "bsw", "rcta", "backup_cam", "acc"]
_EYESIGHT = ["fcw", "aeb", "ldw", "lka", "backup_cam", "acc"]
_EYESIGHT_FULL = ["fcw", "aeb", "ldw", "lka", "bsw", "rcta", "backup_cam", "acc"]
_VOLVO_CITY = ["fcw", "aeb", "backup_cam", "ped_detect"]  # City Safety std 2014+
_VOLVO_FULL = ["fcw", "aeb", "ldw", "lka", "bsw", "rcta", "backup_cam", "acc", "ped_detect"]
_MAZDA_IACT = ["fcw", "aeb", "ldw", "bsw", "rcta", "backup_cam"]
_MAZDA_IACT_LKA = ["fcw", "aeb", "ldw", "lka", "bsw", "rcta", "backup_cam"]

# ---------------------------------------------------------------------------
# Curated vehicle catalog  (~75 entries)
# ---------------------------------------------------------------------------

CURATED_VEHICLES: list[dict[str, Any]] = [

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  TOYOTA                                                              ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    # RAV4 — 4th gen (2013-2018), TSS-P standard on 2018 only
    {
        "make": "Toyota", "model": "RAV4 AWD", "yearRange": "2015-2017",
        "purchasePrice": 18500, "combinedMPG": 26,
        "annualMaintenance": 400, "insuranceAdjustment": 0.98,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "On-demand AWD", "winterCapability": "Good",
        "reliabilityRating": "Excellent", "transmissionType": "6-speed auto",
        "cvtRisk": "None", "notes": "4th gen; no standard ADAS on base trim",
    },
    {
        "make": "Toyota", "model": "RAV4 AWD", "yearRange": "2018",
        "purchasePrice": 20000, "combinedMPG": 27,
        "annualMaintenance": 400, "insuranceAdjustment": 0.98,
        "safetyFeatures": _TSS2,
        "awdType": "On-demand AWD", "winterCapability": "Good",
        "reliabilityRating": "Excellent", "transmissionType": "6-speed auto",
        "cvtRisk": "None", "notes": "4th gen; TSS-P standard all trims (FCW+AEB+LDA+ACC+Ped)",
    },
    # RAV4 — 5th gen (2019-2024), TSS 2.0 standard all trims
    {
        "make": "Toyota", "model": "RAV4 AWD", "yearRange": "2019-2024",
        "purchasePrice": 25000, "combinedMPG": 30,
        "annualMaintenance": 400, "insuranceAdjustment": 1.0,
        "safetyFeatures": _TSS2_FULL,
        "awdType": "Dynamic Torque Vectoring AWD", "winterCapability": "Good",
        "reliabilityRating": "Excellent", "transmissionType": "8-speed auto",
        "cvtRisk": "None", "notes": "5th gen; TSS 2.0 standard all trims; IIHS Top Safety Pick+",
    },
    # Camry — 8th gen (2018-2024), TSS 2.0 standard
    {
        "make": "Toyota", "model": "Camry", "yearRange": "2015-2017",
        "purchasePrice": 13500, "combinedMPG": 32,
        "annualMaintenance": 380, "insuranceAdjustment": 0.93,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "FWD", "winterCapability": "Fair",
        "reliabilityRating": "Excellent", "transmissionType": "6-speed auto",
        "cvtRisk": "None", "notes": "7th gen; no standard ADAS",
    },
    {
        "make": "Toyota", "model": "Camry", "yearRange": "2018-2024",
        "purchasePrice": 19000, "combinedMPG": 34,
        "annualMaintenance": 380, "insuranceAdjustment": 0.95,
        "safetyFeatures": _TSS2,
        "awdType": "FWD (AWD avail 2020+)", "winterCapability": "Fair",
        "reliabilityRating": "Excellent", "transmissionType": "8-speed auto",
        "cvtRisk": "None", "notes": "TSS 2.0 standard all trims",
    },
    # Corolla — 12th gen (2020-2024), TSS 2.0 standard
    {
        "make": "Toyota", "model": "Corolla", "yearRange": "2015-2019",
        "purchasePrice": 12000, "combinedMPG": 32,
        "annualMaintenance": 370, "insuranceAdjustment": 0.90,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "FWD", "winterCapability": "Fair",
        "reliabilityRating": "Excellent", "transmissionType": "CVT",
        "cvtRisk": "Low — Toyota CVT reliable", "notes": "11th gen; no standard ADAS on base",
    },
    {
        "make": "Toyota", "model": "Corolla", "yearRange": "2020-2024",
        "purchasePrice": 16500, "combinedMPG": 34,
        "annualMaintenance": 370, "insuranceAdjustment": 0.92,
        "safetyFeatures": _TSS2,
        "awdType": "FWD (AWD avail 2023+)", "winterCapability": "Fair",
        "reliabilityRating": "Excellent", "transmissionType": "CVT",
        "cvtRisk": "Low — Toyota CVT reliable", "notes": "12th gen; TSS 2.0 standard",
    },
    # Highlander — 3rd gen (2014-2019), TSS-P standard from 2018
    {
        "make": "Toyota", "model": "Highlander AWD", "yearRange": "2015-2017",
        "purchasePrice": 20000, "combinedMPG": 22,
        "annualMaintenance": 450, "insuranceAdjustment": 1.02,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "On-demand AWD", "winterCapability": "Good",
        "reliabilityRating": "Very Good", "transmissionType": "6-speed auto",
        "cvtRisk": "None", "notes": "3rd gen; no standard ADAS on base",
    },
    {
        "make": "Toyota", "model": "Highlander AWD", "yearRange": "2018-2019",
        "purchasePrice": 25000, "combinedMPG": 23,
        "annualMaintenance": 450, "insuranceAdjustment": 1.02,
        "safetyFeatures": _TSS2,
        "awdType": "On-demand AWD", "winterCapability": "Good",
        "reliabilityRating": "Very Good", "transmissionType": "6-speed auto",
        "cvtRisk": "None", "notes": "3rd gen; TSS-P standard all trims (FCW+AEB+LDA+ACC+Ped)",
    },
    # Highlander — 4th gen (2020-2024), TSS 2.5 standard
    {
        "make": "Toyota", "model": "Highlander AWD", "yearRange": "2020-2024",
        "purchasePrice": 31500, "combinedMPG": 24,
        "annualMaintenance": 450, "insuranceAdjustment": 1.05,
        "safetyFeatures": _TSS2_FULL,
        "awdType": "On-demand AWD", "winterCapability": "Good",
        "reliabilityRating": "Very Good", "transmissionType": "8-speed auto",
        "cvtRisk": "None", "notes": "4th gen; TSS 2.5 standard; 3-row SUV",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  HONDA                                                               ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    # CR-V — 5th gen (2017-2022): Honda Sensing std on EX+, NOT base LX until 2020
    {
        "make": "Honda", "model": "CR-V AWD", "yearRange": "2015-2016",
        "purchasePrice": 16500, "combinedMPG": 29,
        "annualMaintenance": 410, "insuranceAdjustment": 0.98,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "Real-time AWD", "winterCapability": "Good",
        "reliabilityRating": "Very Good", "transmissionType": "CVT",
        "cvtRisk": "Low — Honda CVT reliable", "notes": "4th gen; no standard ADAS",
    },
    {
        "make": "Honda", "model": "CR-V AWD", "yearRange": "2017-2019",
        "purchasePrice": 20500, "combinedMPG": 30,
        "annualMaintenance": 420, "insuranceAdjustment": 1.0,
        "safetyFeatures": _BACKUP_ONLY,  # Honda Sensing NOT std on base LX
        "awdType": "Real-time AWD", "winterCapability": "Good",
        "reliabilityRating": "Very Good", "transmissionType": "CVT",
        "cvtRisk": "Low — Honda CVT reliable",
        "notes": "5th gen; Honda Sensing std on EX+ only, NOT base LX",
    },
    {
        "make": "Honda", "model": "CR-V AWD", "yearRange": "2020-2024",
        "purchasePrice": 24500, "combinedMPG": 30,
        "annualMaintenance": 420, "insuranceAdjustment": 1.0,
        "safetyFeatures": _HONDA_SENSING_FULL,
        "awdType": "Real-time AWD", "winterCapability": "Good",
        "reliabilityRating": "Very Good", "transmissionType": "CVT",
        "cvtRisk": "Low — Honda CVT reliable",
        "notes": "Honda Sensing standard ALL trims from 2020+; turbo 1.5L",
    },
    # Civic — 11th gen (2022-2024): Honda Sensing std all trims
    {
        "make": "Honda", "model": "Civic", "yearRange": "2016-2018",
        "purchasePrice": 13500, "combinedMPG": 35,
        "annualMaintenance": 390, "insuranceAdjustment": 0.93,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "FWD", "winterCapability": "Fair",
        "reliabilityRating": "Very Good", "transmissionType": "CVT",
        "cvtRisk": "Low", "notes": "10th gen; Honda Sensing optional",
    },
    {
        "make": "Honda", "model": "Civic", "yearRange": "2019-2021",
        "purchasePrice": 17000, "combinedMPG": 36,
        "annualMaintenance": 390, "insuranceAdjustment": 0.93,
        "safetyFeatures": _HONDA_SENSING,
        "awdType": "FWD", "winterCapability": "Fair",
        "reliabilityRating": "Very Good", "transmissionType": "CVT",
        "cvtRisk": "Low", "notes": "10th gen facelift; Honda Sensing std from 2019",
    },
    {
        "make": "Honda", "model": "Civic", "yearRange": "2022-2024",
        "purchasePrice": 20500, "combinedMPG": 36,
        "annualMaintenance": 390, "insuranceAdjustment": 0.95,
        "safetyFeatures": _HONDA_SENSING,
        "awdType": "FWD", "winterCapability": "Fair",
        "reliabilityRating": "Excellent", "transmissionType": "CVT",
        "cvtRisk": "Low", "notes": "11th gen; Honda Sensing std all trims",
    },
    # Accord — 10th gen (2018-2022): Honda Sensing std all trims
    {
        "make": "Honda", "model": "Accord", "yearRange": "2018-2022",
        "purchasePrice": 20500, "combinedMPG": 33,
        "annualMaintenance": 400, "insuranceAdjustment": 0.95,
        "safetyFeatures": _HONDA_SENSING,
        "awdType": "FWD", "winterCapability": "Fair",
        "reliabilityRating": "Excellent", "transmissionType": "CVT / 10-speed auto",
        "cvtRisk": "Low", "notes": "10th gen; Honda Sensing standard all trims 2018+",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  MAZDA                                                               ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "Mazda", "model": "CX-5 AWD", "yearRange": "2017",
        "purchasePrice": 16000, "combinedMPG": 27,
        "annualMaintenance": 420, "insuranceAdjustment": 0.96,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "i-ACTIV AWD", "winterCapability": "Good",
        "reliabilityRating": "Very Good", "transmissionType": "6-speed auto",
        "cvtRisk": "None — traditional auto",
        "notes": "2nd gen first year; i-Activsense NOT standard on base Sport",
    },
    {
        "make": "Mazda", "model": "CX-5 AWD", "yearRange": "2018-2024",
        "purchasePrice": 21000, "combinedMPG": 28,
        "annualMaintenance": 420, "insuranceAdjustment": 0.98,
        "safetyFeatures": _MAZDA_IACT,
        "awdType": "i-ACTIV AWD", "winterCapability": "Good",
        "reliabilityRating": "Very Good", "transmissionType": "6-speed auto",
        "cvtRisk": "None — traditional auto",
        "notes": "i-Activsense standard all trims from 2018; fun to drive",
    },
    {
        "make": "Mazda", "model": "Mazda3", "yearRange": "2015-2018",
        "purchasePrice": 12500, "combinedMPG": 33,
        "annualMaintenance": 400, "insuranceAdjustment": 0.93,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "FWD", "winterCapability": "Fair",
        "reliabilityRating": "Very Good", "transmissionType": "6-speed auto",
        "cvtRisk": "None", "notes": "3rd gen; ADAS optional only",
    },
    {
        "make": "Mazda", "model": "Mazda3", "yearRange": "2019-2024",
        "purchasePrice": 18500, "combinedMPG": 31,
        "annualMaintenance": 400, "insuranceAdjustment": 0.95,
        "safetyFeatures": _MAZDA_IACT_LKA,
        "awdType": "FWD (AWD avail)", "winterCapability": "Fair",
        "reliabilityRating": "Very Good", "transmissionType": "6-speed auto",
        "cvtRisk": "None", "notes": "4th gen; i-Activsense standard all trims",
    },
    {
        "make": "Mazda", "model": "CX-30 AWD", "yearRange": "2020-2024",
        "purchasePrice": 20500, "combinedMPG": 28,
        "annualMaintenance": 420, "insuranceAdjustment": 0.96,
        "safetyFeatures": _MAZDA_IACT_LKA,
        "awdType": "i-ACTIV AWD", "winterCapability": "Good",
        "reliabilityRating": "Very Good", "transmissionType": "6-speed auto",
        "cvtRisk": "None", "notes": "i-Activsense standard; subcompact crossover",
    },
    {
        "make": "Mazda", "model": "CX-50 AWD", "yearRange": "2023-2024",
        "purchasePrice": 27000, "combinedMPG": 28,
        "annualMaintenance": 430, "insuranceAdjustment": 0.98,
        "safetyFeatures": _MAZDA_IACT_LKA,
        "awdType": "i-ACTIV AWD", "winterCapability": "Good",
        "reliabilityRating": "Good", "transmissionType": "6-speed auto",
        "cvtRisk": "None", "notes": "New model; standard AWD; rugged styling",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  SUBARU                                                              ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    # Forester — EyeSight NOT std on base until 2019
    {
        "make": "Subaru", "model": "Forester", "yearRange": "2015-2018",
        "purchasePrice": 15000, "combinedMPG": 28,
        "annualMaintenance": 440, "insuranceAdjustment": 0.97,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "Symmetrical AWD", "winterCapability": "Excellent",
        "reliabilityRating": "Good", "transmissionType": "CVT (Lineartronic)",
        "cvtRisk": "Moderate — older Subaru CVT", "notes": "4th gen; EyeSight optional on higher trims",
    },
    {
        "make": "Subaru", "model": "Forester", "yearRange": "2019-2024",
        "purchasePrice": 22500, "combinedMPG": 29,
        "annualMaintenance": 450, "insuranceAdjustment": 1.0,
        "safetyFeatures": _EYESIGHT_FULL,
        "awdType": "Symmetrical AWD", "winterCapability": "Excellent",
        "reliabilityRating": "Good", "transmissionType": "CVT (Lineartronic)",
        "cvtRisk": "Moderate — improved post-2018",
        "notes": "5th gen; EyeSight standard ALL trims; IIHS Top Safety Pick+",
    },
    # Outback — EyeSight NOT std on base until 2020
    {
        "make": "Subaru", "model": "Outback", "yearRange": "2015-2019",
        "purchasePrice": 16000, "combinedMPG": 28,
        "annualMaintenance": 450, "insuranceAdjustment": 0.98,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "Symmetrical AWD", "winterCapability": "Excellent",
        "reliabilityRating": "Good", "transmissionType": "CVT (Lineartronic)",
        "cvtRisk": "Moderate", "notes": "5th gen; EyeSight optional on Premium+, NOT base",
    },
    {
        "make": "Subaru", "model": "Outback", "yearRange": "2020-2024",
        "purchasePrice": 24500, "combinedMPG": 29,
        "annualMaintenance": 460, "insuranceAdjustment": 1.0,
        "safetyFeatures": _EYESIGHT_FULL,
        "awdType": "Symmetrical AWD", "winterCapability": "Excellent",
        "reliabilityRating": "Good", "transmissionType": "CVT (Lineartronic)",
        "cvtRisk": "Moderate — improved", "notes": "6th gen; EyeSight standard ALL trims",
    },
    # Crosstrek — EyeSight NOT std until 2021
    {
        "make": "Subaru", "model": "Crosstrek", "yearRange": "2018-2020",
        "purchasePrice": 18500, "combinedMPG": 29,
        "annualMaintenance": 430, "insuranceAdjustment": 0.97,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "Symmetrical AWD", "winterCapability": "Excellent",
        "reliabilityRating": "Good", "transmissionType": "CVT (Lineartronic)",
        "cvtRisk": "Moderate", "notes": "2nd gen; EyeSight only on Limited/higher",
    },
    {
        "make": "Subaru", "model": "Crosstrek", "yearRange": "2021-2024",
        "purchasePrice": 22500, "combinedMPG": 29,
        "annualMaintenance": 430, "insuranceAdjustment": 0.98,
        "safetyFeatures": _EYESIGHT_FULL,
        "awdType": "Symmetrical AWD", "winterCapability": "Excellent",
        "reliabilityRating": "Good", "transmissionType": "CVT (Lineartronic)",
        "cvtRisk": "Moderate — improved", "notes": "EyeSight standard ALL trims from 2021",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  HYUNDAI                                                             ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    # Tucson — SmartSense NOT std on base until 2022 (4th gen)
    {
        "make": "Hyundai", "model": "Tucson AWD", "yearRange": "2016-2021",
        "purchasePrice": 16500, "combinedMPG": 26,
        "annualMaintenance": 420, "insuranceAdjustment": 0.93,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "HTRAC AWD", "winterCapability": "Good",
        "reliabilityRating": "Good", "transmissionType": "6-speed auto",
        "cvtRisk": "None", "notes": "3rd gen; SmartSense optional on higher trims only",
    },
    {
        "make": "Hyundai", "model": "Tucson AWD", "yearRange": "2022-2024",
        "purchasePrice": 22000, "combinedMPG": 29,
        "annualMaintenance": 430, "insuranceAdjustment": 0.95,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "bsw", "rcta", "backup_cam"],
        "awdType": "HTRAC AWD", "winterCapability": "Good",
        "reliabilityRating": "Good", "transmissionType": "8-speed auto",
        "cvtRisk": "None", "notes": "4th gen; SmartSense standard all trims",
    },
    # Santa Fe — SmartSense (FCW+AEB+LDW+LKA) standard from 2021 facelift
    {
        "make": "Hyundai", "model": "Santa Fe AWD", "yearRange": "2019-2020",
        "purchasePrice": 16500, "combinedMPG": 25,
        "annualMaintenance": 440, "insuranceAdjustment": 0.97,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "HTRAC AWD", "winterCapability": "Good",
        "reliabilityRating": "Good", "transmissionType": "8-speed auto",
        "cvtRisk": "None", "notes": "SmartSense optional only; 10yr/100k warranty",
    },
    {
        "make": "Hyundai", "model": "Santa Fe AWD", "yearRange": "2021-2024",
        "purchasePrice": 24000, "combinedMPG": 27,
        "annualMaintenance": 440, "insuranceAdjustment": 0.98,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "bsw", "rcta", "backup_cam"],
        "awdType": "HTRAC AWD", "winterCapability": "Good",
        "reliabilityRating": "Good", "transmissionType": "8-speed DCT",
        "cvtRisk": "None", "notes": "SmartSense standard all trims from 2021 facelift; 2-row redesign 2024",
    },
    # Elantra
    {
        "make": "Hyundai", "model": "Elantra", "yearRange": "2021-2024",
        "purchasePrice": 16000, "combinedMPG": 37,
        "annualMaintenance": 400, "insuranceAdjustment": 0.90,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "backup_cam"],
        "awdType": "FWD", "winterCapability": "Fair",
        "reliabilityRating": "Good", "transmissionType": "CVT (IVT)",
        "cvtRisk": "Low", "notes": "7th gen; SmartSense standard all trims",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  KIA                                                                 ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "Kia", "model": "Sportage AWD", "yearRange": "2017-2022",
        "purchasePrice": 16500, "combinedMPG": 25,
        "annualMaintenance": 420, "insuranceAdjustment": 0.93,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "Dynamax AWD", "winterCapability": "Good",
        "reliabilityRating": "Good", "transmissionType": "6-speed auto",
        "cvtRisk": "None", "notes": "4th gen; Drive Wise optional on higher trims",
    },
    {
        "make": "Kia", "model": "Sportage AWD", "yearRange": "2023-2024",
        "purchasePrice": 25500, "combinedMPG": 29,
        "annualMaintenance": 430, "insuranceAdjustment": 0.95,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "bsw", "rcta", "backup_cam"],
        "awdType": "Dynamax AWD", "winterCapability": "Good",
        "reliabilityRating": "Good", "transmissionType": "8-speed auto",
        "cvtRisk": "None", "notes": "5th gen; Drive Wise standard all trims",
    },
    {
        "make": "Kia", "model": "Seltos AWD", "yearRange": "2021-2024",
        "purchasePrice": 20000, "combinedMPG": 29,
        "annualMaintenance": 410, "insuranceAdjustment": 0.92,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "backup_cam"],
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Good", "transmissionType": "CVT (IVT)",
        "cvtRisk": "Low", "notes": "Drive Wise standard; subcompact crossover",
    },
    {
        "make": "Kia", "model": "Forte", "yearRange": "2022-2024",
        "purchasePrice": 15500, "combinedMPG": 35,
        "annualMaintenance": 390, "insuranceAdjustment": 0.88,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "backup_cam"],
        "awdType": "FWD", "winterCapability": "Fair",
        "reliabilityRating": "Good", "transmissionType": "CVT (IVT)",
        "cvtRisk": "Low", "notes": "Drive Wise standard from 2022; value sedan",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  FORD                                                                ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "Ford", "model": "Escape AWD", "yearRange": "2017-2019",
        "purchasePrice": 13500, "combinedMPG": 26,
        "annualMaintenance": 500, "insuranceAdjustment": 0.98,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "Intelligent AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "6-speed auto",
        "cvtRisk": "None", "notes": "3rd gen; ADAS optional only",
    },
    {
        "make": "Ford", "model": "Escape AWD", "yearRange": "2020-2024",
        "purchasePrice": 20000, "combinedMPG": 30,
        "annualMaintenance": 500, "insuranceAdjustment": 1.0,
        "safetyFeatures": ["fcw", "aeb", "bsw", "lka", "backup_cam"],
        "awdType": "Intelligent AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "8-speed auto",
        "cvtRisk": "None", "notes": "4th gen; Co-Pilot360 standard (FCW+AEB+BSW+LKA)",
    },
    {
        "make": "Ford", "model": "Explorer AWD", "yearRange": "2016-2019",
        "purchasePrice": 17500, "combinedMPG": 22,
        "annualMaintenance": 550, "insuranceAdjustment": 1.02,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "Intelligent 4WD", "winterCapability": "Good",
        "reliabilityRating": "Below Average", "transmissionType": "6-speed auto",
        "cvtRisk": "None", "notes": "5th gen; ADAS optional",
    },
    {
        "make": "Ford", "model": "Explorer AWD", "yearRange": "2020-2024",
        "purchasePrice": 27000, "combinedMPG": 24,
        "annualMaintenance": 550, "insuranceAdjustment": 1.05,
        "safetyFeatures": ["fcw", "aeb", "bsw", "lka", "backup_cam"],
        "awdType": "Intelligent 4WD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "10-speed auto",
        "cvtRisk": "None", "notes": "6th gen; Co-Pilot360 standard; 3-row",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  CHEVROLET                                                           ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "Chevrolet", "model": "Equinox AWD", "yearRange": "2018-2021",
        "purchasePrice": 15500, "combinedMPG": 28,
        "annualMaintenance": 480, "insuranceAdjustment": 0.95,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "6-speed auto / 9-speed auto",
        "cvtRisk": "None", "notes": "3rd gen; AEB optional on higher trims",
    },
    {
        "make": "Chevrolet", "model": "Equinox AWD", "yearRange": "2022-2024",
        "purchasePrice": 21000, "combinedMPG": 28,
        "annualMaintenance": 490, "insuranceAdjustment": 0.97,
        "safetyFeatures": ["fcw", "aeb", "backup_cam"],
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "6-speed auto",
        "cvtRisk": "None", "notes": "AEB standard from 2022; Chevy Safety Assist",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  NISSAN                                                              ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "Nissan", "model": "Rogue AWD", "yearRange": "2017-2020",
        "purchasePrice": 15000, "combinedMPG": 29,
        "annualMaintenance": 470, "insuranceAdjustment": 0.96,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "Intuitive AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "CVT (Xtronic)",
        "cvtRisk": "Elevated — Nissan CVT warranty concerns",
        "notes": "T32; Safety Shield 360 NOT standard on base",
    },
    {
        "make": "Nissan", "model": "Rogue AWD", "yearRange": "2021-2024",
        "purchasePrice": 22000, "combinedMPG": 33,
        "annualMaintenance": 470, "insuranceAdjustment": 0.98,
        "safetyFeatures": ["fcw", "aeb", "ldw", "bsw", "rcta", "backup_cam", "rear_aeb"],
        "awdType": "Intelligent AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "CVT (Xtronic)",
        "cvtRisk": "Moderate — improved CVT",
        "notes": "T33; Safety Shield 360 standard all trims",
    },
    {
        "make": "Nissan", "model": "Sentra", "yearRange": "2021-2024",
        "purchasePrice": 15500, "combinedMPG": 33,
        "annualMaintenance": 430, "insuranceAdjustment": 0.88,
        "safetyFeatures": ["fcw", "aeb", "ldw", "bsw", "rcta", "backup_cam", "rear_aeb"],
        "awdType": "FWD", "winterCapability": "Fair",
        "reliabilityRating": "Average", "transmissionType": "CVT (Xtronic)",
        "cvtRisk": "Moderate",
        "notes": "Safety Shield 360 standard all trims from 2021",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  VOLKSWAGEN                                                          ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "Volkswagen", "model": "Tiguan AWD", "yearRange": "2018-2021",
        "purchasePrice": 16500, "combinedMPG": 25,
        "annualMaintenance": 550, "insuranceAdjustment": 1.03,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "4MOTION AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "8-speed auto",
        "cvtRisk": "None", "notes": "2nd gen; AEB NOT standard on base S trim",
    },
    {
        "make": "Volkswagen", "model": "Tiguan AWD", "yearRange": "2022-2024",
        "purchasePrice": 23000, "combinedMPG": 25,
        "annualMaintenance": 550, "insuranceAdjustment": 1.05,
        "safetyFeatures": ["fcw", "aeb", "ldw", "backup_cam"],
        "awdType": "4MOTION AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "8-speed auto",
        "cvtRisk": "None", "notes": "AEB standard from 2022; IQ.DRIVE",
    },
    {
        "make": "Volkswagen", "model": "Jetta", "yearRange": "2019-2021",
        "purchasePrice": 14000, "combinedMPG": 34,
        "annualMaintenance": 520, "insuranceAdjustment": 0.95,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "FWD", "winterCapability": "Fair",
        "reliabilityRating": "Average", "transmissionType": "8-speed auto",
        "cvtRisk": "None", "notes": "7th gen; AEB optional only",
    },
    {
        "make": "Volkswagen", "model": "Jetta", "yearRange": "2022-2024",
        "purchasePrice": 18000, "combinedMPG": 34,
        "annualMaintenance": 520, "insuranceAdjustment": 0.97,
        "safetyFeatures": ["fcw", "aeb", "ldw", "backup_cam"],
        "awdType": "FWD", "winterCapability": "Fair",
        "reliabilityRating": "Average", "transmissionType": "8-speed auto",
        "cvtRisk": "None", "notes": "AEB standard from 2022; IQ.DRIVE",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  VOLVO  — City Safety (FCW+AEB+Ped) standard ALL models 2014+       ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    # --- Pre-City-Safety era (2007-2013): no standard ADAS on base trims ---
    # XC90 1st gen (2003-2014)
    {
        "make": "Volvo", "model": "XC90 AWD", "yearRange": "2007-2014",
        "purchasePrice": 6500, "combinedMPG": 18,
        "annualMaintenance": 900, "insuranceAdjustment": 1.05,
        "safetyFeatures": [],
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Below Average", "transmissionType": "6-speed auto",
        "cvtRisk": "None",
        "notes": "1st gen; no standard ADAS; known for T6 engine reliability issues; 7-seat",
    },
    # XC70 2007-2013 (pre-City Safety)
    {
        "make": "Volvo", "model": "XC70 AWD", "yearRange": "2007-2013",
        "purchasePrice": 6000, "combinedMPG": 20,
        "annualMaintenance": 850, "insuranceAdjustment": 1.02,
        "safetyFeatures": [],
        "awdType": "AWD", "winterCapability": "Excellent",
        "reliabilityRating": "Average", "transmissionType": "6-speed auto",
        "cvtRisk": "None",
        "notes": "Pre-City Safety; raised wagon with 8.3in ground clearance; great winter car; no ADAS",
    },
    # V70 2008-2016 (wagon, same platform as XC70 but lower ride)
    {
        "make": "Volvo", "model": "V70", "yearRange": "2008-2013",
        "purchasePrice": 5000, "combinedMPG": 22,
        "annualMaintenance": 800, "insuranceAdjustment": 1.00,
        "safetyFeatures": [],
        "awdType": "FWD (AWD avail)", "winterCapability": "Fair",
        "reliabilityRating": "Average", "transmissionType": "6-speed auto",
        "cvtRisk": "None",
        "notes": "Pre-City Safety; standard wagon; no ADAS; solid structure",
    },
    {
        "make": "Volvo", "model": "V70", "yearRange": "2014-2016",
        "purchasePrice": 8000, "combinedMPG": 22,
        "annualMaintenance": 780, "insuranceAdjustment": 1.00,
        "safetyFeatures": _VOLVO_CITY,
        "awdType": "FWD (AWD avail)", "winterCapability": "Fair",
        "reliabilityRating": "Average", "transmissionType": "6-speed auto",
        "cvtRisk": "None",
        "notes": "City Safety std (FCW+AEB+Ped) from 2014; wagon; ACC/LKA optional",
    },
    # XC60 1st gen (2009-2017) — City Safety (low-speed AEB ≤19mph) standard from launch
    {
        "make": "Volvo", "model": "XC60 AWD", "yearRange": "2009-2013",
        "purchasePrice": 7000, "combinedMPG": 20,
        "annualMaintenance": 780, "insuranceAdjustment": 1.05,
        "safetyFeatures": ["fcw", "aeb"],
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "6-speed auto",
        "cvtRisk": "None",
        "notes": "1st gen; City Safety std from 2009 (low-speed AEB ≤19mph); no ped detect until 2014",
    },
    # S60 2nd gen (2011-2018) — City Safety std 2014+
    {
        "make": "Volvo", "model": "S60", "yearRange": "2011-2013",
        "purchasePrice": 5500, "combinedMPG": 26,
        "annualMaintenance": 720, "insuranceAdjustment": 1.00,
        "safetyFeatures": [],
        "awdType": "FWD (AWD avail)", "winterCapability": "Fair",
        "reliabilityRating": "Average", "transmissionType": "6-speed auto",
        "cvtRisk": "None",
        "notes": "2nd gen; pre-City Safety standard; no base-trim ADAS",
    },
    {
        "make": "Volvo", "model": "S60", "yearRange": "2014-2018",
        "purchasePrice": 9000, "combinedMPG": 27,
        "annualMaintenance": 700, "insuranceAdjustment": 1.02,
        "safetyFeatures": _VOLVO_CITY,
        "awdType": "FWD (AWD avail)", "winterCapability": "Fair",
        "reliabilityRating": "Average", "transmissionType": "6-speed auto",
        "cvtRisk": "None",
        "notes": "2nd gen; City Safety std (FCW+AEB+Ped) from 2014; ACC/LKA optional",
    },
    # S80 (2007-2016) — Volvo's flagship sedan
    {
        "make": "Volvo", "model": "S80", "yearRange": "2007-2013",
        "purchasePrice": 5000, "combinedMPG": 22,
        "annualMaintenance": 850, "insuranceAdjustment": 1.02,
        "safetyFeatures": [],
        "awdType": "FWD (AWD avail)", "winterCapability": "Fair",
        "reliabilityRating": "Below Average", "transmissionType": "6-speed auto",
        "cvtRisk": "None",
        "notes": "Pre-City Safety; flagship sedan; no ADAS; T6 engine issues common",
    },
    {
        "make": "Volvo", "model": "S80", "yearRange": "2014-2016",
        "purchasePrice": 9500, "combinedMPG": 23,
        "annualMaintenance": 800, "insuranceAdjustment": 1.02,
        "safetyFeatures": _VOLVO_CITY,
        "awdType": "FWD (AWD avail)", "winterCapability": "Fair",
        "reliabilityRating": "Average", "transmissionType": "6-speed auto",
        "cvtRisk": "None",
        "notes": "City Safety std from 2014; flagship sedan; ACC/LKA optional",
    },
    # --- City Safety era (2014+) and newer platforms ---
    {
        "make": "Volvo", "model": "XC40 AWD", "yearRange": "2019-2024",
        "purchasePrice": 24000, "combinedMPG": 28,
        "annualMaintenance": 700, "insuranceAdjustment": 1.08,
        "safetyFeatures": _VOLVO_FULL,
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "8-speed auto",
        "cvtRisk": "None",
        "notes": "City Safety std (FCW+AEB+Ped); Pilot Assist (ACC+LKA) std",
    },
    {
        "make": "Volvo", "model": "XC60 AWD", "yearRange": "2015-2017",
        "purchasePrice": 11500, "combinedMPG": 22,
        "annualMaintenance": 720, "insuranceAdjustment": 1.08,
        "safetyFeatures": _VOLVO_CITY,
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "6-speed auto",
        "cvtRisk": "None",
        "notes": "1st gen; City Safety std (FCW+AEB+Ped); ACC/LKA optional",
    },
    {
        "make": "Volvo", "model": "XC60 AWD", "yearRange": "2018-2024",
        "purchasePrice": 26500, "combinedMPG": 27,
        "annualMaintenance": 730, "insuranceAdjustment": 1.10,
        "safetyFeatures": _VOLVO_FULL,
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "8-speed auto",
        "cvtRisk": "None",
        "notes": "2nd gen; City Safety + Pilot Assist (ACC+LKA) standard all trims",
    },
    {
        "make": "Volvo", "model": "XC90 AWD", "yearRange": "2016-2024",
        "purchasePrice": 27000, "combinedMPG": 25,
        "annualMaintenance": 780, "insuranceAdjustment": 1.12,
        "safetyFeatures": _VOLVO_FULL,
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "8-speed auto",
        "cvtRisk": "None",
        "notes": "2nd gen; City Safety + Pilot Assist standard; 3-row luxury",
    },
    {
        "make": "Volvo", "model": "S60", "yearRange": "2019-2024",
        "purchasePrice": 22000, "combinedMPG": 30,
        "annualMaintenance": 680, "insuranceAdjustment": 1.05,
        "safetyFeatures": _VOLVO_FULL,
        "awdType": "FWD (AWD avail)", "winterCapability": "Fair",
        "reliabilityRating": "Average", "transmissionType": "8-speed auto",
        "cvtRisk": "None",
        "notes": "3rd gen; City Safety + Pilot Assist standard",
    },
    # XC70 — discontinued after 2016, replaced by V90 Cross Country
    {
        "make": "Volvo", "model": "XC70 AWD", "yearRange": "2014-2016",
        "purchasePrice": 11000, "combinedMPG": 22,
        "annualMaintenance": 740, "insuranceAdjustment": 1.05,
        "safetyFeatures": _VOLVO_CITY,
        "awdType": "AWD", "winterCapability": "Excellent",
        "reliabilityRating": "Average", "transmissionType": "6-speed auto",
        "cvtRisk": "None",
        "notes": "City Safety std (FCW+AEB+Ped) from 2014; wagon with 8.3in ground clearance; great winter car",
    },
    # V60 Cross Country — raised wagon, successor spirit to XC70
    {
        "make": "Volvo", "model": "V60 Cross Country AWD", "yearRange": "2015-2018",
        "purchasePrice": 14000, "combinedMPG": 25,
        "annualMaintenance": 710, "insuranceAdjustment": 1.05,
        "safetyFeatures": _VOLVO_CITY,
        "awdType": "AWD", "winterCapability": "Very Good",
        "reliabilityRating": "Average", "transmissionType": "6-speed auto",
        "cvtRisk": "None",
        "notes": "1st gen; City Safety std; raised wagon; ACC/LKA optional",
    },
    {
        "make": "Volvo", "model": "V60 Cross Country AWD", "yearRange": "2019-2024",
        "purchasePrice": 27000, "combinedMPG": 28,
        "annualMaintenance": 720, "insuranceAdjustment": 1.08,
        "safetyFeatures": _VOLVO_FULL,
        "awdType": "AWD", "winterCapability": "Very Good",
        "reliabilityRating": "Average", "transmissionType": "8-speed auto",
        "cvtRisk": "None",
        "notes": "2nd gen; City Safety + Pilot Assist standard; spiritual successor to XC70",
    },
    # V90 Cross Country — full-size raised wagon
    {
        "make": "Volvo", "model": "V90 Cross Country AWD", "yearRange": "2017-2024",
        "purchasePrice": 16500, "combinedMPG": 27,
        "annualMaintenance": 760, "insuranceAdjustment": 1.10,
        "safetyFeatures": _VOLVO_FULL,
        "awdType": "AWD", "winterCapability": "Very Good",
        "reliabilityRating": "Average", "transmissionType": "8-speed auto",
        "cvtRisk": "None",
        "notes": "Direct XC70 replacement; City Safety + Pilot Assist standard; T6 turbo",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  BMW  — Active Guard (FCW+low-speed AEB) std 2018+;                  ║
    # ║        full Driving Assistant (LDW+LKA+Ped) std ~2022+              ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "BMW", "model": "X3 xDrive30i", "yearRange": "2018-2021",
        "purchasePrice": 20500, "combinedMPG": 27,
        "annualMaintenance": 750, "insuranceAdjustment": 1.15,
        "safetyFeatures": ["fcw", "aeb", "backup_cam"],
        "awdType": "xDrive AWD", "winterCapability": "Good",
        "reliabilityRating": "Below Average", "transmissionType": "8-speed auto (ZF)",
        "cvtRisk": "None", "notes": "G01; Active Guard std (FCW+AEB low-speed); full ADAS optional pkg",
    },
    {
        "make": "BMW", "model": "X3 xDrive30i", "yearRange": "2022-2024",
        "purchasePrice": 32000, "combinedMPG": 27,
        "annualMaintenance": 750, "insuranceAdjustment": 1.15,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "backup_cam", "ped_detect"],
        "awdType": "xDrive AWD", "winterCapability": "Good",
        "reliabilityRating": "Below Average", "transmissionType": "8-speed auto (ZF)",
        "cvtRisk": "None", "notes": "G01 LCI; full Driving Assistant standard",
    },
    {
        "make": "BMW", "model": "3 Series", "yearRange": "2019-2021",
        "purchasePrice": 22000, "combinedMPG": 30,
        "annualMaintenance": 730, "insuranceAdjustment": 1.12,
        "safetyFeatures": ["fcw", "aeb", "backup_cam"],
        "awdType": "RWD (xDrive avail)", "winterCapability": "Fair (RWD)",
        "reliabilityRating": "Below Average", "transmissionType": "8-speed auto (ZF)",
        "cvtRisk": "None", "notes": "G20; Active Guard std (FCW+AEB low-speed); full ADAS optional pkg",
    },
    {
        "make": "BMW", "model": "3 Series", "yearRange": "2022-2024",
        "purchasePrice": 30500, "combinedMPG": 30,
        "annualMaintenance": 730, "insuranceAdjustment": 1.15,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "backup_cam", "ped_detect"],
        "awdType": "RWD (xDrive avail)", "winterCapability": "Fair (RWD)",
        "reliabilityRating": "Below Average", "transmissionType": "8-speed auto (ZF)",
        "cvtRisk": "None", "notes": "G20 LCI; full Driving Assistant standard",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  MERCEDES-BENZ  — Active Brake Assist (AEB) std from ~2016;          ║
    # ║                   full ADAS (LDW+LKA+BSW+Ped) std ~2021+           ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "Mercedes-Benz", "model": "GLC 300 4MATIC", "yearRange": "2016-2020",
        "purchasePrice": 18500, "combinedMPG": 25,
        "annualMaintenance": 800, "insuranceAdjustment": 1.15,
        "safetyFeatures": ["fcw", "aeb", "backup_cam"],
        "awdType": "4MATIC AWD", "winterCapability": "Good",
        "reliabilityRating": "Below Average", "transmissionType": "9-speed auto",
        "cvtRisk": "None", "notes": "X253; Active Brake Assist (AEB) std; full ADAS optional pkg",
    },
    {
        "make": "Mercedes-Benz", "model": "GLC 300 4MATIC", "yearRange": "2021-2024",
        "purchasePrice": 31000, "combinedMPG": 27,
        "annualMaintenance": 830, "insuranceAdjustment": 1.18,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "bsw", "backup_cam", "ped_detect"],
        "awdType": "4MATIC AWD", "winterCapability": "Good",
        "reliabilityRating": "Below Average", "transmissionType": "9-speed auto",
        "cvtRisk": "None", "notes": "AEB + Active Brake Assist standard",
    },
    {
        "make": "Mercedes-Benz", "model": "C-Class", "yearRange": "2022-2024",
        "purchasePrice": 30000, "combinedMPG": 30,
        "annualMaintenance": 790, "insuranceAdjustment": 1.15,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "bsw", "backup_cam", "ped_detect"],
        "awdType": "RWD (4MATIC avail)", "winterCapability": "Fair",
        "reliabilityRating": "Below Average", "transmissionType": "9-speed auto",
        "cvtRisk": "None", "notes": "W206; Active Brake Assist standard",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  AUDI  — pre-sense (AEB) standard ~2018+ on Q5/A4                   ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "Audi", "model": "Q5 quattro", "yearRange": "2018-2024",
        "purchasePrice": 24000, "combinedMPG": 26,
        "annualMaintenance": 780, "insuranceAdjustment": 1.12,
        "safetyFeatures": ["fcw", "aeb", "backup_cam", "ped_detect"],
        "awdType": "quattro AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "7-speed dual-clutch",
        "cvtRisk": "None",
        "notes": "FY; Audi pre-sense city (AEB) standard; ACC/LKA optional",
    },
    {
        "make": "Audi", "model": "A4 quattro", "yearRange": "2017-2024",
        "purchasePrice": 22000, "combinedMPG": 29,
        "annualMaintenance": 760, "insuranceAdjustment": 1.10,
        "safetyFeatures": ["fcw", "aeb", "backup_cam", "ped_detect"],
        "awdType": "quattro AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "7-speed dual-clutch",
        "cvtRisk": "None",
        "notes": "B9; pre-sense city standard; other ADAS optional",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  LEXUS  — Lexus Safety System+ mirrors Toyota TSS timeline          ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "Lexus", "model": "RX 350 AWD", "yearRange": "2016-2019",
        "purchasePrice": 27000, "combinedMPG": 23,
        "annualMaintenance": 500, "insuranceAdjustment": 1.05,
        "safetyFeatures": _TSS2,  # LSS+ standard from 2016 on RX
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Excellent", "transmissionType": "8-speed auto",
        "cvtRisk": "None", "notes": "4th gen; LSS+ standard (FCW+AEB+LDW+ACC)",
    },
    {
        "make": "Lexus", "model": "RX 350 AWD", "yearRange": "2020-2024",
        "purchasePrice": 41000, "combinedMPG": 25,
        "annualMaintenance": 510, "insuranceAdjustment": 1.08,
        "safetyFeatures": _TSS2_FULL,
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Excellent", "transmissionType": "8-speed auto",
        "cvtRisk": "None", "notes": "LSS+ 2.0/3.0 standard; BSW added",
    },
    {
        "make": "Lexus", "model": "NX 350 AWD", "yearRange": "2022-2024",
        "purchasePrice": 35000, "combinedMPG": 28,
        "annualMaintenance": 490, "insuranceAdjustment": 1.05,
        "safetyFeatures": _TSS2_FULL,
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Very Good", "transmissionType": "8-speed auto",
        "cvtRisk": "None", "notes": "2nd gen; LSS+ 3.0 standard all trims",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  ACURA                                                               ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "Acura", "model": "RDX AWD", "yearRange": "2019-2024",
        "purchasePrice": 27500, "combinedMPG": 25,
        "annualMaintenance": 520, "insuranceAdjustment": 1.05,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "backup_cam", "acc"],
        "awdType": "SH-AWD", "winterCapability": "Good",
        "reliabilityRating": "Very Good", "transmissionType": "10-speed auto",
        "cvtRisk": "None", "notes": "3rd gen; AcuraWatch standard all trims",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  JEEP                                                                ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "Jeep", "model": "Cherokee 4x4", "yearRange": "2019-2021",
        "purchasePrice": 16000, "combinedMPG": 25,
        "annualMaintenance": 520, "insuranceAdjustment": 1.0,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "Active Drive Lock 4x4", "winterCapability": "Very Good",
        "reliabilityRating": "Below Average", "transmissionType": "9-speed auto",
        "cvtRisk": "None", "notes": "KL facelift; ADAS optional only",
    },
    {
        "make": "Jeep", "model": "Cherokee 4x4", "yearRange": "2022-2023",
        "purchasePrice": 20500, "combinedMPG": 26,
        "annualMaintenance": 530, "insuranceAdjustment": 1.02,
        "safetyFeatures": ["fcw", "aeb", "backup_cam"],
        "awdType": "Active Drive Lock 4x4", "winterCapability": "Very Good",
        "reliabilityRating": "Below Average", "transmissionType": "9-speed auto",
        "cvtRisk": "None", "notes": "KL final years; AEB standard from 2022",
    },
    {
        "make": "Jeep", "model": "Grand Cherokee 4x4", "yearRange": "2022-2024",
        "purchasePrice": 33000, "combinedMPG": 23,
        "annualMaintenance": 560, "insuranceAdjustment": 1.08,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "bsw", "rcta", "backup_cam", "ped_detect"],
        "awdType": "Quadra-Trac II 4x4", "winterCapability": "Excellent",
        "reliabilityRating": "Average", "transmissionType": "8-speed auto (ZF)",
        "cvtRisk": "None", "notes": "WL; full ADAS suite standard",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  GMC                                                                 ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "GMC", "model": "Terrain AWD", "yearRange": "2018-2021",
        "purchasePrice": 16000, "combinedMPG": 28,
        "annualMaintenance": 490, "insuranceAdjustment": 0.97,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "9-speed auto",
        "cvtRisk": "None", "notes": "2nd gen; AEB optional",
    },
    {
        "make": "GMC", "model": "Terrain AWD", "yearRange": "2022-2024",
        "purchasePrice": 22000, "combinedMPG": 28,
        "annualMaintenance": 500, "insuranceAdjustment": 0.98,
        "safetyFeatures": ["fcw", "aeb", "backup_cam"],
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "9-speed auto",
        "cvtRisk": "None", "notes": "AEB standard from 2022; GM Safety features",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  DODGE                                                               ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "Dodge", "model": "Durango AWD", "yearRange": "2016-2020",
        "purchasePrice": 19000, "combinedMPG": 19,
        "annualMaintenance": 540, "insuranceAdjustment": 1.05,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Below Average", "transmissionType": "8-speed auto (ZF)",
        "cvtRisk": "None",
        "notes": "3rd gen; AEB NOT standard on base; optional higher trims only",
    },
    {
        "make": "Dodge", "model": "Durango AWD", "yearRange": "2021-2024",
        "purchasePrice": 27000, "combinedMPG": 19,
        "annualMaintenance": 540, "insuranceAdjustment": 1.05,
        "safetyFeatures": ["fcw", "aeb", "backup_cam"],
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Below Average", "transmissionType": "8-speed auto (ZF)",
        "cvtRisk": "None",
        "notes": "3rd gen refresh; FCW+AEB standard all trims from 2021",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  BUICK                                                               ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "Buick", "model": "Encore GX AWD", "yearRange": "2020-2024",
        "purchasePrice": 19000, "combinedMPG": 30,
        "annualMaintenance": 470, "insuranceAdjustment": 0.95,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "backup_cam"],
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "CVT / 9-speed auto",
        "cvtRisk": "Low", "notes": "AEB and LKA standard all trims",
    },
    {
        "make": "Buick", "model": "Envision AWD", "yearRange": "2021-2024",
        "purchasePrice": 24500, "combinedMPG": 28,
        "annualMaintenance": 490, "insuranceAdjustment": 0.98,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "bsw", "rcta", "backup_cam"],
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Average", "transmissionType": "9-speed auto",
        "cvtRisk": "None", "notes": "2nd gen; full safety suite standard",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  GENESIS                                                             ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "Genesis", "model": "GV70 AWD", "yearRange": "2022-2024",
        "purchasePrice": 33500, "combinedMPG": 25,
        "annualMaintenance": 550, "insuranceAdjustment": 1.08,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "bsw", "rcta", "backup_cam", "acc", "ped_detect"],
        "awdType": "AWD", "winterCapability": "Good",
        "reliabilityRating": "Good", "transmissionType": "8-speed auto",
        "cvtRisk": "None", "notes": "Full ADAS standard; luxury compact SUV; 5yr/60k free maint",
    },

    # ╔═══════════════════════════════════════════════════════════════════════╗
    # ║  MINI                                                                ║
    # ╚═══════════════════════════════════════════════════════════════════════╝

    {
        "make": "MINI", "model": "Countryman ALL4", "yearRange": "2017-2022",
        "purchasePrice": 16500, "combinedMPG": 27,
        "annualMaintenance": 650, "insuranceAdjustment": 1.05,
        "safetyFeatures": _BACKUP_ONLY,
        "awdType": "ALL4 AWD", "winterCapability": "Good",
        "reliabilityRating": "Below Average", "transmissionType": "8-speed auto",
        "cvtRisk": "None",
        "notes": "F60; AEB optional pkg only; BMW maintenance costs",
    },
    {
        "make": "MINI", "model": "Countryman ALL4", "yearRange": "2023-2024",
        "purchasePrice": 24000, "combinedMPG": 27,
        "annualMaintenance": 650, "insuranceAdjustment": 1.05,
        "safetyFeatures": ["fcw", "aeb", "ldw", "lka", "backup_cam", "ped_detect"],
        "awdType": "ALL4 AWD", "winterCapability": "Good",
        "reliabilityRating": "Below Average", "transmissionType": "7-speed DCT",
        "cvtRisk": "None",
        "notes": "F60 LCI / J9; Driving Assistant (FCW+AEB+LDW+LKA+Ped) standard",
    },
]


# ---------------------------------------------------------------------------
# Provider class
# ---------------------------------------------------------------------------

class VehicleProvider:
    """Serves the curated vehicle list."""

    def __init__(self, vehicles: list[dict[str, Any]] | None = None):
        self._vehicles = vehicles if vehicles is not None else CURATED_VEHICLES

    def list_vehicles(self) -> list[dict[str, Any]]:
        return list(self._vehicles)

    def get_vehicle(self, make: str, model: str, year_range: str) -> dict[str, Any] | None:
        for v in self._vehicles:
            if v["make"] == make and v["model"] == model and v["yearRange"] == year_range:
                return dict(v)
        return None

    def makes(self) -> list[str]:
        return sorted({v["make"] for v in self._vehicles})


def get_provider() -> VehicleProvider:
    """Factory used by app.py."""
    return VehicleProvider()
