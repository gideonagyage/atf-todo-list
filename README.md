# atf-todo-list
A simple to-do list web app with user accounts.

---

Sign up, make lists, add items, tick them off. Each user sees only their own data.

## Stack
Django REST Framework, React (Vite), PostgreSQL (SQLite locally), hosted on Render.
Django serves the built React app, so there is one service and one address.

## Run locally (Python 3.12+, Node 22+)
Terminal 1:

    cd backend
    python -m venv .venv
    source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    export DEBUG=true                  # Windows PowerShell: $env:DEBUG="true"
    python manage.py migrate
    python manage.py runserver

Terminal 2:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173

## Tests
    cd backend
    python manage.py test todos        # with DEBUG=true set

## Deploy (Render)
1. Push this folder to GitHub.
2. Create a PostgreSQL database (for example on Neon) and copy its connection string.
3. In Render: New > Blueprint > choose the repo.
4. Enter DATABASE_URL (the connection string) and DEMO_PASSWORD (a strong password).
5. Deploy, then open the URL and log in with judge@example.com and that password.

Never commit real passwords or keys.

## API
| Method | Address | Does |
|---|---|---|
| GET | /api/auth/me/ | who is logged in |
| POST | /api/auth/signup/, /login/, /logout/ (under /api/auth/) | accounts |
| GET, POST | /api/lists/ | see and create lists |
| GET, PATCH, DELETE | /api/lists/{id}/ | one list, rename, delete |
| GET, POST | /api/lists/{id}/items/ | see and add items |
| GET, PATCH, DELETE | /api/items/{id}/ | edit, tick, delete |
| POST | /api/lists/{id}/clear-completed/ | remove done items |

## Security
Hashed passwords, HttpOnly session cookie, CSRF protection, every query limited to the
logged-in user, and login rate limiting (per server process, so it only slows guessing).

## Known issues
- A free Render service sleeps after 15 idle minutes; the first visit can take about a minute.
- No password reset yet.
