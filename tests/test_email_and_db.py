import os
import pytest
from datetime import datetime
from app.models.event import Event
from app.db.database import (
    init_db,
    detect_and_save_events,
    is_notification_sent,
    mark_notification_sent,
    get_recent_change_logs,
    compute_content_hash
)
from app.notification.email import render_new_hackathon_html, render_updated_hackathon_html


@pytest.fixture
def temp_db(tmp_path):
    db_file = str(tmp_path / "test_knowafest.db")
    init_db(db_file)
    return db_file


def test_db_initialization_and_new_event(temp_db):
    event = Event(
        id="test-fest-1",
        name="Coimbatore Hackathon 2026",
        category="Hackathon",
        organizer="PSG College of Technology",
        event_start=datetime(2026, 9, 1),
        event_end=datetime(2026, 9, 2),
        registration_deadline=datetime(2026, 8, 28),
        location="Coimbatore, Tamil Nadu",
        city="Coimbatore",
        state="Tamil Nadu",
        departments=["CSE", "AIDS"],
        event_url="https://www.knowafest.com/explore/events/test-fest-1",
        registration_url="https://forms.gle/test"
    )

    processed = detect_and_save_events([event], db_file=temp_db)
    assert len(processed) == 1
    assert processed[0].is_new_event is True
    assert processed[0].is_updated_event is False
    assert processed[0].content_hash is not None


def test_db_alteration_detection(temp_db):
    event_v1 = Event(
        id="test-fest-2",
        name="Erode Code Fest",
        category="Hackathon",
        organizer="Kongu Engineering College",
        event_start=datetime(2026, 9, 10),
        registration_deadline=datetime(2026, 9, 5),
        registration_fee="Rs. 200",
        location="Erode",
        city="Erode",
        event_url="https://www.knowafest.com/explore/events/test-fest-2"
    )

    detect_and_save_events([event_v1], db_file=temp_db)

    # Second pass: update deadline and registration fee
    event_v2 = Event(
        id="test-fest-2",
        name="Erode Code Fest",
        category="Hackathon",
        organizer="Kongu Engineering College",
        event_start=datetime(2026, 9, 10),
        registration_deadline=datetime(2026, 9, 8),  # Updated deadline
        registration_fee="Free",                    # Updated fee
        location="Erode",
        city="Erode",
        event_url="https://www.knowafest.com/explore/events/test-fest-2"
    )

    processed_v2 = detect_and_save_events([event_v2], db_file=temp_db)
    assert processed_v2[0].is_new_event is False
    assert processed_v2[0].is_updated_event is True
    assert "registration_deadline" in processed_v2[0].diffs
    assert "registration_fee" in processed_v2[0].diffs

    logs = get_recent_change_logs(limit=5, db_file=temp_db)
    assert len(logs) == 2


def test_notification_deduplication(temp_db):
    event_id = "test-event-3"
    content_hash = "abc123hash"

    assert is_notification_sent(event_id, content_hash, db_file=temp_db) is False
    mark_notification_sent(event_id, "NEW_EVENT", content_hash, db_file=temp_db)
    assert is_notification_sent(event_id, content_hash, db_file=temp_db) is True


def test_email_template_rendering():
    evt = Event(
        name="Coimbatore AI Hackathon",
        organizer="CIT",
        location="Coimbatore",
        departments=["CSE", "AIDS"],
        event_url="https://www.knowafest.com/test",
        registration_url="https://register.com"
    )

    html_new = render_new_hackathon_html(evt)
    assert "NEW HACKATHON DETECTED" in html_new
    assert "Coimbatore AI Hackathon" in html_new

    diffs = {
        "registration_deadline": {"old": "2026-08-20", "new": "2026-08-25"}
    }
    html_updated = render_updated_hackathon_html(evt, diffs)
    assert "HACKATHON DETAILS UPDATED" in html_updated
    assert "2026-08-25" in html_updated
