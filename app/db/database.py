import json
import re
import hashlib
import sqlite3
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple

from app.config import settings
from app.models.event import Event
from app.utils.logger import logger


def get_db_path(custom_path: Optional[str] = None) -> str:
    return custom_path or settings.DB_FILE


def init_db(db_file: Optional[str] = None) -> None:
    """Initializes the SQLite database tables for events, change_logs, and notification_logs."""
    db_path = get_db_path(db_file)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS events (
        id TEXT PRIMARY KEY,
        title TEXT,
        organizer TEXT,
        category TEXT,
        event_type TEXT,
        description TEXT,
        start_date TEXT,
        end_date TEXT,
        registration_deadline TEXT,
        registration_fee TEXT,
        location TEXT,
        city TEXT,
        state TEXT,
        departments TEXT,
        prizes TEXT,
        registration_url TEXT,
        event_url TEXT,
        content_hash TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS change_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id TEXT,
        field_name TEXT,
        old_value TEXT,
        new_value TEXT,
        detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS notification_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id TEXT,
        notification_type TEXT,
        content_hash TEXT,
        status TEXT DEFAULT 'SENT',
        sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()


def generate_event_id(event_url: str) -> str:
    """Generates a stable event ID from the URL path or hash."""
    path_parts = [p for p in event_url.split('/') if p]
    if path_parts:
        return path_parts[-1]
    return hashlib.md5(event_url.encode('utf-8')).hexdigest()


def compute_content_hash(event: Event) -> str:
    """Computes a SHA-256 hash of the normalized event data for change detection."""
    dept_str = ", ".join(event.departments) if event.departments else ""
    start_str = event.event_start.strftime("%Y-%m-%d") if event.event_start else ""
    end_str = event.event_end.strftime("%Y-%m-%d") if event.event_end else ""
    deadline_str = event.registration_deadline.strftime("%Y-%m-%d") if event.registration_deadline else ""

    payload = {
        "title": event.name or "",
        "organizer": event.organizer or "",
        "category": event.category or "",
        "event_type": event.event_type or "",
        "description": event.description or "",
        "start_date": start_str,
        "end_date": end_str,
        "registration_deadline": deadline_str,
        "registration_fee": event.registration_fee or "",
        "location": event.location or "",
        "city": event.city or "",
        "state": event.state or "",
        "departments": dept_str,
        "prizes": event.prizes or "",
        "registration_url": event.registration_url or "",
    }
    
    clean_json = json.dumps(payload, sort_keys=True)
    return hashlib.sha256(clean_json.encode('utf-8')).hexdigest()


def detect_and_save_events(events: List[Event], db_file: Optional[str] = None) -> List[Event]:
    """
    Saves events into SQLite and detects NEW and ALTERED/UPDATED events.
    Mutates Event objects with `id`, `content_hash`, `is_new_event`, `is_updated_event`, and `diffs`.
    Returns the processed list of events.
    """
    init_db(db_file)
    db_path = get_db_path(db_file)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    new_count = 0
    updated_count = 0

    for event in events:
        if not event.id:
            event.id = generate_event_id(event.event_url)

        event.content_hash = compute_content_hash(event)

        start_str = event.event_start.strftime("%Y-%m-%d") if event.event_start else ""
        end_str = event.event_end.strftime("%Y-%m-%d") if event.event_end else ""
        deadline_str = event.registration_deadline.strftime("%Y-%m-%d") if event.registration_deadline else ""
        dept_str = ", ".join(event.departments) if event.departments else ""

        cursor.execute("SELECT * FROM events WHERE id = ?", (event.id,))
        existing = cursor.fetchone()

        if not existing:
            # Case 1: NEW EVENT
            event.is_new_event = True
            new_count += 1
            logger.info(f"🆕 [DB NEW EVENT] Detected new event: '{event.name}' ({event.id})")

            cursor.execute("""
            INSERT INTO events (
                id, title, organizer, category, event_type, description,
                start_date, end_date, registration_deadline, registration_fee,
                location, city, state, departments, prizes, registration_url,
                event_url, content_hash
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                event.id, event.name, event.organizer, event.category, event.event_type, event.description,
                start_str, end_str, deadline_str, event.registration_fee,
                event.location, event.city, event.state, dept_str, event.prizes, event.registration_url,
                event.event_url, event.content_hash
            ))
            conn.commit()

        else:
            # Case 2: EXISTING EVENT - CHECK FOR FIELD ALTERATIONS
            existing_dict = dict(existing)
            diffs: Dict[str, Dict[str, str]] = {}

            field_mappings = [
                ("title", event.name or ""),
                ("organizer", event.organizer or ""),
                ("category", event.category or ""),
                ("event_type", event.event_type or ""),
                ("description", event.description or ""),
                ("start_date", start_str),
                ("end_date", end_str),
                ("registration_deadline", deadline_str),
                ("registration_fee", event.registration_fee or ""),
                ("location", event.location or ""),
                ("city", event.city or ""),
                ("state", event.state or ""),
                ("departments", dept_str),
                ("prizes", event.prizes or ""),
                ("registration_url", event.registration_url or "")
            ]

            for field_name, new_val in field_mappings:
                old_val = (existing_dict.get(field_name) or "").strip()
                new_val_clean = str(new_val or "").strip()
                if old_val != new_val_clean:
                    diffs[field_name] = {
                        "old": old_val or "(Not specified)",
                        "new": new_val_clean or "(Removed)"
                    }

            if diffs:
                event.is_updated_event = True
                event.diffs = diffs
                updated_count += 1
                logger.info(f"🔄 [DB UPDATED EVENT] Detected alterations in '{event.name}' ({event.id}): {list(diffs.keys())}")

                for f_name, d_info in diffs.items():
                    cursor.execute("""
                    INSERT INTO change_logs (event_id, field_name, old_value, new_value)
                    VALUES (?, ?, ?, ?)
                    """, (event.id, f_name, d_info['old'], d_info['new']))

                cursor.execute("""
                UPDATE events SET
                    title = ?, organizer = ?, category = ?, event_type = ?, description = ?,
                    start_date = ?, end_date = ?, registration_deadline = ?, registration_fee = ?,
                    location = ?, city = ?, state = ?, departments = ?, prizes = ?,
                    registration_url = ?, content_hash = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """, (
                    event.name, event.organizer, event.category, event.event_type, event.description,
                    start_str, end_str, deadline_str, event.registration_fee,
                    event.location, event.city, event.state, dept_str, event.prizes,
                    event.registration_url, event.content_hash, event.id
                ))
                conn.commit()

    conn.close()
    logger.info(f"💾 DB Update Complete. Scraped: {len(events)} | New: {new_count} | Altered: {updated_count}")
    return events


def is_notification_sent(event_id: str, content_hash: str, db_file: Optional[str] = None) -> bool:
    """Checks if a notification was already delivered for this event and exact content hash."""
    db_path = get_db_path(db_file)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM notification_logs WHERE event_id = ? AND content_hash = ?", (event_id, content_hash))
    row = cursor.fetchone()
    conn.close()
    return row is not None


def mark_notification_sent(event_id: str, notification_type: str, content_hash: str, status: str = "SENT", db_file: Optional[str] = None) -> None:
    """Records sent notification in notification_logs table."""
    db_path = get_db_path(db_file)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO notification_logs (event_id, notification_type, content_hash, status)
    VALUES (?, ?, ?, ?)
    """, (event_id, notification_type, content_hash, status))
    conn.commit()
    conn.close()


def get_recent_change_logs(limit: int = 10, db_file: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieves recent change log entries for dashboard display."""
    db_path = get_db_path(db_file)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
    SELECT c.event_id, e.title, c.field_name, c.old_value, c.new_value, c.detected_at
    FROM change_logs c
    LEFT JOIN events e ON c.event_id = e.id
    ORDER BY c.detected_at DESC
    LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]
