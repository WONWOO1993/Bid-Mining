# G2B Bid Monitor Desktop App Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python Windows desktop app that collects G2B bid notices through the official public data API, matches user keywords, exports Excel results, and sends the Excel file by email.

**Architecture:** The app is split into focused Python modules: models, settings storage, G2B API client, keyword matcher, Excel exporter, email sender, and PySide6 UI. Business logic is testable without the UI, and the UI only orchestrates settings, fetch, match, export, and send actions.

**Tech Stack:** Python 3.13, PySide6, requests, openpyxl, pytest, PyInstaller.

---

## Source References

- Public API: `조달청_나라장터 입찰공고정보서비스`
- Base URL: `http://apis.data.go.kr/1230000/ad/BidPublicInfoService`
- First-version list endpoints:
  - `getBidPblancListInfoThng` for 물품
  - `getBidPblancListInfoServc` for 용역
  - `getBidPblancListInfoCnstwk` for 공사
  - `getBidPblancListInfoFrgcpt` for 외자
- Common request parameters:
  - `serviceKey`
  - `pageNo`
  - `numOfRows`
  - `inqryDiv`
  - `inqryBgnDt`
  - `inqryEndDt`
  - `type=json`

## File Structure

- Create: `pyproject.toml`  
  Defines dependencies, package metadata, pytest configuration.
- Create: `README.md`  
  Documents setup, run, test, API key, SMTP, and packaging.
- Create: `src/g2b_info_system/__init__.py`  
  Package marker and version.
- Create: `src/g2b_info_system/models.py`  
  Dataclasses for keywords, settings, bid notices, and matched results.
- Create: `src/g2b_info_system/storage.py`  
  JSON settings and keyword persistence.
- Create: `src/g2b_info_system/keyword_matcher.py`  
  Keyword normalization, matching, and relevance grading.
- Create: `src/g2b_info_system/excel_exporter.py`  
  Excel file generation.
- Create: `src/g2b_info_system/email_sender.py`  
  SMTP email delivery with attachment.
- Create: `src/g2b_info_system/g2b_client.py`  
  API request construction, pagination, response normalization.
- Create: `src/g2b_info_system/app.py`  
  Application entry point.
- Create: `src/g2b_info_system/ui/__init__.py`  
  UI package marker.
- Create: `src/g2b_info_system/ui/main_window.py`  
  PySide6 main window and user interactions.
- Create: `tests/test_keyword_matcher.py`  
  Unit tests for matching and relevance.
- Create: `tests/test_storage.py`  
  Unit tests for settings persistence.
- Create: `tests/test_excel_exporter.py`  
  Unit tests for Excel output.
- Create: `tests/test_g2b_client.py`  
  Unit tests for API response parsing and request mapping.
- Create: `tests/test_email_sender.py`  
  Unit tests for SMTP validation and message construction.

## Task 1: Project Skeleton

**Files:**
- Create: `pyproject.toml`
- Create: `README.md`
- Create: `src/g2b_info_system/__init__.py`
- Create: `src/g2b_info_system/app.py`
- Create: `src/g2b_info_system/ui/__init__.py`

- [ ] **Step 1: Create package folders**

Run:

```powershell
New-Item -ItemType Directory -Force -Path src\g2b_info_system\ui, tests
```

Expected: directories exist.

- [ ] **Step 2: Create `pyproject.toml`**

```toml
[project]
name = "g2b-info-system"
version = "0.1.0"
description = "Windows desktop app for collecting and exporting G2B bid notices"
requires-python = ">=3.13"
dependencies = [
  "PySide6>=6.8",
  "requests>=2.32",
  "openpyxl>=3.1",
]

[project.optional-dependencies]
dev = [
  "pytest>=8.3",
  "pyinstaller>=6.11",
]

[project.scripts]
g2b-info-system = "g2b_info_system.app:main"

[build-system]
requires = ["setuptools>=75", "wheel"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
```

- [ ] **Step 3: Create minimal package files**

`src/g2b_info_system/__init__.py`:

```python
__version__ = "0.1.0"
```

`src/g2b_info_system/ui/__init__.py`:

```python
"""User interface package for the G2B bid monitor."""
```

`src/g2b_info_system/app.py`:

```python
from __future__ import annotations

import sys


def main() -> int:
    from PySide6.QtWidgets import QApplication
    from g2b_info_system.ui.main_window import MainWindow

    qt_app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return qt_app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Create `README.md`**

```markdown
# G2B Info System

Windows desktop app for collecting Korean G2B bid notices, matching user keywords, exporting Excel files, and sending results by email.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
```

## Run

```powershell
.\.venv\Scripts\python -m g2b_info_system.app
```

## Test

```powershell
.\.venv\Scripts\python -m pytest -q
```

## Required Settings

- Public data API service key for `조달청_나라장터 입찰공고정보서비스`
- SMTP settings if email sending is used
```

