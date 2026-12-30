# ATF To-Do List

A simple, secure and responsive to-do list application that helps users organize their tasks into personalized lists, track progress and stay productive.

**Live Application:** [Visit Live URL](https://stepup-todo-list.vercel.app)  
**Repository:** https://github.com/gideonagyage/atf-todo-list

---

## Overview

ATF To-Do List is a full-stack web application developed as part of the ATF AI Challenge - Warm Up Exercise. It allows users to create accounts, manage personal to-do lists, organize tasks and track completed activities.

The application provides secure user authentication and ensures that each user can only access and manage their own lists and items.

Built with React and Django REST Framework, the application uses Neon PostgreSQL for persistent cloud database storage and Vercel for deployment.

## Features

### Core Features

**Authentication**
- User registration and login.
- Secure password hashing.
- User logout.
- Persistent authentication sessions.
- Protected routes and API endpoints.
- User-specific data access and isolation.
- Clear authentication and validation errors.

**List Management**
- Create new lists.
- Rename existing lists.
- Delete lists with confirmation.
- View all personal lists.
- Track the number of outstanding items in each list.

**Task Management**
- Add tasks to individual lists.
- Edit task descriptions.
- Mark tasks as completed or reopen them.
- Delete tasks.
- Visually distinguish completed and outstanding tasks.
- Clear completed tasks.

**User Experience**
- Responsive design for desktop and mobile devices.
- Simple and intuitive interface.
- Persistent server-side data storage.
- Consistent access across browsers and devices.

### Additional Features (Stretch Goals)

The project also includes the following optional enhancements:

- **List Filtering:** Filter tasks by All, Open and Done.
- **Password Reset:** Reset forgotten passwords through email.
- **Google Authentication:** Sign in using a Google account.
- **Automated Testing (CI):** Run backend tests and frontend production build checks on every push to the `main` branch.
- **Dark Mode:** Alternative dark appearance for improved viewing comfort.

---

## Technology Stack

| Category | Technology |
|---|---|
| Frontend | React |
| Build Tool | Vite |
| Backend | Python, Django |
| API | Django REST Framework |
| Database | Neon PostgreSQL |
| Local Database | SQLite |
| Database Configuration | dj-database-url |
| Python Dependency Management | uv |
| Static File Handling | WhiteNoise |
| Frontend Hosting | Vercel |
| Backend Hosting | Vercel |
| Database Hosting | Neon |
| Email Delivery Service | Brevo |
| CI/CD | GitHub Actions |
| Deployment CLI | Vercel CLI |

### Application Architecture

The application is deployed as a monorepo containing both the React frontend and Django backend.

- **React + Vite:** Provides the user interface and frontend experience.
- **Django REST Framework:** Handles authentication, business logic and API requests.
- **Neon PostgreSQL:** Stores user accounts, lists and tasks persistently.
- **Vercel:** Hosts and deploys both frontend and backend services.
- **Brevo:** Password-reset email delivery service provider.
- **GitHub Actions:** Automates testing, database migrations and production deployments.

The frontend and backend are deployed through a single Vercel project, with API requests routed to the Django service.

---

## Getting Started

Follow these instructions to run the application locally.

### Prerequisites

Install the following:

- Python 3.12 or later
- Node.js 22 or later
- npm
- Git
- uv (recommended for Python dependency management)

### 1. Clone the repository

```bash
git clone https://github.com/gideonagyage/atf-todo-list.git

cd atf-todo-list
```

### 2. Configure the backend

Navigate to the backend directory:

```bash
cd backend
```

Install Python dependencies using uv:

```bash
uv sync --locked
```

Alternatively, use a virtual environment and pip:

```bash
python -m venv .venv
```

Activate the environment:

**Linux/macOS**
```bash
source .venv/bin/activate
```

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Configure the following variables for your local development environment:

| Variable | Description |
|---|---|
| `SECRET_KEY` | Django application secret key |
| `DEBUG` | Enables or disables Django debug mode |
| `DATABASE_URL` | PostgreSQL connection string; optional for local SQLite development |

For local development, you can use:

```env
DEBUG=true
SECRET_KEY=your-local-development-secret-key
```

If using Neon PostgreSQL locally, also configure:

```env
DATABASE_URL=postgresql://username:password@hostname/database?sslmode=require
```

Never commit actual credentials or production secrets to the repository.

### 4. Run database migrations

From the backend directory:

```bash
uv run python manage.py migrate
```

Or, if using your activated virtual environment:

```bash
python manage.py migrate
```

### 5. Start the Django backend

```bash
uv run python manage.py runserver
```

The backend will be available at:

`http://127.0.0.1:8000`

### 6. Start the React frontend

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install frontend dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Open the application at:

**http://localhost:5173**

---

## Environment Variables and Secrets

The following environment variables are used across the application and deployment environments.

| Variable | Purpose | Where to configure |
|---|---|---|
| `DEBUG` | Django debug configuration `true` or `false` | Vercel / GitHub Actions |
| `DATABASE_URL` | Neon PostgreSQL connection string | Vercel / GitHub Secrets |
| `VERCEL_TOKEN` | Vercel deployment authentication | GitHub Secrets |
| `VERCEL_ORG_ID` | Vercel organization identifier | GitHub Secrets |
| `VERCEL_PROJECT_ID` | Vercel project identifier | GitHub Secrets |
| `SECRET_KEY` | GitHub Actions secret for Djangos migrations and cryptographic signing key | Vercel / GitHub Secrets |

**Additional authentication configuration:** Google OAuth and password-reset email functionality may require provider credentials and email service settings. Configure the actual variable names used by the application when setting up these integrations.

### GitHub Secrets Configuration

Navigate to:

GitHub Repository → Settings → Secrets and variables → Actions.

Configure:

- `VERCEL_TOKEN`
- `VERCEL_ORG_ID`
- `VERCEL_PROJECT_ID`
- `DATABASE_URL`
- `SECRET_KEY`

The deployment workflow uses the GitHub Actions `production` environment.

### Vercel Environment Variables

Navigate to:

Vercel Dashboard → Project → Settings → Environment Variables.

Configure the production application variables:

- `DATABASE_URL`
- `SECRET_KEY`
- `DEBUG=false`
- `BREVO_API_KEY`
- `BREVO_SENDER_EMAIL`
- `SITE_URL`
- `VERCEL_ORG_ID`
- `VERCEL_PROJECT_ID`
- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`

Ensure that the Neon connection string and Django secret key are configured for the Production environment.

---

## Deployment

The application is deployed using Vercel, Neon PostgreSQL and GitHub Actions.

### Deployment Architecture

1. Code is pushed to the `main` branch.
2. GitHub Actions runs backend tests.
3. GitHub Actions builds the React frontend.
4. Python dependencies are installed using the committed `backend/uv.lock` file.
5. Django database migrations are applied to Neon PostgreSQL.
6. Vercel pulls the production project configuration.
7. Vercel builds the frontend and backend services.
8. The application is deployed to production.

### Continuous Integration and Deployment

The deployment workflow is located at:

```text
.github/workflows/deploy-main.yml
```

Every push to `main` automatically triggers the configured testing and deployment pipeline.

### Database

The production application uses Neon PostgreSQL for persistent database storage.

Local development can use SQLite by default, or a PostgreSQL database through `DATABASE_URL`.

**Important:** Database credentials and deployment secrets must be configured through environment variables and must never be committed to Git.

---

## Running Tests

### Backend Tests

From the repository root:

```bash
cd backend
```

Run Django system checks:

```bash
python manage.py check
```

Run the application tests:

```bash
python manage.py test todos
```

### Frontend Production Build

From the repository root:

```bash
cd frontend
```

Install dependencies:

```bash
npm ci
```

Build the frontend:

```bash
npm run build
```

### Automated Testing

GitHub Actions automatically executes the backend tests and frontend production build checks whenever changes are pushed to `main`.

---

## API Endpoints

The backend exposes REST API endpoints for authentication, list management and task operations.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/auth/me/` | Retrieve the authenticated user |
| POST | `/api/auth/signup/` | Register a new account |
| POST | `/api/auth/login/` | Authenticate a user |
| POST | `/api/auth/logout/` | Log out the current user |
| GET, POST | `/api/lists/` | Retrieve or create lists |
| GET, PATCH, DELETE | `/api/lists/{id}/` | Retrieve, rename or delete a list |
| GET, POST | `/api/lists/{id}/items/` | Retrieve or create list items |
| GET, PATCH, DELETE | `/api/items/{id}/` | Retrieve, update or delete an item |
| POST | `/api/lists/{id}/clear-completed/` | Remove completed items |

All protected endpoints require an authenticated session.

---

## Security

Security and data isolation are important aspects of the application.

The application implements:

- Password hashing through Django's authentication framework.
- HTTP-only session cookies.
- CSRF protection.
- Authentication-protected API endpoints.
- User-specific database queries to prevent unauthorized access to other users' data.
- Production secrets stored outside the source repository.
- HTTPS through the production hosting platform.
- Login rate limiting.

---

## Project Structure

```text
atf-todo-list/
│
├── backend/
│   ├── config/
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   │
│   ├── todos/
│   ├── manage.py
│   ├── pyproject.toml
│   ├── uv.lock
│   ├── requirements.txt
│   └── .python-version
│
├── frontend/
│   ├── src/
│   ├── index.html
│   ├── package-lock.json
│   ├── tsconfig.json
│   ├── package.json
│   └── vite.config.js
│
├── .github/
│   └── workflows/
│       ├── deploy-main.yml
│       ├── generate-uv-lock.yml
│       └── test.yml
│
├── .env.example
├── .gitignore
├── README.md
├── build.sh
└── vercel.json
```

---

## Known Limitations

- Email delivery for password resets depends on the configured email service.
- Google authentication depends on the availability and configuration of Google OAuth credentials.
- The application requires an active internet connection for production use and changes to take effect.
- Free-tier hosting and database plans may have usage, storage or connection limits.

---

## Team

Developed by the following team members:

| No. | Name |
|---|---|
| 1 | [Gideon Agyage](https://github.com/gideonagyage) (Lead) |
| 2 | [Gift Friday](https://github.com/StormD3v) |
| 3 | [Nicholas Amissah](https://github.com/atok624) |
| 4 | [Marvellous Omotosho](https://github.com/Tiseunfunmi) |

---

## Submission Deliverables

| Deliverable | Status |
|---|---|
| Live application URL | [Visit Live URL](https://stepup-todo-list.vercel.app/) |
| Source code repository | [GitHub repository](https://github.com/gideonagyage/atf-todo-list) |
| Project documentation | README.md |
| Test account email | dukezere@mailinator.com |
| Test account password | Pa$$w0rd! |

---

## Acknowledgements

Built as part of the ATF AI Challenge Warm Up Exercise: To-Do List Web App.

The project focuses on delivering a functional, secure, user-friendly and production-deployed application while demonstrating full-stack development, database integration, authentication and continuous deployment.

---

**StepUp Lists — Organize your tasks. Track your progress. Stay productive.**
