from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from math import ceil
import time
from typing import Any
from urllib.parse import quote_plus

import requests

from g2b_info_system import api_logger
from g2b_info_system.models import BidNotice, Keyword


BID_BASE_URL = "https://apis.data.go.kr/1230000/ad/BidPublicInfoService"
ORDER_PLAN_BASE_URL = "https://apis.data.go.kr/1230000/ao/OrderPlanSttusService"
PRE_SPEC_BASE_URL = "https://apis.data.go.kr/1230000/ao/HrcspSsstndrdInfoService"
AWARD_BASE_URL = "https://apis.data.go.kr/1230000/as/ScsbidInfoService"

BUSINESS_ENDPOINT_SUFFIXES = {
    "물품": "Thng",
    "용역": "Servc",
    "공사": "Cnstwk",
    "외자": "Frgcpt",
}

BUSINESS_ENDPOINTS = {
    business_category: f"getBidPblancListInfo{suffix}PPSSrch"
    for business_category, suffix in BUSINESS_ENDPOINT_SUFFIXES.items()
}

ORDER_NOTICE_TYPES = ["발주계획", "사전규격공개", "외자규격공개", "입찰안내서"]
BID_NOTICE_TYPES = ["입찰공고", "개찰결과", "최종낙찰자"]


@dataclass(frozen=True)
class NoticeEndpoint:
    notice_type: str
    base_url: str
    endpoints: dict[str, str]
    keyword_param: str
    number_fields: tuple[str, ...]
    sequence_fields: tuple[str, ...]
    name_fields: tuple[str, ...]
    announcing_institution_fields: tuple[str, ...]
    demand_institution_fields: tuple[str, ...]
    close_datetime_fields: tuple[str, ...]
    progress_datetime_fields: tuple[str, ...] = ()
    bid_datetime_fields: tuple[str, ...] = ()
    budget_amount_fields: tuple[str, ...] = ()
    demand_param: str = "dminsttNm"
    keyword_lookback_days: int = 0


