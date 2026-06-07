from datetime import datetime
from unittest.mock import Mock

import requests
import pytest
from g2b_info_system import api_logger
from g2b_info_system.g2b_client import (
    BUSINESS_ENDPOINTS,
    G2BClient,
    G2BClientError,
    NOTICE_ENDPOINTS,
    g2b_single_notice_link,
    parse_bid_close_datetime,
)
from g2b_info_system.models import Keyword


def test_client_defaults_to_safe_rate_limited_mode():
    client = G2BClient("service-key")

    assert client.max_workers == 1
    assert client.request_delay_seconds >= 0.5
    assert client.max_retries >= 2


def test_business_endpoints_cover_first_version_categories():
    assert BUSINESS_ENDPOINTS == {
        "물품": "getBidPblancListInfoThngPPSSrch",
        "용역": "getBidPblancListInfoServcPPSSrch",
        "공사": "getBidPblancListInfoCnstwkPPSSrch",
        "외자": "getBidPblancListInfoFrgcptPPSSrch",
    }


def test_parse_bid_close_datetime_accepts_api_format():
    assert parse_bid_close_datetime("2026-06-10 15:00") == datetime(2026, 6, 10, 15, 0)
    assert parse_bid_close_datetime("2026-06-10 15:00:30") == datetime(2026, 6, 10, 15, 0, 30)
    assert parse_bid_close_datetime("20260610150030") == datetime(2026, 6, 10, 15, 0, 30)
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
                        "bidNtceDt": "2026-06-01 09:00:30",
                        "bidNtceDtlUrl": "https://example.com/detail",
                        "bdgtAmt": "123456789",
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
    assert notices[0].detail_url == "https://example.com/detail"
    assert notices[0].bid_datetime == datetime(2026, 6, 1, 9, 0, 30)
    assert notices[0].bid_close_datetime == datetime(2026, 6, 10, 15, 0)
    assert notices[0].budget_amount == "123,456,789"
    assert notices[0].raw == {}


def test_api_error_response_raises_clear_message():
    payload = {
        "response": {
            "header": {
                "resultCode": "30",
                "resultMsg": "SERVICE KEY IS NOT REGISTERED ERROR.",
            }
        }
    }

    with pytest.raises(G2BClientError, match="SERVICE KEY IS NOT REGISTERED"):
        G2BClient("service-key")._raise_for_api_error(payload)


def test_bid_notice_budget_amount_falls_back_to_assigned_budget_amount():
    payload = {
        "response": {
            "body": {
                "items": [
                    {
                        "bidNtceNo": "R26BK01561310",
                        "bidNtceOrd": "000",
                        "bidNtceNm": "공간정보 감리",
                        "asignBdgtAmt": "290000000",
                    }
                ]
            }
        }
    }

    notices = G2BClient("service-key").parse_list_response("용역", payload)

    assert notices[0].budget_amount == "290,000,000"


def test_http_error_message_does_not_leak_service_key(monkeypatch):
    response = Mock()
    response.status_code = 401
    response.raise_for_status.side_effect = requests.HTTPError(response=response)
    monkeypatch.setattr(requests, "get", Mock(return_value=response))

    with pytest.raises(G2BClientError) as exc_info:
        G2BClient("secret-value").fetch_notices(
            business_category="물품",
            start_date=datetime(2026, 6, 1).date(),
            end_date=datetime(2026, 6, 6).date(),
        )

    message = str(exc_info.value)
    assert "HTTP 401" in message
    assert "secret-value" not in message
    assert "serviceKey" not in message


def test_fetch_notices_sends_keyword_as_notice_name_filter(monkeypatch):
    responses = []
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {"items": [], "totalCount": 0},
        }
    }
    responses.append(response)
    requests_get = Mock(return_value=response)
    monkeypatch.setattr(requests, "get", requests_get)

    G2BClient("service-key").fetch_notices(
        business_category="용역",
        start_date=datetime(2026, 6, 1).date(),
        end_date=datetime(2026, 6, 6).date(),
        keyword="위성",
    )

    params = requests_get.call_args_list[0].kwargs["params"]
    assert params["bidNtceNm"] == "위성"
    assert params["inqryBgnDt"] == "202606010000"


