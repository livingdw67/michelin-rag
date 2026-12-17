"""Answer-key audit (2026-12-17): other figures a report prints for the same question.

Reading the misses among the 100 development questions showed some answers marked wrong that match the report:
Continental, for one, prints capital expenditure of EUR 1,316 million (continuing operations) and EUR 1,752 million
(continuing and discontinued operations) on the same page, and the question doesn't say which. So all 400 questions
were checked against the reports, without looking at any system's answers to the 300 held-out ones, under one rule:

    An alternate is accepted only if the report prints it under the same metric name, for the same company and
    period, and the question leaves the basis open.

Narrower or differently defined figures are not accepted, even when a system gave one: Continental's cash-flow line
for property, plant and equipment (EUR 1,072 million) leaves out leases, so it isn't its capital expenditure. Questions
that name a basis ("from continuing operations", "before M&A") have no alternates. No question's wording changed.

Every alternate is a figure in values.py, so build_questions.py checks it is on its page like the rest of the key.
Calculated answers also get a rounding range; see `reference` in grading.py.
"""
from eval.factorial.values import V

ALL_OPS = "for continuing and discontinued operations combined"


def _change(new, old):
    return 100 * (V[new].value / V[old].value - 1)


def _v(key):
    return V[key].value


# id: (note shown to the judge, {figure in the key: alternate figure})
ALTERNATES = {
    "MI-N18": ("€665 million, the program as contracted in 2025 (Note 3.1)", {_v("mi_buyback"): _v("mi_buyback_prog")}),
    "MI-C16": ("about €1,639 million, using the €665 million buyback program",
               {_v("mi_divpaid") + _v("mi_buyback"): _v("mi_divpaid") + _v("mi_buyback_prog")}),
    "CO-N16": (f"€1,752 million {ALL_OPS}", {_v("co_capex"): _v("co_capex_all")}),
    "CO-N17": (f"5.3% {ALL_OPS}", {_v("co_capex_ratio"): _v("co_capex_ratio_all")}),
    "CO-N18": (f"€2,193 million {ALL_OPS}", {_v("co_ocf"): _v("co_ocf_all")}),
    "CO-C11": (f"down about {-_change('co_ocf_all', 'co_ocf_all24'):.1f}% (€2,934 million to €2,193 million) {ALL_OPS}",
               {_change("co_ocf", "co_ocf24"): _change("co_ocf_all", "co_ocf_all24")}),
    "CO-C16": (f"down about {-_change('co_capex_all', 'co_capex_all24'):.1f}% (€2,204 million to €1,752 million) {ALL_OPS}",
               {_change("co_capex", "co_capex24"): _change("co_capex_all", "co_capex_all24")}),
    "CO-P08": (f"an answer explaining that free cash flow did fall {ALL_OPS}, to €775 million from €1,114 million",
               {_v("co_fcf"): _v("co_fcf_all")}),
    "X-MC2": (f"Continental €1,752 million {ALL_OPS}, so Michelin spent about €215 million more",
              {651: _v("mi_capex") - _v("co_capex_all")}),
    "X-MC4": (f"Continental €775 million {ALL_OPS}", {967: _v("co_fcf_all")}),
    "X-MC8": (f"Continental €2,193 million {ALL_OPS}", {2014: _v("co_ocf_all")}),
    "X-GC2": (f"Continental 5.3% {ALL_OPS} (still higher than Goodyear)", {6.7: _v("co_capex_ratio_all")}),
    "X-CB2": (f"Continental 5.3% {ALL_OPS}", {6.7: _v("co_capex_ratio_all")}),
    "X-MG5": ("Michelin's operating margin of 9.1%", {10.5: _v("mi_om")}),
    "X-MB5": ("Michelin's operating margin of 9.1%", {10.5: _v("mi_om")}),
    "X-GC4": ("Continental's EBIT margin (return on sales) of 1.4%", {10.3: _v("co_ebit_m")}),
    "X-CB3": ("Continental's EBIT margin (return on sales) of 1.4%", {10.3: _v("co_ebit_m")}),
}


def apply_alternates(items):
    """Add the judge's note (`accept`) and the figures the model-free check may match to each audited item."""
    by_id = {i["id"]: i for i in items}
    for id, (note, figures) in ALTERNATES.items():
        item = by_id[id]
        item["accept"] = note
        if item["type"] == "comparison":
            for target, alternate in figures.items():
                at = item["anchors"].index(target)  # fails if the key and its alternate drift apart
                item["anchors"][at] = (target, round(alternate, 6))
        else:
            (target, alternate), = figures.items()
            if "truth" in item:
                assert abs(item["truth"] - target) < 1e-5, id
            item["alt_truths"] = [round(alternate, 6)]
