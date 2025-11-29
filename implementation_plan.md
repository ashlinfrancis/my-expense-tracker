# Private Personal Expense Tracker: Implementation Plan

This document breaks down the development of the Private Personal Expense Tracker into a series of actionable phases and tasks, following the provided project specification.

---

## Phase 1: User Authentication & Profiles

**Goal:** Establish a secure user account system with JWT-based authentication to enable data isolation.

- [ ] **Task 1.1: Enhance User Model for Authentication**
    - [ ] Update the `User` model in `backend/models.py` to include fields for `email` (unique), `hashed_password`, `full_name`, and `created_at`.
    - [ ] Add a `user_id` foreign key to the `GmailAccount` and `Transaction` models to create a clear ownership link.

- [ ] **Task 1.2: Implement JWT Authentication**
    - [ ] Install `passlib` for password hashing and `python-jose` for JWT creation and validation.
    - [ ] Create a `backend/security.py` module to handle password hashing, token creation, and token decoding.
    - [ ] Implement `POST /auth/register` to create a new user.
    - [ ] Implement `POST /auth/login` to authenticate a user and return a JWT access token.
    - [ ] Create a reusable FastAPI dependency to get the current authenticated user from a JWT in the request header.

- [ ] **Task 1.3: Secure Core Endpoints**
    - [ ] Apply the authentication dependency to all endpoints that handle user-specific data, ensuring unauthorized access is blocked.

---

## Phase 2: Backend Foundation & Gmail Integration

**Goal:** Set up the core backend server, and adapt the Google OAuth2 flow to operate on a per-user basis.

- [ ] **Task 2.1: Project & Environment Setup**
    - [ ] Initialize a `backend` directory.
    - [ ] Set up a Python virtual environment (`venv` or `conda`).
    - [ ] Install core dependencies: `fastapi`, `uvicorn`, `sqlalchemy`, `pydantic`, `python-dotenv`.
    - [ ] Create a `main.py` with a basic FastAPI app instance and a root `/` endpoint for health checks.
    - [ ] Create a `requirements.txt` file.

- [ ] **Task 2.2: Database & ORM Configuration**
    - [ ] Create a `backend/data/` directory. This will hold the SQLite database file.
    - [ ] Create a `backend/database.py` to handle the SQLAlchemy engine and session creation for `sqlite:///./data/expense_tracker.db`.
    - [ ] Update `backend/models.py` to reflect the new foreign key relationships for data isolation.
    - [ ] Write a small utility script to initialize the database and create all tables from the models.

- [ ] **Task 2.3: User-Centric Google OAuth 2.0 Integration**
    - [ ] Set up a project in the Google Cloud Console, enable the Gmail API, and create OAuth 2.0 credentials.
    - [ ] Store credentials securely (e.g., in a `.env` file).
    - [ ] Install `google-auth-oauthlib` and `google-api-python-client`.
    - [ ] Modify `POST /auth/google/start` to require an authenticated user (via JWT) before initiating the flow.
    - [ ] Modify `GET /auth/google/callback` to:
        - Exchange the authorization code for tokens.
        - Store the credentials in the `gmail_accounts` table, **linking them to the authenticated user's ID**.
    - [ ] Modify `GET /config/accounts` to list only the Gmail accounts linked to the currently authenticated user.

---

## Phase 3: The Parsing Engine

**Goal:** Develop the core logic for fetching, parsing, and categorizing transactions from emails, ensuring all operations are scoped to the authenticated user.

- [ ] **Task 3.1: Gmail API Service**
    - [ ] Create `backend/services/gmail_service.py`.
    - [ ] The function to build a Gmail service must now retrieve credentials for a specific `gmail_account_id` belonging to the authenticated user.
    - [ ] Implement a function to search and fetch emails, ensuring it's used only with credentials owned by the user making the request.

- [ ] **Task 3.2: Data Ingestion & Historic Import with Progress Tracking**
    - [ ] Modify `POST /sync/realtime` and `POST /import/historic` to operate on specific `gmail_account_id`s provided by the authenticated user.
    - [ ] **Historic Import:**
        - When a job is created, first query the Gmail API to get the total number of message IDs in the date range.
        - Store the job status (e.g., in a DB table or in-memory cache) with `job_id`, `status`, `total_emails`, and `processed_emails`.
        - The background task will update the `processed_emails` count as it fetches and stores messages.
    - [ ] Ensure all new messages and subsequent transactions are created with the correct `user_id`.
    - [ ] Implement `GET /import/status/{job_id}` to return the full job status, including `processed_emails` and `total_emails`.

