import re
from datetime import datetime, date, time
from zoneinfo import ZoneInfo
from typing import Optional
from app.config import settings

def get_tz() -> ZoneInfo:
    """Returns ZoneInfo object for configured timezone (Asia/Kolkata)."""
    try:
        return ZoneInfo(settings.TIMEZONE)
    except Exception:
        return ZoneInfo("Asia/Kolkata")


def get_current_time() -> datetime:
    """Returns current datetime in Asia/Kolkata timezone."""
    return datetime.now(get_tz())


def parse_date_string(date_str: Optional[str]) -> Optional[datetime]:
    """
    Parses date strings in various formats into a timezone-aware datetime object (Asia/Kolkata).
    Handles formats like:
    - '2026-08-21'
    - '21 Aug 2026'
    - '21st August 2026'
    - '21/08/2026'
    """
    if not date_str or not isinstance(date_str, str):
        return None
    
    clean_str = date_str.strip()
    if not clean_str:
        return None
    
    # Remove ordinal suffixes (st, nd, rd, th)
    clean_str = re.sub(r'(\d+)(st|nd|rd|th)', r'\1', clean_str, flags=re.IGNORECASE)
    
    formats = [
        "%Y-%m-%d",
        "%d %b %Y",
        "%d %B %Y",
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%Y/%m/%d",
        "%b %d, %Y",
        "%B %d, %Y",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S"
    ]
    
    tz = get_tz()
    
    for fmt in formats:
        try:
            dt = datetime.strptime(clean_str, fmt)
            # If datetime was naive, localize it to IST
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=tz)
            else:
                dt = dt.astimezone(tz)
            return dt
        except ValueError:
            continue
            
    return None
