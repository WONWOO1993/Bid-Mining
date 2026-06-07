from openpyxl import load_workbook

from datetime import date, datetime

from g2b_info_system.excel_exporter import default_excel_path, export_to_excel
from g2b_info_system.models import BidNotice, MatchedBidNotice


def test_export_to_excel_writes_expected_columns(tmp_path):
    notice = BidNotice(
        business_category="용역",
        notice_number="20260100001",
        notice_sequence="00",
        notice_name="AI 기반 데이터 분석 시스템 구축",
        announcing_institution="서울특별시",
        demand_institution="서울시 데이터담당관",
        notice_type="사전규격공개",
        progress_datetime=datetime(2026, 6, 7, 9, 30),
        budget_amount="321,000,000",
    )
    output = tmp_path / "result.xlsx"

    export_to_excel(
        output,
        [
            MatchedBidNotice(
                notice=notice,
                matched_important_keywords=["AI"],
                    matched_normal_keywords=["데이터"],
                    matched_important_demands=["서울시"],
                    matched_normal_demands=[],
                    relevance="중상",
                )
            ],
    )

    workbook = load_workbook(output)
    sheet = workbook.active
    assert [cell.value for cell in sheet[1]] == [
        "유형",
        "업무",
        "공고번호-차수",
        "공고명",
        "수요기관",
        "접수일시",
        "입찰공고일시",
        "입찰마감일시",
        "사업금액",
        "연관성",
        "중요 키워드",
        "일반 키워드",
        "중요 수요기관",
        "일반 수요기관",
    ]
    assert sheet["A2"].value == "사전규격공개"
    assert sheet["B2"].value == "용역"
    assert sheet["C2"].value == "20260100001-00"
    assert sheet["F2"].value == "2026-06-07 09:30"
    assert sheet["H2"].value is None
    assert sheet["I2"].value == "321,000,000"
    assert sheet["J2"].value == "중상"
    assert sheet["K2"].value == "AI"
    assert sheet["L2"].value == "데이터"
    assert sheet["M2"].value == "서울시"


def test_default_excel_path_uses_lookup_period_even_when_result_dates_are_later(tmp_path):
    notice = BidNotice(
        business_category="용역",
        notice_number="20260100001",
        notice_sequence="00",
        notice_name="AI 기반 데이터 분석 시스템 구축",
        announcing_institution="서울특별시",
        demand_institution="서울시 데이터담당관",
        bid_datetime=datetime(2026, 6, 9, 15, 0),
        bid_close_datetime=datetime(2026, 6, 10, 15, 0),
    )

    path = default_excel_path(
        tmp_path,
        [
            MatchedBidNotice(
                notice=notice,
                matched_important_keywords=["AI"],
                matched_normal_keywords=[],
                relevance="중",
            )
        ],
        lookup_start_date=date(2026, 6, 1),
        lookup_end_date=date(2026, 6, 7),
    )

    assert path.name == "Bid-Mining_results_20260601_20260607.xlsx"