- [ ] **Task 3.3: Parsing & Categorization Engine**
    - [ ] No direct changes needed here, but the calling functions must ensure they only feed messages belonging to the active user into this engine.

- [ ] **Task 3.4: User-Scoped Analytics API Endpoints**
    - [ ] Modify all analytics endpoints (`GET /transactions`, `/stats/*`) to filter results based on the `user_id` of the authenticated user.

---

## Phase 4: Frontend Foundation

**Goal:** Set up the React frontend, configure the theme, and build the layout, including pages for user authentication.

- [ ] **Task 4.1: Vite & React Project Setup**
    - [ ] Initialize a new React + Vite project in a `frontend` directory.
    - [ ] Install dependencies: `react-router-dom`, `axios`, `@mui/material`, `@mui/icons-material`, `@emotion/react`, `@emotion/styled`, `recharts`, `framer-motion`, `zustand`.

- [ ] **Task 4.2: Material 3 Expressive Theming**
    - [ ] Create `src/theme/tokens.js` and `src/theme/theme.js` to define the visual style.
    - [ ] Wrap the application in `<ThemeProvider>`.

- [ ] **Task 4.3: Layout & Navigation**
    - [ ] Set up the main application router.
    - [ ] Create placeholder pages for `Dashboard`, `Transactions`, `HistoricImport`, and `Settings`.
    - [ ] Build the primary layout components: `Sidebar` and `Navbar`.
    - [ ] Create an `AppLayout.jsx` that renders child routes.

- [ ] **Task 4.4: Authentication Pages & Routing**
    - [ ] Create `LoginPage.jsx` and `RegisterPage.jsx`.
    - [ ] Create a `ProtectedRoute.jsx` component that checks for an authentication token and redirects to the login page if it's missing.
    - [ ] Update the main router to wrap protected pages with this component.

---

## Phase 5: Dashboard & Analytics UI

**Goal:** Connect the frontend to the backend, manage user state, and build the interactive data visualization pages.

- [ ] **Task 5.1: API Client & State Management**
    - [ ] Configure an Axios instance to include the JWT in an `Authorization` header for all requests.
    - [ ] Set up a Zustand store (`src/state/userStore.js`) to manage the user's profile, authentication status, and JWT.

- [ ] **Task 5.2: Settings & Historic Import Pages with Progress Bar**
    - [ ] Build the `Settings.jsx` page. The button to add a Google account should now only be active for a logged-in user.
    - [ ] Fetch and display the list of linked accounts from the user-specific endpoint.
    - [ ] Build the `HistoricImport.jsx` page UI with date pickers and a "Start Import" button.
    - [ ] **Import Progress:**
        - After starting an import and getting a `job_id`, use `setInterval` to poll the `GET /import/status/{job_id}` endpoint.
        - Display a `<LinearProgress />` MUI component, updating its value with `(processed_emails / total_emails) * 100`.
        - Display a text label like "Processing 50 of 2500 emails...".
        - Stop polling when the job status is `completed` or `failed`.

- [ ] **Task 5.3: Dashboard & Transactions Pages**
    - [ ] Ensure all data fetches on `Dashboard.jsx` and `Transactions.jsx` are made with the user's authentication token.
    - [ ] The UI should correctly reflect data belonging only to the logged-in user.

---

## Phase 6: Polish & Optimization

**Goal:** Refine the user experience, optimize performance, and ensure the application is secure and well-documented.

- [ ] **Task 6.1: Animations & UX**
    - [ ] Integrate `framer-motion` for page transitions and micro-interactions.
    - [ ] Implement comprehensive loading states and user-friendly error handling (e.g., for login failures or API errors).

- [ ] **Task 6.2: Performance Optimization**
    - [ ] **Backend:** Add database indexes to `user_id` columns to accelerate queries.
    - [ ] **Frontend:** Use `React.memo` and other optimization techniques as needed.

- [ ] **Task 6.3: Security Hardening**
    - [ ] (Recommended) Encrypt the Google `refresh_token` in the database.
    - [ ] Implement `HttpOnly` cookies for storing the JWT to mitigate XSS risks.

- [ ] **Task 6.4: Documentation**
    - [ ] Update the `README.md` to include instructions for the new authentication system.
    - [ ] Ensure the auto-generated API documentation clearly shows which endpoints are protected.
