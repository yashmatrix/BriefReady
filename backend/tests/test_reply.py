import pytest

from app.rules import analyse_request, apply_client_reply
from app.schemas import ProjectType


def reply(text, answer, items=None):
    kind, found, _ = analyse_request(text, ProjectType.website)
    result = apply_client_reply(text, kind, items or found, answer)
    return result[0], result[3]


def of(items, key):
    return [(i.status.value, i.polarity.value) for i in items if i.key == key]


def test_clear_deadline():
    items, changes = reply("Build a website.", "The deadline is 15 December.")
    assert of(items, "deadline") == [("Confirmed", "required")]
    assert changes[0].previous_value == "Deadline" and changes[0].new_value == "15 December"


@pytest.mark.parametrize("answer", ["Maybe 15 December.", "Either 15 December or 30 January."])
def test_doubtful_deadline(answer):
    items, _ = reply("Build a website.", answer)
    assert [s for s, _ in of(items, "deadline")] == ["Unclear"]


@pytest.mark.parametrize("answer", ["I will send nothing.", "I will send the invoice tomorrow.",
                                    "My birthday is 3 March.", "Thanks, talk soon."])
def test_unrelated_or_empty_reply_changes_nothing(answer):
    _, changes = reply("Build a website.", answer)
    assert changes == []


def test_negated_login_is_never_required_and_confirmed():
    items, changes = reply("Build a website.", "We don't need login.")
    assert of(items, "login") == [("Unclear", "excluded")]
    assert any(c.before == "New" for c in changes)


def test_rejection_resolves_open_item():
    items, _ = reply("Build an online store. I do not want a payment gateway.", "Yes, exclude the payment gateway.")
    assert of(items, "payment_gateway") == [("Confirmed", "excluded")]


def test_changed_value_becomes_conflict():
    items, _ = reply("Build a website with 5 pages.", "Make it 8 pages.")
    assert [s for s, _ in of(items, "pages")] == ["Unclear", "Unclear"]


def test_multiple_answers_and_repeat_adds_nothing():
    answer = "The deadline is 15 December. Budget is ₹40,000. I will send the content."
    items, _ = reply("Build a website.", answer)
    for key in ("deadline", "budget", "content"):
        assert [s for s, _ in of(items, key)] == ["Confirmed"]
    again, changes = reply("Build a website.", answer, items)
    assert changes == [] and len(again) == len(items)
