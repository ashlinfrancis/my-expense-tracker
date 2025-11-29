import unittest
from unittest.mock import MagicMock, patch
import os
import sys
import json
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add backend to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.main import app, get_db
from backend.database import Base
from backend import models
from backend.services import imap_service

from sqlalchemy.pool import StaticPool

# Setup in-memory DB
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, 
    connect_args={"check_same_thread": False}, 
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

class TestManualFlow(unittest.TestCase):
    def setUp(self):
        # Reset DB? For in-memory, we might want to drop/create.
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        print(f"DEBUG: Tables created: {Base.metadata.tables.keys()}")

    @patch("backend.main.SessionLocal")
    @patch("backend.services.imap_service.imaplib.IMAP4_SSL")
    def test_full_flow(self, mock_imap_cls, mock_session_local):
        # Ensure SessionLocal returns our test session
        mock_session_local.side_effect = TestingSessionLocal

        # Mock IMAP connection and login
        mock_imap = MagicMock()
        mock_imap_cls.return_value = mock_imap
        mock_imap.login.return_value = ("OK", [b"Logged in"])
        mock_imap.search.return_value = ("OK", [b"1 2"])
        # Mock fetch for X-GM-MSGID
        # fetch return format: ('OK', [ (b'1 (X-GM-MSGID 100)',), (b'2 (X-GM-MSGID 101)',) ]) roughly
        # actually fetch returns list of message parts.
        # imap_service logic: typ, data = self.imap.fetch(id_list, "(X-GM-MSGID)")
        # data is list of (data_bytes) or (data_bytes, something)
        mock_imap.fetch.side_effect = [
            ("OK", [(b'1 (X-GM-MSGID 100)',), (b'2 (X-GM-MSGID 101)',)]), # First fetch for IDs
            ("OK", [(b'1 (RFC822)', b'Subject: Purchase $10.00\r\n\r\nBody 1')]), # Fetch content 1
            ("OK", [(b'2 (RFC822)', b'Subject: Refund $5.50\r\n\r\nBody 2')])  # Fetch content 2
        ]

        # 1. Register
        response = client.post("/auth/register", json={"email": "test@example.com", "password": "password123", "full_name": "Test User"})
        self.assertEqual(response.status_code, 200)

        # 2. Login
        response = client.post("/auth/login", json={"email": "test@example.com", "password": "password123"})
        self.assertEqual(response.status_code, 200)
        # token = response.json()["access_token"]
        # headers = {"Authorization": f"Bearer {token}"}
        # TestClient automatically manages cookies

        # 3. Add Manual Account
        # This calls verify_imap_credentials which uses imaplib.IMAP4_SSL
        account_data = {"email": "myemail@gmail.com", "password": "app_password"}
        response = client.post("/config/accounts/manual", json=account_data)
        self.assertEqual(response.status_code, 200)
        account_id = response.json()["id"]

        # 4. Start Import
        import_data = {"start_date": "2025-01-01", "end_date": "2025-01-31"}
        response = client.post(f"/import/historic?gmail_account_id={account_id}", json=import_data)
        self.assertEqual(response.status_code, 200)
        job_id = response.json()["id"]

        # 5. Sync Task (Simulate Background Task)
        # Since TestClient doesn't run background tasks automatically in the same thread usually, 
        # or it might depending on implementation. FastAPI TestClient usually runs them?
        # Actually TestClient with Starlette DOES run background tasks after the response is sent.
        # But we mocked IMAP, so we need to ensure the mock was called correctly.
        
        # Let's check status.
        # We might need to wait or manually call the task function if TestClient doesn't run it synchronously enough.
        # Starlette TestClient runs background tasks synchronously.
        
        response = client.get(f"/import/status/{job_id}")
        self.assertEqual(response.status_code, 200)
        status_data = response.json()
        
        # It might fail if the background task failed.
        if status_data["status"] == "failed":
            print(f"Job Failed: {status_data.get('message')}")
        
        self.assertEqual(status_data["status"], "completed")
        self.assertEqual(status_data["total_emails"], 2)
        self.assertEqual(status_data["processed_emails"], 2)

        # Verify Transactions
        db = TestingSessionLocal()
        transactions = db.query(models.Transaction).all()
        # Note: Parser relies on snippet/subject.
        self.assertEqual(len(transactions), 2, "Should have created 2 transactions")
        self.assertEqual(transactions[0].amount, 10.0)
        self.assertEqual(transactions[1].amount, 5.50)
        db.close()

if __name__ == "__main__":
    unittest.main()
