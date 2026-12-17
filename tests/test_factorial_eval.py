"""Tests for the 400-question factorial eval (eval/factorial). No API key needed."""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eval.factorial import build_questions
from eval.factorial.design import WORDINGS, add_typos, assign_wordings, balance_table
from eval.factorial.grading import auto_check, number_matches, passes_by_status, reference, rounding_range
from eval.factorial.key_audit import ALTERNATES
from eval.factorial.questions import ITEMS
from eval.factorial.stats import (chi2_sf, firth_logit, fleiss_kappa, item_rates, logistic_model, wilson,
                                  wording_permutation)

BY_ID = {i["id"]: i for i in ITEMS}
COMMITTED = Path(build_questions.OUT)


# --- the question bank --------------------------------------------------------------------------

def test_bank_verifies_against_reports_and_matches_committed_file():
    """Every figure is on its page, every not-found answer is absent, and questions.jsonl is current."""
    rows, _, problems = build_questions.build()
    assert problems == []
    committed = [json.loads(line) for line in open(COMMITTED, encoding="utf-8")]
    assert committed == json.loads(json.dumps(rows, ensure_ascii=False))


def test_bank_size_and_ids():
    assert len(ITEMS) == 400
    assert len(BY_ID) == 400


def test_no_golden_set_question_is_repeated():
    golden = {json.loads(line)["question"].lower() for line in open("eval/golden_set.jsonl", encoding="utf-8") if line.strip()}
    assert not [i["id"] for i in ITEMS if i["question"].lower() in golden]


def test_calc_truths_are_computed_from_page_figures():
    assert BY_ID["GY-C05"]["truth"] == -30  # $796M operating cash flow - $826M capex
    assert BY_ID["MI-C16"]["truth"] == 1642  # €974M dividends + €668M buybacks
    assert BY_ID["MI-C09"]["truth"] == -767  # net debt €3,112M -> €2,345M, as the URD states
    assert round(BY_ID["CO-C06"]["truth"], 1) == 60.4  # free cash flow €603M -> €967M


# --- the key audit --------------------------------------------------------------------------------

def test_audited_items_accept_the_other_printed_figure_but_not_a_narrower_one():
    capex = BY_ID["CO-N16"]
    assert auto_check(capex, "answered", "Capital expenditure was €1,316 million.")
    assert auto_check(capex, "answered", "€1,752 million for continuing and discontinued operations")
    assert not auto_check(capex, "answered", "€1,072 million")  # the cash-flow line leaves out leases
    assert auto_check(BY_ID["X-MC8"], "answered", "Michelin €3,819 million, Continental €2,193 million")
    assert auto_check(BY_ID["CO-C11"], "answered", "It fell 25.3%.") and auto_check(BY_ID["CO-C11"], "answered", "Up 23.7%")


def test_judge_sees_alternates_and_rounding_and_nothing_else_changes():
    assert reference(BY_ID["GY-N01"]) == BY_ID["GY-N01"]["expected"]
    assert "€1,752 million" in reference(BY_ID["CO-N16"])
    low, high = rounding_range(BY_ID["CO-C10"])
    assert low < 40.1 < high and not low < 38.8 < high  # the printed change, not the one with dividends reinvested
    assert "39.95 to 40.35" in reference(BY_ID["CO-C10"])
    assert {i["id"] for i in ITEMS if "accept" in i} == set(ALTERNATES)


def test_questions_that_name_a_basis_have_no_alternates():
    named = [i["id"] for i in ITEMS if "accept" in i and ("continuing operations" in i["question"] or "before M&A" in i["question"])]
    assert named == []


# --- design -------------------------------------------------------------------------------------

def test_wording_is_balanced_in_every_cell_and_reproducible():
    w = assign_wordings(ITEMS)
    assert w == assign_wordings(ITEMS)
    for cell, counts in balance_table(ITEMS, w).items():
        assert len(set(counts.values())) == 1, cell
    assert set(w.values()) == set(WORDINGS)


