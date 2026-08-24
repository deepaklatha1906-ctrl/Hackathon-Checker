import pytest
from app.models.event import Event
from app.filters.location_filter import matches_target_location, filter_target_locations
from app.utils.location_utils import normalize_location_string, match_target_location

TARGETS = ["Coimbatore", "Tirupur", "Erode", "Salem", "Karur"]


def test_normalize_location_string():
    assert normalize_location_string("Coimbatore Dt.") == "coimbatore district"
    assert normalize_location_string("Coimbatore, Tamil Nadu") == "coimbatore tamil nadu"
    assert normalize_location_string("Erode Dist") == "erode district"


def test_match_target_location():
    matched, name = match_target_location("Coimbatore, Tamil Nadu", TARGETS)
    assert matched is True
    assert name == "Coimbatore"

    matched, name = match_target_location("Erode Dt", TARGETS)
    assert matched is True
    assert name == "Erode"

    matched, name = match_target_location("Chennai, Tamil Nadu", TARGETS)
    assert matched is False
    assert name is None


def test_matches_target_location_event():
    e1 = Event(name="H1", location="Coimbatore, Tamil Nadu", event_url="https://example.com/1")
    e2 = Event(name="H2", organizer="SNS College of Technology, Coimbatore", event_url="https://example.com/2")
    e3 = Event(name="H3", location="Chennai", city="Chennai", event_url="https://example.com/3")

    assert matches_target_location(e1, TARGETS) is True
    assert matches_target_location(e2, TARGETS) is True
    assert matches_target_location(e3, TARGETS) is False


def test_filter_target_locations():
    events = [
        Event(name="H1", location="Coimbatore", event_url="https://example.com/1"),
        Event(name="H2", location="Erode", event_url="https://example.com/2"),
        Event(name="H3", location="Chennai", event_url="https://example.com/3")
    ]
    filtered = filter_target_locations(events, TARGETS)
    assert len(filtered) == 2
    assert set(e.name for e in filtered) == {"H1", "H2"}
