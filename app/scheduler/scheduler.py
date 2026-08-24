import time
from datetime import datetime
from typing import List, Dict, Any
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.config import settings
from app.scraper.knowafest import fetch_knowafest_events, enrich_events
from app.filters.hackathon_filter import filter_hackathons
from app.filters.registration_filter import filter_open_registrations
from app.filters.location_filter import filter_target_locations
from app.filters.deduplication import remove_duplicates, sort_events
from app.notification.telegram import send_telegram_notification
from app.notification.email import send_email_notifications
from app.db.database import detect_and_save_events
from app.utils.datetime_utils import get_current_time, get_tz
from app.utils.logger import logger
from app.models.event import Event

# Global state to record statistics for the local dashboard
LAST_RUN_STATS: Dict[str, Any] = {
    "last_execution": None,
    "events_retrieved": 0,
    "hackathons_found": 0,
    "open_registrations": 0,
    "location_matches": 0,
    "final_events_count": 0,
    "telegram_sent": False,
    "emails_sent": 0,
    "new_events_count": 0,
    "altered_events_count": 0,
    "next_run": None,
    "status": "Idle"
}


def run_pipeline(dry_run: bool = False) -> List[Event]:
    """
    Executes the unified automation & change monitoring pipeline:
    1. Scrape Knowafest
    2. Save to SQLite & Detect Field Alterations (knowafest.db)
    3. Filter Hackathons
    4. Filter Open Registrations
    5. Filter Coimbatore & Nearby Locations
    6. Deduplicate & Enrich Details
    7. Filter Eligible Departments (CSE / AIDS)
    8. Send Gmail Email Alerts & Telegram Notifications
    """
    global LAST_RUN_STATS

    print("\n" + "=" * 50)
    print("🤖 UNIFIED HACKATHON MONITORING & ALERT SYSTEM")
    print("=" * 50)
    print(f"Mode: {settings.RUN_MODE.upper()}")
    print(f"Timezone: {settings.TIMEZONE}")
    if settings.RUN_MODE.lower() == "development":
        print(f"Schedule: Every {settings.SCHEDULE_MINUTES} minutes")
    else:
        print("Schedule: Every day at 06:00 AM IST")
    print("=" * 50 + "\n")

    logger.info("🚀 Starting unified automation pipeline...")
    LAST_RUN_STATS["status"] = "Running"
    LAST_RUN_STATS["last_execution"] = get_current_time().strftime("%Y-%m-%d %H:%M:%S IST")

    # Stage 1: Scrape Knowafest
    logger.info("[1/7] 🌐 Retrieving Knowafest events...")
    raw_events = fetch_knowafest_events(fetch_details=False)
    LAST_RUN_STATS["events_retrieved"] = len(raw_events)
    logger.info(f"       Events retrieved: {len(raw_events)}")

    # Stage 2: SQLite Persistence & Alteration Detection
    logger.info("[2/7] 💾 Updating SQLite DB (knowafest.db) & detecting alterations...")
    events = detect_and_save_events(raw_events)
    new_count = sum(1 for e in events if e.is_new_event)
    altered_count = sum(1 for e in events if e.is_updated_event)
    LAST_RUN_STATS["new_events_count"] = new_count
    LAST_RUN_STATS["altered_events_count"] = altered_count
    logger.info(f"       New events: {new_count} | Altered events: {altered_count}")

    # Stage 3: Filter Hackathons
    logger.info("[3/7] 🏆 Filtering hackathons...")
    hackathons = filter_hackathons(events)
    LAST_RUN_STATS["hackathons_found"] = len(hackathons)
    logger.info(f"       Hackathons found: {len(hackathons)}")

    # Stage 4: Filter Open Registrations
    logger.info("[4/7] ⏰ Checking registration status...")
    open_hackathons = filter_open_registrations(hackathons)
    LAST_RUN_STATS["open_registrations"] = len(open_hackathons)
    logger.info(f"       Currently open: {len(open_hackathons)}")

    # Stage 5: Filter Target Locations
    logger.info("[5/7] 📍 Checking location...")
    location_matches = filter_target_locations(open_hackathons)
    LAST_RUN_STATS["location_matches"] = len(location_matches)
    logger.info(f"       Coimbatore/nearby: {len(location_matches)}")

    # Stage 6: Deduplicate & Enrich Candidate Details
    logger.info("[6/7] 🔄 Removing duplicates & enriching details...")
    unique_candidates = sort_events(remove_duplicates(location_matches))
    if unique_candidates:
        enrich_events(unique_candidates)

    # Filter Eligible Departments (CSE / AIDS)
    from app.filters.department_filter import filter_departments
    logger.info(f"       Checking department eligibility ({', '.join(settings.TARGET_DEPARTMENTS)})...")
    final_events = filter_departments(unique_candidates)
    LAST_RUN_STATS["final_events_count"] = len(final_events)
    logger.info(f"       Final matching hackathons: {len(final_events)}")

    # Stage 7: Terminal Output & Multi-Channel Notifications
    _print_terminal_results(final_events)

    # Dispatch Gmail HTML Email Alerts
    if settings.ENABLE_EMAIL_ALERTS:
        logger.info("[7/7] 📧 Checking Email notifications...")
        emails_sent = send_email_notifications(final_events, dry_run=dry_run)
        LAST_RUN_STATS["emails_sent"] = emails_sent

    # Dispatch Telegram Bot Notifications
    if settings.ENABLE_TELEGRAM_ALERTS and settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_CHAT_ID:
        logger.info("📱 Checking Telegram notifications...")
        sent = send_telegram_notification(final_events, dry_run=dry_run)
        LAST_RUN_STATS["telegram_sent"] = sent

    LAST_RUN_STATS["status"] = "Success"

    print("\n" + "=" * 50)
    print("✅ AUTOMATION PIPELINE COMPLETED SUCCESSFULLY")
    print("=" * 50 + "\n")

    return final_events


