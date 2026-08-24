import requests
from typing import List, Optional
from app.config import settings
from app.models.event import Event
from app.utils.datetime_utils import get_current_time
from app.utils.logger import logger

TELEGRAM_MAX_LENGTH = 4000


def format_event_message(events: List[Event]) -> List[str]:
    """
    Formats list of events into one or more Telegram messages (chunked if over 4096 chars).
    """
    now = get_current_time()
    time_str = now.strftime("%I:%M %p IST")
    date_str = now.strftime("%B %d, %Y")

    if not events:
        if not settings.SEND_EMPTY_RESULT:
            return []
        empty_msg = (
            "🔍 DAILY HACKATHON SCAN\n\n"
            f"Checked Knowafest at {time_str} ({date_str}).\n\n"
            "No currently-open hackathons were found in:\n\n"
            "📍 Coimbatore\n"
            "📍 Configured nearby locations\n\n"
            "I'll check again during the next scheduled run."
        )
        return [empty_msg]

    header = (
        "🚀 HACKATHON ALERT\n\n"
        f"📅 Daily Hackathon Scan\n"
        f"🕕 Checked: {time_str}\n\n"
        f"🎯 Found: {len(events)} matching hackathons\n\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
    )

    messages: List[str] = []
    current_msg = header

    for event in events:
        # Event date formatting
        if event.event_start and event.event_end and event.event_start != event.event_end:
            event_dates_str = f"{event.event_start.strftime('%B %d')}–{event.event_end.strftime('%d, %Y')}"
        elif event.event_start:
            event_dates_str = event.event_start.strftime("%B %d, %Y")
        else:
            event_dates_str = "Not Specified"

        # Deadline formatting
        if event.registration_deadline:
            deadline_str = event.registration_deadline.strftime("%B %d, %Y")
        else:
            deadline_str = "Not Specified"


        # Department formatting
        dept_str = ", ".join(event.departments) if event.departments else "Open to all (CSE, AIDS, IT, etc.)"

        item_str = (
            f"🏆 {event.name}\n\n"
            f"📍 Location:\n{event.location or 'Coimbatore / Nearby'}\n\n"
            f"🎓 Departments:\n{dept_str}\n\n"
            f"📅 Event:\n{event_dates_str}\n\n"
            f"🟢 Registration:\n{event.registration_status}\n\n"
            f"⏰ Deadline:\n{deadline_str}\n\n"
            f"🏫 Organizer:\n{event.organizer or 'Not Specified'}\n\n"
            f"🔗 Event:\n{event.event_url}\n\n"
            f"📝 Register:\n{event.registration_url or event.event_url}\n\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
        )


        if len(current_msg) + len(item_str) > TELEGRAM_MAX_LENGTH:
            messages.append(current_msg.strip())
            current_msg = item_str
        else:
            current_msg += item_str

    if current_msg.strip():
        messages.append(current_msg.strip())

    return messages


def send_telegram_notification(events: List[Event], dry_run: bool = False) -> bool:
    """
    Sends telegram message containing event discovery results.
    If dry_run is True, logs message without making API requests.
    """
    token = settings.TELEGRAM_BOT_TOKEN
    chat_id = settings.TELEGRAM_CHAT_ID

    messages = format_event_message(events)

    if dry_run:
        logger.info("📱 DRY RUN: Telegram notification prepared (not sent).")
        for idx, msg in enumerate(messages, 1):
            logger.info(f"\n--- Telegram Message Chunk #{idx} ---\n{msg}\n-------------------")
        return True

    if not token or not chat_id:
        return False


    url = f"https://api.telegram.org/bot{token}/sendMessage"
    success = True

    for msg in messages:
        payload = {
            "chat_id": chat_id,
            "text": msg,
            "disable_web_page_preview": False
        }
        try:
            res = requests.post(url, json=payload, timeout=10)
            res_data = res.json()
            if res.status_code == 200 and res_data.get("ok"):
                logger.info("📱 Sending Telegram notification... ✅ Telegram message sent")
            else:
                logger.error(f"❌ Telegram API Error: {res_data.get('description', res.text)}")
                success = False
        except Exception as e:
            logger.error(f"❌ Network error sending Telegram message: {e}")
            success = False

    return success
