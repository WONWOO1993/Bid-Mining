from g2b_info_system.models import AppSettings, Keyword, ScheduleSettings, SmtpSettings
from g2b_info_system.storage import load_settings, save_settings


def test_save_and_load_settings(tmp_path):
    path = tmp_path / "settings.json"
    settings = AppSettings(
        service_key="abc",
        default_lookup_days=3,
        business_categories=["용역"],
        order_notice_types=["발주계획", "사전규격공개"],
        bid_notice_types=["입찰공고", "개찰결과"],
        table_column_widths=[80, 90, 120],
        table_column_order=[2, 0, 1],
        schedule=ScheduleSettings(
            enabled=True,
            run_time="09:30",
            frequency="weekly",
            weekday=2,
            send_email_after_collect=True,
            output_directory="C:/Bid-Mining",
            last_run_date="2026-06-06",
            last_run_at="2026-06-06 09:30",
        ),
        keywords=[Keyword("AI", importance="important"), Keyword("조경", enabled=False)],
        demand_institutions=[Keyword("항공우주연구원", importance="important")],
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

    assert loaded.default_lookup_days == 3
    assert loaded.business_categories == ["물품", "용역", "공사", "외자"]
    assert loaded.order_notice_types == []
    assert loaded.bid_notice_types == ["입찰공고"]
    assert loaded.table_column_widths == []
    assert loaded.table_column_order == []
    assert loaded.schedule == ScheduleSettings()
    assert loaded.schedule.output_directory == "C:/Bid-Mining"