def _print_terminal_results(events: List[Event]) -> None:
    """Prints clean, formatted event information directly in the terminal."""
    print("\n" + "━" * 55)
    print("🎯 FILTERED HACKATHON RESULTS (COIMBATORE/NEARBY | CSE & AIDS)")
    print("━" * 55)

    if not events:
        print("\n🔍 No matching open hackathons found for Coimbatore/nearby & CSE/AIDS.")
        print("━" * 55 + "\n")
        return

    for idx, event in enumerate(events, 1):
        dept_info = ", ".join(event.departments) if event.departments else "Open to all (CSE, AIDS, IT, etc.)"
        ev_start = event.event_start.strftime("%B %d, %Y") if event.event_start else "N/A"
        ev_end = event.event_end.strftime("%B %d, %Y") if event.event_end else ""
        date_display = f"{ev_start} - {ev_end}" if (ev_end and ev_start != ev_end) else ev_start
        dl_display = event.registration_deadline.strftime("%B %d, %Y") if event.registration_deadline else "Not Specified"

        status_flag = "🆕 NEW" if event.is_new_event else ("🔄 UPDATED" if event.is_updated_event else "EXISTS")

        print(f"\n[{idx}] 🏆 {event.name} ({status_flag})")
        print(f"    📍 Location:     {event.location or 'Coimbatore / Nearby'}")
        print(f"    🏫 Organizer:    {event.organizer or 'Not Specified'}")
        print(f"    🎓 Departments:  {dept_info}")
        print(f"    📅 Event Date:   {date_display}")
        print(f"    ⏰ Deadline:     {dl_display}")
        print(f"    🟢 Status:       {event.registration_status}")
        print(f"    🔗 Event URL:    {event.event_url}")
        print(f"    📝 Register:     {event.registration_url or event.event_url}")

    print("\n" + "━" * 55 + "\n")


def start_scheduler() -> None:
    """Starts the APScheduler background daemon."""
    scheduler = BlockingScheduler(timezone=get_tz())

    if settings.RUN_MODE.lower() == "development":
        trigger = IntervalTrigger(minutes=settings.SCHEDULE_MINUTES, timezone=get_tz())
        logger.info(f"⏰ Scheduler configured for DEVELOPMENT: Every {settings.SCHEDULE_MINUTES} minutes.")
    else:
        trigger = CronTrigger(hour=6, minute=0, timezone=get_tz())
        logger.info("⏰ Scheduler configured for PRODUCTION: Daily at 06:00 AM IST.")

    scheduler.add_job(run_pipeline, trigger=trigger, id="hackathon_pipeline_job")

    # Log next run time
    job = scheduler.get_job("hackathon_pipeline_job")
    if job and job.next_run_time:
        next_run_str = job.next_run_time.strftime("%Y-%m-%d %H:%M:%S IST")
        LAST_RUN_STATS["next_run"] = next_run_str
        logger.info(f"🗓️ Next execution scheduled at: {next_run_str}")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("🛑 Scheduler stopped.")
