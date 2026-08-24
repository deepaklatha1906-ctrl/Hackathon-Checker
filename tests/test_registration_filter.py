from datetime import datetime
from zoneinfo import ZoneInfo
import pytest
from app.models.event import Event
from app.filters.registration_filter import is_registration_open, filter_open_registrations

IST = ZoneInfo("Asia/Kolkata")


def test_registration_open_future_deadline():
    # Current time: Aug 20, 2026
    ref_time = datetime(2026, 8, 20, 10, 0, tzinfo=IST)
    
    # Registration deadline: Sep 10, 2026
    event = Event(
        name="Hackathon A",
        event_start=datetime(2026, 9, 20, tzinfo=IST),
        registration_deadline=datetime(2026, 9, 10, tzinfo=IST),
        event_url="https://example.com/1"
    )
    
    assert is_registration_open(event, reference_time=ref_time) is True


def test_registration_closed_past_deadline():
    ref_time = datetime(2026, 8, 20, 10, 0, tzinfo=IST)
    
    # Registration deadline: Aug 10, 2026
    event = Event(
        name="Hackathon B",
        event_start=datetime(2026, 8, 25, tzinfo=IST),
        registration_deadline=datetime(2026, 8, 10, tzinfo=IST),
        event_url="https://example.com/2"
    )
    
    assert is_registration_open(event, reference_time=ref_time) is False


def test_registration_fallback_to_event_start():
    ref_time = datetime(2026, 8, 20, 10, 0, tzinfo=IST)
    
    # No explicit deadline, event start is Aug 25, 2026
    event = Event(
        name="Hackathon C",
        event_start=datetime(2026, 8, 25, tzinfo=IST),
        registration_deadline=None,
        event_url="https://example.com/3"
    )
    
    assert is_registration_open(event, reference_time=ref_time) is True


def test_filter_open_registrations_list():
    ref_time = datetime(2026, 8, 20, 10, 0, tzinfo=IST)
    
    e1 = Event(
        name="Open Hackathon",
        registration_deadline=datetime(2026, 8, 25, tzinfo=IST),
        event_url="https://example.com/1"
    )
    e2 = Event(
        name="Closed Hackathon",
        registration_deadline=datetime(2026, 8, 15, tzinfo=IST),
        event_url="https://example.com/2"
    )
    
    filtered = filter_open_registrations([e1, e2], reference_time=ref_time)
    assert len(filtered) == 1
    assert filtered[0].name == "Open Hackathon"
    assert filtered[0].registration_status == "OPEN"