- [ ] **Step 5: Install dependencies**

Run:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
```

Expected: dependencies install successfully.

- [ ] **Step 6: Run baseline test command**

Run:

```powershell
.\.venv\Scripts\python -m pytest -q
```

Expected: `no tests ran`.

## Task 2: Domain Models

**Files:**
- Create: `src/g2b_info_system/models.py`

- [ ] **Step 1: Create `models.py`**

```python
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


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
class AppSettings:
    service_key: str = ""
    default_lookup_days: int = 7
    business_categories: list[str] = field(default_factory=lambda: ["물품", "용역", "공사", "외자"])
    keywords: list[Keyword] = field(default_factory=list)
    smtp: SmtpSettings = field(default_factory=SmtpSettings)


@dataclass(frozen=True)
class BidNotice:
    business_category: str
    notice_number: str
    notice_sequence: str
    notice_name: str
    announcing_institution: str
    demand_institution: str
    bid_close_datetime: datetime | None = None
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

    @property
    def matched_keywords(self) -> list[str]:
        return self.matched_important_keywords + self.matched_normal_keywords
```

- [ ] **Step 2: Run import check**

Run:

```powershell
.\.venv\Scripts\python -c "from g2b_info_system.models import AppSettings, BidNotice; print(AppSettings().__class__.__name__, BidNotice.__name__)"
```

Expected: `AppSettings BidNotice`.

## Task 3: Keyword Matcher

**Files:**
- Create: `tests/test_keyword_matcher.py`
- Create: `src/g2b_info_system/keyword_matcher.py`

- [ ] **Step 1: Write failing tests**

```python
from g2b_info_system.keyword_matcher import match_notice, relevance_for_matches
from g2b_info_system.models import BidNotice, Keyword


def make_notice() -> BidNotice:
    return BidNotice(
        business_category="용역",
        notice_number="20260100001",
        notice_sequence="00",
        notice_name="AI 기반 데이터 분석 시스템 구축",
        announcing_institution="서울특별시",
        demand_institution="서울시 데이터담당관",
    )


def test_relevance_for_normal_keywords_only():
    assert relevance_for_matches(important_count=0, normal_count=1) == "하"
    assert relevance_for_matches(important_count=0, normal_count=2) == "중하"
    assert relevance_for_matches(important_count=0, normal_count=20) == "중하"


def test_relevance_for_important_keywords_has_minimum_middle_grade():
    assert relevance_for_matches(important_count=1, normal_count=0) == "중"
    assert relevance_for_matches(important_count=1, normal_count=1) == "중상"
    assert relevance_for_matches(important_count=2, normal_count=0) == "중상"
    assert relevance_for_matches(important_count=2, normal_count=2) == "상"


def test_match_notice_separates_enabled_unique_keywords_by_importance():
    keywords = [
        Keyword("AI", importance="important"),
        Keyword("ai"),
        Keyword("데이터"),
        Keyword(" 데이터 "),
        Keyword("서울", enabled=False),
    ]

    result = match_notice(make_notice(), keywords)

    assert result is not None
    assert result.matched_important_keywords == ["AI"]
    assert result.matched_normal_keywords == ["데이터"]
    assert result.relevance == "중상"


def test_match_notice_returns_none_without_matches():
    result = match_notice(make_notice(), [Keyword("조경")])

    assert result is None
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```powershell
.\.venv\Scripts\python -m pytest tests\test_keyword_matcher.py -q
```

Expected: import error for `g2b_info_system.keyword_matcher`.

- [ ] **Step 3: Implement matcher**

