from datetime import datetime
from logger import notifier as log_notifier
from mailer import EmailSender


def send_alert_email(data: dict) -> None:
    sender = EmailSender()
    sender.send_template(
        subject=f"⚠ Alert – {data['type']} on {data['deviceId']}",
        template_name="alert.html",
        device_id=data["deviceId"],
        alert_type=data["type"],
        temperature=data["temperature"],
        humidity=data["humidity"],
        message=data["message"],
        timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )
    log_notifier(f"Alert email sent for {data['deviceId']}")
