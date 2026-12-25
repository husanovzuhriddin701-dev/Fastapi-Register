import os
from dotenv import load_dotenv

load_dotenv()


def _get_int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return int(value)


DB_PATH: str = os.getenv("DB_PATH", "app.db")
SECRET_KEY: str = os.getenv("SECRET_KEY", "")
ALGORITHM: str = "HS256"
ACCESS_TOKEN_TIME: int = _get_int_env("ACCESS_TOKEN_TIME", 30)
REFRESH_TOKEN_TIME: int = _get_int_env("REFRESH_TOKEN_TIME", 1440)

RESEND_API_KEY: str | None = os.getenv("RESEND_API_KEY")
EMAIL_FROM: str | None = os.getenv("EMAIL_FROM")
EMAIL_MANZIL: str | None = os.getenv("EMAIL_MANZIL")
EMAIL_PAROL: str | None = os.getenv("EMAIL_PAROL")
MUDDAT: str | None = os.getenv("MUDDAT")
QAYTA_YUBORISH: str | None = os.getenv("QAYTA_YUBORISH")
MAX_URINISH: str | None = os.getenv("MAX_URINISH")

MAIL_USERNAME: str = os.getenv("MAIL_USERNAME") or ""
MAIL_PASSWORD: str = os.getenv("MAIL_PASSWORD") or ""
MAIL_FROM: str = os.getenv("MAIL_FROM") or ""