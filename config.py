import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
DB_PATH = os.getenv("DB_PATH") or DATABASE_URL or "sqlite:///baza.db"

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", 30))
REFRESH_TOKEN_DAYS = int(os.getenv("REFRESH_TOKEN_DAYS", 7))

RESEND_API_KEY = os.getenv("RESEND_API_KEY")
EMAIL_FROM = os.getenv("EMAIL_FROM")

EMAIL_MANZIL = os.getenv("EMAIL_MANZIL")
EMAIL_PAROL = os.getenv("EMAIL_PAROL")

MAIL_USERNAME = os.getenv("MAIL_USERNAME") or EMAIL_MANZIL or ""
MAIL_PASSWORD = os.getenv("MAIL_PASSWORD") or EMAIL_PAROL or ""
MAIL_FROM = os.getenv("MAIL_FROM") or MAIL_USERNAME or "noreply@example.com"

MUDDAT = int(os.getenv("MUDDAT", 120))
MAX_URINISH = int(os.getenv("MAX_URINISH", 3))
QAYTA_YUBORISH = int(os.getenv("QAYTA_YUBORISH", 60))

if not SECRET_KEY:
    raise RuntimeError(".env faylida SECRET_KEY yo'q")