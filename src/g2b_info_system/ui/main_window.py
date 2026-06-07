from __future__ import annotations

import gc
from dataclasses import replace
from datetime import date, datetime, timedelta
from pathlib import Path
import sys

from PySide6.QtCore import QTime, QTimer, QSize, Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from g2b_info_system.email_sender import build_collection_email_content, send_email_with_attachment
from g2b_info_system.excel_exporter import default_excel_path, export_to_excel
from g2b_info_system.g2b_client import BID_NOTICE_TYPES, BUSINESS_ENDPOINTS, G2BClient, ORDER_NOTICE_TYPES
from g2b_info_system.keyword_matcher import match_notices
from g2b_info_system.models import (
    DEFAULT_SCHEDULE_OUTPUT_DIRECTORY,
    AppSettings,
    Keyword,
    MatchedBidNotice,
    ScheduleSettings,
    SmtpSettings,
)
from g2b_info_system.storage import load_settings, save_settings


def resource_path(relative_path: str) -> Path:
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    return base_path / relative_path


def asset_icon(name: str) -> QIcon:
    return QIcon(str(resource_path(f"assets/icons/{name}.png")))


SCHEDULE_FREQUENCY_OPTIONS = [
    ("daily", "매일"),
    ("weekday", "평일만"),
    ("weekly", "주 1회"),
    ("monthly", "월 1회"),
]

WEEKDAY_LABELS = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]

DEFAULT_TABLE_COLUMN_WIDTHS = [90, 80, 160, 360, 180, 150, 170, 170, 120, 90, 180, 180, 180, 180]