```python
from __future__ import annotations

from g2b_info_system.models import BidNotice, Keyword, MatchedBidNotice


def normalize_keyword(text: str) -> str:
    return " ".join(text.strip().split())


def relevance_for_matches(important_count: int, normal_count: int) -> str:
    if important_count < 0 or normal_count < 0:
        raise ValueError("match counts must not be negative")
    if important_count == 0 and normal_count == 0:
        raise ValueError("at least one match is required")
    if important_count == 0:
        if normal_count == 1:
            return "하"
        return "중하"
    if important_count == 1 and normal_count == 0:
        return "중"
    if important_count >= 2 and normal_count >= 2:
        return "상"
    return "중상"


def normalize_importance(value: str) -> str:
    if value == "important":
        return "important"
    return "normal"


def label_for_importance(value: str) -> str:
    if normalize_importance(value) == "important":
        return "중요"
    return "일반"


def searchable_text_for_notice(notice: BidNotice) -> str:
    return " ".join(
        [
            notice.business_category,
            notice.notice_name,
            notice.announcing_institution,
            notice.demand_institution,
        ]
    ).casefold()


def active_unique_keywords(keywords: list[Keyword]) -> list[Keyword]:
    normalized_by_text: dict[str, Keyword] = {}
    for keyword in keywords:
        if not keyword.enabled:
            continue
        text = normalize_keyword(keyword.text)
        if not text:
            continue
        importance = normalize_importance(keyword.importance)
        key = text.casefold()
        existing = normalized_by_text.get(key)
        if existing is not None and existing.importance == "important":
            continue
        if existing is not None and importance == "normal":
            continue
        normalized_by_text[key] = Keyword(text=text, enabled=True, importance=importance)
    return list(normalized_by_text.values())


def match_notice(notice: BidNotice, keywords: list[Keyword]) -> MatchedBidNotice | None:
    searchable_text = searchable_text_for_notice(notice)
    active_keywords = active_unique_keywords(keywords)
    matched_important = [
        keyword.text
        for keyword in active_keywords
        if keyword.importance == "important" and keyword.text.casefold() in searchable_text
    ]
    matched_normal = [
        keyword.text
        for keyword in active_keywords
        if keyword.importance == "normal" and keyword.text.casefold() in searchable_text
    ]
    if not matched_important and not matched_normal:
        return None
    return MatchedBidNotice(
        notice=notice,
        matched_important_keywords=matched_important,
        matched_normal_keywords=matched_normal,
        relevance=relevance_for_matches(len(matched_important), len(matched_normal)),
    )


def match_notices(notices: list[BidNotice], keywords: list[Keyword]) -> list[MatchedBidNotice]:
    results: list[MatchedBidNotice] = []
    for notice in notices:
        matched = match_notice(notice, keywords)
        if matched is not None:
            results.append(matched)
    return results
```

- [ ] **Step 4: Run tests and verify pass**

Run:

```powershell
.\.venv\Scripts\python -m pytest tests\test_keyword_matcher.py -q
```

Expected: `4 passed`.

## Task 4: Settings Storage

**Files:**
- Create: `tests/test_storage.py`
- Create: `src/g2b_info_system/storage.py`

- [ ] **Step 1: Write failing tests**

```python
from g2b_info_system.models import AppSettings, Keyword, SmtpSettings
from g2b_info_system.storage import load_settings, save_settings


def test_save_and_load_settings(tmp_path):
    path = tmp_path / "settings.json"
    settings = AppSettings(
        service_key="abc",
        default_lookup_days=3,
        business_categories=["용역"],
        keywords=[Keyword("AI", importance="important"), Keyword("조경", enabled=False)],
        smtp=SmtpSettings(
            host="smtp.example.com",
            port=465,
            use_tls=True,
            sender="from@example.com",
            recipient="to@example.com",
            username="user",
            password="secret",
        ),
    )

    save_settings(path, settings)
    loaded = load_settings(path)

    assert loaded == settings


def test_load_settings_returns_defaults_when_missing(tmp_path):
    loaded = load_settings(tmp_path / "missing.json")

    assert loaded.default_lookup_days == 7
    assert loaded.business_categories == ["물품", "용역", "공사", "외자"]
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```powershell
.\.venv\Scripts\python -m pytest tests\test_storage.py -q
```

Expected: import error for `g2b_info_system.storage`.

- [ ] **Step 3: Implement storage**

```python
from __future__ import annotations

import json
import os
from dataclasses import asdict
from pathlib import Path
from typing import Any

