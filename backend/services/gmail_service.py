import os
import pickle
import datetime
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from dotenv import load_dotenv

load_dotenv()

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "openid",
    "https://www.googleapis.com/auth/userinfo.email"
]

def get_gmail_service(credentials_data: dict, db_session=None):
    """
    Builds and returns a Gmail API service object using provided credentials.
    Handles token refreshing if necessary and updates the database.
    
    :param credentials_data: A dictionary containing 'access_token', 'refresh_token',
                             'token_expiry' (datetime object), 'email', 'id' (gmail_account_id)
    :param db_session: SQLAlchemy session for updating credentials in the database
    """
    if not credentials_data:
        raise ValueError("credentials_data cannot be empty")

    creds = Credentials(
        token=credentials_data["access_token"],
        refresh_token=credentials_data["refresh_token"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.getenv("GOOGLE_CLIENT_ID"),
        client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
        scopes=SCOPES,
        expiry=credentials_data["token_expiry"]
    )

    if not creds.valid:
        if creds.refresh_token:
            creds.refresh(GoogleAuthRequest())
            # If token was refreshed, update the database
            if db_session:
                from .. import models
                gmail_account = db_session.query(models.GmailAccount).filter(models.GmailAccount.id == credentials_data["id"]).first()
                if gmail_account:
                    gmail_account.access_token = creds.token
                    gmail_account.token_expiry = creds.expiry
                    # Refresh token might also be updated by Google, store it if available
                    if creds.refresh_token:
                        gmail_account.refresh_token = creds.refresh_token
                    db_session.add(gmail_account)
                    db_session.commit()
                    db_session.refresh(gmail_account)
                else:
                    print(f"Warning: GmailAccount with ID {credentials_data['id']} not found for update.")
            else:
                print("Warning: No database session provided to update refreshed credentials.")
        else:
            raise Exception("Missing or expired credentials and no refresh token available.")

    try:
        service = build("gmail", "v1", credentials=creds)
        return service
    except HttpError as error:
        print(f"An error occurred: {error}")
        return None

def search_emails(service, user_id="me", query="is:unread", max_results=10):
    """
    Searches for emails based on a query.
    """
    try:
        response = service.users().messages().list(userId=user_id, q=query, maxResults=max_results).execute()
        messages = []
        if "messages" in response:
            messages.extend(response["messages"])
        while "nextPageToken" in response:
            page_token = response["nextPageToken"]
            response = service.users().messages().list(userId=user_id, q=query, pageToken=page_token, maxResults=max_results).execute()
            if "messages" in response:
                messages.extend(response["messages"])
        return messages
    except HttpError as error:
        print(f"An error occurred: {error}")
        return []

def get_email_content(service, msg_id, user_id="me"):
    """
    Gets the full content of an email message.
    """
    try:
        message = service.users().messages().get(userId=user_id, id=msg_id, format="full").execute()
        return message
    except HttpError as error:
        print(f"An error occurred: {error}")
        return None