def test_fetch_notices_logs_api_request_without_service_key(monkeypatch, tmp_path):
    log_path = tmp_path / "api_requests.log"
    monkeypatch.setattr(api_logger, "API_LOG_PATH", log_path)
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {"items": [], "totalCount": 0},
        }
    }
    monkeypatch.setattr(requests, "get", Mock(return_value=response))

    G2BClient("secret-service-key", request_source="manual").fetch_notices(
        business_category="용역",
        start_date=datetime(2026, 6, 1).date(),
        end_date=datetime(2026, 6, 6).date(),
        keyword="공간정보",
    )

    log_text = log_path.read_text(encoding="utf-8")
    assert "manual" in log_text
    assert "REQUEST" in log_text
    assert "getBidPblancListInfoServcPPSSrch" in log_text
    assert "keyword=공간정보" in log_text
    assert "page=1" in log_text
    assert "secret-service-key" not in log_text
    assert "serviceKey" not in log_text


def test_bid_notice_search_uses_selected_start_date(monkeypatch):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {
                "items": [
                    {
                        "bidNtceNo": "R26BK01541587",
                        "bidNtceOrd": "000",
                        "bidNtceNm": "(용역)후속 산림위성 임무도입 및 개발사양 설계 연구",
                        "bidNtceDt": "2026-05-26 10:00",
                        "bidClseDt": "2026-06-08 10:00",
                    }
                ],
                "totalCount": 1,
            },
        }
    }
    requests_get = Mock(return_value=response)
    monkeypatch.setattr(requests, "get", requests_get)

    notices = G2BClient("service-key").fetch_notices(
        business_category="용역",
        start_date=datetime(2026, 5, 30).date(),
        end_date=datetime(2026, 6, 6).date(),
        keyword="산림위성",
    )

    params = requests_get.call_args.kwargs["params"]
    assert params["inqryBgnDt"] == "202605300000"
    assert [notice.notice_number_with_sequence for notice in notices] == ["R26BK01541587-000"]


def test_bid_notice_keyword_search_does_not_fall_back_to_unfiltered_fetch(monkeypatch):
    empty_keyword_response = Mock()
    empty_keyword_response.raise_for_status.return_value = None
    empty_keyword_response.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {"items": [], "totalCount": 0},
        }
    }
    requests_get = Mock(return_value=empty_keyword_response)
    monkeypatch.setattr(requests, "get", requests_get)

    notices = G2BClient("service-key").fetch_notices(
        business_category="용역",
        start_date=datetime(2026, 6, 1).date(),
        end_date=datetime(2026, 6, 6).date(),
        keyword="공간정보",
    )

    keyword_params = requests_get.call_args_list[0].kwargs["params"]
    assert keyword_params["bidNtceNm"] == "공간정보"
    assert requests_get.call_count == 1
    assert notices == []


def test_keyword_search_rejects_blank_keyword_before_request(monkeypatch):
    requests_get = Mock()
    monkeypatch.setattr(requests, "get", requests_get)

    with pytest.raises(G2BClientError, match="검색어"):
        G2BClient("service-key").fetch_notices_for_endpoint(
            NOTICE_ENDPOINTS["입찰공고"],
            "용역",
            datetime(2026, 6, 1).date(),
            datetime(2026, 6, 6).date(),
            keyword="",
            search_kind="keyword",
        )

    assert requests_get.call_count == 0


def test_fetch_selected_notices_sends_demand_institution_filter(monkeypatch):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {
                "items": [
                    {
                        "bidNtceNo": "202600001",
                        "bidNtceOrd": "00",
                        "bidNtceNm": "위성 데이터 분석",
                        "dminsttNm": "한국항공우주연구원",
                    }
                ],
                "totalCount": 1,
            },
        }
    }
    requests_get = Mock(return_value=response)
    monkeypatch.setattr(requests, "get", requests_get)

    notices = G2BClient("service-key").fetch_selected_notices(
        notice_types=["입찰공고"],
        business_categories=["용역"],
        keywords=[],
        demand_institutions=[Keyword("항공우주연구원", importance="important")],
        start_date=datetime(2026, 6, 1).date(),
        end_date=datetime(2026, 6, 6).date(),
    )

    params = requests_get.call_args.kwargs["params"]
    assert params["dminsttNm"] == "항공우주연구원"
    assert params["inqryBgnDt"] == "202606010000"
    assert notices[0].demand_institution == "한국항공우주연구원"