from g2b_info_system.models import AppSettings, Keyword, SmtpSettings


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
    keyword_data = data.get("keywords") or []
    return AppSettings(
        service_key=str(data.get("service_key", "")),
        default_lookup_days=int(data.get("default_lookup_days", 7)),
        business_categories=list(data.get("business_categories") or ["물품", "용역", "공사", "외자"]),
        keywords=[
            Keyword(
                text=str(item.get("text", "")),
                enabled=bool(item.get("enabled", True)),
                importance=str(item.get("importance", "normal")),
            )
            for item in keyword_data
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
    )
```

- [ ] **Step 4: Run storage tests**

Run:

```powershell
.\.venv\Scripts\python -m pytest tests\test_storage.py -q
```

Expected: `2 passed`.

## Task 5: Excel Exporter

**Files:**
- Create: `tests/test_excel_exporter.py`
- Create: `src/g2b_info_system/excel_exporter.py`

- [ ] **Step 1: Write failing test**

```python
from openpyxl import load_workbook

from g2b_info_system.excel_exporter import export_to_excel
from g2b_info_system.models import BidNotice, MatchedBidNotice


def test_export_to_excel_writes_expected_columns(tmp_path):
    notice = BidNotice(
        business_category="용역",
        notice_number="20260100001",
        notice_sequence="00",
        notice_name="AI 기반 데이터 분석 시스템 구축",
        announcing_institution="서울특별시",
        demand_institution="서울시 데이터담당관",
    )
    output = tmp_path / "result.xlsx"

    export_to_excel(
        output,
        [
            MatchedBidNotice(
                notice=notice,
                matched_important_keywords=["AI"],
                matched_normal_keywords=["데이터"],
                relevance="중상",
            )
        ],
    )

    workbook = load_workbook(output)
    sheet = workbook.active
    assert [cell.value for cell in sheet[1]] == [
        "업무",
        "공고번호-차수",
        "공고명",
        "공고기관",
        "수요기관",
        "입찰마감일시",
        "중요 키워드",
        "일반 키워드",
        "연관성",
    ]
    assert sheet["A2"].value == "용역"
    assert sheet["B2"].value == "20260100001-00"
    assert sheet["G2"].value == "AI"
    assert sheet["H2"].value == "데이터"
    assert sheet["I2"].value == "중상"
```

- [ ] **Step 2: Run test and verify failure**

Run:

```powershell
.\.venv\Scripts\python -m pytest tests\test_excel_exporter.py -q
```

Expected: import error for `g2b_info_system.excel_exporter`.

- [ ] **Step 3: Implement exporter**

```python
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

from g2b_info_system.models import MatchedBidNotice


HEADERS = [
    "업무",
    "공고번호-차수",
    "공고명",
    "공고기관",
    "수요기관",
    "입찰마감일시",
    "중요 키워드",
    "일반 키워드",
    "연관성",
]


def default_excel_path(directory: Path) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return directory / f"g2b_bid_results_{timestamp}.xlsx"


def export_to_excel(path: Path, results: list[MatchedBidNotice]) -> Path:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "입찰공고"
    sheet.append(HEADERS)

    for cell in sheet[1]:
        cell.font = Font(bold=True)

    for result in results:
        notice = result.notice
        close_text = ""
        if notice.bid_close_datetime is not None:
            close_text = notice.bid_close_datetime.strftime("%Y-%m-%d %H:%M")
        sheet.append(
            [
                notice.business_category,
                notice.notice_number_with_sequence,
                notice.notice_name,
                notice.announcing_institution,
                notice.demand_institution,
                close_text,
                ", ".join(result.matched_important_keywords),
                ", ".join(result.matched_normal_keywords),
                result.relevance,
            ]
        )

    sheet.auto_filter.ref = sheet.dimensions
    widths = [12, 20, 48, 24, 24, 20, 24, 24, 10]
    for index, width in enumerate(widths, start=1):
        column_letter = sheet.cell(row=1, column=index).column_letter
        sheet.column_dimensions[column_letter].width = width

    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)
    return path
```

- [ ] **Step 4: Run exporter tests**

Run:

```powershell
.\.venv\Scripts\python -m pytest tests\test_excel_exporter.py -q
```

Expected: `1 passed`.

## Task 6: G2B API Client

**Files:**
- Create: `tests/test_g2b_client.py`
- Create: `src/g2b_info_system/g2b_client.py`

- [ ] **Step 1: Write failing tests**

```python
from datetime import datetime

from g2b_info_system.g2b_client import (
    BUSINESS_ENDPOINTS,
    G2BClient,
    parse_bid_close_datetime,
)


def test_business_endpoints_cover_first_version_categories():
    assert BUSINESS_ENDPOINTS == {
        "물품": "getBidPblancListInfoThng",
        "용역": "getBidPblancListInfoServc",
        "공사": "getBidPblancListInfoCnstwk",
        "외자": "getBidPblancListInfoFrgcpt",
    }


def test_parse_bid_close_datetime_accepts_api_format():
    assert parse_bid_close_datetime("2026-06-10 15:00") == datetime(2026, 6, 10, 15, 0)
    assert parse_bid_close_datetime("") is None


def test_parse_response_normalizes_items():
    payload = {
        "response": {
            "body": {
                "items": [
                    {
                        "bidNtceNo": "20260100001",
                        "bidNtceOrd": "00",
                        "bidNtceNm": "AI 기반 데이터 분석 시스템 구축",
                        "ntceInsttNm": "서울특별시",
                        "dminsttNm": "서울시 데이터담당관",
                        "bidClseDt": "2026-06-10 15:00",
                    }
                ]
            }
        }
    }

    notices = G2BClient("service-key").parse_list_response("용역", payload)

    assert len(notices) == 1
    assert notices[0].business_category == "용역"
    assert notices[0].notice_number == "20260100001"
    assert notices[0].notice_sequence == "00"
    assert notices[0].notice_name == "AI 기반 데이터 분석 시스템 구축"
```

- [ ] **Step 2: Run test and verify failure**

Run:

```powershell
.\.venv\Scripts\python -m pytest tests\test_g2b_client.py -q
```

Expected: import error for `g2b_info_system.g2b_client`.

- [ ] **Step 3: Implement client**

```python
from __future__ import annotations

from datetime import date, datetime
from typing import Any

import requests

from g2b_info_system.models import BidNotice


BASE_URL = "http://apis.data.go.kr/1230000/ad/BidPublicInfoService"

BUSINESS_ENDPOINTS = {
    "물품": "getBidPblancListInfoThng",
    "용역": "getBidPblancListInfoServc",
    "공사": "getBidPblancListInfoCnstwk",
    "외자": "getBidPblancListInfoFrgcpt",
}


