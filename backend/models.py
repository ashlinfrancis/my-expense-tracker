import datetime
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Float, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    gmail_accounts = relationship("GmailAccount", back_populates="user")
    transactions = relationship("Transaction", back_populates="user")
    import_jobs = relationship("ImportJob", back_populates="user")

class GmailAccount(Base):
    __tablename__ = "gmail_accounts"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password = Column(String, nullable=True) # For manual IMAP/App Password accounts
    is_oauth = Column(Boolean, default=True) # Flag to distinguish OAuth vs Manual
    refresh_token = Column(String, nullable=True)
    access_token = Column(String, nullable=True)
    token_expiry = Column(DateTime, nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    user = relationship("User", back_populates="gmail_accounts")
    messages = relationship("Message", back_populates="gmail_account")

class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    gmail_msg_id = Column(String, unique=True, index=True)
    raw_content = Column(String)
    parsed = Column(Boolean, default=False)
    gmail_account_id = Column(Integer, ForeignKey("gmail_accounts.id"), nullable=False)

    gmail_account = relationship("GmailAccount", back_populates="messages")
    transaction = relationship("Transaction", back_populates="message", uselist=False)

class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    amount = Column(Float, nullable=False)
    currency = Column(String(3))
    merchant = Column(String)
    normalized_merchant = Column(String, index=True)
    category = Column(String, index=True)
    transaction_type = Column(String) # e.g., 'purchase', 'refund'
    transaction_date = Column(DateTime)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))
    message_id = Column(Integer, ForeignKey("messages.id"), unique=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    message = relationship("Message", back_populates="transaction")
    user = relationship("User", back_populates="transactions")

class ImportJob(Base):
    __tablename__ = "import_jobs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    gmail_account_id = Column(Integer, ForeignKey("gmail_accounts.id"), nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    status = Column(String, default="pending") # pending, in_progress, completed, failed
    total_emails = Column(Integer, default=0)
    processed_emails = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), onupdate=lambda: datetime.datetime.now(datetime.timezone.utc))

    user = relationship("User", back_populates="import_jobs")
