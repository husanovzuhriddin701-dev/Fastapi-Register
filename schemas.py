from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator
from database.models import PaymentMethod, PaymentStatus


class Register_In(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: Optional[EmailStr] = None
    password: str = Field(min_length=4, max_length=128)


class User_Out(BaseModel):
    id: int
    username: str
    email: Optional[str] = None
    role: str


class Refresh_Token(BaseModel):
    refresh_token: str


class Email_Message(BaseModel):
    email: EmailStr
    message: str = Field(min_length=1)


class OTP_Email(BaseModel):
    email: EmailStr


class OTP_Tekshirish(BaseModel):
    email: EmailStr
    kod: str = Field(min_length=6, max_length=6)


class Payment_Create(BaseModel):
    amount: float = Field(gt=0, le=1_000_000_000)
    currency: str = Field(default="UZS", min_length=3, max_length=10)
    payment_method: PaymentMethod = PaymentMethod.CARD
    card_last4: Optional[str] = None
    description: str = Field(default="", max_length=255)

    @field_validator("card_last4")
    @classmethod
    def validate_card_last4(cls, value: Optional[str]) -> Optional[str]:
        if value is None or value.strip() == "":
            return None
        cleaned = value.strip()
        if not (len(cleaned) == 4 and cleaned.isdigit()):
            raise ValueError("Karta oxirgi 4 raqami faqat 4 ta raqamdan iborat bo'lishi kerak")
        return cleaned


class Payment_Status_Update(BaseModel):
    status: PaymentStatus


class Payment_Out(BaseModel):
    id: int
    user_id: int
    username: str
    amount: float
    currency: str
    payment_method: str
    card_last4: Optional[str] = None
    description: str
    status: str
    created_at: datetime
