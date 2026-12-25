import os
from dotenv import load_dotenv

load_dotenv()

DB_PATH = os.getenv("DB_PATH")
SECTET_KEY = os.getenv("SECRET_KEY")
ALOGORITM = "HS256"
ACCESS_TOKEN_TIME = int(os.getenv("ACCESS_TOKEN_TIME"))
REFTESH_TOKEN_TIME = int(os.getenv("REFRESH_TOKEN_TIME"))
RESEND_API_KEY = os.getenv("RESEND_API_KEY")
EMAIL_FROM = os.getenv("EMAIL_FROM")
EMAIL_MANZIL = os.getenv("EMAIL_MANZIL")
EMAIL_PAROL = os.getenv("EMAIL_PAROL")
MUDDAT = os.getenv("MUDDAT")
QAYTA_YUBORISH = os.getenv("QAYTA_YUBORISH")
MAX_URINISH = os.getenv("MAX_URINISH")


