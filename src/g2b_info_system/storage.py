from __future__ import annotations

import json
import os
from dataclasses import asdict
from pathlib import Path
from typing import Any

from g2b_info_system.models import (
    DEFAULT_SCHEDULE_OUTPUT_DIRECTORY,
    AppSettings,
    Keyword,
    ScheduleSettings,
    SmtpSettings,
)


def default_settings_path() -> Path:
    appdata = os.environ.get("APPDATA")
    if appdata:
        base = Path(appdata)
    else:
        base = Path.home() / ".config"
    return base / "g2b_info_system" / "settings.json"


def load_settings(path: Path | None = None) -> AppSettings:
    settings_path = path or default_settings_path()
    if not settings_path.exists():
        return AppSettings()

    data = json.loads(settings_path.read_text(encoding="utf-8"))
    return _settings_from_dict(data)


def save_settings(path: Path | None, settings: AppSettings) -> None:
    settings_path = path or default_settings_path()
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.write_text(
        json.dumps(asdict(settings), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _settings_from_dict(data: dict[str, Any]) -> AppSettings:
    smtp_data = data.get("smtp") or {}
    schedule_data = data.get("schedule") or {}
    keyword_data = data.get("keywords") or []
    demand_data = data.get("demand_institutions") or []
    return AppSettings(
        service_key=str(data.get("service_key", "")),
        default_lookup_days=int(data.get("default_lookup_days", 3)),
        business_categories=list(data.get("business_categories") or ["물품", "용역", "공사", "외자"]),
        order_notice_types=list(data.get("order_notice_types") or []),
        bid_notice_types=list(data.get("bid_notice_types") or ["입찰공고"]),
        table_column_widths=[
            int(width)
            for width in data.get("table_column_widths", [])
            if isinstance(width, int | float) and int(width) > 0
        ],
        table_column_order=[
            int(column)
            for column in data.get("table_column_order", [])
            if isinstance(column, int | float) and int(column) >= 0
        ],
        keywords=[
            Keyword(
                text=str(item.get("text", "")),
                enabled=bool(item.get("enabled", True)),
                importance=str(item.get("importance", "normal")),
            )
            for item in keyword_data
            if isinstance(item, dict)
        ],
        demand_institutions=[
            Keyword(
                text=str(item.get("text", "")),
                enabled=bool(item.get("enabled", True)),
                importance=str(item.get("importance", "normal")),
            )
            for item in demand_data
            if isinstance(item, dict)
        ],
        smtp=SmtpSettings(
            host=str(smtp_data.get("host", "")),
            port=int(smtp_data.get("port", 587)),
            use_tls=bool(smtp_data.get("use_tls", True)),
            sender=str(smtp_data.get("sender", "")),
            recipient=str(smtp_data.get("recipient", "")),
            username=str(smtp_data.get("username", "")),
            password=str(smtp_data.get("password", "")),
        ),
        schedule=ScheduleSettings(
            enabled=bool(schedule_data.get("enabled", False)),
            run_time=str(schedule_data.get("run_time", "09:00")),
            frequency=str(schedule_data.get("frequency", "daily")),
            weekday=int(schedule_data.get("weekday", 0)),
            send_email_after_collect=bool(schedule_data.get("send_email_after_collect", True)),
            output_directory=str(schedule_data.get("output_directory") or DEFAULT_SCHEDULE_OUTPUT_DIRECTORY),
            last_run_date=str(schedule_data.get("last_run_date", "")),
            last_run_at=str(schedule_data.get("last_run_at", "")),
        ),
    )
