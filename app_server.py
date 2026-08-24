import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from app.scheduler.scheduler import LAST_RUN_STATS
from app.config import settings
from app.db.database import get_recent_change_logs

app = FastAPI(title="Unified Hackathon Monitoring Bot Dashboard")


@app.get("/", response_class=HTMLResponse)
def dashboard():
    telegram_status_badge = "✅ Sent" if LAST_RUN_STATS.get("telegram_sent") else "⚠️ Pending / Not Configured"
    email_count = LAST_RUN_STATS.get("emails_sent", 0)
    email_status_badge = f"✅ {email_count} Delivered" if email_count > 0 else ("⚠️ Configured" if settings.GMAIL_SENDER_EMAIL else "⚠️ Not Configured")

    recent_logs = get_recent_change_logs(limit=5)
    log_rows = ""
    if recent_logs:
        for log in recent_logs:
            title = log.get("title") or log.get("event_id")
            field = (log.get("field_name") or "").replace("_", " ").title()
            old_v = log.get("old_value") or "-"
            new_v = log.get("new_value") or "-"
            time_v = log.get("detected_at") or ""
            log_rows += f"""
            <tr style="border-bottom: 1px solid #334155; font-size: 12px;">
                <td style="padding: 6px 8px; color: #38bdf8;">{title}</td>
                <td style="padding: 6px 8px; color: #fbbf24;">{field}</td>
                <td style="padding: 6px 8px; color: #f87171; text-decoration: line-through;">{old_v}</td>
                <td style="padding: 6px 8px; color: #4ade80;">{new_v}</td>
                <td style="padding: 6px 8px; color: #94a3b8;">{time_v}</td>
            </tr>
            """
    else:
        log_rows = '<tr><td colspan="5" style="padding: 12px; text-align: center; color: #64748b; font-size: 13px;">No alteration logs recorded yet.</td></tr>'

    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Unified Hackathon Automation & Alteration Dashboard</title>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
            body {{
                font-family: 'Inter', sans-serif;
                background-color: #0f172a;
                color: #f8fafc;
                margin: 0;
                padding: 40px 20px;
            }}
            .container {{
                max-width: 800px;
                margin: 0 auto;
                background: #1e293b;
                border-radius: 16px;
                padding: 32px;
                box-shadow: 0 10px 25px rgba(0,0,0,0.5);
                border: 1px solid #334155;
            }}
            h1 {{
                margin-top: 0;
                font-size: 22px;
                color: #38bdf8;
                display: flex;
                align-items: center;
                gap: 10px;
            }}
            .badge {{
                display: inline-block;
                padding: 4px 12px;
                border-radius: 9999px;
                font-size: 12px;
                font-weight: 600;
                background: #0284c7;
                color: white;
            }}
            .grid {{
                display: grid;
                grid-template-columns: repeat(2, 1fr);
                gap: 16px;
                margin-top: 24px;
            }}
            .card {{
                background: #0f172a;
                padding: 16px;
                border-radius: 12px;
                border: 1px solid #334155;
            }}
            .card-title {{
                font-size: 11px;
                color: #94a3b8;
                text-transform: uppercase;
                letter-spacing: 0.5px;
                margin-bottom: 6px;
            }}
            .card-value {{
                font-size: 18px;
                font-weight: 700;
                color: #f1f5f9;
            }}
            .full-width {{
                grid-column: span 2;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 10px;
            }}
            th {{
                text-align: left;
                font-size: 11px;
                color: #94a3b8;
                text-transform: uppercase;
                padding: 6px 8px;
                border-bottom: 1px solid #334155;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🤖 Unified Hackathon & Alteration System <span class="badge">{settings.RUN_MODE.upper()}</span></h1>
            
            <div class="grid">
                <div class="card">
                    <div class="card-title">Pipeline Status</div>
                    <div class="card-value" style="color: #4ade80;">{LAST_RUN_STATS.get('status', 'Idle')}</div>
                </div>
                
                <div class="card">
                    <div class="card-title">Timezone</div>
                    <div class="card-value">{settings.TIMEZONE}</div>
                </div>
                
                <div class="card full-width">
                    <div class="card-title">Last Execution</div>
                    <div class="card-value">{LAST_RUN_STATS.get('last_execution') or 'Not executed yet'}</div>
                </div>
                
                <div class="card">
                    <div class="card-title">Scraped Events</div>
                    <div class="card-value">{LAST_RUN_STATS.get('events_retrieved', 0)}</div>
                </div>
                
                <div class="card">
                    <div class="card-title">New / Altered Events</div>
                    <div class="card-value" style="color: #fbbf24;">
                        🆕 {LAST_RUN_STATS.get('new_events_count', 0)} | 🔄 {LAST_RUN_STATS.get('altered_events_count', 0)}
                    </div>
                </div>

                <div class="card">
                    <div class="card-title">Matching Hackathons</div>
                    <div class="card-value">{LAST_RUN_STATS.get('final_events_count', 0)}</div>
                </div>

                <div class="card">
                    <div class="card-title">Coimbatore / Nearby</div>
                    <div class="card-value">{LAST_RUN_STATS.get('location_matches', 0)}</div>
                </div>
                
                <div class="card">
                    <div class="card-title">Gmail Email Alerts</div>
                    <div class="card-value" style="font-size: 15px;">{email_status_badge}</div>
                </div>

                <div class="card">
                    <div class="card-title">Telegram Status</div>
                    <div class="card-value" style="font-size: 15px;">{telegram_status_badge}</div>
                </div>
                
                <div class="card full-width">
                    <div class="card-title">Next Scheduled Run</div>
                    <div class="card-value" style="color: #38bdf8;">{LAST_RUN_STATS.get('next_run') or 'Configured upon launch'}</div>
                </div>

                <div class="card full-width">
                    <div class="card-title">Recent Event Alteration Logs (knowafest.db)</div>
                    <table>
                        <thead>
                            <tr>
                                <th>Event</th>
                                <th>Field</th>
                                <th>Previous</th>
                                <th>New Value</th>
                                <th>Detected At</th>
                            </tr>
                        </thead>
                        <tbody>
                            {log_rows}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    return html_content


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
