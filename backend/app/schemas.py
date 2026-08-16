from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: str
    email: str
    created_at: datetime

    class Config:
        from_attributes = True


class PaymentOut(BaseModel):
    id: str
    amount: float
    currency: str
    status: str
    description: str | None
    customer_name: str | None
    source: str
    created_at: datetime

    class Config:
        from_attributes = True


class StatsOut(BaseModel):
    gross_volume: float
    transaction_count: int
    average_payment: float
    record_count: int


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class AskResponse(BaseModel):
    question: str
    sql: str
    columns: list[str]
    rows: list[list]
    row_count: int
