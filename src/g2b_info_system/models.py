from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


DEFAULT_SCHEDULE_OUTPUT_DIRECTORY = "C:/Bid-Mining"


@dataclass(frozen=True)
class Keyword:
    text: str
    enabled: bool = True
    importance: str = "normal"


@dataclass(frozen=True)
class SmtpSettings:
    host: str = ""
    port: int = 587
    use_tls: bool = True
    sender: str = ""
    recipient: str = ""
    username: str = ""
    password: str = ""


@dataclass(frozen=True)
class ScheduleSettings:
    enabled: bool = False
    run_time: str = "09:00"
    frequency: str = "daily"
    weekday: int = 0
    send_email_after_collect: bool = True
    output_directory: str = DEFAULT_SCHEDULE_OUTPUT_DIRECTORY
    last_run_date: str = ""
    last_run_at: str = ""


@dataclass(frozen=True)
class AppSettings:
    service_key: str = ""
    default_lookup_days: int = 3
    business_categories: list[str] = field(default_factory=lambda: ["물품", "용역", "공사", "외자"])
    order_notice_types: list[str] = field(default_factory=list)
    bid_notice_types: list[str] = field(default_factory=lambda: ["입찰공고"])
    table_column_widths: list[int] = field(default_factory=list)
    table_column_order: list[int] = field(default_factory=list)
    keywords: list[Keyword] = field(default_factory=list)
    demand_institutions: list[Keyword] = field(default_factory=list)
    smtp: SmtpSettings = field(default_factory=SmtpSettings)
    schedule: ScheduleSettings = field(default_factory=ScheduleSettings)


@dataclass(frozen=True)
class BidNotice:
    business_category: str
    notice_number: str
    notice_sequence: str
    notice_name: str
    announcing_institution: str
    demand_institution: str
    notice_type: str = "입찰공고"
    detail_url: str = ""
    bid_close_datetime: datetime | None = None
    progress_datetime: datetime | None = None
    bid_datetime: datetime | None = None
    budget_amount: str = ""
    raw: dict[str, object] = field(default_factory=dict)

    @property
    def notice_number_with_sequence(self) -> str:
        if self.notice_sequence:
            return f"{self.notice_number}-{self.notice_sequence}"
        return self.notice_number


@dataclass(frozen=True)
class MatchedBidNotice:
    notice: BidNotice
    matched_important_keywords: list[str]
    matched_normal_keywords: list[str]
    relevance: str
    matched_important_demands: list[str] = field(default_factory=list)
    matched_normal_demands: list[str] = field(default_factory=list)

    @property
    def matched_keywords(self) -> list[str]:
        return self.matched_important_keywords + self.matched_normal_keywords

    @property
    def matched_demands(self) -> list[str]:
        return self.matched_important_demands + self.matched_normal_demands