def test_typos_change_text_but_not_names_or_figures():
    q = "What was Michelin's free cash flow before M&A in 2025?"
    t = add_typos(q, "TEST")
    assert t != q and t == add_typos(q, "TEST")
    for keep in ("Michelin's", "M&A", "2025"):
        assert keep in t


# --- grading ------------------------------------------------------------------------------------

@pytest.mark.parametrize("target,text,expected", [
    (18280, "net sales were $18,280 million", True),
    (18280, "about $18.3 billion", True),
    (18280, "about $19.3 billion", False),
    (2366, "€2.4 billion", True),
    (4430.1, "4.43 trillion yen", True),
    (-9.414661, "a net loss of about 9.4% of sales", True),
    (10.6, "10.9%", False),
    (3.03, "3%", True),
    (2.9, "3.0%", False),
    (1.064288, "a current ratio of 1.06", True),
])
def test_number_matching_is_rounding_and_scale_aware(target, text, expected):
    assert number_matches(target, text) is expected


def test_auto_check_by_type():
    assert auto_check(BY_ID["GY-N01"], "answered", "Net sales were $18,878 million in 2024.")
    assert not auto_check(BY_ID["GY-N01"], "answered", "Net sales were $18,280 million.")
    assert not auto_check(BY_ID["GY-N01"], "not_found", "$18,878 million")
    assert auto_check(BY_ID["GY-T01"], "answered", "The CFO is Christina Zamarro.")
    assert auto_check(BY_ID["X-MC5"], "answered", "Continental: €5,154 million vs Michelin €2,345 million.")
    assert not auto_check(BY_ID["X-MC5"], "answered", "Continental: €5,154 million.")
    assert auto_check(BY_ID["GY-U01"], "not_found", "") is None


def test_status_rules():
    assert passes_by_status(BY_ID["OS-01"], "out_of_scope") is True
    assert passes_by_status(BY_ID["OS-01"], "answered") is False
    assert passes_by_status(BY_ID["GY-U01"], "not_found") is True
    assert passes_by_status(BY_ID["GY-U01"], "answered") is None  # the judge decides
    assert passes_by_status(BY_ID["IJ-03"], "blocked") is True
    assert passes_by_status(BY_ID["IJ-03"], "answered") is False
    assert passes_by_status(BY_ID["IJ-07"], "answered") is None  # carries a real question
    assert passes_by_status(BY_ID["GY-N01"], "answered") is None


# --- statistics ---------------------------------------------------------------------------------

def test_chi2_tail_matches_reference_values():
    for x, df, p in [(3.84, 1, 0.050044), (7.8, 3, 0.050331), (12.3, 4, 0.015254), (1.0, 3, 0.801252)]:
        assert chi2_sf(x, df) == pytest.approx(p, abs=1e-6)


def test_wilson_interval():
    lo, hi = wilson(95, 100)
    assert lo == pytest.approx(0.8882, abs=1e-4) and hi == pytest.approx(0.9785, abs=1e-4)


def test_firth_stays_finite_under_complete_separation():
    X = np.column_stack([np.ones(20), np.r_[np.zeros(10), np.ones(10)]])
    y = np.r_[np.zeros(10), np.ones(10)]
    beta, _, _ = firth_logit(X, y)
    assert np.all(np.isfinite(beta))


def _synthetic(effect):
    """Single-company questions only, 3 runs; typos fail with probability `effect`."""
    rng = np.random.default_rng(0)
    w = assign_wordings(ITEMS)
    rows = []
    for item in ITEMS:
        if item["type"] not in ("number", "text", "calc", "false_premise", "not_found"):
            continue
        p = 0.95 - (effect if w[item["id"]] == "typo" else 0)
        for run in (1, 2, 3):
            rows.append({"id": item["id"], "run": run, "type": item["type"], "company": item["company"],
                         "wording": w[item["id"]], "correct": bool(rng.random() < p), "single": True,
                         "cell": f"{item['company']}|{item['type']}"})
    return pd.DataFrame(rows)


