import re
from typing import List, Optional
from app.config import settings
from app.models.event import Event
from app.utils.logger import logger

# Map target departments to common variations / abbreviations / sub-fields
DEPARTMENT_SYNONYMS = {
    "CSE": ["CSE", "COMPUTER SCIENCE", "COMPUTER SCIENCE ENGINEERING", "CS", "COMPUTERS", "IT"],
    "AIDS": ["AIDS", "AI", "DATA SCIENCE", "ARTIFICIAL INTELLIGENCE", "AI&DS", "AI & DS", "AIML", "MACHINE LEARNING"]
}


def is_department_eligible(
    event: Event,
    target_departments: Optional[List[str]] = None
) -> bool:
    """
    Checks if an event is open to students from target departments (e.g. CSE, AIDS).
    
    Logic:
    1. If explicit department tags exist on event (e.g., ['CSE', 'AIDS', 'ECE']),
       check if any target department or synonym matches.
    2. If no department tags are specified (None/empty), check description or title for restrictions,
       or default to True (open to all departments).
    """
    if target_departments is None:
        target_departments = settings.TARGET_DEPARTMENTS

    # Normalize target department list
    targets_upper = [t.upper().strip() for t in target_departments]

    # Build set of all acceptable department tokens/synonyms
    acceptable_tokens = set(targets_upper)
    for target in targets_upper:
        if target in DEPARTMENT_SYNONYMS:
            for syn in DEPARTMENT_SYNONYMS[target]:
                acceptable_tokens.add(syn.upper())

    # Case 1: Event has explicitly parsed department tags
    if event.departments and len(event.departments) > 0:
        event_depts_upper = [d.upper().strip() for d in event.departments]
        
        # Check direct match or synonym match
        for dept in event_depts_upper:
            if dept in acceptable_tokens:
                return True
            for acc in acceptable_tokens:
                if acc in dept:
                    return True
                    
        # Explicit departments listed, but none matched CSE/AIDS
        return False

    # Case 2: No explicit department tags found on page
    # Check title & description text
    text_to_check = f"{event.name or ''} {event.description or ''}".upper()
    
    # Check if text contains explicit CSE/AIDS/AI/CS keywords
    for token in acceptable_tokens:
        pattern = r'\b' + re.escape(token) + r'\b'
        if re.search(pattern, text_to_check):
            return True

    # If no restriction is mentioned, assume open to all departments
    return True


def filter_departments(
    events: List[Event],
    target_departments: Optional[List[str]] = None
) -> List[Event]:
    """Filters events to include only those eligible for target departments (e.g., CSE, AIDS)."""
    if target_departments is None:
        target_departments = settings.TARGET_DEPARTMENTS

    filtered = [e for e in events if is_department_eligible(e, target_departments)]
    logger.info(f"🎓 Checking department eligibility ({', '.join(target_departments)})... Matches: {len(filtered)}")
    return filtered
