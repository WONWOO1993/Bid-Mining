from unittest.mock import MagicMock, Mock

from datetime import date

import pytest

from g2b_info_system import email_sender
from g2b_info_system.email_sender import (
    build_collection_email_content,
    build_message,
    parse_recipients,
    send_email_with_attachment,
    validate_smtp_settings,
)
from g2b_info_system.models import SmtpSettings


def test_validate_smtp_settings_rejects_missing_required_values():
    with pytest.raises(ValueError, match="SMTP host"):
        validate_smtp_settings(SmtpSettings())


def test_build_message_attaches_file(tmp_path):
    attachment = tmp_path / "result.xlsx"
    attachment.write_bytes(b"excel-bytes")
    settings = SmtpSettings(
        host="smtp.example.com",
        sender="from@example.com",
        recipient="to@example.com",
        username="user",
        password="secret",
    )

    message = build_message(settings, "subject", "body", attachment)

    assert message["From"] == "from@example.com"
    assert message["To"] == "to@example.com"
    assert message["Subject"] == "subject"
    assert "result.xlsx" in message.as_string()


def test_build_collection_email_content_uses_lookup_period():
    subject, body = build_collection_email_content(date(2026, 6, 1), date(2026, 6, 7))

    assert subject == "[Bid-Mining] 맞춤 키워드 수집 결과 (26/06/01~26/06/07)"
    assert "안녕하세요," in body
    assert "키워드 기반 나라장터(G2B) 공고 수집 시스템 비드마이닝(Bid-Mining) 발송 메일입니다." in body
    assert "2026년 6월 1일부터 6월 7일까지 등록된 입찰공고 수집 결과" in body
    assert "본 메일은 시스템에 의해 자동으로 발송되었습니다." in body
    assert body.endswith("감사합니다.")


def test_parse_recipients_accepts_semicolon_and_comma():
    recipients = parse_recipients("winter0233@3dlabs.co.kr; winter1260@naver.com, test@example.com")

    assert recipients == [
        "winter0233@3dlabs.co.kr",
        "winter1260@naver.com",
        "test@example.com",
    ]


def test_build_message_normalizes_multiple_recipients(tmp_path):
    attachment = tmp_path / "result.xlsx"
    attachment.write_bytes(b"excel-bytes")
    settings = SmtpSettings(
        host="smtp.example.com",
        sender="from@example.com",
        recipient="winter0233@3dlabs.co.kr; winter1260@naver.com",
        username="user",
        password="secret",
    )

    message = build_message(settings, "subject", "body", attachment)

    assert message["To"] == "winter0233@3dlabs.co.kr, winter1260@naver.com"


def test_send_email_passes_multiple_recipients_to_smtp(monkeypatch, tmp_path):
    attachment = tmp_path / "result.xlsx"
    attachment.write_bytes(b"excel-bytes")
    settings = SmtpSettings(
        host="smtp.example.com",
        sender="from@example.com",
        recipient="winter0233@3dlabs.co.kr; winter1260@naver.com",
        username="user",
        password="secret",
    )
    smtp = Mock()
    smtp_context = MagicMock()
    smtp_context.__enter__.return_value = smtp
    smtp_context.__exit__.return_value = None
    smtp_factory = Mock(return_value=smtp_context)
    monkeypatch.setattr(email_sender.smtplib, "SMTP", smtp_factory)

    send_email_with_attachment(settings, "subject", "body", attachment)

    smtp.send_message.assert_called_once()
    assert smtp.send_message.call_args.kwargs["to_addrs"] == [
        "winter0233@3dlabs.co.kr",
        "winter1260@naver.com",
    ]
