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
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from resend.exceptions import ResendError
from sqlalchemy import select, or_
from sqlalchemy.orm import selectinload


from config import (
    EMAIL_FROM, RESEND_API_KEY, EMAIL_MANZIL, EMAIL_PAROL,
    MUDDAT, MAX_URINISH, QAYTA_YUBORISH, SECRET_KEY
)
from database.db import db_dependecy, init_db
from database.models import User, Role, Payment, PaymentStatus
from email_sender import send_message_to_email
from permissions import User_Check, Manager_Check, Admin_Check
from schemas import (
    Register_In, Refresh_Token, Email_Message, OTP_Email, OTP_Tekshirish,
    User_Out, Payment_Create, Payment_Status_Update,
)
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


app = FastAPI(lifespan=lifespan, title="FastAPI Auth & OTP Platform")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Frontend: http://127.0.0.1:8000/app/
app.mount("/app", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="frontend")

resend.api_key = RESEND_API_KEY

qulf = Lock()


@app.get("/", include_in_schema=False)
def root_redirect():
    return RedirectResponse(url="/app/", status_code=status.HTTP_307_TEMPORARY_REDIRECT)


@app.get("/check-user-status", status_code=status.HTTP_200_OK)
def get_healty(user: User_Check):
    return {"Status": True}


@app.get("/me", response_model=User_Out, status_code=status.HTTP_200_OK)
def get_me(user: User_Check):
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "role": user.role.value if hasattr(user.role, "value") else user.role,
    }


@app.get("/check-manager-status")
def check_manager_status(user: Manager_Check):
    return {"Status": True}


@app.get("/check-admin-status")
def check_admin_status(user: Admin_Check):
    return {"Status": True}


def _enum_val(val) -> str:
    return val.value if hasattr(val, "value") else str(val)


def serialize_payment(payment: Payment) -> dict:
    return {
        "id": payment.id,
        "user_id": payment.user_id,
        "username": payment.user.username if payment.user else "",
        "amount": float(payment.amount),
        "currency": payment.currency,
        "payment_method": _enum_val(payment.payment_method),
        "card_last4": payment.card_last4,
        "description": payment.description,
        "status": _enum_val(payment.status),
        "created_at": payment.created_at.isoformat() if payment.created_at else None,
    }


def _is_privileged(user: User) -> bool:
    return _enum_val(user.role) in (Role.ADMIN.value, Role.MANAGER.value)


# User
@app.post("/do-payment", status_code=status.HTTP_201_CREATED)
def do_payment(form: Payment_Create, user: User_Check, db: db_dependecy):
    payment = Payment(
        user_id=user.id,
        amount=form.amount,
        currency=form.currency.strip().upper(),
        payment_method=form.payment_method.value,
        card_last4=form.card_last4,
        description=form.description.strip(),
        status=PaymentStatus.PAID.value,
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return {
        "Status": True,
        "message": "To'lov muvaffaqiyatli amalga oshirildi!",
        "payment": serialize_payment(payment),
    }


# Manager, User
@app.get("/payment-list", status_code=status.HTTP_200_OK)
def payment_list(user: User_Check, db: db_dependecy, status_filter: PaymentStatus | None = None):
    stmt = select(Payment).options(selectinload(Payment.user)).order_by(Payment.id.desc())
    if not _is_privileged(user):
        stmt = stmt.where(Payment.user_id == user.id)
    if status_filter is not None:
        stmt = stmt.where(Payment.status == status_filter.value)

    payments = db.scalars(stmt).all()
    serialized = [serialize_payment(p) for p in payments]
    paid_sum = sum(p["amount"] for p in serialized if p["status"] == PaymentStatus.PAID.value)
    refunded_sum = sum(
        p["amount"] for p in serialized
        if p["status"] in (PaymentStatus.CANCELLED.value, PaymentStatus.REFUNDED.value)
    )
    return {
        "Status": True,
        "summary": {
            "count": len(serialized),
            "paid_total": round(paid_sum, 2),
            "refunded_total": round(refunded_sum, 2),
        },
        "payments": serialized,
    }


@app.get("/payment-detail/{payment_id}", status_code=status.HTTP_200_OK)
def payment_detail(payment_id: int, user: User_Check, db: db_dependecy):
    payment = db.scalar(
        select(Payment).options(selectinload(Payment.user)).where(Payment.id == payment_id)
    )
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="To'lov topilmadi")
    if not _is_privileged(user) and payment.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu to'lovni ko'rish mumkin emas")
    return {"Status": True, "payment": serialize_payment(payment)}


