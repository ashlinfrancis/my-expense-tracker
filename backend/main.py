import os
import json
import datetime
import uuid
import logging
from typing import List
from fastapi import FastAPI, Depends, HTTPException, status, Request, Response, BackgroundTasks
from fastapi.security import OAuth2PasswordBearer
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from urllib.parse import urlencode, quote_plus, parse_qs
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request as GoogleAuthRequest
from googleapiclient.discovery import build
from dotenv import load_dotenv

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

from . import models, schemas
from .database import SessionLocal, engine
from .security import get_password_hash, verify_password, create_access_token, decode_access_token
from .services.gmail_service import SCOPES, get_gmail_service, search_emails, get_email_content
from .services.imap_service import ImapService, verify_imap_credentials
from .services.parser_service import parse_and_create_transaction

load_dotenv()

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://localhost:5175", "http://localhost:5176", "http://localhost:5177", "http://localhost:5178", "http://localhost:5179", "http://localhost:3000"], # Add frontend URLs
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/auth/register", response_model=schemas.User)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed_password = get_password_hash(user.password)
    db_user = models.User(email=user.email, hashed_password=hashed_password, full_name=user.full_name)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.post("/auth/login")
def login(response: Response, form_data: schemas.UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == form_data.email).first()
    if not db_user or not verify_password(form_data.password, db_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(data={"sub": db_user.email})
    
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        max_age=1800, # 30 minutes
        expires=1800,
        samesite="lax",
        secure=False # Set to True in production
    )
    return {"message": "Login successful"}

@app.post("/auth/logout")
def logout(response: Response):
    response.delete_cookie("access_token")
    return {"message": "Logout successful"}

def get_current_user(request: Request, db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    token = request.cookies.get("access_token")
    if not token:
        # Fallback to Authorization header
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
    
    if not token:
        raise credentials_exception

    payload = decode_access_token(token)
    
    if payload is None:
        raise credentials_exception
    email: str = payload.get("sub")
    if email is None:
        raise credentials_exception
    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        raise credentials_exception
    return user

@app.get("/auth/me", response_model=schemas.User)
def get_me(current_user: models.User = Depends(get_current_user)):
    return current_user

@app.get("/")
def read_root():
    return {"message": "Expense Tracker API is running"}

CLIENT_SECRETS_FILE = {
    "web": {
        "client_id": os.getenv("GOOGLE_CLIENT_ID"),
        "project_id": "gemini-expense-tracker",
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
        "client_secret": os.getenv("GOOGLE_CLIENT_SECRET"),
        "redirect_uris": os.getenv("GOOGLE_REDIRECT_URIS", "http://localhost:8000/auth/google/callback").split(','),
        "javascript_origins": os.getenv("GOOGLE_JAVASCRIPT_ORIGINS", "http://localhost:8000,http://localhost:5173").split(',')
    }
}

@app.get("/auth/google/start")
async def google_auth_start(request: Request, current_user: models.User = Depends(get_current_user)):
    if not CLIENT_SECRETS_FILE["web"]["client_id"] or not CLIENT_SECRETS_FILE["web"]["client_secret"]:
        raise HTTPException(status_code=500, detail="Google client ID or secret not configured.")

    flow = InstalledAppFlow.from_client_config(
        CLIENT_SECRETS_FILE, SCOPES, redirect_uri=CLIENT_SECRETS_FILE["web"]["redirect_uris"][0]
    )
    
    state_payload = {"user_id": current_user.id, "uuid": str(uuid.uuid4())}
    state = urlencode(state_payload, quote_via=quote_plus)

    authorization_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        state=state
    )
    return {"authorization_url": authorization_url, "state": state}