class G2BClientError(RuntimeError):
    pass


def format_api_datetime(value: date, end_of_day: bool = False) -> str:
    suffix = "2359" if end_of_day else "0000"
    return value.strftime("%Y%m%d") + suffix


def parse_bid_close_datetime(value: object) -> datetime | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d %H:%M", "%Y%m%d%H%M"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            pass
    return None


class G2BClient:
    def __init__(self, service_key: str, base_url: str = BASE_URL, timeout_seconds: int = 20) -> None:
        self.service_key = service_key
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def fetch_notices(
        self,
        business_category: str,
        start_date: date,
        end_date: date,
        rows: int = 100,
    ) -> list[BidNotice]:
        if not self.service_key:
            raise G2BClientError("공공데이터포털 API 인증키가 필요합니다.")
        endpoint = BUSINESS_ENDPOINTS.get(business_category)
        if endpoint is None:
            raise G2BClientError(f"지원하지 않는 업무구분입니다: {business_category}")

        payload = self._get_json(
            endpoint,
            {
                "serviceKey": self.service_key,
                "pageNo": 1,
                "numOfRows": rows,
                "inqryDiv": 1,
                "inqryBgnDt": format_api_datetime(start_date),
                "inqryEndDt": format_api_datetime(end_date, end_of_day=True),
                "type": "json",
            },
        )
        return self.parse_list_response(business_category, payload)

    def _get_json(self, endpoint: str, params: dict[str, object]) -> dict[str, Any]:
        url = f"{self.base_url}/{endpoint}"
        try:
            response = requests.get(url, params=params, timeout=self.timeout_seconds)
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as exc:
            raise G2BClientError(f"나라장터 API 요청 실패: {exc}") from exc
        except ValueError as exc:
            raise G2BClientError("나라장터 API 응답을 JSON으로 해석하지 못했습니다.") from exc
        if not isinstance(data, dict):
            raise G2BClientError("나라장터 API 응답 형식이 올바르지 않습니다.")
        return data

    def parse_list_response(self, business_category: str, payload: dict[str, Any]) -> list[BidNotice]:
        body = payload.get("response", {}).get("body", {})
        items = body.get("items", [])
        if isinstance(items, dict):
            items = items.get("item", [])
        if isinstance(items, dict):
            items = [items]
        if not isinstance(items, list):
            return []

        notices: list[BidNotice] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            notices.append(
                BidNotice(
                    business_category=business_category,
                    notice_number=str(item.get("bidNtceNo", "")),
                    notice_sequence=str(item.get("bidNtceOrd", "")),
                    notice_name=str(item.get("bidNtceNm", "")),
                    announcing_institution=str(item.get("ntceInsttNm", "")),
                    demand_institution=str(item.get("dminsttNm", "")),
                    bid_close_datetime=parse_bid_close_datetime(item.get("bidClseDt")),
                    raw=item,
                )
            )
        return notices
```

- [ ] **Step 4: Run client tests**

Run:

```powershell
.\.venv\Scripts\python -m pytest tests\test_g2b_client.py -q
```

Expected: `3 passed`.

## Task 7: Email Sender

**Files:**
- Create: `tests/test_email_sender.py`
- Create: `src/g2b_info_system/email_sender.py`

- [ ] **Step 1: Write failing tests**

```python
from pathlib import Path

import pytest

from g2b_info_system.email_sender import build_message, validate_smtp_settings
from g2b_info_system.models import SmtpSettings


def test_validate_smtp_settings_rejects_missing_required_values():
    with pytest.raises(ValueError, match="SMTP host"):
        validate_smtp_settings(SmtpSettings())


def test_build_message_attaches_file(tmp_path):
    attachment = tmp_path / "result.xlsx"
    attachment.write_bytes(b"excel-bytes")
    settings = SmtpSettings(
        host="smtp.example.com",
        sender="from@example.com",
        recipient="to@example.com",
        username="user",
        password="secret",
    )

    message = build_message(settings, "subject", "body", attachment)

    assert message["From"] == "from@example.com"
    assert message["To"] == "to@example.com"
    assert message["Subject"] == "subject"
    assert "result.xlsx" in message.as_string()
```

- [ ] **Step 2: Run test and verify failure**

Run:

```powershell
.\.venv\Scripts\python -m pytest tests\test_email_sender.py -q
```

Expected: import error for `g2b_info_system.email_sender`.

- [ ] **Step 3: Implement email sender**

```python
from __future__ import annotations

import smtplib
from email.message import EmailMessage
from pathlib import Path

from g2b_info_system.models import SmtpSettings


def validate_smtp_settings(settings: SmtpSettings) -> None:
    if not settings.host:
        raise ValueError("SMTP host is required.")
    if not settings.sender:
        raise ValueError("Sender email is required.")
    if not settings.recipient:
        raise ValueError("Recipient email is required.")
    if not settings.username:
        raise ValueError("SMTP username is required.")
    if not settings.password:
        raise ValueError("SMTP password is required.")