NOTICE_ENDPOINTS = {
    "입찰공고": NoticeEndpoint(
        notice_type="입찰공고",
        base_url=BID_BASE_URL,
        endpoints=BUSINESS_ENDPOINTS,
        keyword_param="bidNtceNm",
        number_fields=("bidNtceNo", "bidPbancNo"),
        sequence_fields=("bidNtceOrd", "bidPbancOrd"),
        name_fields=("bidNtceNm", "bidPbancNm"),
        announcing_institution_fields=("ntceInsttNm",),
        demand_institution_fields=("dminsttNm",),
        close_datetime_fields=("bidClseDt",),
        bid_datetime_fields=("bidNtceDt", "ntceDt", "bidBeginDt", "bidClseDt"),
        budget_amount_fields=("bdgtAmt", "asignBdgtAmt"),
    ),
    "발주계획": NoticeEndpoint(
        notice_type="발주계획",
        base_url=ORDER_PLAN_BASE_URL,
        endpoints={
            business_category: f"getOrderPlanSttusList{suffix}PPSSrch"
            for business_category, suffix in BUSINESS_ENDPOINT_SUFFIXES.items()
        },
        keyword_param="bsnsNm",
        number_fields=("bfSpecRgstNo", "orderPlanNo", "orderPlanRegNo", "bizno"),
        sequence_fields=(),
        name_fields=("bsnsNm", "prdctClsfcNoNm", "orderPlanNm"),
        announcing_institution_fields=("orderInsttNm", "ntceInsttNm"),
        demand_institution_fields=("dminsttNm", "realDmndInsttNm", "orderInsttNm"),
        close_datetime_fields=("orderRcptDt", "orderPlanDt"),
        progress_datetime_fields=("rcptDt",),
        budget_amount_fields=("asignBdgtAmt",),
    ),
    "사전규격공개": NoticeEndpoint(
        notice_type="사전규격공개",
        base_url=PRE_SPEC_BASE_URL,
        endpoints={
            business_category: f"getPublicPrcureThngInfo{suffix}PPSSrch"
            for business_category, suffix in BUSINESS_ENDPOINT_SUFFIXES.items()
        },
        keyword_param="prdctClsfcNoNm",
        number_fields=("bfSpecRgstNo",),
        sequence_fields=(),
        name_fields=("prdctClsfcNoNm", "bfSpecNm", "bsnsNm"),
        announcing_institution_fields=("orderInsttNm", "ntceInsttNm"),
        demand_institution_fields=("rlDminsttNm", "dminsttNm", "orderInsttNm"),
        close_datetime_fields=("opninRgstClseDt", "rcptDt"),
        progress_datetime_fields=("rcptDt",),
        budget_amount_fields=("asignBdgtAmt",),
        demand_param="dminsttNm",
    ),
    "외자규격공개": NoticeEndpoint(
        notice_type="외자규격공개",
        base_url=PRE_SPEC_BASE_URL,
        endpoints={"외자": "getPublicPrcureThngInfoFrgcptPPSSrch"},
        keyword_param="prdctClsfcNoNm",
        number_fields=("bfSpecRgstNo",),
        sequence_fields=(),
        name_fields=("prdctClsfcNoNm", "bfSpecNm", "bsnsNm"),
        announcing_institution_fields=("orderInsttNm", "ntceInsttNm"),
        demand_institution_fields=("rlDminsttNm", "dminsttNm", "orderInsttNm"),
        close_datetime_fields=("opninRgstClseDt", "rcptDt"),
        progress_datetime_fields=("rcptDt",),
        budget_amount_fields=("asignBdgtAmt",),
        demand_param="dminsttNm",
    ),
    "개찰결과": NoticeEndpoint(
        notice_type="개찰결과",
        base_url=AWARD_BASE_URL,
        endpoints={
            business_category: f"getOpengResultListInfo{suffix}PPSSrch"
            for business_category, suffix in BUSINESS_ENDPOINT_SUFFIXES.items()
        },
        keyword_param="bidNtceNm",
        number_fields=("bidNtceNo", "bidPbancNo"),
        sequence_fields=("bidNtceOrd", "bidPbancOrd"),
        name_fields=("bidNtceNm", "bidPbancNm"),
        announcing_institution_fields=("ntceInsttNm",),
        demand_institution_fields=("dminsttNm",),
        close_datetime_fields=("opengDt", "bidClseDt"),
        bid_datetime_fields=("opengDt", "bidClseDt"),
    ),
    "최종낙찰자": NoticeEndpoint(
        notice_type="최종낙찰자",
        base_url=AWARD_BASE_URL,
        endpoints={
            business_category: f"getScsbidListSttus{suffix}PPSSrch"
            for business_category, suffix in BUSINESS_ENDPOINT_SUFFIXES.items()
        },
        keyword_param="bidNtceNm",
        number_fields=("bidNtceNo", "bidPbancNo"),
        sequence_fields=("bidNtceOrd", "bidPbancOrd"),
        name_fields=("bidNtceNm", "bidPbancNm"),
        announcing_institution_fields=("ntceInsttNm",),
        demand_institution_fields=("dminsttNm",),
        close_datetime_fields=("opengDt", "bidClseDt"),
        bid_datetime_fields=("opengDt", "bidClseDt"),
    ),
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
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y%m%d%H%M%S",
        "%Y%m%d%H%M",
        "%Y-%m-%d",
        "%Y%m%d",
    ):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            pass
    return None


def first_text(item: dict[str, object], fields: tuple[str, ...]) -> str:
    for field in fields:
        value = item.get(field)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def format_amount_text(value: object) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if not text:
        return ""
    normalized = text.replace(",", "")
    if normalized.isdigit():
        return f"{int(normalized):,}"
    return text


DETAIL_URL_FIELDS = (
    "bidNtceDtlUrl",
    "bfSpecDtlUrl",
    "orderPlanDtlUrl",
    "detailUrl",
    "url",
)


def g2b_single_notice_link(notice_number: str, notice_sequence: str = "000") -> str:
    sequence = notice_sequence or "000"
    return (
        "https://www.g2b.go.kr/link/PNPE027_01/single/"
        f"?bidPbancNo={quote_plus(notice_number)}&bidPbancOrd={quote_plus(sequence)}"
    )


