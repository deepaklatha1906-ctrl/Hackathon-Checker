import json
import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from typing import List, Optional
from urllib.parse import urljoin


from app.models.event import Event
from app.utils.datetime_utils import parse_date_string
from app.utils.logger import logger

BASE_URL = "https://www.knowafest.com"
UPCOMING_EVENTS_URL = "https://www.knowafest.com/explore/upcomingfests"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}


def fetch_knowafest_events(fetch_details: bool = False, max_events: Optional[int] = None) -> List[Event]:
    """
    Scrapes events from Knowafest list page.
    
    1. Connects to Knowafest upcoming fests page.
    2. Parses HTML table to extract raw event data.
    3. Returns list of Pydantic Event models.
    """
    logger.info("🌐 Connecting to Knowafest...")
    logger.info("📄 Retrieving event pages...")

    try:
        response = requests.get(UPCOMING_EVENTS_URL, headers=HEADERS, timeout=15)
        response.raise_for_status()
    except Exception as e:
        logger.error(f"❌ Failed to retrieve Knowafest events page: {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    table = soup.find("table", {"id": "tablaDatos"}) or soup.find("table")
    
    if not table:
        logger.warning("⚠️ No event table found on Knowafest page.")
        return []

    rows = table.find_all("tr", attrs={"itemscope": True})
    logger.info(f"🔍 Found {len(rows)} raw event entries in list.")

    events: List[Event] = []

    for row in rows:
        if max_events and len(events) >= max_events:
            break
            
        try:
            event = _parse_row_to_event(row)
            if event:
                events.append(event)
        except Exception as e:
            logger.debug(f"Error parsing row: {e}")
            continue

    logger.info(f"📊 Events retrieved: {len(events)}")

    # Enrich events with detail pages if requested
    if fetch_details:
        enrich_events(events)

    return events



def _parse_row_to_event(row: BeautifulSoup) -> Optional[Event]:
    """Parses a single <tr> row from the table into an Event object."""
    # Extract event URL from onClick attribute or href
    onclick_attr = row.get("onClick", "") or row.get("onclick", "")
    event_path = ""
    match = re.search(r"window\.open\(\s*['\"]([^'\"]+)['\"]", onclick_attr)
    if match:
        event_path = match.group(1).strip()
    
    if not event_path:
        link = row.find("a", href=True)
        if link:
            event_path = link["href"].strip()

    if not event_path:
        return None

    # Handle relative or absolute URLs
    if event_path.startswith("http"):
        event_url = event_path
    else:
        if not event_path.startswith("/"):
            event_path = "/" + event_path
        event_url = urljoin(BASE_URL, event_path)

    # Extract start date
    start_date_elem = row.find(attrs={"itemprop": "startDate"})
    start_date_str = start_date_elem.get_text(strip=True) if start_date_elem else None
    event_start = parse_date_string(start_date_str)

    # Extract end date
    end_date_elem = row.find(attrs={"itemprop": "endDate"})
    end_date_str = end_date_elem.get_text(strip=True) if end_date_elem else None
    event_end = parse_date_string(end_date_str)

    # Extract name (remove extra buttons inside name cell)
    name_elem = row.find(attrs={"itemprop": "name"})
    if name_elem:
        # Create a shallow copy to decompose buttons without mutating DOM permanently
        name_cell = BeautifulSoup(str(name_elem), "html.parser")
        for btn in name_cell.find_all("span"):
            btn.decompose()
        name = name_cell.get_text(strip=True)
    else:
        name = "Unknown Event"

    # Extract category (fest type)
    tds = row.find_all("td")
    category = tds[2].get_text(strip=True) if len(tds) > 2 else None

    # Extract organizer & location
    organizer = None
    location = None
    city = None
    state = None

    loc_elem = row.find(attrs={"itemprop": "location"})
    if loc_elem:
        org_elem = loc_elem.find(attrs={"itemprop": "name"})
        if org_elem:
            organizer = re.sub(r'\s+', ' ', org_elem.get_text(strip=True)).rstrip(",")
        
        addr_elem = loc_elem.find(attrs={"itemprop": "address"})
        if addr_elem:
            raw_loc = addr_elem.get_text()
            location = re.sub(r'\s+', ' ', raw_loc).strip()
            parts = [p.strip() for p in location.split(",") if p.strip()]
            if len(parts) >= 1:
                city = parts[0]
            if len(parts) >= 2:
                state = parts[1]


    # Generate event_id from path
    path_parts = [p for p in event_path.split('/') if p]
    event_id = path_parts[-1] if path_parts else None

    return Event(
        id=event_id,
        name=name,
        category=category,
        event_type=category,
        organizer=organizer,
        event_start=event_start,
        event_end=event_end,
        registration_start=None,
        registration_deadline=None,  # Only populated if explicitly specified on page
        registration_status="OPEN",
        location=location,
        city=city,
        state=state,
        event_url=event_url,
        registration_url=event_url  # Default to event_url, updated via detail enrichment if present
    )


DATE_REGEX = r'((?:[0-9]{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]+|[A-Za-z]+\s+[0-9]{1,2}(?:st|nd|rd|th)?)(?:,?\s+[0-9]{4}))'


def _extract_registration_deadline(soup: BeautifulSoup) -> Optional[datetime]:
    """
    Parses explicit registration deadline date from detail page HTML text.
    Supports both '29 August 2026' and 'August 29, 2026' formats.
    Returns None if no explicit deadline text is found on page.
    """
    # 1. Inspect cards / containers (< 300 chars) specifically containing deadline keywords
    for tag in soup.find_all(["div", "p", "li", "span", "td", "h4", "h5", "h6"]):
        text = tag.get_text(separator=" ", strip=True)
        if len(text) > 300:
            continue
            
        if any(kw in text.lower() for kw in ["last dates for registration", "registration deadline", "last date to register", "last date for registration", "registration closes"]):
            match = re.search(DATE_REGEX, text)
            if match:
                dt = parse_date_string(match.group(1).strip())
                if dt:
                    return dt

    # 2. Page-wide regex fallback for explicit registration deadline phrases
    clean_text = re.sub(r'\s+', ' ', soup.get_text(separator=" "))
    patterns = [
        r'registration\s+deadline\s*[:\-\s]*\s*' + DATE_REGEX,
        r'last\s+dates?\s+for\s+registration\s*[:\-\s]*\s*' + DATE_REGEX,
        r'last\s+date\s+to\s+register\s*[:\-\s]*\s*' + DATE_REGEX,
        r'registration\s+closes?\s+(?:on|by)?\s*' + DATE_REGEX,
    ]
    for pattern in patterns:
        match = re.search(pattern, clean_text, re.IGNORECASE)
        if match:
            dt = parse_date_string(match.group(1).strip())
            if dt:
                return dt

    return None




def enrich_events(events: List[Event]) -> None:
    """
    Fetches individual event detail pages for candidate events to extract
    description, JSON-LD microdata, registration form URLs, and explicit registration deadlines.
    """
    for event in events:
        try:
            res = requests.get(event.event_url, headers=HEADERS, timeout=8)
            if res.status_code != 200:
                continue
            
            soup = BeautifulSoup(res.text, "html.parser")

            # Extract exact registration deadline if explicitly specified in detail page text
            exact_deadline = _extract_registration_deadline(soup)
            if exact_deadline:
                event.registration_deadline = exact_deadline


            # Parse JSON-LD metadata if present
            json_ld_script = soup.find("script", type="application/ld+json")
            if json_ld_script and json_ld_script.string:
                try:
                    ld_data = json.loads(json_ld_script.string)
                    if isinstance(ld_data, dict):
                        desc = ld_data.get("description")
                        if desc and not event.description:
                            event.description = desc.strip()
                        
                        # Check VirtualLocation for registration form link
                        locs = ld_data.get("location", [])
                        if isinstance(locs, list):
                            for loc_item in locs:
                                if isinstance(loc_item, dict) and loc_item.get("@type") == "VirtualLocation":
                                    reg_url = loc_item.get("url")
                                    if reg_url:
                                        event.registration_url = reg_url
                except Exception:
                    pass


            # Extract eligible department badges specifically from "Who Can Attend:" section
            main_content = soup.find("main") or soup.find("body")
            if main_content:
                # Find department badge buttons (excluding navbar/header links)
                dept_links = [
                    a for a in main_content.find_all("a", href=re.compile(r"/explore/fest-departments/", re.I))
                    if not a.find_parent(["header", "nav", "ul", "div"], class_=re.compile(r"navbar|mega-menu|hs-mega-menu", re.I))
                ]
                # Prefer btn-soft-secondary badges if present (used on Knowafest 'Who Can Attend' sections)
                soft_links = [a for a in dept_links if "btn-soft-secondary" in a.get("class", [])]
                if soft_links:
                    dept_links = soft_links

                if dept_links:
                    depts = [a.get_text(strip=True).upper() for a in dept_links if a.get_text(strip=True)]
                    if depts:
                        event.departments = list(dict.fromkeys(depts))

            # Search HTML for explicit 'Register Now' link if registration_url not set


            if not event.registration_url or event.registration_url == event.event_url:
                reg_link = soup.find("a", href=True, string=re.compile(r"register", re.I))
                if reg_link:
                    event.registration_url = reg_link["href"].strip()
            
            # Extract description text if not found yet
            if not event.description:
                about_section = soup.find("div", class_=re.compile(r"about", re.I))
                if about_section:
                    event.description = about_section.get_text(separator=" ", strip=True)

            page_text = soup.get_text()
            fee_match = re.search(r'(?:Registration Fee|Entry Fee|Fee)\s*[:\-]\s*([^\n\r<]+)', page_text, re.IGNORECASE)
            if fee_match:
                event.registration_fee = fee_match.group(1).strip()

            prize_match = re.search(r'(?:Prize Money|Prizes)\s*[:\-]\s*([^\n\r<]+)', page_text, re.IGNORECASE)
            if prize_match:
                event.prizes = prize_match.group(1).strip()

        except Exception as e:
            logger.debug(f"Could not enrich details for {event.name}: {e}")
            continue