@app.post("/cancel-payment/{payment_id}", status_code=status.HTTP_200_OK)
def cancel_payment(payment_id: int, user: User_Check, db: db_dependecy):
    payment = db.scalar(
        select(Payment).options(selectinload(Payment.user)).where(Payment.id == payment_id)
    )
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="To'lov topilmadi")
    if not _is_privileged(user) and payment.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu to'lovni bekor qilish mumkin emas")
    if _enum_val(payment.status) in (PaymentStatus.CANCELLED.value, PaymentStatus.REFUNDED.value):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="To'lov allaqachon bekor qilingan")

    payment.status = PaymentStatus.REFUNDED.value if _enum_val(payment.status) == PaymentStatus.PAID.value else PaymentStatus.CANCELLED.value
    db.commit()
    db.refresh(payment)
    return {
        "Status": True,
        "message": "To'lov bekor qilindi va mablag' qaytarildi",
        "payment": serialize_payment(payment),
    }


@app.patch("/payment-status/{payment_id}", status_code=status.HTTP_200_OK)
def update_payment_status(payment_id: int, body: Payment_Status_Update, user: Manager_Check, db: db_dependecy):
    payment = db.scalar(
        select(Payment).options(selectinload(Payment.user)).where(Payment.id == payment_id)
    )
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="To'lov topilmadi")
    payment.status = body.status.value
    db.commit()
    db.refresh(payment)
    return {"Status": True, "payment": serialize_payment(payment)}


# Admin
@app.delete("/delete-payment/{payment_id}", status_code=status.HTTP_200_OK)
def delete_payment(payment_id: int, user: Admin_Check, db: db_dependecy):
    payment = db.scalar(select(Payment).where(Payment.id == payment_id))
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="To'lov topilmadi")
    db.delete(payment)
    db.commit()
    return {"Status": True, "message": "To'lov muvaffaqiyatli o'chirildi"}


@app.get("/users", status_code=status.HTTP_200_OK)
def list_users(user: Admin_Check, db: db_dependecy):
    users = db.scalars(select(User).order_by(User.id.asc())).all()
    return {
        "Status": True,
        "users": [
            {
                "id": u.id,
                "username": u.username,
                "email": u.email,
                "role": _enum_val(u.role),
            }
            for u in users
        ],
    }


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
    username = form.username.strip()
    email = form.email.strip().lower() if form.email else None

    user_check = db.scalar(select(User).where(User.username == username))
    if user_check:
        raise HTTPException(status_code=400, detail="Username band")

    if email:
        email_check = db.scalar(select(User).where(User.email == email))
        if email_check:
            raise HTTPException(status_code=400, detail="Bu email allaqachon ro'yxatdan o'tgan")

    new_user = User(username=username, email=email, password=password_hash_func(form.password))
    db.add(new_user)
    db.commit()
    return {
        "access_token": create_access_token(username),
        "refresh_token": create_refresh_token(username),
        "token_type": "bearer",
    }


@app.post("/login")
def login_api(db: db_dependecy, form: OAuth2PasswordRequestForm = Depends()):
    login_input = form.username.strip()
    user = db.scalar(
        select(User).where(
            or_(User.username == login_input, User.email == login_input.lower())
        )
    )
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
    if not RESEND_API_KEY:
        raise HTTPException(status_code=500, detail="RESEND_API_KEY sozlanmagan")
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
    email_id = result.get("id") if isinstance(result, dict) else getattr(result, "id", None)
    return {"success": True, "id": email_id}


##############################################################################################
#                                     OTP
##############################################################################################

# Eslatma: kodlar xotirada saqlanadi. Bitta worker uchun yetarli;
# bir nechta worker/server bo'lsa Redis yoki DB ishlating.
kodlar = {}


def xesh(kod):
    return hmac.new(str(SECRET_KEY).encode(), kod.encode(), hashlib.sha256).hexdigest()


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