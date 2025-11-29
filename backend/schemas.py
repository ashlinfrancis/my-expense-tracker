from pydantic import BaseModel, EmailStr
from typing import Optional
import datetime

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
    id: int
    email: EmailStr
    full_name: Optional[str] = None

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[EmailStr] = None

class GmailAccountBase(BaseModel):
    email: EmailStr

class GmailAccountCreateManual(GmailAccountBase):
    password: str

class GmailAccount(GmailAccountBase):
    id: int
    user_id: int
    is_oauth: bool
    # Do not expose refresh_token, access_token, or password directly in responses
    # token_expiry: datetime.datetime # Consider if needed for frontend to show validity
    class Config:
        from_attributes = True

class MessageBase(BaseModel):
    gmail_msg_id: str
    raw_content: str
    parsed: bool = False
    gmail_account_id: int

class Message(MessageBase):
    id: int
    class Config:
        from_attributes = True

class TransactionBase(BaseModel):
    amount: float
    currency: Optional[str] = None
    merchant: Optional[str] = None
    normalized_merchant: Optional[str] = None
    category: Optional[str] = None
    transaction_type: Optional[str] = None
    transaction_date: Optional[datetime.datetime] = None
    message_id: Optional[int] = None
    user_id: int

class Transaction(TransactionBase):
    id: int
    created_at: datetime.datetime
    class Config:
        from_attributes = True

class ImportJobBase(BaseModel):
    start_date: datetime.date
    end_date: datetime.date

class ImportJob(ImportJobBase):
    id: int
    user_id: int
    status: str = "pending" # e.g., pending, in_progress, completed, failed
    total_emails: int = 0
    processed_emails: int = 0
    created_at: datetime.datetime
    updated_at: datetime.datetime

    class Config:
        from_attributes = True

class ImportJobStatus(BaseModel):
    job_id: int
    status: str
    total_emails: int
    processed_emails: int
    progress: float
    message: Optional[str] = None
