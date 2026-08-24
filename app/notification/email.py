import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List, Optional, Dict, Any
from bs4 import BeautifulSoup

from app.config import settings
from app.models.event import Event
from app.db.database import is_notification_sent, mark_notification_sent
from app.utils.logger import logger


def send_email(subject: str, html_body: str, dry_run: bool = False) -> bool:
    """
    Sends an HTML email notification via Gmail SMTP_SSL.
    """
    sender = settings.GMAIL_SENDER_EMAIL
    password = settings.GMAIL_APP_PASSWORD
    recipient = settings.NOTIFICATION_EMAIL or sender

    if dry_run:
        logger.info(f"📧 DRY RUN: Email alert prepared (not sent).\nSubject: {subject}\nRecipient: {recipient}")
        return True

    if not sender or not password:
        logger.warning("⚠️ Gmail credentials (GMAIL_SENDER_EMAIL / GMAIL_APP_PASSWORD) not configured in .env. Skipping email dispatch.")
        return False

    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = f"Knowafest Hackathon Alert <{sender}>"
    msg['To'] = recipient

    plain_text = BeautifulSoup(html_body, 'html.parser').get_text('\n')
    msg.attach(MIMEText(plain_text, 'plain', 'utf-8'))
    msg.attach(MIMEText(html_body, 'html', 'utf-8'))

    try:
        logger.info(f"📧 Dispatching email alert to {recipient}...")
        with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=15) as server:
            server.login(sender, password)
            server.sendmail(sender, recipient, msg.as_string())
        logger.info("✅ [EMAIL DELIVERED] Email alert sent successfully!")
        return True
    except Exception as e:
        logger.error(f"❌ [EMAIL ERROR] Failed to deliver email: {e}")
        return False


