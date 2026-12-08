import pytest

from app.rules import analyse_request
from app.schemas import ProjectType, Status


def items_for(text, key):
    _, items, _ = analyse_request(text, ProjectType.website)
    return [item for item in items if item.key == key and item.quote and item.kind != "vague"]


@pytest.mark.parametrize("text,keys", [
    ("I don't need a login.", ["login"]),
    ("I don’t want a login.", ["login"]),
    ("No blog, login or chat.", ["blog", "login", "chat"]),
    ("A login is not needed.", ["login"]),
])
def test_rejected_features_are_not_confirmed_or_required(text, keys):
    for key in keys:
        (item,) = items_for(text, key)
        assert item.status == Status.unclear
        assert item.polarity == "excluded"


@pytest.mark.parametrize("text", [
    "Add a login. Actually, no login.",
    "No login. Actually, add a login.",
    "The website must have login. The website must not have login.",
    "Add a login, but on second thought no login.",
])
def test_reversals_and_contradictions_need_review(text):
    found = items_for(text, "login")
    assert {item.polarity.value for item in found} == {"required", "excluded"}
    assert all(item.status == Status.unclear and item.group_id == "login" for item in found)
    assert all(any(flag.type == "conflict" for flag in item.flags) for item in found)


@pytest.mark.parametrize("text,key", [
    ("Maybe a login.", "login"),
    ("We are not sure if we need a login.", "login"),
    ("Do we need a login?", "login"),
    ("We may add a blog.", "blog"),
    ("Add a login. Maybe a login, we will see.", "login"),
    ("May 5 pages be enough?", "pages"),
])
def test_uncertain_statements_stay_unclear(text, key):
    found = items_for(text, key)
    assert found
    assert all(item.status == Status.unclear for item in found)


@pytest.mark.parametrize("text,key", [
    ("Could you build a website?", "website"),
    ("Can you build a website with a contact form?", "contact_form"),
    ("No problem, add a login.", "login"),
    ("I don't want a blog, but add a login.", "login"),
    ("Build a website. The website must not have a blog.", "website"),
])
def test_ordinary_requirements_are_not_over_flagged(text, key):
    assert all(item.status == Status.confirmed for item in items_for(text, key))


def test_question_about_pages_is_not_a_deadline():
    assert not items_for("May 5 pages be enough?", "deadline")


def test_start_date_and_delivery_date_do_not_conflict():
    text = "Start 1 November, deliver 15 December."
    (start,) = items_for(text, "start_date")
    (end,) = items_for(text, "deadline")
    assert start.status == end.status == Status.confirmed


def test_start_date_alone_leaves_deadline_missing():
    _, items, _ = analyse_request("We start on 1 November.", ProjectType.website)
    assert any(item.key == "deadline" and item.status == Status.missing for item in items)


@pytest.mark.parametrize("second", ["December 15", "15th Dec", "15/12"])
def test_same_deadline_written_differently_is_not_a_conflict(second):
    found = items_for(f"Launch on 15 December. Deadline is {second}.", "deadline")
    assert len(found) == 2
    assert all(item.status == Status.confirmed for item in found)


def test_different_deadlines_still_conflict():
    found = items_for("Launch on 15 December. Deadline is 20 December.", "deadline")
    assert all(item.status == Status.unclear for item in found)