def detail_url_for_item(
    item: dict[str, object],
    notice_number: str,
    notice_sequence: str,
    notice_type: str = "입찰공고",
) -> str:
    detail_url = first_text(item, DETAIL_URL_FIELDS)
    if detail_url.startswith(("http://", "https://")):
        return detail_url
    if not notice_number:
        return ""
    if notice_type in {"사전규격공개", "외자규격공개"}:
        return g2b_single_notice_link(notice_number, notice_sequence)

    query = quote_plus(notice_number)
    if notice_sequence:
        query = f"{query}+{quote_plus(notice_sequence)}"
    return f"https://www.g2b.go.kr/index.jsp?keyword={query}"


def normalize_items(payload: dict[str, Any]) -> list[dict[str, object]]:
    body = payload.get("response", {}).get("body", {})
    items = body.get("items", [])
    if isinstance(items, dict):
        items = items.get("item", [])
    if isinstance(items, dict):
        items = [items]
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)]


def total_count(payload: dict[str, Any]) -> int:
    body = payload.get("response", {}).get("body", {})
    try:
        return int(body.get("totalCount", 0))
    except (TypeError, ValueError):
        return 0


def item_count(payload: dict[str, Any]) -> int:
    return len(normalize_items(payload))


def active_keyword_texts(keywords: list[Keyword]) -> list[str]:
    seen: set[str] = set()
    values: list[str] = []
    for keyword in keywords:
        if not keyword.enabled:
            continue
        text = " ".join(keyword.text.strip().split())
        if not text:
            continue
        key = text.casefold()
        if key in seen:
            continue
        seen.add(key)
        values.append(text)
    return values


def compact_text(value: str) -> str:
    return "".join(value.casefold().split())


def text_matches_keyword(text: str, keyword: str) -> bool:
    normalized_keyword = " ".join(keyword.strip().split()).casefold()
    if not normalized_keyword:
        return False
    normalized_text = text.casefold()
    return normalized_keyword in normalized_text or compact_text(normalized_keyword) in compact_text(normalized_text)


