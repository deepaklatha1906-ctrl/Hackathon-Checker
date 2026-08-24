import re
from typing import Optional, List, Tuple


def normalize_location_string(location: Optional[str]) -> str:
    """
    Normalizes a location string:
    - Lowercases
    - Replaces 'dt.', 'dt', 'dist' with 'district'
    - Removes punctuation & extra spaces
    """
    if not location or not isinstance(location, str):
        return ""
    
    loc = location.lower().strip()
    # Normalize common abbreviations
    loc = re.sub(r'\b(dt\.|dt|dist\.|dist)\b', 'district', loc)
    # Remove special characters except alphanumeric and spaces
    loc = re.sub(r'[^\w\s]', ' ', loc)
    # Collapse multiple whitespaces
    loc = re.sub(r'\s+', ' ', loc).strip()
    return loc


def match_target_location(location: Optional[str], target_locations: List[str]) -> Tuple[bool, Optional[str]]:
    """
    Checks if the given location matches any of the configured target locations.
    Returns a tuple: (is_match, matched_location_name)
    """
    if not location or not location.strip():
        return False, None
    
    norm_loc = normalize_location_string(location)
    if not norm_loc:
        return False, None
    
    for target in target_locations:
        norm_target = normalize_location_string(target)
        if not norm_target:
            continue
        
        # Word boundary match to avoid false positives (e.g., 'Erode' matching 'Eroded')
        pattern = r'\b' + re.escape(norm_target) + r'\b'
        if re.search(pattern, norm_loc):
            return True, target.strip().title()
            
    return False, None
