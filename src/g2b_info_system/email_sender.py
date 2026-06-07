from __future__ import annotations

import smtplib
from datetime import date
from email.message import EmailMessage
from pathlib import Path
import re

from g2b_info_system.models import SmtpSettings


def parse_recipients(value: str) -> list[str]:
    return [
        recipient
        for recipient in (part.strip() for part in re.split(r"[;,]", value))
        if recipient
    ]


def validate_smtp_settings(settings: SmtpSettings) -> None:
    if not settings.host:
        raise ValueError("SMTP host is required.")
    if not settings.sender:
        raise ValueError("Sender email is required.")
    if not settings.recipient:
        raise ValueError("Recipient email is required.")
    if not parse_recipients(settings.recipient):
        raise ValueError("Recipient email is required.")
    if not settings.username:
        raise ValueError("SMTP username is required.")
    if not settings.password:
        raise ValueError("SMTP password is required.")


def build_collection_email_content(start_date: date, end_date: date) -> tuple[str, str]:
    subject = (
        f"[Bid-Mining] 맞춤 키워드 수집 결과 "
        f"({start_date.strftime('%y/%m/%d')}~{end_date.strftime('%y/%m/%d')})"
    )
    body = "\n".join(
        [
            "안녕하세요,",
            "",
            "키워드 기반 나라장터(G2B) 공고 수집 시스템 비드마이닝(Bid-Mining) 발송 메일입니다.",
            (
                "지정하신 키워드, 수요기관을 기반으로 "
                f"{start_date.year}년 {start_date.month}월 {start_date.day}일부터 "
                f"{end_date.month}월 {end_date.day}일까지 등록된 입찰공고 수집 결과를 공유해 드립니다."
            ),
            "본 메일은 시스템에 의해 자동으로 발송되었습니다.",
            "키워드 수정 및 시스템 오류 관련 문의는 개발 담당자에게 연락 바랍니다.",
            "",
            "감사합니다.",
        ]
    )
    return subject, body


def build_message(
    settings: SmtpSettings,
    subject: str,
    body: str,
    attachment_path: Path,
) -> EmailMessage:
    validate_smtp_settings(settings)
    recipients = parse_recipients(settings.recipient)
    message = EmailMessage()
    message["From"] = settings.sender
    message["To"] = ", ".join(recipients)
    message["Subject"] = subject
    message.set_content(body)
    message.add_attachment(
        attachment_path.read_bytes(),
        maintype="application",
        subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=attachment_path.name,
    )
    return message


def send_email_with_attachment(
    settings: SmtpSettings,
    subject: str,
    body: str,
    attachment_path: Path,
) -> None:
    message = build_message(settings, subject, body, attachment_path)
    recipients = parse_recipients(settings.recipient)
    with smtplib.SMTP(settings.host, settings.port, timeout=20) as smtp:
        if settings.use_tls:
            smtp.starttls()
        smtp.login(settings.username, settings.password)
        smtp.send_message(message, to_addrs=recipients)
