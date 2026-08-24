from typing import List
from app.models.event import Event
from app.utils.logger import logger


def remove_duplicates(events: List[Event]) -> List[Event]:
    """
    Deduplicates events using:
    1. Primary key: event_url (canonical URL)
    2. Secondary composite key: (normalized name, organizer, event_start date string)
    
    Maintains relative event ordering.
    """
    seen_urls = set()
    seen_keys = set()
    unique_events: List[Event] = []

    for event in events:
        # 1. URL key
        clean_url = event.event_url.strip().lower()
        if clean_url in seen_urls:
            continue

        # 2. Composite key
        name_key = (event.name or "").strip().lower()
        org_key = (event.organizer or "").strip().lower()
        start_key = event.event_start.strftime("%Y-%m-%d") if event.event_start else ""
        composite_key = (name_key, org_key, start_key)

        if composite_key in seen_keys:
            continue

        seen_urls.add(clean_url)
        seen_keys.add(composite_key)
        unique_events.append(event)

    logger.info(f"🔄 Removing duplicates... Final events: {len(unique_events)}")
    return unique_events


def sort_events(events: List[Event]) -> List[Event]:
    """
    Sorts matching events by:
    1. Registration deadline (earliest first)
    2. Event date (earliest first)
    """
    def sort_key(e: Event):
        # Use datetime.max as fallback for missing dates so they appear at the end
        from datetime import datetime
        far_future = datetime(2099, 12, 31)
        reg_dl = e.registration_deadline or far_future
        ev_st = e.event_start or far_future
        return (reg_dl, ev_st)

    return sorted(events, key=sort_key)
