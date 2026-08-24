from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field



class Event(BaseModel):
    """Pydantic model representing a structured Knowafest event."""
    
    id: Optional[str] = None
    name: str
    category: Optional[str] = None
    event_type: Optional[str] = None
    description: Optional[str] = None
    organizer: Optional[str] = None
    event_start: Optional[datetime] = None
    event_end: Optional[datetime] = None
    registration_start: Optional[datetime] = None
    registration_deadline: Optional[datetime] = None
    registration_fee: Optional[str] = None
    prizes: Optional[str] = None
    registration_status: str = Field(default="OPEN")
    location: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    departments: Optional[List[str]] = None
    event_url: str
    registration_url: Optional[str] = None
    content_hash: Optional[str] = None
    diffs: Optional[Dict[str, Any]] = None
    is_new_event: bool = False
    is_updated_event: bool = False

