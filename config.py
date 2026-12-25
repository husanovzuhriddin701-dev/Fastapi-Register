import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./app.db")

SECTET_KEY = os.getenv("SECTET_KEY", "")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "30"))
REFRESH_TOKEN_DAYS = int(os.getenv("REFRESH_TOKEN_DAYS", "7"))

RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")
EMAIL_FROM = os.getenv("EMAIL_FROM", "onboarding@resend.dev")

EMAIL_MANZIL = os.getenv("EMAIL_MANZIL", "")
EMAIL_PAROL = os.getenv("EMAIL_PAROL", "")

MUDDAT = int(os.getenv("MUDDAT", "120"))                  
MAX_URINISH = int(os.getenv("MAX_URINISH", "5"))            
QAYTA_YUBORISH = int(os.getenv("QAYTA_YUBORISH", "60"))     

if not SECTET_KEY:
    raise RuntimeError(".env faylida SECTET_KEY yo'q")