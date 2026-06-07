import os
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QDate, QTime, Qt
from PySide6.QtWidgets import QApplication, QHeaderView, QPushButton, QTableWidgetItem

from g2b_info_system.models import AppSettings, BidNotice, MatchedBidNotice, ScheduleSettings
from g2b_info_system.storage import load_settings as storage_load_settings
from g2b_info_system.ui import main_window
from g2b_info_system.ui.main_window import MainWindow


os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def get_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def make_window(monkeypatch) -> MainWindow:
    monkeypatch.setattr(main_window, "load_settings", lambda: AppSettings())
    return MainWindow()


def make_window_with_settings(monkeypatch, settings: AppSettings) -> MainWindow:
    monkeypatch.setattr(main_window, "load_settings", lambda: settings)
    return MainWindow()


def test_result_table_columns_are_user_resizable(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        assert window.table.horizontalHeader().sectionResizeMode(0) == QHeaderView.Interactive
        assert window.table.horizontalHeader().sectionsMovable() is True
        assert window.table.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOn
        assert window.table.verticalScrollBarPolicy() == Qt.ScrollBarAlwaysOn
    finally:
        window.close()
        app.processEvents()


def test_header_date_inputs_are_wide_enough_and_buttons_have_icons(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        assert window.start_date.displayFormat() == "yyyy-MM-dd"
        assert window.end_date.displayFormat() == "yyyy-MM-dd"
        assert window.start_date.minimumWidth() >= 136
        assert window.end_date.minimumWidth() >= 136
        assert window.settings_button.icon().isNull() is False
    finally:
        window.close()
        app.processEvents()


def test_fetch_loading_indicator_toggles(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        assert window.loading_label.isHidden() is True
        window.set_fetch_loading(True)

        assert window.loading_label.isHidden() is False
        assert window.fetch_button.isEnabled() is False

        window.set_fetch_loading(False)

        assert window.loading_label.isHidden() is True
        assert window.fetch_button.isEnabled() is True
    finally:
        window.close()
        app.processEvents()


def test_fetch_clears_previous_results_before_collecting(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        window.service_key_input.setText("service-key")
        window.results = [
            MatchedBidNotice(
                notice=BidNotice(
                    business_category="용역",
                    notice_number="OLD",
                    notice_sequence="000",
                    notice_name="old",
                    announcing_institution="old",
                    demand_institution="old",
                ),
                matched_important_keywords=[],
                matched_normal_keywords=[],
                relevance="하",
            )
        ]
        window.populate_table()

        def fake_collect_notices():
            assert window.results == []
            assert window.table.rowCount() == 0
            return []

        monkeypatch.setattr(window, "collect_notices", fake_collect_notices)
        monkeypatch.setattr(main_window.QMessageBox, "warning", lambda *args, **kwargs: None)
        monkeypatch.setattr(main_window.QMessageBox, "critical", lambda *args, **kwargs: None)

        window.fetch_notices()

        assert window.results == []
        assert window.table.rowCount() == 0
    finally:
        window.close()
        app.processEvents()


def test_main_window_prioritizes_notice_table_and_moves_settings_to_dialog(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        assert window.width() >= 1500
        assert window.logo_label.pixmap() is not None
        assert window.logo_label.pixmap().isNull() is False
        assert window.settings_button.text() == "설정"
        assert window.windowTitle() == "비드마이닝(Bid-Mining) v1.0.0"
        assert window.settings_dialog.windowTitle() == "설정"
        assert "자동수집:" in window.schedule_status_label.text()
        assert "Off" in window.schedule_status_label.text()
        assert "#dc2626" in window.schedule_status_label.text()
        assert window.centralWidget().objectName() == "backgroundRoot"
        assert window.centralWidget().layout().indexOf(window.notice_panel) < window.centralWidget().layout().indexOf(window.keyword_box)
        assert window.centralWidget().layout().indexOf(window.settings_dialog) == -1
    finally:
        window.close()
        app.processEvents()


def test_keyword_enter_adds_keyword_and_important_keywords_are_red(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        window.keyword_input.setText("AI")
        window.important_keyword_input.setChecked(True)
        window.keyword_input.returnPressed.emit()

        assert window.keyword_list.count() == 1
        item = window.keyword_list.item(0)
        assert item.data(Qt.UserRole) == "important"
        assert item.data(Qt.UserRole + 1) == "AI"
        assert item.foreground().color().name() == "#d92d20"
    finally:
        window.close()
        app.processEvents()


def test_demand_tab_adds_important_demand_filter(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        assert window.filter_tabs.tabText(0) == "키워드"
        assert window.filter_tabs.tabText(1) == "수요기관"

        window.demand_input.setText("항공우주연구원")
        window.important_demand_input.setChecked(True)
        window.demand_input.returnPressed.emit()

        assert window.demand_list.count() == 1
        item = window.demand_list.item(0)
        assert item.data(Qt.UserRole) == "important"
        assert item.data(Qt.UserRole + 1) == "항공우주연구원"
        assert item.foreground().color().name() == "#d92d20"
    finally:
        window.close()
        app.processEvents()


def test_keyword_and_demand_lists_are_tall_enough_for_multiple_items(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        assert window.filter_tabs.maximumHeight() == 286
        assert window.keyword_list.maximumHeight() == 196
        assert window.demand_list.maximumHeight() == 196
    finally:
        window.close()
        app.processEvents()


def test_settings_can_be_exported_and_imported_as_json(monkeypatch, tmp_path):
    app = get_app()
    window = make_window(monkeypatch)
    exported = tmp_path / "settings.json"
    save_dialog_defaults: list[str] = []
    open_dialog_defaults: list[str] = []
    original_save_settings = main_window.save_settings

    def fake_get_save_file_name(*args, **kwargs):
        save_dialog_defaults.append(args[2])
        return str(exported), "JSON Files (*.json)"

    def fake_get_open_file_name(*args, **kwargs):
        open_dialog_defaults.append(args[2])
        return str(exported), "JSON Files (*.json)"

    monkeypatch.setattr(
        main_window.QFileDialog,
        "getSaveFileName",
        fake_get_save_file_name,
    )
    monkeypatch.setattr(
        main_window.QFileDialog,
        "getOpenFileName",
        fake_get_open_file_name,
    )
    monkeypatch.setattr(main_window.QMessageBox, "information", lambda *args, **kwargs: None)
    errors: list[str] = []
    monkeypatch.setattr(main_window.QMessageBox, "critical", lambda *args, **kwargs: errors.append(str(args[-1])))
    monkeypatch.setattr(
        main_window,
        "save_settings",
        lambda path, settings: original_save_settings(path, settings) if path is not None else None,
    )
    monkeypatch.setattr(main_window, "load_settings", storage_load_settings)

    try:
        window.service_key_input.setText("portable-key")
        window.lookup_days_input.setValue(12)
        window.demand_input.setText("항공우주연구원")
        window.add_demand_filter()
        window.export_settings_file()

        window.service_key_input.setText("changed")
        window.lookup_days_input.setValue(1)
        window.import_settings_file()

        assert errors == []
        assert save_dialog_defaults == ["C:/Bid-Mining/Bid-Mining_settings.json"]
        assert open_dialog_defaults == ["C:/Bid-Mining/Bid-Mining_settings.json"]
        assert window.service_key_input.text() == "portable-key"
        assert window.lookup_days_input.value() == 12
        assert window.demand_list.item(0).data(Qt.UserRole + 1) == "항공우주연구원"
    finally:
        window.close()
        app.processEvents()


def test_reset_settings_clears_inputs_without_saving(monkeypatch):
    app = get_app()
    settings = AppSettings(
        service_key="key",
        default_lookup_days=15,
        business_categories=["용역"],
        order_notice_types=["발주계획"],
        bid_notice_types=["입찰공고"],
        keywords=[],
        demand_institutions=[],
        smtp=main_window.SmtpSettings(
            host="smtp.example.com",
            port=465,
            use_tls=True,
            sender="from@example.com",
            recipient="to@example.com",
            username="user",
            password="secret",
        ),
        schedule=ScheduleSettings(
            enabled=True,
            run_time="10:30",
            frequency="weekly",
            weekday=2,
            send_email_after_collect=True,
            output_directory="D:/Exports",
            last_run_date="2026-06-06",
            last_run_at="2026-06-06 10:30",
        ),
        table_column_widths=[100] * 14,
        table_column_order=list(range(14)),
    )
    window = make_window_with_settings(monkeypatch, settings)
    saved: list[object] = []
    questions: list[str] = []
    monkeypatch.setattr(main_window, "save_settings", lambda *args, **kwargs: saved.append(args))

    def fake_question(*args, **kwargs):
        questions.append(args[2])
        return main_window.QMessageBox.Yes

    monkeypatch.setattr(main_window.QMessageBox, "question", fake_question)

    try:
        window.keyword_input.setText("위성")
        window.add_keyword()
        window.demand_input.setText("국토지리정보원")
        window.add_demand_filter()

        window.reset_settings_controls()
        collected = window.collect_current_settings()

        assert questions == ["설정을 초기화하시겠습니까?"]
        assert saved == []
        assert collected.service_key == ""
        assert collected.default_lookup_days == 3
        assert collected.business_categories == []
        assert collected.order_notice_types == []
        assert collected.bid_notice_types == []
        assert collected.keywords == []
        assert collected.demand_institutions == []
        assert collected.smtp.host == ""
        assert collected.smtp.port == 587
        assert collected.smtp.use_tls is False
        assert collected.smtp.sender == ""
        assert collected.smtp.recipient == ""
        assert collected.smtp.username == ""
        assert collected.smtp.password == ""
        assert collected.schedule.enabled is False
        assert collected.schedule.run_time == "09:00"
        assert collected.schedule.frequency == "daily"
        assert collected.schedule.weekday == 0
        assert collected.schedule.send_email_after_collect is False
        assert collected.schedule.output_directory == "C:/Bid-Mining"
        assert collected.table_column_widths == window.current_table_column_widths()
        assert collected.table_column_order == window.current_table_column_order()
    finally:
        window.close()
        app.processEvents()


def test_reset_settings_button_has_icon(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        reset_buttons = [
            button
            for button in window.settings_dialog.findChildren(QPushButton)
            if button.text() == "설정 초기화"
        ]

        assert len(reset_buttons) == 1
        assert reset_buttons[0].icon().isNull() is False
        assert main_window.resource_path("assets/icons/reset.png").exists()
    finally:
        window.close()
        app.processEvents()


def test_excel_export_defaults_to_bid_mining_folder(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)
    save_dialog_defaults: list[str] = []

    def fake_get_save_file_name(*args, **kwargs):
        save_dialog_defaults.append(args[2])
        return "", "Excel Files (*.xlsx)"

    monkeypatch.setattr(main_window.QFileDialog, "getSaveFileName", fake_get_save_file_name)
    monkeypatch.setattr(main_window.QMessageBox, "warning", lambda *args, **kwargs: None)
    window.results = [
        MatchedBidNotice(
            notice=BidNotice(
                business_category="용역",
                notice_number="R26BK01561310",
                notice_sequence="000",
                notice_name="3차원 공간정보 자동제작 SW개발(2차) 감리",
                announcing_institution="국토교통부 국토지리정보원",
                demand_institution="국토교통부 국토지리정보원",
            ),
            matched_important_keywords=[],
            matched_normal_keywords=["공간정보"],
            relevance="중하",
        )
    ]

    try:
        window.start_date.setDate(QDate(2026, 6, 1))
        window.end_date.setDate(QDate(2026, 6, 7))
        window.export_results()

        assert len(save_dialog_defaults) == 1
        assert save_dialog_defaults[0] == "C:/Bid-Mining/Bid-Mining_results_20260601_20260607.xlsx"
    finally:
        window.close()
        app.processEvents()


def test_schedule_settings_controls_are_collected(monkeypatch, tmp_path):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        window.schedule_enabled_input.setChecked(True)
        window.schedule_frequency_input.setCurrentIndex(2)
        window.schedule_weekday_input.setCurrentIndex(1)
        window.schedule_time_input.setTime(QTime(9, 30))
        window.schedule_send_email_input.setChecked(False)
        window.schedule_output_dir_input.setText(str(tmp_path))

        collected = window.collect_current_settings()

        assert collected.schedule.enabled is True
        assert collected.schedule.run_time == "09:30"
        assert collected.schedule.frequency == "weekly"
        assert collected.schedule.weekday == 1
        assert collected.schedule.send_email_after_collect is False
        assert collected.schedule.output_directory == str(tmp_path)
    finally:
        window.close()
        app.processEvents()


def test_schedule_status_label_reflects_enabled_setting(monkeypatch):
    app = get_app()
    settings = AppSettings(
        schedule=ScheduleSettings(
            enabled=True,
            run_time="09:30",
            frequency="monthly",
            weekday=0,
            send_email_after_collect=True,
        )
    )
    window = make_window_with_settings(monkeypatch, settings)

    try:
        text = window.schedule_status_label.text()
        assert "자동수집:" in text
        assert "On" in text
        assert "#16a34a" in text
        assert "매월 첫 번째 월요일 09:30" in text
    finally:
        window.close()
        app.processEvents()


def test_schedule_time_input_is_visible_and_easy_to_edit(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        assert window.schedule_time_input.minimumWidth() >= 132
        assert window.schedule_time_input.minimumHeight() >= 36
        assert window.schedule_frequency_input.minimumHeight() == window.schedule_time_input.minimumHeight()
        assert window.schedule_weekday_input.minimumHeight() == window.schedule_time_input.minimumHeight()
        assert window.schedule_layout.labelAlignment() & Qt.AlignVCenter
        assert "QTimeEdit" in window.styleSheet()
        assert "color: #111827" in window.styleSheet()
        assert "QTimeEdit::up-button" in window.styleSheet()
        assert "width: 24px" in window.styleSheet()
    finally:
        window.close()
        app.processEvents()


def test_schedule_output_directory_defaults_to_bid_mining_folder(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        assert window.schedule_output_dir_input.text() == "C:/Bid-Mining"
        assert window.collect_current_settings().schedule.output_directory == "C:/Bid-Mining"
    finally:
        window.close()
        app.processEvents()


def test_schedule_due_respects_frequency(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        window.settings = AppSettings(schedule=ScheduleSettings(frequency="weekday"))
        assert window.is_schedule_due(datetime(2026, 6, 5, 9, 0)) is True
        assert window.is_schedule_due(datetime(2026, 6, 6, 9, 0)) is False

        window.settings = AppSettings(schedule=ScheduleSettings(frequency="weekly", weekday=0))
        assert window.is_schedule_due(datetime(2026, 6, 1, 9, 0)) is True
        assert window.is_schedule_due(datetime(2026, 6, 2, 9, 0)) is False

        window.settings = AppSettings(schedule=ScheduleSettings(frequency="monthly", weekday=0))
        assert window.is_schedule_due(datetime(2026, 6, 1, 9, 0)) is True
        assert window.is_schedule_due(datetime(2026, 6, 8, 9, 0)) is False
    finally:
        window.close()
        app.processEvents()


def test_run_scheduled_collection_exports_and_emails(monkeypatch, tmp_path):
    app = get_app()
    settings = AppSettings(
        schedule=ScheduleSettings(
            enabled=True,
            run_time="09:30",
            send_email_after_collect=True,
            output_directory=str(tmp_path),
        )
    )
    window = make_window_with_settings(monkeypatch, settings)
    result = MatchedBidNotice(
        notice=BidNotice(
            notice_type="입찰공고",
            business_category="용역",
            notice_number="BID-1",
            notice_sequence="000",
            notice_name="입찰공고",
            announcing_institution="공고기관",
            demand_institution="수요기관",
            bid_close_datetime=datetime(2026, 6, 8, 10, 30),
        ),
        matched_important_keywords=[],
        matched_normal_keywords=["입찰"],
        relevance="하",
    )
    exports: list[Path] = []
    emails: list[tuple[str, str, Path]] = []
    monkeypatch.setattr(window, "collect_notices", lambda *args, **kwargs: [result])
    monkeypatch.setattr(
        main_window,
        "export_to_excel",
        lambda path, results: exports.append(path) or path,
    )
    monkeypatch.setattr(
        main_window,
        "send_email_with_attachment",
        lambda settings, subject, body, attachment_path: emails.append((subject, body, attachment_path)),
    )

    try:
        window.start_date.setDate(QDate(2026, 6, 1))
        window.end_date.setDate(QDate(2026, 6, 7))
        window.run_scheduled_collection()

        assert exports
        assert exports[0].parent == tmp_path
        assert emails[0][0] == "[Bid-Mining] 맞춤 키워드 수집 결과 (26/06/01~26/06/07)"
        assert "2026년 6월 1일부터 6월 7일까지 등록된 입찰공고 수집 결과" in emails[0][1]
        assert emails[0][2] == exports[0]
        assert window.results == [result]
        assert window.settings.schedule.last_run_date
    finally:
        window.close()
        app.processEvents()


def test_email_results_uses_lookup_period_subject_and_body(monkeypatch, tmp_path):
    app = get_app()
    window = make_window(monkeypatch)
    attachment = tmp_path / "result.xlsx"
    attachment.write_bytes(b"excel")
    emails: list[tuple[str, str, Path]] = []
    monkeypatch.setattr(
        main_window,
        "send_email_with_attachment",
        lambda settings, subject, body, attachment_path: emails.append((subject, body, attachment_path)),
    )
    monkeypatch.setattr(main_window.QMessageBox, "information", lambda *args, **kwargs: None)

    try:
        window.start_date.setDate(QDate(2026, 6, 1))
        window.end_date.setDate(QDate(2026, 6, 7))
        window.last_export_path = attachment
        window.email_results()

        assert emails[0][0] == "[Bid-Mining] 맞춤 키워드 수집 결과 (26/06/01~26/06/07)"
        assert "키워드 기반 나라장터(G2B) 공고 수집 시스템 비드마이닝(Bid-Mining) 발송 메일입니다." in emails[0][1]
        assert "2026년 6월 1일부터 6월 7일까지 등록된 입찰공고 수집 결과" in emails[0][1]
        assert emails[0][2] == attachment
    finally:
        window.close()
        app.processEvents()


def test_result_table_restores_and_collects_column_widths(monkeypatch):
    app = get_app()
    settings = AppSettings(table_column_widths=[61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74])
    window = make_window_with_settings(monkeypatch, settings)

    try:
        assert [window.table.columnWidth(column) for column in range(window.table.columnCount())] == settings.table_column_widths

        window.table.setColumnWidth(3, 222)
        collected = window.collect_current_settings()

        assert collected.table_column_widths[3] == 222
    finally:
        window.close()
        app.processEvents()


def test_result_table_restores_and_collects_column_order(monkeypatch):
    app = get_app()
    settings = AppSettings(table_column_order=[2, 0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13])
    window = make_window_with_settings(monkeypatch, settings)

    try:
        header = window.table.horizontalHeader()

        assert window.current_table_column_order() == settings.table_column_order

        header.moveSection(header.visualIndex(3), 0)
        collected = window.collect_current_settings()

        assert collected.table_column_order[0] == 3
    finally:
        window.close()
        app.processEvents()


def test_notice_type_checklists_are_available(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        assert list(window.order_notice_type_checks) == ["발주계획", "사전규격공개", "외자규격공개", "입찰안내서"]
        assert list(window.bid_notice_type_checks) == ["입찰공고", "개찰결과", "최종낙찰자"]
        assert window.bid_notice_type_checks["입찰공고"].isChecked() is True
    finally:
        window.close()
        app.processEvents()


def test_populate_table_includes_notice_type_column(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        window.results = [
            MatchedBidNotice(
                notice=BidNotice(
                    notice_type="발주계획",
                    business_category="용역",
                    notice_number="202600001",
                    notice_sequence="",
                    notice_name="위성 자료 분석",
                    announcing_institution="공고기관",
                    demand_institution="수요기관",
                    budget_amount="123,000,000",
                ),
                matched_important_keywords=[],
                matched_normal_keywords=["위성"],
                relevance="하",
            )
        ]

        window.populate_table()

        assert window.table.columnCount() == 14
        assert window.table.horizontalHeaderItem(0).text() == "유형"
        assert window.table.horizontalHeaderItem(4).text() == "수요기관"
        assert window.table.horizontalHeaderItem(5).text() == "접수일시"
        assert window.table.horizontalHeaderItem(6).text() == "입찰공고일시"
        assert window.table.horizontalHeaderItem(7).text() == "입찰마감일시"
        assert window.table.horizontalHeaderItem(8).text() == "사업금액"
        assert window.table.horizontalHeaderItem(9).text() == "연관성"
        assert window.table.item(0, 8).text() == "123,000,000"
        assert window.table.item(0, 0).text() == "발주계획"
        assert window.table.item(0, 1).text() == "용역"
        assert window.table.item(0, 0).textAlignment() == Qt.AlignCenter
        assert window.table.item(0, 3).textAlignment() == int(Qt.AlignLeft | Qt.AlignVCenter)
        assert window.table.item(0, 4).textAlignment() == Qt.AlignCenter
    finally:
        window.close()
        app.processEvents()


def test_populate_table_splits_receipt_and_bid_close_datetime_columns(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        window.results = [
            MatchedBidNotice(
                notice=BidNotice(
                    notice_type="사전규격공개",
                    business_category="용역",
                    notice_number="PRE-1",
                    notice_sequence="",
                    notice_name="사전규격",
                    announcing_institution="공고기관",
                    demand_institution="수요기관",
                    progress_datetime=datetime(2026, 6, 4, 9, 0),
                    bid_datetime=datetime(2026, 6, 4, 10, 0),
                    bid_close_datetime=datetime(2026, 6, 5, 9, 0),
                ),
                matched_important_keywords=[],
                matched_normal_keywords=["사전"],
                relevance="하",
            ),
            MatchedBidNotice(
                notice=BidNotice(
                    notice_type="입찰공고",
                    business_category="용역",
                    notice_number="BID-1",
                    notice_sequence="000",
                    notice_name="입찰공고",
                    announcing_institution="공고기관",
                    demand_institution="수요기관",
                    progress_datetime=datetime(2026, 6, 7, 9, 0),
                    bid_datetime=datetime(2026, 6, 7, 10, 0),
                    bid_close_datetime=datetime(2026, 6, 8, 10, 30),
                    budget_amount="77,000,000",
                ),
                matched_important_keywords=[],
                matched_normal_keywords=["입찰"],
                relevance="하",
            ),
        ]

        window.populate_table()

        assert window.table.item(0, 5).text() == "2026-06-04 09:00"
        assert window.table.item(0, 6).text() == ""
        assert window.table.item(0, 7).text() == ""
        assert window.table.item(1, 5).text() == ""
        assert window.table.item(1, 6).text() == "2026-06-07 10:00"
        assert window.table.item(1, 7).text() == "2026-06-08 10:30"
        assert window.table.item(1, 8).text() == "77,000,000"
        assert window.table.item(1, 9).text() == "하"
    finally:
        window.close()
        app.processEvents()


def test_notice_name_click_opens_detail_url(monkeypatch):
    app = get_app()
    opened_urls: list[str] = []
    monkeypatch.setattr(
        main_window.QDesktopServices,
        "openUrl",
        lambda url: opened_urls.append(url.toString()),
    )
    window = make_window(monkeypatch)

    try:
        window.results = [
            MatchedBidNotice(
                notice=BidNotice(
                    notice_type="입찰공고",
                    business_category="용역",
                    notice_number="202600001",
                    notice_sequence="00",
                    notice_name="위성 자료 분석",
                    announcing_institution="공고기관",
                    demand_institution="수요기관",
                    detail_url="https://example.com/notice/202600001",
                ),
                matched_important_keywords=[],
                matched_normal_keywords=["위성"],
                relevance="하",
            )
        ]
        window.populate_table()

        window.open_notice_link_for_item(window.table.item(0, 3))

        assert opened_urls == ["https://example.com/notice/202600001"]
    finally:
        window.close()
        app.processEvents()


def test_context_menu_actions_do_not_include_notice_specific_copy(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        action_texts = [action.text() for action in window.table_context_menu.actions()]

        assert action_texts == ["복사", "행 전체 복사"]
        assert "공고번호 복사" not in action_texts
        assert "공고명 복사" not in action_texts
    finally:
        window.close()
        app.processEvents()


def test_copy_selected_cells_uses_tab_and_newline_format(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        window.table.setRowCount(2)
        window.table.setItem(0, 1, QTableWidgetItem("202600001-00"))
        window.table.setItem(0, 2, QTableWidgetItem("첫 번째 공고"))
        window.table.setItem(1, 1, QTableWidgetItem("202600002-00"))
        window.table.setItem(1, 2, QTableWidgetItem("두 번째 공고"))
        window.table.item(0, 1).setSelected(True)
        window.table.item(0, 2).setSelected(True)
        window.table.item(1, 1).setSelected(True)
        window.table.item(1, 2).setSelected(True)

        window.copy_selected_cells()

        assert app.clipboard().text() == "202600001-00\t첫 번째 공고\n202600002-00\t두 번째 공고"
    finally:
        window.close()
        app.processEvents()


def test_copy_current_row_copies_all_columns(monkeypatch):
    app = get_app()
    window = make_window(monkeypatch)

    try:
        values = [
            "입찰공고",
            "용역",
            "202600001-00",
            "분석 용역",
            "수요기관",
            "",
            "2026-06-09 09:00",
            "2026-06-10 15:00",
            "",
            "상",
            "AI",
            "데이터",
            "",
            "",
        ]
        window.table.setRowCount(1)
        for column, value in enumerate(values):
            window.table.setItem(0, column, QTableWidgetItem(value))
        window.table.setCurrentCell(0, 2)

        window.copy_current_row()

        assert app.clipboard().text() == "\t".join(values)
    finally:
        window.close()
        app.processEvents()
