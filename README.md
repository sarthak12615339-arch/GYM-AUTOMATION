# Multi-Gym Management Platform (Django)

A multi-tenant starter for a gym management SaaS. It is not branded permanently as JP FITNESS KUKANA: each owner registers a gym name and gets a separate workspace.

## Stack
- Python + Django
- HTML, CSS, JavaScript, Bootstrap-ready templates
- SQLite for local development; PostgreSQL via `DATABASE_URL` for deployment

## Current multi-gym foundation
- Gym owner signup creates a Gym record and its first Gym Admin.
- Each gym receives a unique slug and a member registration URL: `/g/<gym-slug>/register/`.
- Members, trainers, plans, memberships, payments, expenses, attendance and QR tokens have a gym foreign key.
- Admin dashboard totals and pending approvals are filtered to the signed-in admin's gym.
- Platform superusers can view a platform-level list of registered gyms at `/dashboard/`.
- Gym branding in the shared base template uses the current gym name where a gym context is supplied.

## Run locally (Windows)
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py makemigrations core
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Open `http://127.0.0.1:8000/`. Use **Register your gym** to create a gym and its admin. A platform superuser is created separately with `createsuperuser`.

## Important migration note
This is an updated development starter. If you already ran migrations or created a database using the earlier single-gym starter, back up that database first. For a fresh prototype, remove the old local `db.sqlite3` and the app's generated migration files (keep `core/migrations/__init__.py`), then run `makemigrations` and `migrate`. Do not delete production data; existing single-gym records require a deliberate data migration and gym assignment.

## Security and tenant isolation
- Never commit `.env`, secrets, API keys, real member data or production database files.
- Keep `.env.example` as a placeholder only.
- The included views explicitly filter tenant records by `request.user.gym`.
- Before production, add comprehensive tenant-scoped CRUD, automated cross-tenant permission tests, secure gym owner verification, rate limiting, audit logs, backups, HTTPS, email verification, billing/subscriptions, and monitoring.
- Do not treat this starter as production-ready. The multi-tenant foundation is implemented, but QR attendance, WhatsApp, payment gateway, report generation, trainer provisioning and full gym settings UI remain future modules.
