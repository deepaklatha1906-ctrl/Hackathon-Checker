from app.filters.hackathon_filter import filter_hackathons
from app.filters.registration_filter import filter_open_registrations
from app.filters.location_filter import filter_target_locations
from app.filters.department_filter import filter_departments
from app.filters.deduplication import remove_duplicates

__all__ = [
    "filter_hackathons",
    "filter_open_registrations",
    "filter_target_locations",
    "filter_departments",
    "remove_duplicates",
]

