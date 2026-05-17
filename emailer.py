from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

from models import LeadSubmission


OUTBOX_DIR = Path(__file__).resolve().parent / "outbox"
OUTBOX_DIR.mkdir(exist_ok=True)


def send_report_email(lead: LeadSubmission, report_path: str, outreach_email: str) -> str:
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "").strip()
    sender = os.getenv("SMTP_FROM", smtp_user or "noreply@auditflow.local")

    if not smtp_host or not smtp_user or not smtp_password:
        file_path = OUTBOX_DIR / f"{lead.company_name.lower().replace(' ', '_')}.txt"
        file_path.write_text(
            f"TO: {lead.email}\nFROM: {sender}\nATTACHMENT: {report_path}\n\n{outreach_email}",
            encoding="utf-8",
        )
        return f"simulated_to_outbox:{file_path.name}"

    message = EmailMessage()
    message["Subject"] = f"AuditFlow AI Growth Audit for {lead.company_name}"
    message["From"] = sender
    message["To"] = lead.email
    message.set_content(outreach_email)

    with open(report_path, "rb") as handle:
        message.add_attachment(
            handle.read(),
            maintype="application",
            subtype="pdf",
            filename=Path(report_path).name,
        )

    with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
        server.starttls()
        server.login(smtp_user, smtp_password)
        server.send_message(message)
    return "sent_via_smtp"
