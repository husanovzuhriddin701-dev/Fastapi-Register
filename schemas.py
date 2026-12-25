from pydantic import BaseModel

class Register_In(BaseModel):
    username: str
    password: str

class Refresh_Token(BaseModel):
    refresh_token: str

class Email_Message(BaseModel):
    email: str 
    message: str

class OTP_Email(BaseModel):
    email: str


class OTP_Tekshirish(BaseModel):
    email: str
    kod: str