def test_fetch_selected_notices_requests_order_and_bid_notice_types(monkeypatch):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {"items": [], "totalCount": 0},
        }
    }
    requests_get = Mock(return_value=response)
    monkeypatch.setattr(requests, "get", requests_get)

    G2BClient("service-key", max_workers=1).fetch_selected_notices(
        notice_types=["사전규격공개", "입찰공고"],
        business_categories=["용역"],
        keywords=[Keyword("산림위성")],
        start_date=datetime(2026, 5, 30).date(),
        end_date=datetime(2026, 6, 6).date(),
    )

    urls = [call.args[0] for call in requests_get.call_args_list]
    assert len(urls) >= 2
    assert any("HrcspSsstndrdInfoService" in url for url in urls)
    assert any("BidPublicInfoService" in url for url in urls)


def test_fetch_notices_collects_all_pages_from_total_count(monkeypatch):
    first = Mock()
    first.raise_for_status.return_value = None
    first.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {
                "items": [
                    {
                        "bidNtceNo": "202600001",
                        "bidNtceOrd": "00",
                        "bidNtceNm": "위성 분석 용역",
                    }
                ],
                "totalCount": 3,
            },
        }
    }
    second = Mock()
    second.raise_for_status.return_value = None
    second.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {
                "items": [
                    {
                        "bidNtceNo": "202600002",
                        "bidNtceOrd": "00",
                        "bidNtceNm": "위성 자료 처리",
                    },
                    {
                        "bidNtceNo": "202600003",
                        "bidNtceOrd": "00",
                        "bidNtceNm": "위성 통신 장비",
                    },
                ],
                "totalCount": 3,
            },
        }
    }
    requests_get = Mock(side_effect=[first, second])
    monkeypatch.setattr(requests, "get", requests_get)

    notices = G2BClient("service-key").fetch_notices(
        business_category="용역",
        start_date=datetime(2026, 6, 1).date(),
        end_date=datetime(2026, 6, 6).date(),
        keyword="위성",
        rows=2,
    )

    assert [notice.notice_number for notice in notices] == ["202600001", "202600002", "202600003"]
    assert [call.kwargs["params"]["pageNo"] for call in requests_get.call_args_list] == [1, 2]


def test_fetch_notices_fetches_pages_sequentially_with_delay(monkeypatch):
    first = Mock()
    first.raise_for_status.return_value = None
    first.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {"items": [{"bidNtceNo": "1", "bidNtceNm": "첫 페이지"}], "totalCount": 3},
        }
    }
    second = Mock()
    second.raise_for_status.return_value = None
    second.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {"items": [{"bidNtceNo": "2", "bidNtceNm": "두 번째 페이지"}], "totalCount": 3},
        }
    }
    third = Mock()
    third.raise_for_status.return_value = None
    third.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {"items": [{"bidNtceNo": "3", "bidNtceNm": "세 번째 페이지"}], "totalCount": 3},
        }
    }
    events: list[str] = []

    def fake_get(*args, **kwargs):
        events.append(f"request-{kwargs['params']['pageNo']}")
        return [first, second, third][len([event for event in events if event.startswith("request-")]) - 1]

    def fake_sleep(seconds):
        events.append(f"sleep-{seconds}")

    monkeypatch.setattr(requests, "get", fake_get)
    monkeypatch.setattr("g2b_info_system.g2b_client.time.sleep", fake_sleep)

    G2BClient("service-key", request_delay_seconds=0.5).fetch_notices(
        business_category="용역",
        start_date=datetime(2026, 6, 1).date(),
        end_date=datetime(2026, 6, 6).date(),
        rows=1,
    )

    request_events = [event for event in events if event.startswith("request-")]
    sleep_events = [event for event in events if event.startswith("sleep-")]
    assert request_events == ["request-1", "request-2", "request-3"]
    assert len(sleep_events) == 2
    assert all(float(event.removeprefix("sleep-")) >= 0.49 for event in sleep_events)


