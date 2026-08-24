import pytest
from app.models.event import Event
from app.filters.department_filter import is_department_eligible, filter_departments

TARGETS = ["CSE", "AIDS"]


def test_department_filter_explicit_cse_aids():
    e1 = Event(name="Hackathon 1", departments=["CSE", "AIDS", "ECE"], event_url="https://example.com/1")
    e2 = Event(name="Hackathon 2", departments=["MECHANICAL", "CIVIL"], event_url="https://example.com/2")
    e3 = Event(name="Hackathon 3", departments=["AIDS"], event_url="https://example.com/3")

    assert is_department_eligible(e1, TARGETS) is True
    assert is_department_eligible(e2, TARGETS) is False
    assert is_department_eligible(e3, TARGETS) is True


def test_department_filter_synonyms():
    e1 = Event(name="Hackathon 1", departments=["COMPUTER SCIENCE AND ENGINEERING"], event_url="https://example.com/1")
    e2 = Event(name="Hackathon 2", departments=["ARTIFICIAL INTELLIGENCE"], event_url="https://example.com/2")

    assert is_department_eligible(e1, TARGETS) is True
    assert is_department_eligible(e2, TARGETS) is True


def test_department_filter_unspecified():
    # If no department tag is specified, assume open to all
    e = Event(name="Hackathon General", departments=None, event_url="https://example.com/gen")
    assert is_department_eligible(e, TARGETS) is True


def test_filter_departments_list():
    events = [
        Event(name="H1", departments=["CSE", "IT"], event_url="https://example.com/1"),
        Event(name="H2", departments=["BIOTECHNOLOGY"], event_url="https://example.com/2"),
        Event(name="H3", departments=["AIDS"], event_url="https://example.com/3"),
    ]
    filtered = filter_departments(events, TARGETS)
    assert len(filtered) == 2
    assert set(e.name for e in filtered) == {"H1", "H3"}