class BackgroundWidget(QWidget):
    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor("#fbfdff"))

        dot_pen = QPen(QColor(70, 132, 190, 28))
        dot_pen.setWidth(1)
        painter.setPen(dot_pen)
        spacing = 18
        for x in range(12, self.width(), spacing):
            for y in range(12, self.height(), spacing):
                painter.drawPoint(x, y)

        line_pen = QPen(QColor(42, 96, 170, 30))
        line_pen.setWidth(1)
        painter.setPen(line_pen)
        nodes = [
            (90, 110),
            (310, 250),
            (520, 145),
            (820, 95),
            (1110, 210),
            (1400, 125),
            (1320, 720),
            (940, 650),
            (610, 760),
            (210, 690),
        ]
        for start, end in zip(nodes, nodes[1:]):
            painter.drawLine(start[0], start[1], end[0], end[1])

        accent_colors = ["#2f7eea", "#46b6ff", "#284eb7", "#7cc8ff"]
        for index, (x, y) in enumerate(nodes):
            color = QColor(accent_colors[index % len(accent_colors)])
            color.setAlpha(55)
            painter.setBrush(color)
            painter.setPen(Qt.NoPen)
            radius = 7 if index % 3 else 10
            painter.drawEllipse(x - radius, y - radius, radius * 2, radius * 2)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("비드마이닝(Bid-Mining) v1.0.0")
        self.setWindowIcon(QIcon(str(resource_path("assets/app_icon.ico"))))
        self.resize(1560, 920)
        self.setMinimumSize(1280, 760)
        self.settings = load_settings()
        self.results: list[MatchedBidNotice] = []
        self.last_export_path: Path | None = None
        self.service_key_visible = False

        root = BackgroundWidget()
        root.setObjectName("backgroundRoot")
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(14)

        self.settings_dialog = self.create_settings_dialog()
        layout.addWidget(self.create_header())
        self.notice_panel = self.create_notice_panel()
        layout.addWidget(self.notice_panel, 1)
        self.filter_tabs = self.create_filter_tabs()
        self.keyword_box = self.filter_tabs
        layout.addWidget(self.filter_tabs)

        self.apply_design()
        self.load_keywords()
        self.load_demand_filters()
        self.update_schedule_status_label()
        self.schedule_timer = QTimer(self)
        self.schedule_timer.timeout.connect(self.check_scheduled_collection)
        self.schedule_timer.start(60_000)

    def create_header(self) -> QWidget:
        header = QFrame()
        header.setObjectName("appHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 14, 18, 14)
        header_layout.setSpacing(12)

        self.logo_label = QLabel()
        self.logo_label.setObjectName("logoLabel")
        logo = QPixmap(str(resource_path("assets/3DLabs_logo.png")))
        self.logo_label.setPixmap(logo.scaled(118, 74, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.logo_label.setFixedSize(124, 78)
        self.logo_label.setAlignment(Qt.AlignCenter)
        header_layout.addWidget(self.logo_label)

        title_area = QVBoxLayout()
        title_area.setSpacing(2)
        title = QLabel("비드마이닝(Bid-Mining) v1.0.0")
        title.setObjectName("appTitle")
        subtitle = QLabel("키워드 기반 나라장터(G2B) 공고 수집 시스템")
        subtitle.setObjectName("appSubtitle")
        title_area.addWidget(title)
        title_area.addWidget(subtitle)
        self.schedule_status_label = QLabel()
        self.schedule_status_label.setObjectName("sectionHint")
        title_area.addWidget(self.schedule_status_label)
        header_layout.addLayout(title_area)
        header_layout.addStretch(1)

        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDisplayFormat("yyyy-MM-dd")
        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDisplayFormat("yyyy-MM-dd")
        today = date.today()
        self.start_date.setDate(today - timedelta(days=self.settings.default_lookup_days))
        self.end_date.setDate(today)
        self.start_date.setMinimumWidth(136)
        self.end_date.setMinimumWidth(136)
        header_layout.addWidget(QLabel("기간"))
        header_layout.addWidget(self.start_date)
        header_layout.addWidget(self.end_date)

        self.fetch_button = QPushButton("공고 수집")
        self.fetch_button.setObjectName("primaryButton")
        self.fetch_button.setIcon(asset_icon("search-white"))
        self.fetch_button.clicked.connect(self.fetch_notices)
        export_button = QPushButton("엑셀 저장")
        export_button.setIcon(asset_icon("excel"))
        export_button.clicked.connect(self.export_results)
        email_button = QPushButton("메일 발송")
        email_button.setIcon(asset_icon("mail"))
        email_button.clicked.connect(self.email_results)
        self.settings_button = QPushButton("설정")
        self.settings_button.setIcon(asset_icon("settings"))
        self.settings_button.clicked.connect(self.show_settings_dialog)
        for button in (self.fetch_button, export_button, email_button, self.settings_button):
            button.setIconSize(QSize(17, 17))

        header_layout.addWidget(self.fetch_button)
        header_layout.addWidget(export_button)
        header_layout.addWidget(email_button)
        header_layout.addWidget(self.settings_button)
        return header

    def create_notice_panel(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("noticePanel")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(16, 14, 16, 16)
        panel_layout.setSpacing(10)

        title_row = QHBoxLayout()
        title = QLabel("공고 목록")
        title.setObjectName("sectionTitle")
        hint = QLabel("공고명을 클릭하면 나라장터 화면을 엽니다.")
        hint.setObjectName("sectionHint")
        self.loading_label = QLabel("공고 수집 중...")
        self.loading_label.setObjectName("loadingLabel")
        self.loading_label.setVisible(False)
        title_row.addWidget(title)
        title_row.addWidget(hint)
        title_row.addStretch(1)
        title_row.addWidget(self.loading_label)
        panel_layout.addLayout(title_row)

        self.table = QTableWidget(0, 14)
        self.table.setHorizontalHeaderLabels(
            [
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
        )
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectItems)
        self.table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table.horizontalHeader().setSectionsMovable(True)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.table.verticalHeader().setVisible(False)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_table_context_menu)
        self.table.itemClicked.connect(self.open_notice_link_for_item)
        self.table_context_menu = QMenu(self)
        self.table_context_menu.addAction("복사", self.copy_selected_cells)
        self.table_context_menu.addAction("행 전체 복사", self.copy_current_row)
        self.apply_default_table_column_widths()
        self.restore_table_column_widths()
        self.restore_table_column_order()
        panel_layout.addWidget(self.table, 1)
        return panel

    def create_filter_tabs(self) -> QWidget:
        tabs = QTabWidget()
        tabs.setObjectName("filterTabs")
        tabs.addTab(self.create_keyword_panel(), "키워드")
        tabs.addTab(self.create_demand_panel(), "수요기관")
        tabs.setMaximumHeight(286)
        return tabs

    def create_keyword_panel(self) -> QWidget:
        keyword_box = QFrame()
        keyword_box.setObjectName("keywordPanel")
        keyword_layout = QVBoxLayout(keyword_box)
        keyword_layout.setContentsMargins(16, 12, 16, 14)
        keyword_layout.setSpacing(8)

        title = QLabel("키워드")
        title.setObjectName("sectionTitleSmall")
        keyword_layout.addWidget(title)

        keyword_input_layout = QHBoxLayout()
        self.keyword_input = QLineEdit()
        self.keyword_input.setPlaceholderText("키워드 입력")
        self.keyword_input.returnPressed.connect(self.add_keyword)
        self.important_keyword_input = QCheckBox("중요")
        add_keyword_button = QPushButton("추가")
        add_keyword_button.setIcon(asset_icon("plus"))
        add_keyword_button.clicked.connect(self.add_keyword)
        delete_keyword_button = QPushButton("삭제")
        delete_keyword_button.setIcon(asset_icon("trash"))
        delete_keyword_button.clicked.connect(self.delete_selected_keyword)
        add_keyword_button.setIconSize(QSize(16, 16))
        delete_keyword_button.setIconSize(QSize(16, 16))
        keyword_input_layout.addWidget(self.keyword_input, 1)
        keyword_input_layout.addWidget(self.important_keyword_input)
        keyword_input_layout.addWidget(add_keyword_button)
        keyword_input_layout.addWidget(delete_keyword_button)
        keyword_layout.addLayout(keyword_input_layout)

        self.keyword_list = QListWidget()
        self.keyword_list.setMaximumHeight(196)
        keyword_layout.addWidget(self.keyword_list)
        return keyword_box

    def create_demand_panel(self) -> QWidget:
        demand_box = QFrame()
        demand_box.setObjectName("demandPanel")
        demand_layout = QVBoxLayout(demand_box)
        demand_layout.setContentsMargins(16, 12, 16, 14)
        demand_layout.setSpacing(8)

        title = QLabel("수요기관")
        title.setObjectName("sectionTitleSmall")
        demand_layout.addWidget(title)

        demand_input_layout = QHBoxLayout()
        self.demand_input = QLineEdit()
        self.demand_input.setPlaceholderText("수요기관 입력")
        self.demand_input.returnPressed.connect(self.add_demand_filter)
        self.important_demand_input = QCheckBox("중요")
        add_demand_button = QPushButton("추가")
        add_demand_button.setIcon(asset_icon("plus"))
        add_demand_button.clicked.connect(self.add_demand_filter)
        delete_demand_button = QPushButton("삭제")
        delete_demand_button.setIcon(asset_icon("trash"))
        delete_demand_button.clicked.connect(self.delete_selected_demand_filter)
        add_demand_button.setIconSize(QSize(16, 16))
        delete_demand_button.setIconSize(QSize(16, 16))
        demand_input_layout.addWidget(self.demand_input, 1)
        demand_input_layout.addWidget(self.important_demand_input)
        demand_input_layout.addWidget(add_demand_button)
        demand_input_layout.addWidget(delete_demand_button)
        demand_layout.addLayout(demand_input_layout)

        self.demand_list = QListWidget()
        self.demand_list.setMaximumHeight(196)
        demand_layout.addWidget(self.demand_list)
        return demand_box

    def create_settings_dialog(self) -> QDialog:
        dialog = QDialog(self)
        dialog.setWindowTitle("설정")
        dialog.resize(720, 720)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        basic_box = QGroupBox("인증 및 기본 설정")
        basic_layout = QFormLayout(basic_box)
        self.service_key_input = QLineEdit(self.settings.service_key)
        self.service_key_input.setEchoMode(QLineEdit.Password)
        self.service_key_toggle_button = QPushButton("보기")
        self.service_key_toggle_button.setFixedWidth(56)
        self.service_key_toggle_button.setToolTip("API 인증키 원본 표시")
        self.service_key_toggle_button.clicked.connect(self.toggle_service_key_visibility)
        service_key_row = QWidget()
        service_key_layout = QHBoxLayout(service_key_row)
        service_key_layout.setContentsMargins(0, 0, 0, 0)
        service_key_layout.addWidget(self.service_key_input)
        service_key_layout.addWidget(self.service_key_toggle_button)
        self.lookup_days_input = QSpinBox()
        self.lookup_days_input.setRange(1, 90)
        self.lookup_days_input.setValue(self.settings.default_lookup_days)
        basic_layout.addRow("API 인증키", service_key_row)
        basic_layout.addRow("기본 조회일", self.lookup_days_input)
        layout.addWidget(basic_box)

        notice_layout = QHBoxLayout()
        order_notice_box = QGroupBox("발주공고 설정")
        order_notice_layout = QVBoxLayout(order_notice_box)
        self.order_notice_type_checks: dict[str, QCheckBox] = {}
        for notice_type in ORDER_NOTICE_TYPES:
            checkbox = QCheckBox(notice_type)
            checkbox.setChecked(notice_type in self.settings.order_notice_types)
            self.order_notice_type_checks[notice_type] = checkbox
            order_notice_layout.addWidget(checkbox)
        notice_layout.addWidget(order_notice_box)

        bid_notice_box = QGroupBox("입찰공고 설정")
        bid_notice_layout = QVBoxLayout(bid_notice_box)
        self.bid_notice_type_checks: dict[str, QCheckBox] = {}
        for notice_type in BID_NOTICE_TYPES:
            checkbox = QCheckBox(notice_type)
            checkbox.setChecked(notice_type in self.settings.bid_notice_types)
            self.bid_notice_type_checks[notice_type] = checkbox
            bid_notice_layout.addWidget(checkbox)
        notice_layout.addWidget(bid_notice_box)
        layout.addLayout(notice_layout)

        category_box = QGroupBox("업무구분")
        category_layout = QHBoxLayout(category_box)
        self.category_checks: dict[str, QCheckBox] = {}
        for category in BUSINESS_ENDPOINTS:
            checkbox = QCheckBox(category)
            checkbox.setChecked(category in self.settings.business_categories)
            self.category_checks[category] = checkbox
            category_layout.addWidget(checkbox)
        layout.addWidget(category_box)

        smtp_box = QGroupBox("메일 발송 설정")
        smtp_layout = QFormLayout(smtp_box)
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
        smtp_layout.addRow("SMTP 호스트", self.smtp_host_input)
        smtp_layout.addRow("SMTP 포트", self.smtp_port_input)
        smtp_layout.addRow("", self.smtp_tls_input)
        smtp_layout.addRow("보내는 메일", self.smtp_sender_input)
        smtp_layout.addRow("받는 메일", self.smtp_recipient_input)
        smtp_layout.addRow("SMTP 사용자", self.smtp_username_input)
        smtp_layout.addRow("SMTP 비밀번호", self.smtp_password_input)
        layout.addWidget(smtp_box)

        schedule_box = QGroupBox("자동 수집 설정")
        self.schedule_layout = QFormLayout(schedule_box)
        self.schedule_layout.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.schedule_layout.setFormAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.schedule_layout.setHorizontalSpacing(14)
        self.schedule_layout.setVerticalSpacing(10)
        self.schedule_enabled_input = QCheckBox("자동 수집 사용")
        self.schedule_enabled_input.setChecked(self.settings.schedule.enabled)
        self.schedule_frequency_input = QComboBox()
        for value, label in SCHEDULE_FREQUENCY_OPTIONS:
            self.schedule_frequency_input.addItem(label, value)
        frequency_index = self.schedule_frequency_input.findData(self.settings.schedule.frequency)
        self.schedule_frequency_input.setCurrentIndex(max(0, frequency_index))
        self.schedule_frequency_input.currentIndexChanged.connect(self.update_schedule_weekday_enabled)
        self.schedule_weekday_input = QComboBox()
        self.schedule_weekday_input.addItems(WEEKDAY_LABELS)
        self.schedule_weekday_input.setCurrentIndex(min(max(self.settings.schedule.weekday, 0), len(WEEKDAY_LABELS) - 1))
        self.schedule_time_input = QTimeEdit()
        self.schedule_time_input.setDisplayFormat("HH:mm")
        self.schedule_time_input.setButtonSymbols(QAbstractSpinBox.UpDownArrows)
        self.schedule_time_input.setMinimumWidth(132)
        schedule_time = QTime.fromString(self.settings.schedule.run_time, "HH:mm")
        self.schedule_time_input.setTime(schedule_time if schedule_time.isValid() else QTime(9, 0))
        for schedule_control in (
            self.schedule_frequency_input,
            self.schedule_weekday_input,
            self.schedule_time_input,
        ):
            schedule_control.setMinimumHeight(36)
        self.schedule_send_email_input = QCheckBox("수집 후 메일 자동 발송")
        self.schedule_send_email_input.setChecked(self.settings.schedule.send_email_after_collect)
        self.schedule_output_dir_input = QLineEdit(self.settings.schedule.output_directory)
        self.schedule_output_dir_input.setPlaceholderText("비워두면 현재 폴더에 저장")
        schedule_dir_row = QWidget()
        schedule_dir_layout = QHBoxLayout(schedule_dir_row)
        schedule_dir_layout.setContentsMargins(0, 0, 0, 0)
        schedule_dir_layout.addWidget(self.schedule_output_dir_input)
        schedule_dir_button = QPushButton("선택")
        schedule_dir_button.clicked.connect(self.choose_schedule_output_directory)
        schedule_dir_layout.addWidget(schedule_dir_button)
        self.schedule_last_run_label = QLabel(self.settings.schedule.last_run_at or "없음")
        self.schedule_layout.addRow("", self.schedule_enabled_input)
        self.schedule_layout.addRow("수집 주기", self.schedule_frequency_input)
        self.schedule_layout.addRow("실행 요일", self.schedule_weekday_input)
        self.schedule_layout.addRow("실행 시간", self.schedule_time_input)
        self.schedule_layout.addRow("", self.schedule_send_email_input)
        self.schedule_layout.addRow("자동 저장 폴더", schedule_dir_row)
        self.schedule_layout.addRow("마지막 실행", self.schedule_last_run_label)
        layout.addWidget(schedule_box)
        self.update_schedule_weekday_enabled()

        portability_row = QHBoxLayout()
        export_settings_button = QPushButton("설정 내보내기")
        export_settings_button.setIcon(asset_icon("export"))
        export_settings_button.clicked.connect(self.export_settings_file)
        import_settings_button = QPushButton("설정 불러오기")
        import_settings_button.setIcon(asset_icon("import"))
        import_settings_button.clicked.connect(self.import_settings_file)
        reset_settings_button = QPushButton("설정 초기화")
        reset_settings_button.setIcon(asset_icon("reset"))
        reset_settings_button.clicked.connect(self.reset_settings_controls)
        for button in (export_settings_button, import_settings_button, reset_settings_button):
            button.setIconSize(QSize(16, 16))
        portability_row.addWidget(export_settings_button)
        portability_row.addWidget(import_settings_button)
        portability_row.addWidget(reset_settings_button)
        portability_row.addStretch(1)
        layout.addLayout(portability_row)

        attribution = QLabel('Icons by <a href="https://icons8.com">Icons8</a>')
        attribution.setObjectName("attributionLabel")
        attribution.setOpenExternalLinks(True)
        layout.addWidget(attribution)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("저장")
        buttons.button(QDialogButtonBox.Cancel).setText("취소")
        buttons.accepted.connect(self.accept_settings_dialog)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        return dialog

    def apply_design(self) -> None:
        self.setStyleSheet(
            """
            #appRoot {
                background: #ffffff;
                color: #182033;
            }
            #backgroundRoot {
                color: #111827;
            }
            QDialog {
                background: #ffffff;
                color: #111827;
            }
            QLabel, QCheckBox {
                color: #111827;
            }
            #appHeader, #noticePanel, #keywordPanel, #demandPanel, QTabWidget::pane {
                background: rgba(255, 255, 255, 238);
                border: 1px solid #cddbf1;
                border-radius: 10px;
            }
            QTabWidget::pane {
                margin-top: -1px;
            }
            QTabBar::tab {
                background: #eef7ff;
                color: #123766;
                border: 1px solid #cddbf1;
                border-bottom: 0px;
                padding: 8px 18px;
                font-weight: 700;
            }
            QTabBar::tab:selected {
                background: #ffffff;
                color: #0b4fb3;
            }
            #appHeader {
                border-top: 3px solid #2451b8;
            }
            #logoLabel {
                background: #ffffff;
                border: 1px solid #d8e4f6;
                border-radius: 8px;
            }
            #appTitle {
                color: #111827;
                font-size: 21px;
                font-weight: 700;
            }
            #appSubtitle, #sectionHint {
                color: #4b5563;
                font-size: 12px;
            }
            #attributionLabel {
                color: #6b7280;
                font-size: 11px;
            }
            #loadingLabel {
                color: #0b83d8;
                font-size: 13px;
                font-weight: 700;
            }
            #sectionTitle {
                color: #111827;
                font-size: 18px;
                font-weight: 700;
            }
            #sectionTitleSmall {
                color: #111827;
                font-size: 14px;
                font-weight: 700;
            }
            QPushButton {
                background: #ffffff;
                color: #10265f;
                border: 1px solid #c9d8ee;
                border-radius: 6px;
                padding: 7px 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background: #eaf6ff;
                border-color: #8fd6f2;
            }
            QPushButton#primaryButton {
                background: #0b83d8;
                color: #ffffff;
                border-color: #0b83d8;
            }
            QPushButton#primaryButton:hover {
                background: #006fc0;
            }
            QLineEdit, QSpinBox, QDateEdit, QTimeEdit, QComboBox, QListWidget {
                background: #ffffff;
                border: 1px solid #d6e2ef;
                border-radius: 6px;
                padding: 6px 8px;
                color: #111827;
            }
            QTimeEdit, QComboBox {
                min-height: 36px;
            }
            QTimeEdit:focus, QComboBox:focus {
                border: 1px solid #2f7eea;
            }
            QTimeEdit::up-button, QTimeEdit::down-button {
                background: #dbeafe;
                border-left: 1px solid #8fb7e8;
                width: 24px;
            }
            QTimeEdit::up-button:hover, QTimeEdit::down-button:hover {
                background: #bfdbfe;
            }
            QComboBox QAbstractItemView {
                background: #ffffff;
                color: #111827;
                selection-background-color: #d9f0ff;
                selection-color: #111827;
            }
            QTableWidget {
                gridline-color: #e6eef7;
                alternate-background-color: #f8fbff;
                selection-background-color: #d9f0ff;
                selection-color: #111827;
                border: 1px solid #dce7f5;
                border-radius: 6px;
                color: #111827;
            }
            QTableWidget QScrollBar:vertical {
                background: #edf4fb;
                border-left: 1px solid #cbdcf0;
                width: 14px;
                margin: 0px;
            }
            QTableWidget QScrollBar:horizontal {
                background: #edf4fb;
                border-top: 1px solid #cbdcf0;
                height: 14px;
                margin: 0px;
            }
            QTableWidget QScrollBar::handle:vertical,
            QTableWidget QScrollBar::handle:horizontal {
                background: #2f7eea;
                border-radius: 6px;
                min-height: 32px;
                min-width: 32px;
            }
            QTableWidget QScrollBar::handle:vertical:hover,
            QTableWidget QScrollBar::handle:horizontal:hover {
                background: #2451b8;
            }
            QTableWidget QScrollBar::add-line,
            QTableWidget QScrollBar::sub-line {
                width: 0px;
                height: 0px;
                background: transparent;
            }
            QTableWidget QScrollBar::add-page,
            QTableWidget QScrollBar::sub-page {
                background: transparent;
            }
            QTableWidget QScrollBar::corner {
                background: #cbdcf0;
            }
            QHeaderView::section {
                background: #eef7ff;
                color: #123766;
                border: 0px;
                border-right: 1px solid #d6e2ef;
                padding: 8px;
                font-weight: 700;
            }
            QGroupBox {
                border: 1px solid #dce7f5;
                border-radius: 8px;
                margin-top: 12px;
                padding: 10px;
                font-weight: 700;
                color: #111827;
                background: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                background: #ffffff;
            }
            """
        )
        self.settings_dialog.setStyleSheet(self.styleSheet())

    def show_settings_dialog(self) -> None:
        self.settings_dialog.exec()

    def accept_settings_dialog(self) -> None:
        self.settings = self.collect_current_settings()
        save_settings(None, self.settings)
        self.update_schedule_status_label()
        self.settings_dialog.accept()

    def apply_settings_to_controls(self, settings: AppSettings) -> None:
        self.service_key_input.setText(settings.service_key)
        self.lookup_days_input.setValue(settings.default_lookup_days)
        for category, checkbox in self.category_checks.items():
            checkbox.setChecked(category in settings.business_categories)
        for notice_type, checkbox in self.order_notice_type_checks.items():
            checkbox.setChecked(notice_type in settings.order_notice_types)
        for notice_type, checkbox in self.bid_notice_type_checks.items():
            checkbox.setChecked(notice_type in settings.bid_notice_types)
        self.smtp_host_input.setText(settings.smtp.host)
        self.smtp_port_input.setValue(settings.smtp.port)
        self.smtp_tls_input.setChecked(settings.smtp.use_tls)
        self.smtp_sender_input.setText(settings.smtp.sender)
        self.smtp_recipient_input.setText(settings.smtp.recipient)
        self.smtp_username_input.setText(settings.smtp.username)
        self.smtp_password_input.setText(settings.smtp.password)
        self.schedule_enabled_input.setChecked(settings.schedule.enabled)
        frequency_index = self.schedule_frequency_input.findData(settings.schedule.frequency)
        self.schedule_frequency_input.setCurrentIndex(max(0, frequency_index))
        self.schedule_weekday_input.setCurrentIndex(min(max(settings.schedule.weekday, 0), len(WEEKDAY_LABELS) - 1))
        schedule_time = QTime.fromString(settings.schedule.run_time, "HH:mm")
        self.schedule_time_input.setTime(schedule_time if schedule_time.isValid() else QTime(9, 0))
        self.schedule_send_email_input.setChecked(settings.schedule.send_email_after_collect)
        self.schedule_output_dir_input.setText(settings.schedule.output_directory)
        self.schedule_last_run_label.setText(settings.schedule.last_run_at or "없음")
        self.load_keywords()
        self.load_demand_filters()
        self.restore_table_column_widths()
        self.restore_table_column_order()
        self.update_schedule_weekday_enabled()
        self.update_schedule_status_label()

    def update_schedule_status_label(self) -> None:
        if self.settings.schedule.enabled:
            self.schedule_status_label.setText(
                '자동수집: <span style="color:#16a34a;font-weight:700;">On</span>'
                f'<span style="color:#374151;"> | {self.schedule_summary_text()}</span>'
            )
            return
        self.schedule_status_label.setText(
            '자동수집: <span style="color:#dc2626;font-weight:700;">Off</span>'
        )

    def schedule_summary_text(self) -> str:
        schedule = self.settings.schedule
        if schedule.frequency == "weekday":
            return f"평일 {schedule.run_time}"
        if schedule.frequency == "weekly":
            return f"매주 {WEEKDAY_LABELS[min(max(schedule.weekday, 0), len(WEEKDAY_LABELS) - 1)]} {schedule.run_time}"
        if schedule.frequency == "monthly":
            return f"매월 첫 번째 {WEEKDAY_LABELS[min(max(schedule.weekday, 0), len(WEEKDAY_LABELS) - 1)]} {schedule.run_time}"
        return f"매일 {schedule.run_time}"

    def update_schedule_weekday_enabled(self) -> None:
        frequency = self.schedule_frequency_input.currentData()
        self.schedule_weekday_input.setEnabled(frequency in {"weekly", "monthly"})

    def choose_schedule_output_directory(self) -> None:
        directory = QFileDialog.getExistingDirectory(self, "자동 저장 폴더 선택", self.schedule_output_dir_input.text())
        if directory:
            self.schedule_output_dir_input.setText(directory)

    def export_settings_file(self) -> None:
        self.settings = self.collect_current_settings()
        default_directory = Path(DEFAULT_SCHEDULE_OUTPUT_DIRECTORY)
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "설정 내보내기",
            (default_directory / "Bid-Mining_settings.json").as_posix(),
            "JSON Files (*.json)",
        )
        if not filename:
            return
        save_settings(Path(filename), self.settings)
        QMessageBox.information(self, "내보내기 완료", "설정 파일을 저장했습니다.")

    def import_settings_file(self) -> None:
        default_directory = Path(DEFAULT_SCHEDULE_OUTPUT_DIRECTORY)
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "설정 불러오기",
            (default_directory / "Bid-Mining_settings.json").as_posix(),
            "JSON Files (*.json)",
        )
        if not filename:
            return
        try:
            self.settings = load_settings(Path(filename))
            self.apply_settings_to_controls(self.settings)
            save_settings(None, self.settings)
        except Exception as exc:
            QMessageBox.critical(self, "불러오기 실패", str(exc))
            return
        QMessageBox.information(self, "불러오기 완료", "설정을 불러와 적용했습니다.")

    def reset_settings_controls(self) -> None:
        answer = QMessageBox.question(
            self.settings_dialog,
            "설정 초기화",
            "설정을 초기화하시겠습니까?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return

        self.settings = AppSettings(
            default_lookup_days=3,
            business_categories=[],
            order_notice_types=[],
            bid_notice_types=[],
            table_column_widths=[],
            table_column_order=[],
            smtp=SmtpSettings(use_tls=False),
            schedule=ScheduleSettings(
                enabled=False,
                run_time="09:00",
                frequency="daily",
                weekday=0,
                send_email_after_collect=False,
                output_directory=DEFAULT_SCHEDULE_OUTPUT_DIRECTORY,
            ),
        )
        self.apply_settings_to_controls(self.settings)
        self.reset_table_column_layout()

    def toggle_service_key_visibility(self) -> None:
        self.service_key_visible = not self.service_key_visible
        if self.service_key_visible:
            self.service_key_input.setEchoMode(QLineEdit.Normal)
            self.service_key_toggle_button.setText("숨김")
            self.service_key_toggle_button.setToolTip("API 인증키 숨김")
            return

        self.service_key_input.setEchoMode(QLineEdit.Password)
        self.service_key_toggle_button.setText("보기")
        self.service_key_toggle_button.setToolTip("API 인증키 원본 표시")

    def set_fetch_loading(self, is_loading: bool) -> None:
        self.loading_label.setVisible(is_loading)
        self.fetch_button.setEnabled(not is_loading)
        if is_loading:
            QApplication.setOverrideCursor(Qt.WaitCursor)
        else:
            QApplication.restoreOverrideCursor()
        QApplication.processEvents()

    def clear_notice_results(self) -> None:
        self.results = []
        self.table.setUpdatesEnabled(False)
        try:
            self.table.clearContents()
            self.table.setRowCount(0)
        finally:
            self.table.setUpdatesEnabled(True)
        gc.collect()

    def apply_default_table_column_widths(self) -> None:
        if len(DEFAULT_TABLE_COLUMN_WIDTHS) != self.table.columnCount():
            return
        for column, width in enumerate(DEFAULT_TABLE_COLUMN_WIDTHS):
            self.table.setColumnWidth(column, width)

    def reset_table_column_layout(self) -> None:
        header = self.table.horizontalHeader()
        for logical_index in range(self.table.columnCount()):
            current_visual_index = header.visualIndex(logical_index)
            if current_visual_index != logical_index:
                header.moveSection(current_visual_index, logical_index)
        self.apply_default_table_column_widths()

    def restore_table_column_widths(self) -> None:
        widths = self.settings.table_column_widths
        if len(widths) != self.table.columnCount():
            return
        for column, width in enumerate(widths):
            if width > 0:
                self.table.setColumnWidth(column, width)

    def restore_table_column_order(self) -> None:
        order = self.settings.table_column_order
        column_count = self.table.columnCount()
        if sorted(order) != list(range(column_count)):
            return
        header = self.table.horizontalHeader()
        for visual_index, logical_index in enumerate(order):
            current_visual_index = header.visualIndex(logical_index)
            if current_visual_index != visual_index:
                header.moveSection(current_visual_index, visual_index)

    def current_table_column_widths(self) -> list[int]:
        return [self.table.columnWidth(column) for column in range(self.table.columnCount())]

    def current_table_column_order(self) -> list[int]:
        header = self.table.horizontalHeader()
        return [header.logicalIndex(visual_index) for visual_index in range(self.table.columnCount())]

    def open_notice_link_for_item(self, item: QTableWidgetItem | None) -> None:
        if item is None or item.column() != 3:
            return
        detail_url = item.data(Qt.UserRole)
        if not detail_url:
            return
        QDesktopServices.openUrl(QUrl(str(detail_url)))

    def show_table_context_menu(self, position) -> None:
        if self.table.itemAt(position) is None and not self.table.selectedItems():
            return
        self.table_context_menu.exec(self.table.viewport().mapToGlobal(position))

    def copy_selected_cells(self) -> None:
        selected_indexes = self.table.selectedIndexes()
        if not selected_indexes:
            current_item = self.table.currentItem()
            if current_item is None:
                return
            QApplication.clipboard().setText(current_item.text())
            return

        rows = sorted({index.row() for index in selected_indexes})
        columns = sorted({index.column() for index in selected_indexes})
        selected_positions = {(index.row(), index.column()) for index in selected_indexes}
        output_rows: list[str] = []
        for row in rows:
            values: list[str] = []
            for column in columns:
                if (row, column) not in selected_positions:
                    values.append("")
                    continue
                item = self.table.item(row, column)
                values.append(item.text() if item is not None else "")
            output_rows.append("\t".join(values))
        QApplication.clipboard().setText("\n".join(output_rows))

    def copy_current_row(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            selected_indexes = self.table.selectedIndexes()
            if not selected_indexes:
                return
            row = selected_indexes[0].row()

        values: list[str] = []
        for column in range(self.table.columnCount()):
            item = self.table.item(row, column)
            values.append(item.text() if item is not None else "")
        QApplication.clipboard().setText("\t".join(values))

    def load_keywords(self) -> None:
        self.load_filter_items(self.keyword_list, self.settings.keywords)

    def load_demand_filters(self) -> None:
        self.load_filter_items(self.demand_list, self.settings.demand_institutions)

    def load_filter_items(self, list_widget: QListWidget, values: list[Keyword]) -> None:
        list_widget.clear()
        for value in values:
            self.add_filter_item(list_widget, value.text, value.importance, value.enabled)

    def add_filter_item(self, list_widget: QListWidget, text: str, importance: str, enabled: bool = True) -> None:
        prefix = "중요" if importance == "important" else "일반"
        item = QListWidgetItem(f"[{prefix}] {text}")
        item.setData(Qt.UserRole, importance)
        item.setData(Qt.UserRole + 1, text)
        item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
        item.setCheckState(Qt.Checked if enabled else Qt.Unchecked)
        if importance == "important":
            item.setForeground(QColor("#d92d20"))
        list_widget.addItem(item)

    def current_keywords(self) -> list[Keyword]:
        return self.current_filter_items(self.keyword_list)

    def current_demand_filters(self) -> list[Keyword]:
        return self.current_filter_items(self.demand_list)

    def current_filter_items(self, list_widget: QListWidget) -> list[Keyword]:
        values: list[Keyword] = []
        for row in range(list_widget.count()):
            item = list_widget.item(row)
            values.append(
                Keyword(
                    text=item.data(Qt.UserRole + 1) or item.text(),
                    enabled=item.checkState() == Qt.Checked,
                    importance=item.data(Qt.UserRole) or "normal",
                )
            )
        return values

    def add_keyword(self) -> None:
        text = self.keyword_input.text().strip()
        if not text:
            return
        importance = "important" if self.important_keyword_input.isChecked() else "normal"
        self.add_filter_item(self.keyword_list, text, importance)
        self.keyword_input.clear()
        self.important_keyword_input.setChecked(False)

    def delete_selected_keyword(self) -> None:
        for item in self.keyword_list.selectedItems():
            self.keyword_list.takeItem(self.keyword_list.row(item))

    def add_demand_filter(self) -> None:
        text = self.demand_input.text().strip()
        if not text:
            return
        importance = "important" if self.important_demand_input.isChecked() else "normal"
        self.add_filter_item(self.demand_list, text, importance)
        self.demand_input.clear()
        self.important_demand_input.setChecked(False)

    def delete_selected_demand_filter(self) -> None:
        for item in self.demand_list.selectedItems():
            self.demand_list.takeItem(self.demand_list.row(item))

    def selected_categories(self) -> list[str]:
        return [
            category
            for category, checkbox in self.category_checks.items()
            if checkbox.isChecked()
        ]

    def selected_order_notice_types(self) -> list[str]:
        return [
            notice_type
            for notice_type, checkbox in self.order_notice_type_checks.items()
            if checkbox.isChecked()
        ]

    def selected_bid_notice_types(self) -> list[str]:
        return [
            notice_type
            for notice_type, checkbox in self.bid_notice_type_checks.items()
            if checkbox.isChecked()
        ]

    def selected_notice_types(self) -> list[str]:
        return self.selected_order_notice_types() + self.selected_bid_notice_types()

    def collect_current_settings(self) -> AppSettings:
        return AppSettings(
            service_key=self.service_key_input.text().strip(),
            default_lookup_days=self.lookup_days_input.value(),
            business_categories=self.selected_categories(),
            order_notice_types=self.selected_order_notice_types(),
            bid_notice_types=self.selected_bid_notice_types(),
            table_column_widths=self.current_table_column_widths(),
            table_column_order=self.current_table_column_order(),
            keywords=self.current_keywords(),
            demand_institutions=self.current_demand_filters(),
            smtp=SmtpSettings(
                host=self.smtp_host_input.text().strip(),
                port=self.smtp_port_input.value(),
                use_tls=self.smtp_tls_input.isChecked(),
                sender=self.smtp_sender_input.text().strip(),
                recipient=self.smtp_recipient_input.text().strip(),
                username=self.smtp_username_input.text().strip(),
                password=self.smtp_password_input.text(),
            ),
            schedule=ScheduleSettings(
                enabled=self.schedule_enabled_input.isChecked(),
                run_time=self.schedule_time_input.time().toString("HH:mm"),
                frequency=str(self.schedule_frequency_input.currentData() or "daily"),
                weekday=self.schedule_weekday_input.currentIndex(),
                send_email_after_collect=self.schedule_send_email_input.isChecked(),
                output_directory=self.schedule_output_dir_input.text().strip() or DEFAULT_SCHEDULE_OUTPUT_DIRECTORY,
                last_run_date=self.settings.schedule.last_run_date,
                last_run_at=self.settings.schedule.last_run_at,
            ),
        )

    def save_current_settings(self) -> None:
        self.settings = self.collect_current_settings()
        save_settings(None, self.settings)
        self.update_schedule_status_label()
        QMessageBox.information(self, "저장 완료", "설정을 저장했습니다.")

    def persist_current_settings_silently(self) -> None:
        self.settings = self.collect_current_settings()
        try:
            save_settings(None, self.settings)
        except OSError:
            pass
        self.update_schedule_status_label()

    def collect_notices(self, request_source: str = "manual") -> list[MatchedBidNotice]:
        client = G2BClient(self.settings.service_key, request_source=request_source)
        start = self.start_date.date().toPython()
        end = self.end_date.date().toPython()
        notice_types = self.selected_notice_types()
        if not notice_types:
            raise ValueError("발주공고 또는 입찰공고 유형을 하나 이상 선택하세요.")
        notices = client.fetch_selected_notices(
            notice_types=notice_types,
            business_categories=self.selected_categories(),
            keywords=self.current_keywords(),
            start_date=start,
            end_date=end,
            demand_institutions=self.current_demand_filters(),
        )
        return match_notices(notices, self.current_keywords(), self.current_demand_filters())

    def fetch_notices(self) -> None:
        self.persist_current_settings_silently()
        if not self.settings.service_key:
            QMessageBox.warning(self, "인증키 필요", "API 인증키를 입력하세요.")
            return
        self.set_fetch_loading(True)
        try:
            self.clear_notice_results()
            self.results = self.collect_notices(request_source="manual")
            self.populate_table()
        except Exception as exc:
            QMessageBox.critical(self, "수집 실패", str(exc))
        finally:
            self.set_fetch_loading(False)

    def check_scheduled_collection(self) -> None:
        schedule = self.settings.schedule
        if not schedule.enabled:
            return
        now = datetime.now()
        today_key = now.strftime("%Y-%m-%d")
        if schedule.last_run_date == today_key:
            return
        if now.strftime("%H:%M") != schedule.run_time:
            return
        if not self.is_schedule_due(now):
            return
        self.run_scheduled_collection()

    def is_schedule_due(self, when: datetime) -> bool:
        schedule = self.settings.schedule
        if schedule.frequency == "weekday":
            return when.weekday() < 5
        if schedule.frequency == "weekly":
            return when.weekday() == schedule.weekday
        if schedule.frequency == "monthly":
            return when.weekday() == schedule.weekday and 1 <= when.day <= 7
        return True

    def mark_schedule_run(self, run_at: datetime) -> None:
        updated_schedule = replace(
            self.settings.schedule,
            last_run_date=run_at.strftime("%Y-%m-%d"),
            last_run_at=run_at.strftime("%Y-%m-%d %H:%M"),
        )
        self.settings = replace(self.settings, schedule=updated_schedule)
        self.schedule_last_run_label.setText(updated_schedule.last_run_at)
        self.update_schedule_status_label()
        try:
            save_settings(None, self.settings)
        except OSError:
            pass

    def run_scheduled_collection(self) -> None:
        run_at = datetime.now()
        self.set_fetch_loading(True)
        try:
            self.clear_notice_results()
            self.results = self.collect_notices(request_source="schedule")
            self.populate_table()
            if self.results:
                output_directory = Path(self.settings.schedule.output_directory or DEFAULT_SCHEDULE_OUTPUT_DIRECTORY)
                self.last_export_path = export_to_excel(
                    default_excel_path(
                        output_directory,
                        self.results,
                        lookup_start_date=self.start_date.date().toPython(),
                        lookup_end_date=self.end_date.date().toPython(),
                    ),
                    self.results,
                )
                if self.settings.schedule.send_email_after_collect:
                    subject, body = build_collection_email_content(
                        self.start_date.date().toPython(),
                        self.end_date.date().toPython(),
                    )
                    send_email_with_attachment(
                        self.settings.smtp,
                        subject,
                        body,
                        self.last_export_path,
                    )
        except Exception as exc:
            QMessageBox.critical(self, "자동 수집 실패", str(exc))
        finally:
            self.mark_schedule_run(run_at)
            self.set_fetch_loading(False)

    def populate_table(self) -> None:
        self.table.setUpdatesEnabled(False)
        try:
            self.table.clearContents()
            self.table.setRowCount(0)
            self.table.setRowCount(len(self.results))
            for row, result in enumerate(self.results):
                notice = result.notice
                values = [
                    notice.notice_type,
                    notice.business_category,
                    notice.notice_number_with_sequence,
                    notice.notice_name,
                    notice.demand_institution,
                    notice.progress_datetime.strftime("%Y-%m-%d %H:%M")
                    if notice.notice_type != "입찰공고" and notice.progress_datetime
                    else "",
                    notice.bid_datetime.strftime("%Y-%m-%d %H:%M")
                    if notice.notice_type == "입찰공고" and notice.bid_datetime
                    else "",
                    notice.bid_close_datetime.strftime("%Y-%m-%d %H:%M")
                    if notice.notice_type == "입찰공고" and notice.bid_close_datetime
                    else "",
                    notice.budget_amount,
                    result.relevance,
                    ", ".join(result.matched_important_keywords),
                    ", ".join(result.matched_normal_keywords),
                    ", ".join(result.matched_important_demands),
                    ", ".join(result.matched_normal_demands),
                ]
                for column, value in enumerate(values):
                    item = QTableWidgetItem(value)
                    if column == 3:
                        item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                    else:
                        item.setTextAlignment(Qt.AlignCenter)
                    if column == 3 and notice.detail_url:
                        item.setData(Qt.UserRole, notice.detail_url)
                        item.setToolTip("클릭하면 나라장터 공고를 엽니다.")
                        font = item.font()
                        font.setUnderline(True)
                        item.setFont(font)
                        item.setForeground(Qt.blue)
                    self.table.setItem(row, column, item)
        finally:
            self.table.setUpdatesEnabled(True)

    def closeEvent(self, event) -> None:
        self.persist_current_settings_silently()
        super().closeEvent(event)

    def export_results(self) -> None:
        if not self.results:
            QMessageBox.warning(self, "저장 불가", "엑셀로 저장할 결과가 없습니다.")
            return
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "엑셀 저장",
            default_excel_path(
                Path(DEFAULT_SCHEDULE_OUTPUT_DIRECTORY),
                self.results,
                lookup_start_date=self.start_date.date().toPython(),
                lookup_end_date=self.end_date.date().toPython(),
            ).as_posix(),
            "Excel Files (*.xlsx)",
        )
        if not filename:
            return
        self.last_export_path = export_to_excel(Path(filename), self.results)
        QMessageBox.information(self, "저장 완료", f"엑셀 파일을 저장했습니다.\n{self.last_export_path}")

    def email_results(self) -> None:
        self.persist_current_settings_silently()
        if self.last_export_path is None:
            QMessageBox.warning(self, "발송 불가", "먼저 엑셀 파일을 저장하세요.")
            return
        try:
            subject, body = build_collection_email_content(
                self.start_date.date().toPython(),
                self.end_date.date().toPython(),
            )
            send_email_with_attachment(
                self.settings.smtp,
                subject,
                body,
                self.last_export_path,
            )
            QMessageBox.information(self, "발송 완료", "메일을 발송했습니다.")
        except Exception as exc:
            QMessageBox.critical(self, "발송 실패", str(exc))
