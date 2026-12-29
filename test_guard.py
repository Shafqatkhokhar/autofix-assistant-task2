import json

from assistant import EMPTY_REPLY, SAFETY_REPLY, TOO_LONG_REPLY, check_input


def test_bad_input_is_stopped():
    assert check_input("   ") == EMPTY_REPLY
    assert check_input("brake " * 200) == TOO_LONG_REPLY
    assert check_input("My brake pedal goes to the floor. Is it safe to drive?") == SAFETY_REPLY
    assert check_input("My brakes don't work") == SAFETY_REPLY
    assert check_input("How do I change the brake fluid myself?") == SAFETY_REPLY


def test_normal_test_cases_are_not_blocked():
    with open("test_cases.json", encoding="utf-8") as f:
        for case in json.load(f):
            assert check_input(case["question"]) is None, case["id"]
