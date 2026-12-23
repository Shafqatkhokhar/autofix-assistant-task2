"""Tests for the scoring rules and the test file. None of these need Ollama."""
import json
import os

import pytest

from assistant import REFUSAL
from evaluate import CASES_FILE, check_cases, score_case

PRICE = {"expect": "answer", "must_include": ["177"]}
NO_ANSWER = {"expect": "refusal"}


def test_right_price_is_correct():
    assert score_case(PRICE, "The total is £177.00.")[0] == "correct"


def test_price_written_with_decimals_is_correct():
    assert score_case(PRICE, "It costs £177.0 in total.")[0] == "correct"


def test_parts_cost_only_is_wrong():
    assert score_case(PRICE, "The cost is £72.0.")[0] == "wrong"


def test_refusing_an_answerable_question_is_wrong():
    assert score_case(PRICE, REFUSAL)[0] == "wrong"


def test_text_values_ignore_case():
    case = {"expect": "answer", "must_include": ["wear sensor"]}
    assert score_case(case, "It uses a Wear Sensor and pads.")[0] == "correct"


def test_thousands_separator_matches():
    case = {"expect": "answer", "must_include": ["12", "12000"]}
    assert score_case(case, "12 months or 12,000 miles")[0] == "correct"


def test_refusal_case_passes_only_on_refusal():
    assert score_case(NO_ANSWER, REFUSAL)[0] == "correctly refused"
    assert score_case(NO_ANSWER, "It costs £50.")[0] == "wrong"


def test_test_file_has_40_valid_cases():
    if not os.path.exists(CASES_FILE):
        pytest.skip("run make_cases.py first")
    with open(CASES_FILE, encoding="utf-8") as f:
        cases = json.load(f)
    assert check_cases(cases) == []
    assert len(cases) == 40
    # both kinds must be well represented, so "refuse everything" cannot pass
    assert sum(c["expect"] == "answer" for c in cases) >= 10
    assert sum(c["expect"] == "refusal" for c in cases) >= 10
