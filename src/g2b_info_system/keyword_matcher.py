from __future__ import annotations

from g2b_info_system.models import BidNotice, Keyword, MatchedBidNotice


def normalize_keyword(text: str) -> str:
    return " ".join(text.strip().split())


def compact_text(text: str) -> str:
    return "".join(text.casefold().split())


def keyword_in_text(keyword: str, text: str) -> bool:
    normalized_keyword = normalize_keyword(keyword).casefold()
    normalized_text = text.casefold()
    return normalized_keyword in normalized_text or compact_text(normalized_keyword) in compact_text(normalized_text)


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
    return notice.notice_name.casefold()


def searchable_demand_text_for_notice(notice: BidNotice) -> str:
    return notice.demand_institution.casefold()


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


def matched_terms(active_terms: list[Keyword], text: str, importance: str) -> list[str]:
    return [
        term.text
        for term in active_terms
        if term.importance == importance and keyword_in_text(term.text, text)
    ]


def match_notice(
    notice: BidNotice,
    keywords: list[Keyword],
    demand_institutions: list[Keyword] | None = None,
) -> MatchedBidNotice | None:
    searchable_text = searchable_text_for_notice(notice)
    active_keywords = active_unique_keywords(keywords)
    demand_text = searchable_demand_text_for_notice(notice)
    active_demands = active_unique_keywords(demand_institutions or [])
    matched_important = matched_terms(active_keywords, searchable_text, "important")
    matched_normal = matched_terms(active_keywords, searchable_text, "normal")
    matched_important_demands = matched_terms(active_demands, demand_text, "important")
    matched_normal_demands = matched_terms(active_demands, demand_text, "normal")
    important_count = len(matched_important) + len(matched_important_demands)
    normal_count = len(matched_normal) + len(matched_normal_demands)
    if important_count == 0 and normal_count == 0:
        return None
    return MatchedBidNotice(
        notice=notice,
        matched_important_keywords=matched_important,
        matched_normal_keywords=matched_normal,
        relevance=relevance_for_matches(important_count, normal_count),
        matched_important_demands=matched_important_demands,
        matched_normal_demands=matched_normal_demands,
    )


def match_notices(
    notices: list[BidNotice],
    keywords: list[Keyword],
    demand_institutions: list[Keyword] | None = None,
) -> list[MatchedBidNotice]:
    results: list[MatchedBidNotice] = []
    for notice in notices:
        matched = match_notice(notice, keywords, demand_institutions)
        if matched is not None:
            results.append(matched)
    return results
