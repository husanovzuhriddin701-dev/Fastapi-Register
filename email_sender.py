from fastapi_mail import FastMail, MessageType, MessageSchema, ConnectionConfig

config = ConnectionConfig(
    MAIL_USERNAME="husanovzuhriddin701@gmail.com",
    MAIL_PASSWORD="slnv ifgf pcyv ffts",
    MAIL_FROM="husanovzuhriddin701@gmail.com",
    MAIL_FROM_NAME="Email Message Test",
    MAIL_SERVER="smtp.gmail.com",
    MAIL_PORT=587,
    MAIL_STARTTLS=True,
    MAIL_SSL_TLS=False,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True
)

sener = FastMail(config=config)

async def send_message_to_email(email, message):
    html = f"""

<div>
    <p>Siz Uchun Xabar: {message} </p>
</div>
"""
    message = MessageSchema(
        subject="Email Test xabar",
        recipients=[email],
        body=html,
        subtype=MessageType.html
    )
    await sener.send_message(message=message)
    
