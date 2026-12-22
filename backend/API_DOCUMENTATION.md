# Lab360 Data & Integration — Technical Documentation

**Owner:** Parth Navapariya (Row 8 — Backend & Integration)  
**Frontend Partner:** Uvaish Belim (Row 7 — Frontend POC)  
**Source:** `https://www.deeplabs-pi.com/#labs-360`  
**Stack:** Python / Django / Django REST Framework / `django-cors-headers`

---

## 1. Endpoints

**Local Base URL:** `http://127.0.0.1:5000`  
**Frontend Origin (CORS):** `http://localhost:5173`, `http://127.0.0.1:5173`

### `GET /api/lab360/families`

Returns the 4 verified families and their offerings (15 total).

```json
{
  "success": true,
  "data": [
    {
      "id": "deepschool",
      "name": "DeepSchool",
      "shortName": "DeepSchool",
      "letter": "D",
      "color": "#1F6BFF",
      "darkColor": "#0F4BC4",
      "intro": "Grows people and founders with purpose, through learning paths, public sessions and university partnerships.",
      "offerings": [
        { "id": "learning-paths", "name": "Learning paths" },
        { "id": "public-sessions", "name": "Public sessions" },
        { "id": "university-partnerships", "name": "University partnerships" }
      ]
    }
  ]
}
```

### `GET /api/lab360/products`

Returns the 8 wider ecosystem products derived from `orbit` metadata inside `backend/data/lab360_data.json` (single source of truth — zero duplicate data).

```json
{
  "success": true,
  "data": [
    {
      "id": "deep-scrum",
      "name": "DeepScrum",
      "group": "Deeplabs Presents",
      "color": "#5BA0FF"
    }
  ]
}
```

- **Inner solid ring (`Deeplabs Presents` — 5):** `DeepScrum`, `DeepCloud`, `DeepWiki`, `DeepHealth`, `Physical AI`
- **Outer dashed ring (`Fuelling Deeplabs` — 3):** `Trillium`, `Service 360`, `Integration Technology & Exchange`

---

## 2. Data Verification & Live vs POC Reconciliation

Only verbatim live four-family content supplied from `deeplabs-pi.com` is served:

| Family | Verified Offerings | Changes from Dummy POC |
|---|---|---|
| DeepSchool | Learning paths, Public sessions, University partnerships (3) | Removed `Founder Development` & unverified descriptions |
| Deeplabs Presents | DeepScrum, DeepCloud, DeepWiki, DeepHealth, Physical AI (5) | Exact live `intro`; removed unverified descriptions & statuses |
| Fuelling Deeplabs | Trillium, Service 360, Integration Technology & Exchange (3) | Exact live `intro`; removed unverified descriptions & statuses |
| Building Deeplabs | the Lab Model, SOPs, SOWs, GCC-level readiness (4) | Exact live `intro` & names; removed unverified descriptions |

### Open Content Items (to update in `backend/data/lab360_data.json` when confirmed)

1. Confirm remaining lab(s) if the interactive `#labs-360` section lists **17** labs (this 4-family summary lists **15**).
2. Add optional `description` and `status` values once approved (`repository.py` automatically includes them when added and omits them when absent).

---

## 3. Configuration & Run

| Variable | Default | Purpose |
|---|---|---|
| `DJANGO_DEBUG` | `true` | Django debug mode (`false` in production) |
| `DJANGO_SECRET_KEY` | dev-only key | Set strong secret in production |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,testserver` | Allowed hosts |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed frontend origins |
| `LAB360_DATA_FILE` | `backend/data/lab360_data.json` | Optional custom JSON path |

```bash
# Backend
cd backend && python3 manage.py runserver 127.0.0.1:5000

# Frontend (project root, with VITE_API_BASE_URL=http://127.0.0.1:5000 in .env)
npm install && npm run dev
```

---

## 4. Frontend Integration Points

- `.env` → `VITE_API_BASE_URL=http://127.0.0.1:5000`
- `src/api.js` → `getFamilies()` & `getProducts()`
- `src/App.jsx` → `loadExplorer()` (both APIs) & `retryProducts()` (`getProducts()`)
