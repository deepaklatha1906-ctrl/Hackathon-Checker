import os
from typing import List, Union, Any
from pydantic import field_validator

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""
    GMAIL_SENDER_EMAIL: str = ""
    GMAIL_APP_PASSWORD: str = ""
    NOTIFICATION_EMAIL: str = ""
    ENABLE_EMAIL_ALERTS: bool = True
    ENABLE_TELEGRAM_ALERTS: bool = True
    DB_FILE: str = "knowafest.db"
    TIMEZONE: str = "Asia/Kolkata"
    RUN_MODE: str = "development"
    SCHEDULE_MINUTES: int = 5
    SEND_EMPTY_RESULT: bool = True
    TARGET_LOCATIONS: Union[List[str], str] = [
        "Coimbatore",
        "Tirupur",
        "Erode",
        "Nilgiris",
        "Salem",
        "Karur",
        "Namakkal",
        "Dindigul"
    ]
    TARGET_DEPARTMENTS: Union[List[str], str] = ["CSE", "AIDS"]
    LOG_LEVEL: str = "INFO"

    @field_validator("TARGET_DEPARTMENTS", mode="before")
    def parse_target_departments(cls, v: Any) -> List[str]:
        if isinstance(v, str):
            v_str = v.strip()
            if v_str.startswith("[") and v_str.endswith("]"):
                try:
                    import json
                    parsed = json.loads(v_str)
                    if isinstance(parsed, list):
                        return [str(x).strip().upper() for x in parsed if str(x).strip()]
                except Exception:
                    pass
            return [item.strip().upper() for item in v_str.split(",") if item.strip()]
        elif isinstance(v, list):
            return [str(item).strip().upper() for item in v if str(item).strip()]
        return ["CSE", "AIDS"]

    @field_validator("TARGET_LOCATIONS", mode="before")

    def parse_target_locations(cls, v: Any) -> List[str]:
        if isinstance(v, str):
            # Check if it looks like a JSON array
            v_str = v.strip()
            if v_str.startswith("[") and v_str.endswith("]"):
                try:
                    import json
                    parsed = json.loads(v_str)
                    if isinstance(parsed, list):
                        return [str(x).strip() for x in parsed if str(x).strip()]
                except Exception:
                    pass
            return [item.strip() for item in v_str.split(",") if item.strip()]
        elif isinstance(v, list):
            return [str(item).strip() for item in v if str(item).strip()]
        return ["Coimbatore"]



settings = Settings()