@app.get("/auth/google/callback")
async def google_auth_callback(
    request: Request,
    response: Response,
    code: str,
    state: str,
    db: Session = Depends(get_db),
):
    if not CLIENT_SECRETS_FILE["web"]["client_id"] or not CLIENT_SECRETS_FILE["web"]["client_secret"]:
        raise HTTPException(status_code=500, detail="Google client ID or secret not configured.")

    flow = InstalledAppFlow.from_client_config(
        CLIENT_SECRETS_FILE, SCOPES, redirect_uri=CLIENT_SECRETS_FILE["web"]["redirect_uris"][0]
    )
    flow.current_user_content = {"state": state}

    try:
        flow.fetch_token(code=code)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to fetch token: {e}")

    credentials = flow.credentials

    try:
        parsed_state = parse_qs(state)
        user_id = int(parsed_state.get("user_id", [None])[0])
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="Invalid state parameter or user ID missing.")

    try:
        # Try to get email from id_token first (doesn't require API call)
        gmail_email = None
        if hasattr(credentials, 'id_token') and credentials.id_token:
            import json
            import base64
            # Decode the ID token to get the email
            try:
                # ID tokens are JWTs - split and decode the payload
                parts = credentials.id_token.split('.')
                if len(parts) == 3:
                    # Add padding if needed
                    payload = parts[1]
                    payload += '=' * (4 - len(payload) % 4)
                    decoded = base64.urlsafe_b64decode(payload)
                    token_data = json.loads(decoded)
                    gmail_email = token_data.get('email')
                    print(f"DEBUG: Got email from ID token: {gmail_email}")
            except Exception as id_token_err:
                print(f"DEBUG: Could not decode ID token: {id_token_err}")

        # Fallback: make API call if ID token didn't work
        if not gmail_email:
            import requests
            headers = {'Authorization': f'Bearer {credentials.token}'}
            userinfo_response = requests.get('https://www.googleapis.com/oauth2/v2/userinfo', headers=headers)
            userinfo_response.raise_for_status()
            userinfo = userinfo_response.json()
            gmail_email = userinfo.get("email")
            print(f"DEBUG: Got email from API: {gmail_email}")
    except Exception as e:
        print(f"ERROR: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get user email from Google: {e}")

    if not gmail_email:
        raise HTTPException(status_code=500, detail="Could not retrieve email from Google credentials.")

    user_to_link = db.query(models.User).filter(models.User.id == user_id).first()
    if not user_to_link:
        raise HTTPException(status_code=404, detail="User not found for linking Gmail account.")

    db_gmail_account = db.query(models.GmailAccount).filter(
        models.GmailAccount.email == gmail_email,
        models.GmailAccount.user_id == user_to_link.id
    ).first()

    if db_gmail_account:
        db_gmail_account.access_token = credentials.token
        db_gmail_account.refresh_token = credentials.refresh_token or db_gmail_account.refresh_token
        db_gmail_account.token_expiry = credentials.expiry
        db_gmail_account.is_oauth = True
    else:
        db_gmail_account = models.GmailAccount(
            email=gmail_email,
            access_token=credentials.token,
            refresh_token=credentials.refresh_token,
            token_expiry=credentials.expiry,
            user_id=user_to_link.id,
            is_oauth=True
        )
        db.add(db_gmail_account)
    
    db.commit()
    db.refresh(db_gmail_account)

    current_dir = os.path.dirname(os.path.abspath(__file__))
    callback_html_path = os.path.join(current_dir, "data", "oauth2_callback.html")

    with open(callback_html_path, "r") as f:
        html_content = f.read()

    return Response(content=html_content, media_type="text/html")

