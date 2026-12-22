# Lab360 Backend API (Django / Django REST Framework)

Read-only Django + DRF backend serving structured, verified Lab360 data for the React/Vite **Lab360 Interactive Explorer** frontend.

## Quick start

```bash
cd backend
python3 -m pip install -r requirements.txt
python3 manage.py runserver 127.0.0.1:5000
```

Browsable DRF API endpoints:
- `http://127.0.0.1:5000/health`
- `http://127.0.0.1:5000/api/lab360/families`
- `http://127.0.0.1:5000/api/lab360/products`
- `http://127.0.0.1:5000/api/lab360/meta`

## Connect with frontend

In the project root:

```bash
cp .env.example .env
# VITE_API_BASE_URL=http://127.0.0.1:5000
npm install
npm run dev
```

Frontend runs at `http://localhost:5173` / `http://127.0.0.1:5173`, both allowed by default via `CORS_ORIGINS`.

## Run tests

```bash
cd backend
python3 manage.py test lab360_api -v 2
```

## Key files

- `data/lab360_data.json` — single source of truth containing only verified live website text (no unverified descriptions, statuses, or placeholder offerings)
- `config/settings.py` — Django, DRF, `django-cors-headers`, and env configuration
- `config/urls.py` — root routing + JSON `404`/`500` handlers
- `lab360_api/repository.py` — strict JSON schema validation & mtime-cached loader
- `lab360_api/views.py` — DRF read-only API views
- `lab360_api/urls.py` — URL routes (optional trailing slash, no redirect)
- `lab360_api/exceptions.py` — consistent `{ "success": false, "message": "..." }` error handler
- `lab360_api/tests.py` — automated DRF API & schema-validation tests
- `API_DOCUMENTATION.md` — full data requirements assessment, live vs POC reconciliation, API contract, and integration notes