def render_new_hackathon_html(evt: Event) -> str:
    """Renders HTML body for newly discovered hackathons."""
    dept_info = ", ".join(evt.departments) if evt.departments else "Open to all (CSE, AIDS, IT, etc.)"
    ev_start = evt.event_start.strftime("%B %d, %Y") if evt.event_start else "N/A"
    ev_end = evt.event_end.strftime("%B %d, %Y") if evt.event_end else ""
    date_display = f"{ev_start} - {ev_end}" if (ev_end and ev_start != ev_end) else ev_start
    dl_display = evt.registration_deadline.strftime("%B %d, %Y") if evt.registration_deadline else "Not Specified"

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8">
      <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; background-color: #f1f5f9; color: #1e293b; margin: 0; padding: 20px; }}
        .card {{ max-width: 620px; margin: 0 auto; background: #ffffff; padding: 24px; border-radius: 12px; border: 1px solid #cbd5e1; box-shadow: 0 4px 12px rgba(0,0,0,0.05); }}
        .badge {{ background: #10b981; color: white; padding: 4px 10px; border-radius: 6px; font-size: 11px; font-weight: 700; letter-spacing: 0.5px; text-transform: uppercase; }}
        .title {{ color: #0f172a; margin-top: 12px; font-size: 20px; font-weight: 700; }}
        .info-table {{ width: 100%; border-collapse: collapse; margin-top: 16px; margin-bottom: 20px; }}
        .info-table td {{ padding: 8px 0; border-bottom: 1px solid #f1f5f9; font-size: 14px; }}
        .info-label {{ font-weight: 600; color: #475569; width: 140px; }}
        .info-val {{ color: #0f172a; }}
        .btn {{ display: inline-block; padding: 10px 18px; border-radius: 6px; text-decoration: none; font-weight: 600; font-size: 14px; margin-right: 10px; }}
        .btn-primary {{ background: #2563eb; color: #ffffff !important; }}
        .btn-secondary {{ background: #64748b; color: #ffffff !important; }}
      </style>
    </head>
    <body>
      <div class="card">
        <span class="badge">🆕 NEW HACKATHON DETECTED</span>
        <h2 class="title">🏆 {evt.name}</h2>
        <table class="info-table">
          <tr><td class="info-label">📍 Location:</td><td class="info-val"><strong>{evt.location or evt.city or 'Coimbatore / Nearby'}</strong></td></tr>
          <tr><td class="info-label">🏫 Organizer:</td><td class="info-val">{evt.organizer or 'Not Specified'}</td></tr>
          <tr><td class="info-label">🎓 Departments:</td><td class="info-val">{dept_info}</td></tr>
          <tr><td class="info-label">📅 Event Dates:</td><td class="info-val">{date_display}</td></tr>
          <tr><td class="info-label">⏰ Registration Deadline:</td><td class="info-val"><strong style="color: #d97706;">{dl_display}</strong></td></tr>
          <tr><td class="info-label">💵 Fee / Prizes:</td><td class="info-val">{evt.registration_fee or 'N/A'} {f'| Prizes: {evt.prizes}' if evt.prizes else ''}</td></tr>
        </table>
        {f'<p style="background: #f8fafc; padding: 12px; border-radius: 6px; font-size: 13px; color: #334155;">{evt.description[:400]}...</p>' if evt.description else ''}
        <div style="margin-top: 20px;">
          {f'<a href="{evt.registration_url}" class="btn btn-primary">Register Now</a>' if evt.registration_url else ''}
          <a href="{evt.event_url}" class="btn btn-secondary">View Event Page</a>
        </div>
      </div>
    </body>
    </html>
    """


def render_updated_hackathon_html(evt: Event, diffs: Dict[str, Dict[str, str]]) -> str:
    """Renders HTML body highlighting altered fields for an existing hackathon."""
    dept_info = ", ".join(evt.departments) if evt.departments else "Open to all (CSE, AIDS, IT, etc.)"

    diff_rows = ""
    for field_name, d in diffs.items():
        clean_name = field_name.replace("_", " ").title()
        diff_rows += f"""
        <tr>
          <td style="padding: 8px; border: 1px solid #e2e8f0; font-weight: 600;">{clean_name}</td>
          <td style="padding: 8px; border: 1px solid #e2e8f0; color: #ef4444; text-decoration: line-through;">{d['old']}</td>
          <td style="padding: 8px; border: 1px solid #e2e8f0; color: #10b981; font-weight: 700;">{d['new']}</td>
        </tr>
        """

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8">
      <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; background-color: #f1f5f9; color: #1e293b; margin: 0; padding: 20px; }}
        .card {{ max-width: 620px; margin: 0 auto; background: #ffffff; padding: 24px; border-radius: 12px; border: 1px solid #cbd5e1; box-shadow: 0 4px 12px rgba(0,0,0,0.05); }}
        .badge {{ background: #3b82f6; color: white; padding: 4px 10px; border-radius: 6px; font-size: 11px; font-weight: 700; letter-spacing: 0.5px; text-transform: uppercase; }}
        .title {{ color: #0f172a; margin-top: 12px; font-size: 20px; font-weight: 700; }}
        .diff-table {{ width: 100%; border-collapse: collapse; margin-top: 16px; margin-bottom: 20px; font-size: 13px; }}
        .diff-table th {{ background: #f8fafc; padding: 8px; text-align: left; border: 1px solid #e2e8f0; color: #475569; }}
        .btn {{ display: inline-block; padding: 10px 18px; border-radius: 6px; text-decoration: none; font-weight: 600; font-size: 14px; margin-right: 10px; }}
        .btn-primary {{ background: #2563eb; color: #ffffff !important; }}
        .btn-secondary {{ background: #64748b; color: #ffffff !important; }}
      </style>
    </head>
    <body>
      <div class="card">
        <span class="badge">🔄 HACKATHON DETAILS UPDATED</span>
        <h2 class="title">🏆 {evt.name}</h2>
        <p style="font-size: 14px; color: #475569;">📍 Location: <strong>{evt.location or evt.city or 'Coimbatore / Nearby'}</strong> | 🏫 Organizer: <strong>{evt.organizer or 'N/A'}</strong></p>
        
        <h3 style="font-size: 14px; color: #1e293b; margin-top: 16px;">Detected Field Changes:</h3>
        <table class="diff-table">
          <thead>
            <tr>
              <th>Field</th>
              <th>Previous Value</th>
              <th>Updated Value</th>
            </tr>
          </thead>
          <tbody>
            {diff_rows}
          </tbody>
        </table>

        <div style="margin-top: 20px;">
          {f'<a href="{evt.registration_url}" class="btn btn-primary">Register Now</a>' if evt.registration_url else ''}
          <a href="{evt.event_url}" class="btn btn-secondary">View Event Page</a>
        </div>
      </div>
    </body>
    </html>
    """


def send_email_notifications(events: List[Event], dry_run: bool = False) -> int:
    """
    Evaluates matching hackathons and sends email alerts for NEW or ALTERED hackathons.
    Guarantees duplicate emails are not sent using content_hash in notification_logs table.
    Returns the count of email alerts successfully delivered.
    """
    if not settings.ENABLE_EMAIL_ALERTS:
        logger.info("📧 Email alerts disabled in configuration.")
        return 0

    emails_sent = 0
    for evt in events:
        evt_id = evt.id or generate_event_id(evt.event_url)
        content_hash = evt.content_hash or ""

        # Check duplicate notification guard
        if is_notification_sent(evt_id, content_hash):
            logger.debug(f"📧 Notification already sent for '{evt.name}' ({content_hash[:8]}). Skipping duplicate email.")
            continue

        if evt.is_updated_event and evt.diffs:
            subject = f"🔄 Knowafest Hackathon Updated: {evt.name}"
            html_body = render_updated_hackathon_html(evt, evt.diffs)
            notif_type = "UPDATED_EVENT"
        else:
            subject = f"🆕 New Knowafest Hackathon Alert: {evt.name}"
            html_body = render_new_hackathon_html(evt)
            notif_type = "NEW_EVENT"

        delivered = send_email(subject, html_body, dry_run=dry_run)
        if delivered:
            emails_sent += 1
            if not dry_run:
                mark_notification_sent(evt_id, notif_type, content_hash, status="SENT")

    logger.info(f"📧 Email Dispatch Complete. Delivered: {emails_sent} alert emails.")
    return emails_sent
