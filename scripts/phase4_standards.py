"""Official standards used in Phase 4 (see reports/phase4/RULES.md). Each 'test' takes the row value.

Only official City of Toronto / Toronto Public Library documents with a quantitative threshold are listed.
Measures without one are absent, which the lens reports as "no standard".
"""

VZ = {"text": "Vision Zero: reduce traffic deaths and serious injuries to zero; original plan goal of 20% fewer "
              "fatal and serious injury collisions by 2026 (baseline year not stated).",
      "source": "City of Toronto, Vision Zero Plan Overview; Road Safety Plan 2017-2021 staff report PW14.1 (June 2016)",
      "url": "https://www.toronto.ca/services-payments/streets-parking-transportation/road-safety/vision-zero/vision-zero-plan-overview/",
      "applies_as": "Zero goal is missed by every area (not discriminating); 20% goal has no stated baseline (not measurable).",
      "test": None, "status_if_untestable": "not discriminating (goal is zero)", "discriminates": False}

UNMEASURABLE_311 = {
    "text": "Service standards by request type, e.g. potholes repaired within 4 days of a report; bylaw complaints "
            "responded to within 24 hours, 5 days or 10 days by priority.",
    "source": "City of Toronto, Potholes page; 311 performance report to Executive Committee (2026, backgroundfile-285803)",
    "url": "https://www.toronto.ca/services-payments/streets-parking-transportation/road-repairs/potholes/",
    "applies_as": "Measured from request to completion; open data has no closing dates.",
    "test": None, "status_if_untestable": "standard exists, not measurable here"}

TPL = "Toronto Public Library, Service Delivery Model - 2024 Update, Appendix E (staff report to TPL Board, Oct 2023)"
TPL_URL = "https://tpl.ca/wp-content/uploads/sites/164/2025/05/14-service-delivery-model-2024-update_combined.pdf"

STANDARDS = {
    "ksi_per_100k": VZ,
    "ksi_per_100km": VZ,
    "housing_yellow_red": {
        "text": "RentSafeTO bands: green 85-100 'satisfactory', yellow 70-84 'needs improvement', red 0-69; "
                "audit for the lowest 2.5% evaluated each year.",
        "source": "City of Toronto, RentSafeTO Colour-Coded Signs (2026) and Evaluations & Audits pages",
        "url": "https://www.toronto.ca/community-people/housing-shelter/rental-housing-rights-information/housing-property-standards/apartment-building-standards/rentsafeto-colour-coded-signs/",
        "applies_as": "Meets if no rental units in the area are in buildings scoring below 85.",
        "test": lambda v: v == 0},
    "dist_library": {
        "text": "Neighbourhood branch guideline: residents within a 1.6 km radius.",
        "source": TPL, "url": TPL_URL,
        "applies_as": "Meets if the average resident is within 1.6 km straight line of a branch.",
        "test": lambda v: v <= 1.6},
    "walk_library": {
        "text": "Neighbourhood branch guideline: residents within a 1.6 km radius (a radius, not a walking distance).",
        "source": TPL, "url": TPL_URL,
        "applies_as": "Tested on the straight-line row (dist_library), since the guideline is a radius.",
        "test": None, "status_if_untestable": "see straight-line row"},
    "library_hours": {
        "text": "Neighbourhood branch guideline: open 40 to 69 hours a week.",
        "source": TPL, "url": TPL_URL,
        "applies_as": "Meets if the nearest branch averages 40 or more hours a week.",
        "test": lambda v: v >= 40},
    "library_size": {
        "text": "Neighbourhood branch guideline: 10,000 to 20,000 sq ft.",
        "source": TPL, "url": TPL_URL,
        "applies_as": "Meets if the nearest branch averages 10,000 sq ft or more.",
        "test": lambda v: v >= 10000},
    "dist_rec_centre": {
        "text": "One community recreation centre per 34,000 residents; 2.0 km service radius for mid-size centres.",
        "source": "City of Toronto, Parks and Recreation Facilities Master Plan 2019-2038 (EX28.2, Appendix A, 2017)",
        "url": "https://www.toronto.ca/legdocs/mmis/2017/ex/bgrd/backgroundfile-107775.pdf",
        "applies_as": "Meets if the average resident is within 2.0 km straight line of a community recreation centre.",
        "test": lambda v: v <= 2.0},
    "child_care": {
        "text": "Licensed child care for 50% of children aged 0 to 4 by 2026.",
        "source": "City of Toronto, Licensed Child Care Growth Strategy 2017-2026 (CD19.2, Appendix A, 2017)",
        "url": "https://www.toronto.ca/legdocs/mmis/2017/cd/bgrd/backgroundfile-102626.pdf",
        "applies_as": "Meets at 50 or more licensed infant-to-preschool spaces per 100 children aged 0 to 4 inside the area.",
        "test": lambda v: v >= 50},
    "canopy_2018": {
        "text": "40% tree canopy cover by 2050.",
        "source": "City of Toronto, Actions to Reaffirm Toronto's Tree Canopy Target (staff report, Nov 2021); "
                  "Strategic Forest Management Plan (2013)",
        "url": "https://www.toronto.ca/legdocs/mmis/2021/ie/bgrd/backgroundfile-173560.pdf",
        "applies_as": "Meets at 40% canopy or more (2018 data; target year 2050).",
        "test": lambda v: v >= 0.40},
}
for m in ["311_total", "311_transportation", "311_solid", "311_municipal", "311_environment", "311_toronto", "311_311"]:
    STANDARDS[m] = UNMEASURABLE_311
