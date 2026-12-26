from html import escape
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from config import MAIL_PASSWORD, MAIL_USERNAME, MAIL_FROM

config = ConnectionConfig(
    MAIL_USERNAME=MAIL_USERNAME,
    MAIL_PASSWORD=MAIL_PASSWORD,
    MAIL_FROM=MAIL_FROM,
    MAIL_FROM_NAME="Email Message Test",
    MAIL_SERVER="smtp.gmail.com",
    MAIL_PORT=587,
    MAIL_STARTTLS=True,
    MAIL_SSL_TLS=False,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True,
)

sender = FastMail(config=config)


async def send_message_to_email(email: str, message: str) -> None:
    html = f"""
<div>
    <p>Siz Uchun Xabar: {escape(message)}</p>
</div>
"""
    email_message = MessageSchema(
        subject="Email Test xabar",
        recipients=[email],
        body=html,
        subtype=MessageType.html,
    )
    await sender.send_message(message=email_message)