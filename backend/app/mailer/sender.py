import os
import smtplib
import string
from email.message import EmailMessage
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

TEMPLATES_DIR = Path(__file__).parent / "templates"


class EmailSender:
    def __init__(self):
        self.sender = os.getenv("EMAIL_SENDER")
        self.password = os.getenv("EMAIL_APP_PASSWORD")
        self.to = os.getenv("EMAIL_TO")

        if not all([self.sender, self.password, self.to]):
            raise ValueError("Missing EMAIL_SENDER, EMAIL_APP_PASSWORD or EMAIL_TO env vars")

    def send(self, subject: str, body: str) -> None:
        msg = EmailMessage()
        msg["From"] = self.sender
        msg["To"] = self.to
        msg["Subject"] = subject
        msg.set_content(body)
        self._send(msg)

    def send_html(self, subject: str, html: str, text: str | None = None) -> None:
        msg = EmailMessage()
        msg["From"] = self.sender
        msg["To"] = self.to
        msg["Subject"] = subject
        msg.set_content(text or "This email requires HTML support")
        msg.add_alternative(html, subtype="html")
        self._send(msg)

    def send_template(self, subject: str, template_name: str, **kwargs) -> None:
        html = self._render_template(template_name, **kwargs)
        self.send_html(subject, html)

    def _render_template(self, template_name: str, **kwargs) -> str:
        path = TEMPLATES_DIR / template_name
        return string.Template(path.read_text(encoding="utf-8")).substitute(**kwargs)

    def _send(self, msg: EmailMessage) -> None:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(self.sender, self.password)
            server.send_message(msg)
