import hashlib
import hmac
import secrets
import smtplib
import time
from contextlib import asynccontextmanager
from email.message import EmailMessage
from html import escape
from pathlib import Path
from threading import Lock

import jwt
import resend
from fastapi_mail.errors import ConnectionErrors
from fastapi import FastAPI, status, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from resend.exceptions import ResendError
from sqlalchemy import select

from config import (
    EMAIL_FROM, RESEND_API_KEY, SECTET_KEY, EMAIL_MANZIL, EMAIL_PAROL,
    MUDDAT, MAX_URINISH, QAYTA_YUBORISH,
)
from database.db import db_dependecy, init_db
from database.models import User, Role
from email_sender import send_message_to_email
from permissions import User_Check, Manager_Check, Admin_Check
from schemas import Register_In, Refresh_Token, Email_Message, OTP_Email, OTP_Tekshirish
from security import (
    password_hash_func,
    check_hash_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(lifespan=lifespan)

# Frontend: http://127.0.0.1:8000/app/
app.mount("/app", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="frontend")

resend.api_key = RESEND_API_KEY

qulf = Lock()


@app.get("/", status_code=status.HTTP_200_OK)
def get_healty(user: User_Check):
    return {"Status": True}


@app.get("/check-manager-status")
def check_manager_status(user: Manager_Check):
    return {"Status": True}


@app.get("/check-admin-status")
def check_admin_status(user: Admin_Check):
    return {"Status": True}


# User
@app.post("/do-payment", status_code=status.HTTP_201_CREATED)
def do_payment(user: User_Check, db: db_dependecy):
    return {"Status": True}


# Manager, User
@app.get("/payment-list", status_code=status.HTTP_200_OK)
def payment_list(user: User_Check, db: db_dependecy):
    return {"Status": True}


@app.get("/payment-detail/{payment_id}", status_code=status.HTTP_200_OK)
def payment_detail(payment_id: int, user: User_Check, db: db_dependecy):
    return {"Status": True}


# Admin
@app.delete("/delete-payment/{payment_id}", status_code=status.HTTP_200_OK)
def delete_payment(payment_id: int, user: Admin_Check, db: db_dependecy):
    return {"Status": True}


@app.put("/update-user/{user_id}", status_code=status.HTTP_200_OK)
def update_user(user_id: int, role: Role, user: Admin_Check, db: db_dependecy):
    target_user = db.scalar(select(User).where(User.id == user_id))
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Foydalanuvchi topilmadi",
        )
    target_user.role = role
    db.commit()
    db.refresh(target_user)
    return {"Status": True}


@app.post("/register", status_code=status.HTTP_201_CREATED)
def register(form: Register_In, db: db_dependecy):
    user_check = db.scalar(select(User).where(User.username == form.username))
    if user_check:
        raise HTTPException(status_code=400, detail="Username band")

    new_user = User(username=form.username, password=password_hash_func(form.password))
    db.add(new_user)
    db.commit()
    return {
        "access_token": create_access_token(form.username),
        "refresh_token": create_refresh_token(form.username),
        "token_type": "bearer",
    }


@app.post("/login")
def login_api(db: db_dependecy, form: OAuth2PasswordRequestForm = Depends()):
    user = db.scalar(select(User).where(User.username == form.username))
    if user and check_hash_password(form.password, user.password):
        return {
            "access_token": create_access_token(user.username),
            "refresh_token": create_refresh_token(user.username),
            "token_type": "bearer",
        }
    raise HTTPException(status_code=401, detail="Login yoki parol xato!")


@app.post("/refresh")
def refresh(request: Refresh_Token, db: db_dependecy):
    xato = HTTPException(status_code=401, detail="Refresh token yaroqsiz yoki muddati tugagan")
    try:
        data = decode_token(request.refresh_token)
    except jwt.PyJWTError:
        raise xato
    if data.get("type") != "refresh":  # access token bilan yangilab bo'lmaydi
        raise xato
    username = data.get("sub")
    user = db.scalar(select(User).where(User.username == username))
    if not user:
        raise HTTPException(status_code=401, detail="Foydalanuvchi topilmadi")
    return {
        "access_token": create_access_token(user.username),
        "token_type": "bearer",
    }


