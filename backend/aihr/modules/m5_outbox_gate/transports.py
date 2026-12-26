# TRACE: M5-FN-02 / M5-DES-02 / M5-IMPL-02 -> docs/modules/M5-outbox-gate/functional.md
"""M5 外发传输适配器（默认本地安全发件箱 LocalOutboxTransport，预留 SMTP 生产接口）。"""

from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage
from typing import Any, Protocol


class OutboundTransportProtocol(Protocol):
    def send(self, *, to_email: str, subject: str, body: str) -> dict[str, Any]: ...


class LocalOutboxTransport:
    """开发与演示环境默认使用：仅记录于内存/审计日志，零真实外部群发风险。"""

    def __init__(self) -> None:
        self.sent_records: list[dict[str, Any]] = []

    def send(self, *, to_email: str, subject: str, body: str) -> dict[str, Any]:
        rec = {"channel": "local_outbox", "to_email": to_email, "subject": subject, "body_preview": body[:160]}
        self.sent_records.append(rec)
        return rec


class SmtpOutboundTransport:
    """生产可选 SMTP 发信器（凭据严格从环境变量注入，严禁明文入库）。"""

    def __init__(self) -> None:
        self.host = os.environ.get("AIHR_SMTP_HOST", "")
        self.port = int(os.environ.get("AIHR_SMTP_PORT", "587"))
        self.user = os.environ.get("AIHR_SMTP_USER", "")
        self.password = os.environ.get("AIHR_SMTP_PASS", "")
        self.from_addr = os.environ.get("AIHR_SMTP_FROM", self.user)

    def send(self, *, to_email: str, subject: str, body: str) -> dict[str, Any]:
        if not (self.host and self.user and self.password):
            raise RuntimeError("SMTP 环境变量未配置（AIHR_SMTP_HOST/USER/PASS），请先配置或切换本地发件箱")
        msg = EmailMessage()
        msg["From"] = self.from_addr
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)
        with smtplib.SMTP(self.host, self.port, timeout=15) as smtp:
            smtp.starttls()
            smtp.login(self.user, self.password)
            smtp.send_message(msg)
        return {"channel": "smtp", "to_email": to_email, "subject": subject}
