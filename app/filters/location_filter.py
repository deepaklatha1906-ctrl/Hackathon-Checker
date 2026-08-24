from typing import List, Optional
from app.config import settings
from app.models.event import Event
from app.utils.location_utils import match_target_location
from app.utils.logger import logger


def matches_target_location(event: Event, target_locations: Optional[List[str]] = None) -> bool:
    """
    Checks if event location, city, district, or organizer string matches
    any of the configured target locations (e.g., Coimbatore or nearby districts).
    """
    if target_locations is None:
        target_locations = settings.TARGET_LOCATIONS

    # Search fields in order of specificity
    candidates = [
        event.city,
        event.district,
        event.location,
        event.organizer
    ]

    for candidate in candidates:
        if candidate:
            matched, matched_name = match_target_location(candidate, target_locations)
            if matched:
                return True

    return False


def filter_target_locations(
    events: List[Event],
    target_locations: Optional[List[str]] = None
) -> List[Event]:
    """Filters events by target locations (Coimbatore / nearby configured locations)."""
    if target_locations is None:
        target_locations = settings.TARGET_LOCATIONS

    filtered = [e for e in events if matches_target_location(e, target_locations)]
    logger.info(f"📍 Checking location... Coimbatore/nearby matches: {len(filtered)}")
    return filtered