def test_fetch_notices_stops_when_additional_page_is_empty(monkeypatch):
    first = Mock()
    first.raise_for_status.return_value = None
    first.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {
                "items": [
                    {
                        "bidNtceNo": "202600001",
                        "bidNtceOrd": "00",
                        "bidNtceNm": "위성 영상 분석",
                    }
                ],
                "totalCount": 500,
            },
        }
    }
    empty_second = Mock()
    empty_second.raise_for_status.return_value = None
    empty_second.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {"items": [], "totalCount": 500},
        }
    }
    requests_get = Mock(side_effect=[first, empty_second])
    monkeypatch.setattr(requests, "get", requests_get)

    notices = G2BClient("service-key", request_delay_seconds=0).fetch_notices(
        business_category="용역",
        start_date=datetime(2026, 6, 1).date(),
        end_date=datetime(2026, 6, 6).date(),
        rows=100,
        keyword="위성",
    )

    assert [notice.notice_number for notice in notices] == ["202600001"]
    assert [call.kwargs["params"]["pageNo"] for call in requests_get.call_args_list] == [1, 2]


def test_fetch_notices_logs_response_counts(monkeypatch, tmp_path):
    log_path = tmp_path / "api_requests.log"
    monkeypatch.setattr(api_logger, "API_LOG_PATH", log_path)
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {
                "items": [
                    {
                        "bidNtceNo": "202600001",
                        "bidNtceOrd": "00",
                        "bidNtceNm": "공간정보 분석",
                    }
                ],
                "totalCount": 1,
            },
        }
    }
    monkeypatch.setattr(requests, "get", Mock(return_value=response))

    G2BClient("service-key", request_delay_seconds=0).fetch_notices(
        business_category="용역",
        start_date=datetime(2026, 6, 1).date(),
        end_date=datetime(2026, 6, 6).date(),
        keyword="공간정보",
    )

    log_text = log_path.read_text(encoding="utf-8")
    assert "RESPONSE" in log_text
    assert "totalCount=1" in log_text
    assert "items=1" in log_text


def test_rate_limit_http_errors_backoff_and_retry(monkeypatch):
    throttled_response = Mock()
    throttled_response.status_code = 429
    throttled_response.raise_for_status.side_effect = requests.HTTPError(response=throttled_response)
    ok_response = Mock()
    ok_response.raise_for_status.return_value = None
    ok_response.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {"items": [], "totalCount": 0},
        }
    }
    requests_get = Mock(side_effect=[throttled_response, ok_response])
    sleeps: list[float] = []
    monkeypatch.setattr(requests, "get", requests_get)
    monkeypatch.setattr("g2b_info_system.g2b_client.time.sleep", lambda seconds: sleeps.append(seconds))

    G2BClient("service-key", request_delay_seconds=0, backoff_seconds=5, max_retries=2).fetch_notices(
        business_category="용역",
        start_date=datetime(2026, 6, 1).date(),
        end_date=datetime(2026, 6, 6).date(),
    )

    assert requests_get.call_count == 2
    assert sleeps == [5]


def test_parse_order_plan_response_sets_notice_type_and_name():
    payload = {
        "response": {
            "body": {
                "items": [
                    {
                        "orderPlanNo": "OP-1",
                        "bsnsNm": "위성 자료 분석 발주계획",
                        "orderInsttNm": "발주기관",
                        "dminsttNm": "수요기관",
                        "rcptDt": "2026-06-03 15:30:00",
                        "orderPlanDt": "2026-06-04",
                        "asignBdgtAmt": "987654321",
                    }
                ]
            }
        }
    }

    notices = G2BClient("service-key").parse_list_response("용역", payload, NOTICE_ENDPOINTS["발주계획"])

    assert notices[0].notice_type == "발주계획"
    assert notices[0].notice_name == "위성 자료 분석 발주계획"
    assert notices[0].notice_number == "OP-1"
    assert notices[0].progress_datetime == datetime(2026, 6, 3, 15, 30)
    assert notices[0].budget_amount == "987,654,321"


