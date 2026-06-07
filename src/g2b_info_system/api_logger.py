from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Mapping


API_LOG_PATH = Path("C:/Bid-Mining/logs/api_requests.log")
MAX_LOG_BYTES = 5 * 1024 * 1024


def log_api_request(
    *,
    source: str,
    status: str,
    endpoint: str,
    params: Mapping[str, object],
    message: str = "",
) -> None:
    try:
        API_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        rotate_log_if_needed()
        with API_LOG_PATH.open("a", encoding="utf-8") as log_file:
            log_file.write(format_log_line(source, status, endpoint, params, message))
    except OSError:
        pass


def log_api_response(
    *,
    source: str,
    endpoint: str,
    params: Mapping[str, object],
    total_count: int,
    item_count: int,
) -> None:
    log_api_request(
        source=source,
        status="RESPONSE",
        endpoint=endpoint,
        params=params,
        message=f"totalCount={total_count};items={item_count}",
    )


def rotate_log_if_needed() -> None:
    if not API_LOG_PATH.exists() or API_LOG_PATH.stat().st_size < MAX_LOG_BYTES:
        return
    backup_path = API_LOG_PATH.with_suffix(".log.old")
    if backup_path.exists():
        backup_path.unlink()
    API_LOG_PATH.replace(backup_path)


def format_log_line(
    source: str,
    status: str,
    endpoint: str,
    params: Mapping[str, object],
    message: str,
) -> str:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    parts = [
        timestamp,
        source,
        status,
        f"endpoint={endpoint}",
        f"page={params.get('pageNo', '')}",
        f"numRows={params.get('numOfRows', '')}",
    ]
    keyword = request_keyword(params)
    if keyword:
        parts.append(f"keyword={keyword}")
    if message:
        parts.append(f"message={message}")
    return " | ".join(parts) + "\n"


def request_keyword(params: Mapping[str, object]) -> str:
    for key in ("bidNtceNm", "bsnsNm", "bfSpecNm", "dminsttNm"):
        value = params.get(key)
        if value:
            return str(value)
    return ""