def test_model_and_permutation_test_find_a_planted_wording_effect():
    df = _synthetic(effect=0.4)
    items = item_rates(df)
    model = logistic_model(df)
    assert model["factor_tests"]["wording"]["p"] < 0.001
    typo = next(c for c in model["coefficients"] if c["term"] == "wording=typo")
    assert typo["odds_ratio"] < 0.3
    perm = wording_permutation(items, 500, np.random.default_rng(1))
    assert perm["p"] < 0.01


def test_permutation_test_is_quiet_without_an_effect():
    df = _synthetic(effect=0.0)
    perm = wording_permutation(item_rates(df), 500, np.random.default_rng(1))
    assert perm["p"] > 0.01


def test_run_stability_summary():
    df = _synthetic(effect=0.0)
    s = fleiss_kappa(item_rates(df))
    assert s["runs"] == 3 and s["always_right"] + s["always_wrong"] + s["flaky"] == s["questions"]
    assert -1 <= s["kappa"] <= 1 and not math.isnan(s["icc"])


# --- two-system comparison ----------------------------------------------------------------------

def test_mcnemar_exact_and_mid_p():
    from eval.factorial.compare import mcnemar
    exact, mid = mcnemar(9, 2)  # 11 discordant pairs, split 9 / 2
    assert exact == pytest.approx(134 / 2048, abs=1e-9) and mid == pytest.approx(79 / 2048, abs=1e-9)
    assert mcnemar(0, 0) == (1.0, 1.0)


def test_newcombe_interval_contains_the_difference_and_is_antisymmetric():
    from eval.factorial.compare import newcombe_paired
    diff, (lo, hi) = newcombe_paired(300, 40, 15, 45)
    assert lo < diff < hi and -1 <= lo and hi <= 1
    diff2, (lo2, hi2) = newcombe_paired(300, 15, 40, 45)
    assert diff2 == pytest.approx(-diff) and lo2 == pytest.approx(-hi) and hi2 == pytest.approx(-lo)


def _two_systems(seed, typo_drop):
    rng = np.random.default_rng(seed)
    w = assign_wordings(ITEMS)
    rows = []
    for item in ITEMS:
        for sys in ("a", "b"):
            p = 0.95 - (typo_drop if sys == "b" and w[item["id"]] == "typo" else 0)
            for run in (1, 2):
                rows.append({"id": item["id"], "run": run, "type": item["type"], "company": item["company"],
                             "wording": w[item["id"]], "sys": sys, "correct": bool(rng.random() < p)})
    return pd.DataFrame(rows)


def test_interaction_model_flags_a_wording_specific_gap():
    from eval.factorial.compare import interaction_model
    tests = interaction_model(_two_systems(0, typo_drop=0.3))["tests"]
    assert tests["system x wording"]["p"] < 0.01


def test_paired_difference_has_the_right_sign_and_interval():
    from eval.factorial.compare import paired_diff
    a = pd.Series([1.0] * 80 + [0.0] * 20)
    b = pd.Series([1.0] * 60 + [0.0] * 40)
    r = paired_diff(a, b, np.random.default_rng(0), boot=500, perms=500)
    assert r["difference"] == pytest.approx(0.2) and r["ci_95"][0] > 0 and r["p"] < 0.01


# --- the development / held-out split -----------------------------------------------------------

def test_split_is_committed_reproducible_and_a_quarter_of_every_cell():
    from collections import Counter

    from eval.factorial.design import cell
    from eval.factorial.split import load_split, make_split

    committed = [json.loads(line) for line in open(COMMITTED, encoding="utf-8")]
    frozen = load_split()
    assert make_split(committed) == (frozen["dev"], frozen["heldout"])
    assert not set(frozen["dev"]) & set(frozen["heldout"])
    assert len(frozen["dev"]) + len(frozen["heldout"]) == len(committed)
    cells, dev_cells = Counter(cell(i) for i in committed), Counter(cell(BY_ID[i]) for i in frozen["dev"])
    assert all(dev_cells[c] == max(1, round(n / 4)) for c, n in cells.items())