def build_message(
    settings: SmtpSettings,
    subject: str,
    body: str,
    attachment_path: Path,
) -> EmailMessage:
    validate_smtp_settings(settings)
    message = EmailMessage()
    message["From"] = settings.sender
    message["To"] = settings.recipient
    message["Subject"] = subject
    message.set_content(body)
    message.add_attachment(
        attachment_path.read_bytes(),
        maintype="application",
        subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=attachment_path.name,
    )
    return message


def send_email_with_attachment(
    settings: SmtpSettings,
    subject: str,
    body: str,
    attachment_path: Path,
) -> None:
    message = build_message(settings, subject, body, attachment_path)
    with smtplib.SMTP(settings.host, settings.port, timeout=20) as smtp:
        if settings.use_tls:
            smtp.starttls()
        smtp.login(settings.username, settings.password)
        smtp.send_message(message)
```

- [ ] **Step 4: Run email tests**

Run:

```powershell
.\.venv\Scripts\python -m pytest tests\test_email_sender.py -q
```

Expected: `2 passed`.

## Task 8: Main Window UI

**Files:**
- Create: `src/g2b_info_system/ui/main_window.py`
- Modify: `src/g2b_info_system/app.py`

- [ ] **Step 1: Create UI with settings, keyword list, table, and actions**

```python
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QDateEdit,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from g2b_info_system.email_sender import send_email_with_attachment
from g2b_info_system.excel_exporter import export_to_excel
from g2b_info_system.g2b_client import BUSINESS_ENDPOINTS, G2BClient
from g2b_info_system.keyword_matcher import match_notices
from g2b_info_system.models import AppSettings, Keyword, MatchedBidNotice, SmtpSettings
from g2b_info_system.storage import load_settings, save_settings


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("나라장터 공고 수집기")
        self.resize(1280, 760)
        self.settings = load_settings()
        self.results: list[MatchedBidNotice] = []
        self.last_export_path: Path | None = None

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)

        settings_box = QGroupBox("설정")
        settings_layout = QFormLayout(settings_box)
        self.service_key_input = QLineEdit(self.settings.service_key)
        self.service_key_input.setEchoMode(QLineEdit.Password)
        self.lookup_days_input = QSpinBox()
        self.lookup_days_input.setRange(1, 90)
        self.lookup_days_input.setValue(self.settings.default_lookup_days)
        settings_layout.addRow("API 인증키", self.service_key_input)
        settings_layout.addRow("기본 조회일", self.lookup_days_input)
        layout.addWidget(settings_box)

        category_box = QGroupBox("업무구분")
        category_layout = QHBoxLayout(category_box)
        self.category_checks: dict[str, QCheckBox] = {}
        for category in BUSINESS_ENDPOINTS:
            checkbox = QCheckBox(category)
            checkbox.setChecked(category in self.settings.business_categories)
            self.category_checks[category] = checkbox
            category_layout.addWidget(checkbox)
        layout.addWidget(category_box)

        keyword_box = QGroupBox("키워드")
        keyword_layout = QVBoxLayout(keyword_box)
        keyword_input_layout = QHBoxLayout()
        self.keyword_input = QLineEdit()
        self.keyword_input.setPlaceholderText("키워드 입력")
        self.important_keyword_input = QCheckBox("중요")
        add_keyword_button = QPushButton("추가")
        add_keyword_button.clicked.connect(self.add_keyword)
        delete_keyword_button = QPushButton("삭제")
        delete_keyword_button.clicked.connect(self.delete_selected_keyword)
        keyword_input_layout.addWidget(self.keyword_input)
        keyword_input_layout.addWidget(self.important_keyword_input)
        keyword_input_layout.addWidget(add_keyword_button)
        keyword_input_layout.addWidget(delete_keyword_button)
        self.keyword_list = QListWidget()
        keyword_layout.addLayout(keyword_input_layout)
        keyword_layout.addWidget(self.keyword_list)
        layout.addWidget(keyword_box)

        controls = QHBoxLayout()
        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        today = date.today()
        self.start_date.setDate(today - timedelta(days=self.settings.default_lookup_days))
        self.end_date.setDate(today)
        fetch_button = QPushButton("공고 수집")
        fetch_button.clicked.connect(self.fetch_notices)
        export_button = QPushButton("엑셀 저장")
        export_button.clicked.connect(self.export_results)
        email_button = QPushButton("메일 발송")
        email_button.clicked.connect(self.email_results)
        save_button = QPushButton("설정 저장")
        save_button.clicked.connect(self.save_current_settings)
        controls.addWidget(self.start_date)
        controls.addWidget(self.end_date)
        controls.addWidget(fetch_button)
        controls.addWidget(export_button)
        controls.addWidget(email_button)
        controls.addWidget(save_button)
        layout.addLayout(controls)

        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels([
            "업무",
            "공고번호-차수",
            "공고명",
            "공고기관",
            "수요기관",
            "입찰마감일시",
            "중요 키워드",
            "일반 키워드",
            "연관성",
        ])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        self.load_keywords()

    def load_keywords(self) -> None:
        self.keyword_list.clear()
        for keyword in self.settings.keywords:
            prefix = "중요" if keyword.importance == "important" else "일반"
            item = QListWidgetItem(f"[{prefix}] {keyword.text}")
            item.setData(Qt.UserRole, keyword.importance)
            item.setData(Qt.UserRole + 1, keyword.text)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if keyword.enabled else Qt.Unchecked)
            self.keyword_list.addItem(item)

    def current_keywords(self) -> list[Keyword]:
        keywords: list[Keyword] = []
        for row in range(self.keyword_list.count()):
            item = self.keyword_list.item(row)
            keywords.append(
                Keyword(
                    text=item.data(Qt.UserRole + 1) or item.text(),
                    enabled=item.checkState() == Qt.Checked,
                    importance=item.data(Qt.UserRole) or "normal",
                )
            )
        return keywords

    def add_keyword(self) -> None:
        text = self.keyword_input.text().strip()
        if not text:
            return
        importance = "important" if self.important_keyword_input.isChecked() else "normal"
        prefix = "중요" if importance == "important" else "일반"
        item = QListWidgetItem(f"[{prefix}] {text}")
        item.setData(Qt.UserRole, importance)
        item.setData(Qt.UserRole + 1, text)
        item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
        item.setCheckState(Qt.Checked)
        self.keyword_list.addItem(item)
        self.keyword_input.clear()
        self.important_keyword_input.setChecked(False)

    def delete_selected_keyword(self) -> None:
        for item in self.keyword_list.selectedItems():
            self.keyword_list.takeItem(self.keyword_list.row(item))

    def selected_categories(self) -> list[str]:
        return [
            category
            for category, checkbox in self.category_checks.items()
            if checkbox.isChecked()
        ]

    def save_current_settings(self) -> None:
        self.settings = AppSettings(
            service_key=self.service_key_input.text().strip(),
            default_lookup_days=self.lookup_days_input.value(),
            business_categories=self.selected_categories(),
            keywords=self.current_keywords(),
            smtp=self.settings.smtp,
        )
        save_settings(None, self.settings)
        QMessageBox.information(self, "저장 완료", "설정을 저장했습니다.")

    def fetch_notices(self) -> None:
        self.save_current_settings()
        if not self.settings.service_key:
            QMessageBox.warning(self, "인증키 필요", "API 인증키를 입력하세요.")
            return
        client = G2BClient(self.settings.service_key)
        start = self.start_date.date().toPython()
        end = self.end_date.date().toPython()
        notices = []
        try:
            for category in self.selected_categories():
                notices.extend(client.fetch_notices(category, start, end))
            self.results = match_notices(notices, self.current_keywords())
            self.populate_table()
        except Exception as exc:
            QMessageBox.critical(self, "수집 실패", str(exc))

    def populate_table(self) -> None:
        self.table.setRowCount(len(self.results))
        for row, result in enumerate(self.results):
            notice = result.notice
            values = [
                notice.business_category,
                notice.notice_number_with_sequence,
                notice.notice_name,
                notice.announcing_institution,
                notice.demand_institution,
                notice.bid_close_datetime.strftime("%Y-%m-%d %H:%M") if notice.bid_close_datetime else "",
                ", ".join(result.matched_important_keywords),
                ", ".join(result.matched_normal_keywords),
                result.relevance,
            ]
            for column, value in enumerate(values):
                self.table.setItem(row, column, QTableWidgetItem(value))

    def export_results(self) -> None:
        if not self.results:
            QMessageBox.warning(self, "저장 불가", "엑셀로 저장할 결과가 없습니다.")
            return
        filename, _ = QFileDialog.getSaveFileName(self, "엑셀 저장", "g2b_bid_results.xlsx", "Excel Files (*.xlsx)")
        if not filename:
            return
        self.last_export_path = export_to_excel(Path(filename), self.results)
        QMessageBox.information(self, "저장 완료", f"엑셀 파일을 저장했습니다.\n{self.last_export_path}")

    def email_results(self) -> None:
        if self.last_export_path is None:
            QMessageBox.warning(self, "발송 불가", "먼저 엑셀 파일을 저장하세요.")
            return
        try:
            send_email_with_attachment(
                self.settings.smtp,
                "나라장터 공고 수집 결과",
                "첨부 파일로 나라장터 공고 수집 결과를 송부합니다.",
                self.last_export_path,
            )
            QMessageBox.information(self, "발송 완료", "메일을 발송했습니다.")
        except Exception as exc:
            QMessageBox.critical(self, "발송 실패", str(exc))
