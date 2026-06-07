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


def test_match_notice_searches_notice_name_not_institution_fields():
    notice = BidNotice(
        business_category="용역",
        notice_number="20260100001",
        notice_sequence="00",
        notice_name="데이터 분석 시스템 구축",
        announcing_institution="위성 기관",
        demand_institution="위성 수요기관",
    )

    result = match_notice(notice, [Keyword("위성")])

    assert result is None


def test_match_notice_includes_demand_filters_in_relevance():
    notice = BidNotice(
        business_category="용역",
        notice_number="20260100001",
        notice_sequence="00",
        notice_name="데이터 분석 시스템 구축",
        announcing_institution="공고기관",
        demand_institution="한국항공우주연구원",
    )

    result = match_notice(
        notice,
        [Keyword("위성")],
        [Keyword("항공우주연구원", importance="important")],
    )

    assert result is not None
    assert result.matched_important_keywords == []
    assert result.matched_important_demands == ["항공우주연구원"]
    assert result.relevance == "중"