@app.post("/send-email")
async def send_email_api(request: Email_Message, user: User_Check):
    try:
        await send_message_to_email(request.email, request.message)
    except (ConnectionErrors, smtplib.SMTPException, OSError):
        raise HTTPException(status_code=502, detail="Emailga yuborib bo'lmadi!")
    return {"message": "Message Sent Successfully!"}


@app.post("/resend-email")
async def resend_mail(request: Email_Message, user: User_Check):
    html_body = f"<div><p>{escape(request.message)}</p></div>"
    try:
        result = await resend.Emails.send_async({
            "from": EMAIL_FROM,
            "to": [request.email],
            "subject": "Diqqat!",
            "html": html_body,
        })
    except ResendError:
        raise HTTPException(status_code=502, detail="Emailga yuborib bo'lmadi!")
    return {"success": True, "id": result["id"]}


##############################################################################################
#                                     OTP
##############################################################################################

# Eslatma: kodlar xotirada saqlanadi. Bitta worker uchun yetarli;
# bir nechta worker/server bo'lsa Redis yoki DB ishlating.
kodlar = {}


def xesh(kod):
    return hmac.new(str(SECTET_KEY).encode(), kod.encode(), hashlib.sha256).hexdigest()


def email_yuborish(manzil, kod):
    if not EMAIL_MANZIL or not EMAIL_PAROL:
        raise HTTPException(status_code=500, detail="Email sozlamalari topilmadi")

    xat = EmailMessage()
    xat["Subject"] = "Tasdiqlash kodi"
    xat["From"] = EMAIL_MANZIL
    xat["To"] = manzil
    xat.set_content(f"Sizning kodingiz: {kod}\nKod {MUDDAT // 60} daqiqa amal qiladi.")

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as smtp:
        smtp.login(EMAIL_MANZIL, "".join(EMAIL_PAROL.split()))
        smtp.send_message(xat)


def eskilarni_tozalash():
    hozir = time.time()
    for k in [k for k, v in kodlar.items() if hozir - v["yaratilgan"] > MUDDAT]:
        del kodlar[k]


def kod_yuborish(email):
    eskilarni_tozalash()
    hozir = time.time()
    eski = kodlar.get(email)
    if eski and hozir - eski["yaratilgan"] < QAYTA_YUBORISH:
        return False

    kod = f"{secrets.randbelow(1_000_000):06d}"  # 6 xonali kod
    email_yuborish(email, kod)
    kodlar[email] = {"xesh": xesh(kod), "yaratilgan": hozir, "urinish": 0}
    return True


def kodni_tekshirish(email, kiritilgan):
    yozuv = kodlar.get(email)
    if not yozuv:
        return False, "Kod topilmadi, yangisini so'rang."
    if time.time() - yozuv["yaratilgan"] > MUDDAT:
        del kodlar[email]
        return False, "Kod muddati tugagan."
    if yozuv["urinish"] >= MAX_URINISH:
        return False, "Urinishlar tugadi, yangi kod so'rang."

    yozuv["urinish"] += 1
    if not hmac.compare_digest(yozuv["xesh"], xesh(kiritilgan)):
        return False, "Kod noto'g'ri."

    del kodlar[email]  # kod faqat bir marta ishlaydi
    return True, "Kod tasdiqlandi!"


@app.post("/send-otp")
def send_otp(request: OTP_Email):
    try:
        with qulf:
            yuborildi = kod_yuborish(request.email.strip().lower())
    except (smtplib.SMTPException, OSError) as e:
        print("EMAIL XATOSI:", repr(e))  # xatoni faqat logga yozamiz, foydalanuvchiga ko'rsatmaymiz
        raise HTTPException(status_code=502, detail="Emailga yuborib bo'lmadi")
    if not yuborildi:
        raise HTTPException(status_code=429, detail="Biroz kuting, kod yaqinda yuborilgan.")
    return {"message": "Kod emailingizga yuborildi."}


@app.post("/verify-otp")
def verify_otp(request: OTP_Tekshirish):
    with qulf:
        ok, xabar = kodni_tekshirish(request.email.strip().lower(), request.kod.strip())
    if not ok:
        raise HTTPException(status_code=400, detail=xabar)
    return {"message": xabar}