@app.post("/config/accounts/manual", response_model=schemas.GmailAccount)
async def add_manual_account(
    account: schemas.GmailAccountCreateManual,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not verify_imap_credentials(account.email, account.password):
        raise HTTPException(status_code=400, detail="Invalid email or password (IMAP login failed). Please check your credentials and ensure IMAP is enabled.")
    
    db_account = db.query(models.GmailAccount).filter(
        models.GmailAccount.email == account.email,
        models.GmailAccount.user_id == current_user.id
    ).first()

    if db_account:
        db_account.password = account.password
        db_account.is_oauth = False
        # Clear oauth fields to be safe? Or keep them if they switch back and forth?
        # Better to rely on is_oauth flag.
    else:
        db_account = models.GmailAccount(
            email=account.email,
            password=account.password,
            user_id=current_user.id,
            is_oauth=False
        )
        db.add(db_account)
    
    db.commit()
    db.refresh(db_account)
    return db_account

@app.get("/config/accounts", response_model=List[schemas.GmailAccount])
async def list_linked_accounts(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    accounts = db.query(models.GmailAccount).filter(models.GmailAccount.user_id == current_user.id).all()
    return accounts

async def sync_emails_task(job_id: int, gmail_account_id: int, user_id: int, db_session_maker, start_date: datetime.date, end_date: datetime.date, transaction_only: bool = True):
    db = db_session_maker()
    imap_service = None
    try:
        import_job = db.query(models.ImportJob).filter(models.ImportJob.id == job_id).first()
        if not import_job:
            print(f"Error: ImportJob with ID {job_id} not found.")
            return

        import_job.status = "in_progress"
        db.add(import_job)
        db.commit()
        db.refresh(import_job)

        gmail_account = db.query(models.GmailAccount).filter(models.GmailAccount.id == gmail_account_id).first()
        if not gmail_account:
            raise HTTPException(status_code=404, detail="Gmail account not found.")

        messages_ids = []
        service = None

        if gmail_account.is_oauth:
            creds_data = {
                "id": gmail_account.id,
                "access_token": gmail_account.access_token,
                "refresh_token": gmail_account.refresh_token,
                "token_expiry": gmail_account.token_expiry,
                "email": gmail_account.email,
            }
            service = get_gmail_service(creds_data, db)
            if service:
                query = f"after:{start_date.strftime('%Y/%m/%d')} before:{end_date.strftime('%Y/%m/%d')}"
                if transaction_only:
                    query += ' label:purchases'
                logger.info(f"Searching emails with query: {query}")
                print(f"\n=== EMAIL SEARCH ===")
                print(f"Query: {query}")
                print(f"Date range: {start_date} to {end_date}")
                print(f"Transaction only: {transaction_only}")
                messages_ids = search_emails(service, query=query)
                logger.info(f"Found {len(messages_ids)} emails")
                print(f"Found {len(messages_ids)} emails")
                if len(messages_ids) == 0:
                    print("WARNING: No emails found! Check if 'purchases' label exists or if date range is correct")
        else:
            # Manual IMAP
            imap_service = ImapService(gmail_account.email, gmail_account.password)
            imap_service.connect()
            messages_ids = imap_service.search_emails(start_date, end_date)

        import_job.total_emails = len(messages_ids)
        db.add(import_job)
        db.commit()
        db.refresh(import_job)

        processed_count = 0
        for msg_id_obj in messages_ids:
            msg_id = msg_id_obj["id"]
            
            existing_message = db.query(models.Message).filter(models.Message.gmail_msg_id == msg_id).first()
            if existing_message:
                processed_count += 1
                import_job.processed_emails = processed_count
                db.add(import_job)
                db.commit()
                db.refresh(import_job)
                continue

            msg_content = None
            if gmail_account.is_oauth and service:
                msg_content = get_email_content(service, msg_id)
            elif not gmail_account.is_oauth and imap_service:
                msg_content = imap_service.get_email_content(msg_id_obj)

            if msg_content:
                db_message = models.Message(
                    gmail_msg_id=msg_id,
                    raw_content=json.dumps(msg_content, default=str), # Ensure JSON serializable
                    gmail_account_id=gmail_account_id,
                )
                db.add(db_message)
                db.commit()
                db.refresh(db_message)
                
                # Parse and create transaction
                parse_and_create_transaction(db, db_message, user_id)
                
                processed_count += 1
                import_job.processed_emails = processed_count
                db.add(import_job)
                db.commit()
                db.refresh(import_job)
        
        import_job.status = "completed"
        db.add(import_job)
        db.commit()
        db.refresh(import_job)

    except Exception as e:
        print(f"Error during email sync task for job {job_id}: {e}")
        import_job.status = "failed"
        import_job.message = str(e) # Store error message
        db.add(import_job)
        db.commit()
        db.refresh(import_job)
    finally:
        if imap_service:
            imap_service.disconnect()
        db.close()

@app.post("/sync/realtime", response_model=schemas.ImportJob)
async def sync_realtime(
    gmail_account_id: int,
    background_tasks: BackgroundTasks,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    end_date = datetime.date.today()
    start_date = end_date - datetime.timedelta(days=30)

    import_job = models.ImportJob(
        user_id=current_user.id,
        gmail_account_id=gmail_account_id,
        start_date=start_date,
        end_date=end_date,
        status="pending",
    )
    db.add(import_job)
    db.commit()
    db.refresh(import_job)

    background_tasks.add_task(sync_emails_task, import_job.id, gmail_account_id, current_user.id, SessionLocal, start_date, end_date)
    
    return schemas.ImportJob.model_validate(import_job)

@app.post("/import/historic", response_model=schemas.ImportJob)
async def import_historic(
    job_data: schemas.ImportJobBase,
    gmail_account_id: int,
    transaction_only: bool = True,
    background_tasks: BackgroundTasks = None,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    gmail_account = db.query(models.GmailAccount).filter(
        models.GmailAccount.id == gmail_account_id,
        models.GmailAccount.user_id == current_user.id
    ).first()
    if not gmail_account:
        raise HTTPException(status_code=403, detail="Gmail account not found or does not belong to user.")

    import_job = models.ImportJob(
        user_id=current_user.id,
        gmail_account_id=gmail_account_id,
        start_date=job_data.start_date,
        end_date=job_data.end_date,
        status="pending",
    )
    db.add(import_job)
    db.commit()
    db.refresh(import_job)

    background_tasks.add_task(sync_emails_task, import_job.id, gmail_account_id, current_user.id, SessionLocal, job_data.start_date, job_data.end_date, transaction_only)

    return schemas.ImportJob.model_validate(import_job)

@app.get("/import/status/{job_id}", response_model=schemas.ImportJobStatus)
async def get_import_status(
    job_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    import_job = db.query(models.ImportJob).filter(
        models.ImportJob.id == job_id,
        models.ImportJob.user_id == current_user.id
    ).first()

    if not import_job:
        raise HTTPException(status_code=404, detail="Import job not found.")

    progress = 0.0
    if import_job.total_emails > 0:
        progress = (import_job.processed_emails / import_job.total_emails) * 100

    return schemas.ImportJobStatus(
        job_id=import_job.id,
        status=import_job.status,
        total_emails=import_job.total_emails,
        processed_emails=import_job.processed_emails,
        progress=progress,
        message=import_job.message if hasattr(import_job, 'message') else None
    )

@app.get("/transactions", response_model=List[schemas.Transaction])
async def get_transactions(
    skip: int = 0,
    limit: int = 100,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    transactions = db.query(models.Transaction).filter(
        models.Transaction.user_id == current_user.id
    ).order_by(models.Transaction.transaction_date.desc()).offset(skip).limit(limit).all()
    return transactions

@app.get("/stats/dashboard")
async def get_dashboard_stats(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    total_transactions = db.query(models.Transaction).filter(models.Transaction.user_id == current_user.id).count()
    
    # Calculate total amount (simplified, assuming all USD for now)
    # Sqlalchemy query for sum
    from sqlalchemy import func
    total_amount = db.query(func.sum(models.Transaction.amount)).filter(models.Transaction.user_id == current_user.id).scalar() or 0.0
    
    recent_transactions = db.query(models.Transaction).filter(
        models.Transaction.user_id == current_user.id
    ).order_by(models.Transaction.transaction_date.desc()).limit(5).all()
    
    # Group by category
    category_stats = db.query(
        models.Transaction.category, func.sum(models.Transaction.amount)
    ).filter(
        models.Transaction.user_id == current_user.id
    ).group_by(models.Transaction.category).all()
    
    return {
        "total_transactions": total_transactions,
        "total_amount": total_amount,
        "recent_transactions": [schemas.Transaction.model_validate(t) for t in recent_transactions],
        "category_stats": [{"category": c, "total": a} for c, a in category_stats]
    }

@app.get("/debug/transactions")
async def debug_transactions(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Debug endpoint to check all transactions in database"""
    transactions = db.query(models.Transaction).filter(
        models.Transaction.user_id == current_user.id
    ).order_by(models.Transaction.transaction_date.desc()).all()

    return {
        "total_count": len(transactions),
        "transactions": [
            {
                "id": t.id,
                "amount": t.amount,
                "currency": t.currency,
                "merchant": t.merchant,
                "category": t.category,
                "transaction_date": t.transaction_date,
                "created_at": t.created_at
            }
            for t in transactions
        ]
    }

@app.get("/debug/messages")
async def debug_messages(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Debug endpoint to check all messages in database"""
    messages = db.query(models.Message).all()

    return {
        "total_count": len(messages),
        "messages": [
            {
                "id": m.id,
                "gmail_msg_id": m.gmail_msg_id,
                "parsed": m.parsed,
                "created_at": m.created_at,
                "raw_content_length": len(m.raw_content) if m.raw_content else 0
            }
            for m in messages
        ]
    }

@app.get("/debug/email-snippets")
async def debug_email_snippets(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Debug endpoint to see email content snippets"""
    messages = db.query(models.Message).all()

    snippets = []
    for m in messages:
        try:
            content_data = json.loads(m.raw_content)
            snippet = content_data.get("snippet", "")
            parsed_txn = db.query(models.Transaction).filter(models.Transaction.message_id == m.id).first()
            snippets.append({
                "message_id": m.id,
                "gmail_msg_id": m.gmail_msg_id,
                "snippet": snippet[:200],
                "parsed": m.parsed,
                "has_transaction": parsed_txn is not None,
                "transaction_details": {
                    "amount": parsed_txn.amount,
                    "currency": parsed_txn.currency,
                    "merchant": parsed_txn.merchant
                } if parsed_txn else None
            })
        except:
            pass

    return {
        "total_messages": len(messages),
        "snippets": snippets
    }
