from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

from g2b_info_system.models import MatchedBidNotice


HEADERS = [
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


def latest_result_datetime(results: list[MatchedBidNotice]) -> datetime:
    dates = [
        value
        for result in results
        for value in (result.notice.progress_datetime, result.notice.bid_datetime, result.notice.bid_close_datetime)
        if value is not None
    ]
    if dates:
        return max(dates)
    return datetime.now()


def default_excel_path(
    directory: Path,
    results: list[MatchedBidNotice] | None = None,
    lookup_start_date: date | None = None,
    lookup_end_date: date | None = None,
) -> Path:
    if lookup_start_date and lookup_end_date:
        filename_period = f"{lookup_start_date.strftime('%Y%m%d')}_{lookup_end_date.strftime('%Y%m%d')}"
    else:
        filename_period = latest_result_datetime(results or []).strftime("%Y%m%d")
    return directory / f"Bid-Mining_results_{filename_period}.xlsx"


def export_to_excel(path: Path, results: list[MatchedBidNotice]) -> Path:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "입찰공고"
    sheet.append(HEADERS)

    for cell in sheet[1]:
        cell.font = Font(bold=True)

    for result in results:
        notice = result.notice
        progress_text = (
            notice.progress_datetime.strftime("%Y-%m-%d %H:%M")
            if notice.notice_type != "입찰공고" and notice.progress_datetime
            else ""
        )
        bid_notice_text = (
            notice.bid_datetime.strftime("%Y-%m-%d %H:%M")
            if notice.notice_type == "입찰공고" and notice.bid_datetime
            else ""
        )
        bid_text = (
            notice.bid_close_datetime.strftime("%Y-%m-%d %H:%M")
            if notice.notice_type == "입찰공고" and notice.bid_close_datetime
            else ""
        )
        sheet.append(
            [
                notice.notice_type,
                notice.business_category,
                notice.notice_number_with_sequence,
                notice.notice_name,
                notice.demand_institution,
                progress_text,
                bid_notice_text,
                bid_text,
                notice.budget_amount,
                result.relevance,
                ", ".join(result.matched_important_keywords),
                ", ".join(result.matched_normal_keywords),
                ", ".join(result.matched_important_demands),
                ", ".join(result.matched_normal_demands),
            ]
        )

    sheet.auto_filter.ref = sheet.dimensions
    widths = [16, 12, 20, 48, 24, 18, 22, 22, 16, 10, 24, 24, 24, 24]
    for index, width in enumerate(widths, start=1):
        column_letter = sheet.cell(row=1, column=index).column_letter
        sheet.column_dimensions[column_letter].width = width

    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)
    return path