```

- [ ] **Step 2: Run import check**

Run:

```powershell
.\.venv\Scripts\python -c "from g2b_info_system.ui.main_window import MainWindow; print(MainWindow.__name__)"
```

Expected: `MainWindow`.

- [ ] **Step 3: Run app smoke test**

Run:

```powershell
.\.venv\Scripts\python -m g2b_info_system.app
```

Expected: window opens. Close the window manually.

## Task 9: SMTP Settings UI

**Files:**
- Modify: `src/g2b_info_system/ui/main_window.py`

- [ ] **Step 1: Add SMTP input fields to settings box**

Add these widgets in `MainWindow.__init__` after `self.lookup_days_input`:

```python
self.smtp_host_input = QLineEdit(self.settings.smtp.host)
self.smtp_port_input = QSpinBox()
self.smtp_port_input.setRange(1, 65535)
self.smtp_port_input.setValue(self.settings.smtp.port)
self.smtp_tls_input = QCheckBox("TLS 사용")
self.smtp_tls_input.setChecked(self.settings.smtp.use_tls)
self.smtp_sender_input = QLineEdit(self.settings.smtp.sender)
self.smtp_recipient_input = QLineEdit(self.settings.smtp.recipient)
self.smtp_username_input = QLineEdit(self.settings.smtp.username)
self.smtp_password_input = QLineEdit(self.settings.smtp.password)
self.smtp_password_input.setEchoMode(QLineEdit.Password)
settings_layout.addRow("SMTP 호스트", self.smtp_host_input)
settings_layout.addRow("SMTP 포트", self.smtp_port_input)
settings_layout.addRow("", self.smtp_tls_input)
settings_layout.addRow("보내는 메일", self.smtp_sender_input)
settings_layout.addRow("받는 메일", self.smtp_recipient_input)
settings_layout.addRow("SMTP 사용자", self.smtp_username_input)
settings_layout.addRow("SMTP 비밀번호", self.smtp_password_input)
```

- [ ] **Step 2: Update settings save logic**

Replace `smtp=self.settings.smtp` in `save_current_settings` with:

```python
smtp=SmtpSettings(
    host=self.smtp_host_input.text().strip(),
    port=self.smtp_port_input.value(),
    use_tls=self.smtp_tls_input.isChecked(),
    sender=self.smtp_sender_input.text().strip(),
    recipient=self.smtp_recipient_input.text().strip(),
    username=self.smtp_username_input.text().strip(),
    password=self.smtp_password_input.text(),
),
```

- [ ] **Step 3: Run app smoke test**

Run:

```powershell
.\.venv\Scripts\python -m g2b_info_system.app
```

Expected: settings area includes SMTP inputs and saving settings preserves them.

## Task 10: Full Verification And Packaging Notes

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Run full automated test suite**

Run:

```powershell
.\.venv\Scripts\python -m pytest -q
```

Expected: all tests pass.

- [ ] **Step 2: Add packaging instructions to README**

Append:

````markdown
## Build Windows Executable

```powershell
.\.venv\Scripts\python -m PyInstaller --noconsole --name g2b-info-system src\g2b_info_system\app.py
```

The generated executable is under `dist\g2b-info-system`.

## Notes

- The app uses the official public data API, not G2B browser scraping.
- First-version supported business categories are 물품, 용역, 공사, 외자.
- Email sending requires a working SMTP account. Some providers require an app password.
- Settings are saved locally as JSON under the user's application data directory.
````

- [ ] **Step 3: Run packaging command**

Run:

```powershell
.\.venv\Scripts\python -m PyInstaller --noconsole --name g2b-info-system src\g2b_info_system\app.py
```

Expected: `dist\g2b-info-system\g2b-info-system.exe` or equivalent PyInstaller output exists.

- [ ] **Step 4: Run executable smoke test**

Run:

```powershell
.\dist\g2b-info-system\g2b-info-system.exe
```

Expected: desktop window opens. Close it manually.

## Coverage Review

- Windows desktop app: Task 8 and Task 10.
- Python implementation: Task 1 through Task 10.
- API-based collection: Task 6 and Task 8.
- User keyword add/remove/enable and importance selection: Task 3 and Task 8.
- Relevance grading by important and normal keyword matches: Task 3.
- Required bid fields: Task 2, Task 5, Task 6, and Task 8.
- Excel export: Task 5 and Task 8.
- Email attachment sending: Task 7, Task 8, and Task 9.
- Settings persistence: Task 4, Task 8, and Task 9.
- Testing: Task 3 through Task 7 and Task 10.

## Execution Choice

Plan complete and saved to `docs/superpowers/plans/2026-06-06-g2b-bid-monitor-desktop.md`. Two execution options:

1. Subagent-Driven (recommended) - dispatch a fresh subagent per task and review between tasks.
2. Inline Execution - execute tasks in this session using executing-plans with checkpoints.
