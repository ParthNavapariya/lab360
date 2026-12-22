# Lab360 Backend API (Django / Django REST Framework)

Minimal read-only Django + DRF backend serving verified Lab360 data for the React/Vite **Lab360 Interactive Explorer** frontend.

## Quick start

```bash
cd backend
python3 -m pip install -r requirements.txt
python3 manage.py runserver 127.0.0.1:5000
```

Endpoints:
- `GET http://127.0.0.1:5000/api/lab360/families`
- `GET http://127.0.0.1:5000/api/lab360/products`

## Connect with frontend

In the project root:

```bash
cp .env.example .env
# VITE_API_BASE_URL=http://127.0.0.1:5000
npm install
npm run dev
```

Frontend runs at `http://localhost:5173` / `http://127.0.0.1:5173`, both allowed by default via `CORS_ORIGINS`.

## Files

- `data/lab360_data.json` — single source of truth (verified live Lab360 text only)
- `config/settings.py` — Django, DRF, `django-cors-headers`, and env config
- `config/urls.py` — root routing + JSON `404`/`500` handlers
- `config/wsgi.py` — WSGI deployment entrypoint
- `lab360_api/repository.py` — JSON validation & mtime-cached loader
- `lab360_api/views.py` — DRF read-only views
- `lab360_api/urls.py` — URL routes
- `API_DOCUMENTATION.md` — concise API contract, data reconciliation & integration guide
