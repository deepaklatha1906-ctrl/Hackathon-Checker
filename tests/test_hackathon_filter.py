import pytest
from app.models.event import Event
from app.filters.hackathon_filter import is_hackathon, filter_hackathons


def test_hackathon_classification_positive():
    e1 = Event(name="AI Hackathon 2026", category="Hackathon", event_url="https://example.com/1")
    e2 = Event(name="HACKNEXT'26", category="Coding Fest", event_url="https://example.com/2")
    e3 = Event(name="National Codeathon", category="Competition", event_url="https://example.com/3")
    
    assert is_hackathon(e1) is True
    assert is_hackathon(e2) is True
    assert is_hackathon(e3) is True


def test_hackathon_classification_negative():
    e1 = Event(name="Workshop on Edge AI", category="Workshop", event_url="https://example.com/4")
    e2 = Event(name="Grid 2k26 Technical Symposium", category="Symposium", event_url="https://example.com/5")
    e3 = Event(name="Webinar on Machine Learning", category="Webinar", event_url="https://example.com/6")
    
    assert is_hackathon(e1) is False
    assert is_hackathon(e2) is False
    assert is_hackathon(e3) is False


def test_filter_hackathons_list():
    events = [
        Event(name="Hackathon A", category="Hackathon", event_url="https://example.com/a"),
        Event(name="Workshop B", category="Workshop", event_url="https://example.com/b"),
        Event(name="HackFest C", category="Fest", event_url="https://example.com/c"),
    ]
    filtered = filter_hackathons(events)
    assert len(filtered) == 2
    assert filtered[0].name == "Hackathon A"
    assert filtered[1].name == "HackFest C"
