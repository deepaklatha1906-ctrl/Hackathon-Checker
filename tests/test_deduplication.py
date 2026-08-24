from datetime import datetime
from zoneinfo import ZoneInfo
import pytest
from app.models.event import Event
from app.filters.deduplication import remove_duplicates, sort_events

IST = ZoneInfo("Asia/Kolkata")


def test_remove_duplicates_by_url():
    e1 = Event(name="Hackathon A", event_url="https://example.com/hackathon-a")
    e2 = Event(name="Hackathon A Duplicate", event_url="https://example.com/hackathon-a")
    
    unique = remove_duplicates([e1, e2])
    assert len(unique) == 1
    assert unique[0].name == "Hackathon A"


def test_remove_duplicates_by_composite_key():
    e1 = Event(
        name="AI Hackathon",
        organizer="XYZ Institute",
        event_start=datetime(2026, 9, 20, tzinfo=IST),
        event_url="https://example.com/url-1"
    )
    e2 = Event(
        name="AI Hackathon",
        organizer="XYZ Institute",
        event_start=datetime(2026, 9, 20, tzinfo=IST),
        event_url="https://example.com/url-2-mirror"
    )
    
    unique = remove_duplicates([e1, e2])
    assert len(unique) == 1


def test_sort_events():
    e1 = Event(
        name="Hackathon C",
        registration_deadline=datetime(2026, 9, 5, tzinfo=IST),
        event_url="https://example.com/c"
    )
    e2 = Event(
        name="Hackathon A",
        registration_deadline=datetime(2026, 8, 25, tzinfo=IST),
        event_url="https://example.com/a"
    )
    e3 = Event(
        name="Hackathon B",
        registration_deadline=datetime(2026, 8, 29, tzinfo=IST),
        event_url="https://example.com/b"
    )

    sorted_list = sort_events([e1, e2, e3])
    assert [e.name for e in sorted_list] == ["Hackathon A", "Hackathon B", "Hackathon C"]
