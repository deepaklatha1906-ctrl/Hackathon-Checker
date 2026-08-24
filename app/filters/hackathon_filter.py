import re
from typing import List
from app.models.event import Event
from app.utils.logger import logger

# Configurable keywords that identify hackathons
DEFAULT_HACKATHON_KEYWORDS = [
    "hackathon",
    "ai hackathon",
    "ml hackathon",
    "coding hackathon",
    "software hackathon",
    "innovation hackathon",
    "hack fest",
    "hackfest",
    "codeathon",
    "coding fest",
    "national hackathon",
    "student hackathon",
    "hack-a-thon",
    "hack night"
]

# Keywords that typically indicate non-hackathon events
DEFAULT_EXCLUDE_KEYWORDS = [
    "workshop",
    "webinar",
    "conference",
    "seminar",
    "quiz",
    "symposium",
    "paper presentation",
    "cultural event",
    "sports event",
    "hands-on training",
    "internship",
    "guest lecture"
]


def is_hackathon(
    event: Event,
    keywords: List[str] = DEFAULT_HACKATHON_KEYWORDS,
    exclude_keywords: List[str] = DEFAULT_EXCLUDE_KEYWORDS
) -> bool:
    """
    Determines if an event is a hackathon based on category, title, description, and keywords.
    """
    category = (event.category or "").lower()
    name = (event.name or "").lower()
    desc = (event.description or "").lower()

    # 1. Direct category check (strongest indicator)
    for kw in keywords:
        pattern = r'\b' + re.escape(kw) + r'\b'
        if re.search(pattern, category):
            return True

    # 2. Direct name check
    for kw in keywords:
        pattern = r'\b' + re.escape(kw) + r'\b'
        if re.search(pattern, name):
            return True

    # 3. Check for exclusion keywords if not explicitly matched in title/category
    # e.g., "AI Workshop" should NOT be classified as hackathon
    for ex_kw in exclude_keywords:
        pattern = r'\b' + re.escape(ex_kw) + r'\b'
        if re.search(pattern, category) or re.search(pattern, name):
            return False

    # 4. Description check as fallback
    if desc:
        for kw in keywords:
            pattern = r'\b' + re.escape(kw) + r'\b'
            if re.search(pattern, desc):
                return True

    return False


def filter_hackathons(
    events: List[Event],
    keywords: List[str] = DEFAULT_HACKATHON_KEYWORDS,
    exclude_keywords: List[str] = DEFAULT_EXCLUDE_KEYWORDS
) -> List[Event]:
    """Filters a list of events to include only hackathons."""
    filtered = [e for e in events if is_hackathon(e, keywords, exclude_keywords)]
    logger.info(f"🏆 Filtering hackathons... Found: {len(filtered)}")
    return filtered
