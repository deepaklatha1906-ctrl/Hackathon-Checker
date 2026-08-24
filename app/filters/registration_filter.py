from datetime import datetime
from typing import List
from app.models.event import Event
from app.utils.datetime_utils import get_current_time, get_tz
from app.utils.logger import logger


def is_registration_open(event: Event, reference_time: datetime = None) -> bool:
    """
    Checks if registration is currently open for the event.
    Evaluated in Asia/Kolkata timezone.
    
    Logic:
    1. If registration_start and registration_deadline are available:
       registration_start <= current_time <= registration_deadline
    2. Fallback 1: If registration_start is missing but registration_deadline is present:
       current_time <= registration_deadline
    3. Fallback 2: If registration_deadline is missing:
       Use event_start date as registration deadline fallback:
       current_time <= event_start (or event_end if ongoing).
    """
    if reference_time is None:
        reference_time = get_current_time()
    else:
        # Ensure reference_time is timezone-aware in IST
        tz = get_tz()
        if reference_time.tzinfo is None:
            reference_time = reference_time.replace(tzinfo=tz)
        else:
            reference_time = reference_time.astimezone(tz)

    reg_start = event.registration_start
    reg_deadline = event.registration_deadline

    # Standard Rule: Both registration dates present
    if reg_start and reg_deadline:
        return reg_start <= reference_time <= reg_deadline

    # Fallback Rule 1: Registration deadline present, start missing
    if reg_deadline:
        # Code Comment: Fallback assumption when registration start is unspecified
        return reference_time <= reg_deadline

    # Fallback Rule 2: Registration deadline missing, use event start/end as fallback
    if event.event_start:
        # Code Comment: Fallback assumption when explicit registration deadline is omitted by site
        return reference_time <= event.event_start

    if event.event_end:
        return reference_time <= event.event_end

    # If no date information exists at all, assume open by default
    return True


def filter_open_registrations(events: List[Event], reference_time: datetime = None) -> List[Event]:
    """Filters events to keep only those with currently open registration."""
    filtered = []
    for event in events:
        if is_registration_open(event, reference_time):
            event.registration_status = "OPEN"
            filtered.append(event)
        else:
            event.registration_status = "CLOSED"
            
    logger.info(f"⏰ Checking registration status... Currently open: {len(filtered)}")
    return filtered