class G2BClient:
    def __init__(
        self,
        service_key: str,
        base_url: str = BID_BASE_URL,
        timeout_seconds: int = 20,
        max_workers: int = 1,
        request_source: str = "manual",
        request_delay_seconds: float = 0.7,
        backoff_seconds: float = 5.0,
        max_retries: int = 2,
    ) -> None:
        self.service_key = service_key
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_workers = max(1, max_workers)
        self.request_source = request_source
        self.request_delay_seconds = max(0.0, request_delay_seconds)
        self.backoff_seconds = max(0.0, backoff_seconds)
        self.max_retries = max(0, max_retries)
        self._last_request_at = 0.0

    def fetch_notices(
        self,
        business_category: str,
        start_date: date,
        end_date: date,
        rows: int = 100,
        keyword: str | None = None,
        notice_type: str = "입찰공고",
    ) -> list[BidNotice]:
        endpoint_config = NOTICE_ENDPOINTS.get(notice_type)
        if endpoint_config is None:
            raise G2BClientError(f"지원하지 않는 공고 유형입니다: {notice_type}")
        return self.fetch_notices_for_endpoint(endpoint_config, business_category, start_date, end_date, rows, keyword)

    def fetch_selected_notices(
        self,
        notice_types: list[str],
        business_categories: list[str],
        keywords: list[Keyword],
        start_date: date,
        end_date: date,
        rows: int = 100,
        demand_institutions: list[Keyword] | None = None,
    ) -> list[BidNotice]:
        keyword_texts = active_keyword_texts(keywords)
        demand_texts = active_keyword_texts(demand_institutions or [])
        if not keyword_texts and not demand_texts:
            keyword_texts = [None]

        tasks: list[tuple[NoticeEndpoint, str, str | None, str]] = []
        for notice_type in notice_types:
            endpoint_config = NOTICE_ENDPOINTS.get(notice_type)
            if endpoint_config is None:
                continue
            for business_category in business_categories:
                if business_category not in endpoint_config.endpoints:
                    continue
                for keyword in keyword_texts:
                    tasks.append((endpoint_config, business_category, keyword, "keyword"))
                for demand_text in demand_texts:
                    tasks.append((endpoint_config, business_category, demand_text, "demand"))
        if not tasks:
            return []

        results: list[BidNotice] = []
        seen: set[tuple[str, str, str, str]] = set()
        for endpoint_config, business_category, search_text, search_kind in tasks:
            notices = self.fetch_notices_for_endpoint(
                endpoint_config,
                business_category,
                start_date,
                end_date,
                rows,
                search_text,
                search_kind,
            )
            for notice in notices:
                key = (
                    notice.notice_type,
                    notice.business_category,
                    notice.notice_number,
                    notice.notice_sequence,
                )
                if key in seen:
                    continue
                seen.add(key)
                results.append(notice)
        return results

    def fetch_notices_for_endpoint(
        self,
        endpoint_config: NoticeEndpoint,
        business_category: str,
        start_date: date,
        end_date: date,
        rows: int = 100,
        keyword: str | None = None,
        search_kind: str = "keyword",
    ) -> list[BidNotice]:
        if not self.service_key:
            raise G2BClientError("공공데이터포털 API 인증키가 필요합니다.")
        endpoint = endpoint_config.endpoints.get(business_category)
        if endpoint is None:
            raise G2BClientError(f"지원하지 않는 업무구분입니다: {business_category}")
        if search_kind == "keyword" and keyword is not None and not str(keyword).strip():
            raise G2BClientError("검색어가 비어 있어 전체 공고 조회를 중단했습니다.")

        query_start_date = start_date
        if keyword and endpoint_config.keyword_lookback_days > 0:
            query_start_date = start_date - timedelta(days=endpoint_config.keyword_lookback_days)

        def params_for_page(page: int) -> dict[str, object]:
            params: dict[str, object] = {
                "serviceKey": self.service_key,
                "pageNo": page,
                "numOfRows": rows,
                "inqryDiv": 1,
                "inqryBgnDt": format_api_datetime(query_start_date),
                "inqryEndDt": format_api_datetime(end_date, end_of_day=True),
                "type": "json",
            }
            if keyword and search_kind == "keyword":
                params[endpoint_config.keyword_param] = keyword
            elif keyword and search_kind == "demand":
                params[endpoint_config.demand_param] = keyword
            return params

        def parse_page(payload: dict[str, Any]) -> list[BidNotice]:
            parsed_notices = self.parse_list_response(business_category, payload, endpoint_config)
            if keyword and search_kind == "keyword":
                parsed_notices = [
                    notice
                    for notice in parsed_notices
                    if text_matches_keyword(notice.notice_name, keyword)
                ]
            elif keyword and search_kind == "demand":
                parsed_notices = [
                    notice
                    for notice in parsed_notices
                    if text_matches_keyword(notice.demand_institution, keyword)
                ]
            return parsed_notices

        first_params = params_for_page(1)
        first_payload = self._get_json(endpoint, first_params, endpoint_config.base_url)
        notices: list[BidNotice] = parse_page(first_payload)
        count = total_count(first_payload)
        total_pages = max(1, ceil(count / rows)) if rows > 0 else 1
        if total_pages > 1:
            for page in range(2, total_pages + 1):
                page_payload = self._get_json(endpoint, params_for_page(page), endpoint_config.base_url)
                if item_count(page_payload) == 0:
                    break
                notices.extend(parse_page(page_payload))
        return notices

    def _get_json(self, endpoint: str, params: dict[str, object], base_url: str | None = None) -> dict[str, Any]:
        url = f"{(base_url or self.base_url).rstrip('/')}/{endpoint}"
        api_logger.log_api_request(
            source=self.request_source,
            status="REQUEST",
            endpoint=endpoint,
            params=params,
        )
        try:
            response = self._request_with_retries(url, endpoint, params)
            data = response.json()
        except requests.RequestException as exc:
            api_logger.log_api_request(
                source=self.request_source,
                status=f"ERROR {exc.__class__.__name__}",
                endpoint=endpoint,
                params=params,
            )
            raise G2BClientError(f"나라장터 API 요청 실패: {exc.__class__.__name__}") from exc
        except ValueError as exc:
            api_logger.log_api_request(
                source=self.request_source,
                status="ERROR INVALID_JSON",
                endpoint=endpoint,
                params=params,
            )
            raise G2BClientError("나라장터 API 응답을 JSON으로 해석하지 못했습니다.") from exc
        if not isinstance(data, dict):
            api_logger.log_api_request(
                source=self.request_source,
                status="ERROR INVALID_RESPONSE",
                endpoint=endpoint,
                params=params,
            )
            raise G2BClientError("나라장터 API 응답 형식이 올바르지 않습니다.")
        api_logger.log_api_response(
            source=self.request_source,
            endpoint=endpoint,
            params=params,
            total_count=total_count(data),
            item_count=item_count(data),
        )
        self._raise_for_api_error(data)
        return data

    def _request_with_retries(self, url: str, endpoint: str, params: dict[str, object]) -> requests.Response:
        for attempt in range(self.max_retries + 1):
            self._throttle_request()
            response = requests.get(url, params=params, timeout=self.timeout_seconds)
            try:
                response.raise_for_status()
                return response
            except requests.HTTPError as exc:
                status_code = exc.response.status_code if exc.response is not None else "unknown"
                api_logger.log_api_request(
                    source=self.request_source,
                    status=f"ERROR HTTP {status_code}",
                    endpoint=endpoint,
                    params=params,
                )
                if status_code not in {427, 429, 503} or attempt >= self.max_retries:
                    raise G2BClientError(
                        f"나라장터 API 요청 실패: HTTP {status_code}. "
                        "API 요청 제한 또는 인증키 승인 상태를 확인하세요."
                    ) from exc
                wait_seconds = self.backoff_seconds * (2**attempt)
                api_logger.log_api_request(
                    source=self.request_source,
                    status="BACKOFF",
                    endpoint=endpoint,
                    params=params,
                    message=f"retry_after={wait_seconds}",
                )
                time.sleep(wait_seconds)
        raise G2BClientError("나라장터 API 요청 재시도 한도를 초과했습니다.")

    def _throttle_request(self) -> None:
        if self.request_delay_seconds <= 0:
            return
        now = time.monotonic()
        elapsed = now - self._last_request_at
        if self._last_request_at and elapsed < self.request_delay_seconds:
            time.sleep(round(self.request_delay_seconds - elapsed, 3))
        self._last_request_at = time.monotonic()

    def _raise_for_api_error(self, payload: dict[str, Any]) -> None:
        header = payload.get("response", {}).get("header", {})
        if not isinstance(header, dict):
            return
        result_code = str(header.get("resultCode", "")).strip()
        result_message = str(header.get("resultMsg", "")).strip()
        if result_code and result_code not in {"00", "03"}:
            message = result_message or "공공데이터포털 API 오류가 발생했습니다."
            raise G2BClientError(f"나라장터 API 오류: {message} (resultCode={result_code})")

    def parse_list_response(
        self,
        business_category: str,
        payload: dict[str, Any],
        endpoint_config: NoticeEndpoint | None = None,
    ) -> list[BidNotice]:
        endpoint_config = endpoint_config or NOTICE_ENDPOINTS["입찰공고"]
        notices: list[BidNotice] = []
        for item in normalize_items(payload):
            notice_number = first_text(item, endpoint_config.number_fields)
            notice_sequence = first_text(item, endpoint_config.sequence_fields)
            notices.append(
                BidNotice(
                    notice_type=endpoint_config.notice_type,
                    business_category=business_category,
                    notice_number=notice_number,
                    notice_sequence=notice_sequence,
                    notice_name=first_text(item, endpoint_config.name_fields),
                    announcing_institution=first_text(item, endpoint_config.announcing_institution_fields),
                    demand_institution=first_text(item, endpoint_config.demand_institution_fields),
                    detail_url=detail_url_for_item(
                        item,
                        notice_number,
                        notice_sequence,
                        endpoint_config.notice_type,
                    ),
                    bid_close_datetime=parse_bid_close_datetime(first_text(item, endpoint_config.close_datetime_fields)),
                    progress_datetime=parse_bid_close_datetime(first_text(item, endpoint_config.progress_datetime_fields)),
                    bid_datetime=parse_bid_close_datetime(first_text(item, endpoint_config.bid_datetime_fields)),
                    budget_amount=format_amount_text(first_text(item, endpoint_config.budget_amount_fields)),
                )
            )
        return notices
