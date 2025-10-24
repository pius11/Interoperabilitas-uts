# UTS - Events & Participants API

This repository contains a small Django project that provides an Events management API and a simple browser UI. It supports:

- Events CRUD (admin-only for create/update/delete)
- Participant registration (public)
- Admin dashboard UI for viewing/editing/deleting records
- JWT-based authentication for admin actions (simple custom JWT + SimpleJWT endpoints available)

This README documents the API endpoints, auth usage, and quick run instructions.

## Quick start (development)

1. Create & activate a Python virtual environment and install dependencies (example):

```powershell
# from project root (where manage.py lives)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt   # create requirements.txt if missing: Django, djangorestframework, PyJWT, djangorestframework-simplejwt
```

2. Run migrations and create admin (management command provided):

```powershell
python .\manage.py makemigrations
python .\manage.py migrate
# create a default admin user (script may already create admin)
python .\manage.py create_admin --username admin --password admin123 --email admin@example.com
```

3. Start development server:

```powershell
python .\manage.py runserver
```

Open the UI in a browser:

- Main UI: `http://127.0.0.1:8000/ui/`
- Login: `http://127.0.0.1:8000/ui/login/`
- Register: `http://127.0.0.1:8000/ui/register/`
- Admin dashboard: `http://127.0.0.1:8000/ui/admin-dashboard/`

## Authentication

- There are two auth methods supported:

  - Custom JWT issued by `/api/auth/login/` and `/api/auth/register/` (the UI uses these). The token payload contains `username` and `exp`.
  - SimpleJWT endpoints are available at `/api/token/` and `/api/token/refresh/` (DRF SimpleJWT)

- Admin-only endpoints require a valid Bearer token in the `Authorization` header:

  Authorization: Bearer <token>

- A legacy header `X-ADMIN-TOKEN` is also supported for admin checks if `ADMIN_TOKEN` is set in `settings.py`.

## API Endpoints

All endpoints return JSON unless otherwise noted.

### Events

- GET /api/events/list/

  - Description: List all events
  - Auth: none
  - Response: { "events": [ {id, title, date, location, quota}, ... ] }

- POST /api/events/create/

  - Description: Create a new event
  - Auth: admin (Bearer JWT)
  - Payload JSON: { "title": string, "date": "YYYY-MM-DD", "location": string, "quota": int }
  - Response: created event JSON (201)

- GET /api/events/<event_id>/read/

  - Description: Get event detail
  - Auth: none

- PUT/PATCH /api/events/<event_id>/update/

  - Description: Update event (admin)
  - Auth: admin
  - Payload JSON: any of { title, date, location, quota }

- DELETE /api/events/<event_id>/delete/
  - Description: Delete event (admin)
  - Auth: admin

Note: `quota` field in this project is treated as remaining seats (decremented on registration). See notes below.

### Participants

- POST /api/participants/register/

  - Description: Register (create) a participant for an event
  - Auth: none (public)
  - Payload JSON: { "name": string, "email": string, "event_id": int }
  - Behavior: validates unique email per event and checks remaining quota; on success, participant is created and event.quota is decremented.

- GET /api/participants/list/

  - Description: List participants (admin)
  - Auth: admin

- PUT/PATCH /api/participants/<participant_id>/update/

  - Description: Admin update participant (including move to another event)
  - Auth: admin
  - Behavior: when changing event, the implementation adjusts `quota` (decrement target, increment source) and validates target has remaining seats.

- DELETE /api/participants/<participant_id>/delete/
  - Description: Admin delete participant
  - Auth: admin
  - Behavior: when participant is deleted, event.quota is incremented (if not null).

### Auth

- POST /api/auth/register/

  - Payload JSON: { "username": string, "password": string, "email": string }
  - Response: { "token": "<jwt>" } (201)

- POST /api/auth/login/

  - Payload JSON: { "username": string, "password": string }
  - Response: { "token": "<jwt>" }

- GET /api/auth/me/

  - Description: Validate Bearer token and return current user info
  - Auth: Bearer token
  - Response: { "id": int, "username": string, "email": string, "category": "user"|"admin" }

- Token endpoints (SimpleJWT):
  - POST /api/token/ (obtain pair)
  - POST /api/token/refresh/ (refresh)

## UI routes

- `/ui/` - main UI (register + events table)
- `/ui/login/` - login page (stores JWT in localStorage)
- `/ui/register/` - register page (stores JWT in localStorage)
- `/ui/admin-dashboard/` - admin dashboard (requires admin token in localStorage)

Notes: Login/Register pages detect an existing admin token and automatically redirect to the admin dashboard.

## Data & Quota behavior

- Current implementation treats `Event.quota` as remaining seats. When a participant registers, the code decrements `event.quota` by 1; when a participant is deleted, `event.quota` is incremented by 1. When a participant is moved between events, quotas are adjusted accordingly.
- Caveats: This approach is convenient but may be vulnerable to race conditions under high concurrency. For production, consider:
  - storing both `capacity` and `remaining`,
  - using database transactions and row-level locking for atomic decrement operations,
  - or deriving remaining seats as `capacity - participants_count`.

## Management commands

- `python manage.py create_admin --username <username> --password <password> --email <email>`
  - Creates a Django superuser (or ensures it exists) and an `AppUser` with category `admin` used by the app.

## Examples (PowerShell)

Register a participant (public):

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/participants/register/ -Body (ConvertTo-Json @{name='Alice'; email='a@example.com'; event_id=1}) -ContentType 'application/json'
```

Login and use token for admin calls:

```powershell
$resp = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/auth/login/ -Body (ConvertTo-Json @{username='admin'; password='admin123'}) -ContentType 'application/json'
$token = $resp.token
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/events/create/ -Headers @{ Authorization = "Bearer $token" } -Body (ConvertTo-Json @{title='Test'; date='2025-10-24'; location='Room 1'; quota=10}) -ContentType 'application/json'
```

## Testing & debugging tips

- If you see `OperationalError: no such table`, run `makemigrations` and `migrate`.
- If JWT verification fails, ensure `settings.JWT_SECRET` / `JWT_ALGORITHM` align with the token issuer. The `me` endpoint expects `username` in token payload for the project's custom JWT token. If you use SimpleJWT's access token, `me` may need to read `user_id` claim instead.

## Next improvements (suggestions)

- Use DRF serializers and viewsets for clearer validation and consistent error responses.
- Implement atomic/db-level decrement for quotas to avoid race conditions.
- Store tokens securely (HttpOnly cookies + refresh tokens) for production instead of localStorage.

---

If you'd like, I can: add `requirements.txt`, add a more formal OpenAPI/Swagger spec, convert APIs to DRF viewsets, or change quota handling to `capacity` + derived remaining. Tell me which one to do next.
