import copy
import json
from pathlib import Path

import pytest

from app.verification.verify import verify

GOOD = json.loads((Path(__file__).resolve().parents[1] / "shared/lesson_example.json").read_text())


def changed(path, value):
    lesson = copy.deepcopy(GOOD)
    target = lesson
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    return lesson


def test_good_lesson():
    assert verify(GOOD) == ("approved", None)


def test_unicode_minus_and_implicit_multiplication():
    assert verify(changed(["example", "problem"], "\u22122(x \u2212 3)"))[0] == "approved"


@pytest.mark.parametrize("path,value", [
    (["rule_to"], "a*b*x - a*c"),
    (["example", "correct"], "-2*x-6"),
    (["example", "wrong"], "6-2*x"),
    (["example", "problem"], "__import__('os')"),
    (["example", "problem"], "9^9^9"),
    (["example", "problem"], "2*(x"),
    (["example"], None),
    (["topic_tags"], []),
])
def test_bad_lessons_rejected(path, value):
    assert verify(changed(path, value))[0] == "rejected"


def test_duplicate_and_conflict():
    old = [{**GOOD, "id": 1}]
    assert "duplicate" in verify(GOOD, old)[1]
    assert "conflicts" in verify(changed(["rule_to"], "a*b*x + c"), old)[1]
