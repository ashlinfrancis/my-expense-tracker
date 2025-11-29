# Private Personal Expense Tracker

A full-stack application to track personal expenses by parsing emails from Gmail (via OAuth2) or manual IMAP accounts. Built with **FastAPI** (Backend) and **React + Vite** (Frontend).

## Features

- **User Authentication:** Secure registration and login with JWT.
- **Data Isolation:** Multi-user support; each user has their own transactions, accounts, and settings.
- **Gmail Integration:** 
  - Securely link Gmail accounts using Google OAuth2.
  - Support for manual IMAP accounts (e.g., for testing or non-Gmail providers).
- **Email Parsing:** Automatically extracts transaction details (amount, merchant, date) from emails.
- **Historic Import:** Import past transactions from a specified date range.
- **Dashboard:** (In Progress) View transaction history and analytics.

## Tech Stack

- **Backend:** Python 3.10+, FastAPI, SQLAlchemy, SQLite, Pydantic.
- **Frontend:** React, TypeScript, Vite, Material UI (MUI), Zustand, Axios.
- **Tools:** Uvicorn, Google Gmail API.

## Prerequisites

- Python 3.10 or higher
- Node.js 18 or higher
- A Google Cloud Project with Gmail API enabled (for OAuth functionality)

## Setup Instructions

### 1. Backend Setup

1.  Navigate to the root directory.
2.  Create a virtual environment:
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```
3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
4.  Create a `.env` file in the root directory with the following variables:
    ```env
    SECRET_KEY=your_super_secret_key_change_this
    GOOGLE_CLIENT_ID=your_google_client_id
    GOOGLE_CLIENT_SECRET=your_google_client_secret
    GOOGLE_REDIRECT_URIS=http://localhost:8000/auth/google/callback
    ```
5.  Run the backend server:
    ```bash
    uvicorn backend.main:app --reload
    ```
    The API will be available at `http://localhost:8000`.
    API Documentation: `http://localhost:8000/docs`

### 2. Frontend Setup

1.  Navigate to the frontend directory:
    ```bash
    cd frontend
    ```
2.  Install dependencies:
    ```bash
    npm install
    ```
3.  Run the development server:
    ```bash
    npm run dev
    ```
    The application will be available at `http://localhost:5173`.

## Usage

1.  Open the frontend (`http://localhost:5173`).
2.  Register a new account.
3.  Log in.
4.  Go to **Settings** to link a Gmail account (requires Google Cloud credentials) or add a manual IMAP account.
5.  Go to **Historic Import** to start scanning for past transactions.
6.  Check **Transactions** to see parsed data.

## Running Tests

To run the backend manual flow test:
```bash
python backend/test_manual_flow.py
```