def test_pre_spec_response_uses_rcpt_datetime_for_progress_datetime():
    payload = {
        "response": {
            "body": {
                "items": [
                    {
                        "bfSpecRgstNo": "R26BK01449070",
                        "bfSpecNm": "위성 자료 분석 사전규격",
                        "bfSpecRgstDt": "2026-06-01 09:00:00",
                        "rcptDt": "2026-06-02 10:30:00",
                        "asignBdgtAmt": "456789000",
                    }
                ]
            }
        }
    }

    notices = G2BClient("service-key").parse_list_response("용역", payload, NOTICE_ENDPOINTS["사전규격공개"])

    assert notices[0].progress_datetime == datetime(2026, 6, 2, 10, 30)
    assert notices[0].budget_amount == "456,789,000"


def test_pre_spec_search_uses_product_classification_name_parameter(monkeypatch):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {"items": [], "totalCount": 0},
        }
    }
    requests_get = Mock(return_value=response)
    monkeypatch.setattr(requests, "get", requests_get)

    G2BClient("service-key").fetch_notices(
        business_category="용역",
        start_date=datetime(2026, 6, 1).date(),
        end_date=datetime(2026, 6, 7).date(),
        keyword="공간정보",
        notice_type="사전규격공개",
    )

    params = requests_get.call_args.kwargs["params"]
    assert params["prdctClsfcNoNm"] == "공간정보"
    assert "bfSpecNm" not in params


def test_pre_spec_response_prefers_product_classification_name_as_notice_name():
    payload = {
        "response": {
            "body": {
                "items": [
                    {
                        "bfSpecRgstNo": "R26BD00000001",
                        "bfSpecNm": "사전규격 제목",
                        "prdctClsfcNoNm": "2026년 공간정보산업 통계조사",
                    }
                ]
            }
        }
    }

    notices = G2BClient("service-key").parse_list_response("용역", payload, NOTICE_ENDPOINTS["사전규격공개"])

    assert notices[0].notice_name == "2026년 공간정보산업 통계조사"


def test_pre_spec_response_uses_next_g2b_single_notice_link_when_detail_url_missing():
    payload = {
        "response": {
            "body": {
                "items": [
                    {
                        "bfSpecRgstNo": "R26BK01449070",
                        "bfSpecNm": "위성 자료 분석 사전규격",
                    }
                ]
            }
        }
    }

    notices = G2BClient("service-key").parse_list_response("용역", payload, NOTICE_ENDPOINTS["사전규격공개"])

    assert notices[0].detail_url == g2b_single_notice_link("R26BK01449070")


def test_fetch_selected_notices_deduplicates_keyword_results(monkeypatch):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {
                "items": [
                    {
                        "bidNtceNo": "202600001",
                        "bidNtceOrd": "00",
                        "bidNtceNm": "위성 데이터 분석",
                    }
                ],
                "totalCount": 1,
            },
        }
    }
    monkeypatch.setattr(requests, "get", Mock(return_value=response))

    notices = G2BClient("service-key").fetch_selected_notices(
        notice_types=["입찰공고"],
        business_categories=["용역"],
        keywords=[Keyword("위성"), Keyword("데이터")],
        start_date=datetime(2026, 6, 1).date(),
        end_date=datetime(2026, 6, 6).date(),
    )

    assert len(notices) == 1


def test_fetch_selected_notices_runs_all_combinations_and_deduplicates(monkeypatch):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "response": {
            "header": {"resultCode": "00"},
            "body": {
                "items": [
                    {
                        "bidNtceNo": "202600001",
                        "bidNtceOrd": "00",
                        "bidNtceNm": "위성 데이터 분석",
                    }
                ],
                "totalCount": 1,
            },
        }
    }
    requests_get = Mock(return_value=response)
    monkeypatch.setattr(requests, "get", requests_get)

    notices = G2BClient("service-key", max_workers=4).fetch_selected_notices(
        notice_types=["입찰공고"],
        business_categories=["물품", "용역"],
        keywords=[Keyword("위성"), Keyword("데이터")],
        start_date=datetime(2026, 6, 1).date(),
        end_date=datetime(2026, 6, 6).date(),
    )

    assert len(notices) == 2
    assert requests_get.call_count == 4
