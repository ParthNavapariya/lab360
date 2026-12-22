# Lab360 Data & Integration — Technical Documentation

**Owner:** Parth Navapariya (Backend & Integration — Task Row 8)  
**Frontend Partner:** Uvaish Belim (Frontend POC — Task Row 7)  
**Source Website:** `https://www.deeplabs-pi.com/#labs-360`  
**Backend Stack:** Python 3.14 / Django 6.1 / Django REST Framework / django-cors-headers  
**Last Verified:** 2026-12-22

---

## 1. Data Requirements Assessment

The Lab360 Interactive Explorer frontend contains **no hardcoded content**. It requires two read-only endpoints returning either a raw array or the recommended envelope `{ "success": true, "data": [...] }`:

- `GET /api/lab360/families` — renders the hero orbit, family tabs, family overview panel, offerings list, offering detail card, and pagination.
- `GET /api/lab360/products` — renders the wider Labs 360 product orbit, product detail card, and legend (`Deeplabs Presents` vs `Fuelling Deeplabs`).

### Key Architecture Decision: Single Source of Truth

In the initial POC data, the 8 `orbitProducts` duplicated the exact same `id` and `name` entries from `deeplabs-presents` (5) and `fuelling-deeplabs` (3), risking drift between both views.

This backend stores all content **once** in [`data/lab360_data.json`](data/lab360_data.json). Offerings that belong in the wider product orbit carry an internal `orbit` object (`group`, optional `color`, optional `status`, optional `description`). The repository derives `/api/lab360/products` directly from those offerings, eliminating duplication.

### Validation Rules (`lab360_api/repository.py`)

- Strict schema validation (rejects unexpected extra keys, missing/empty strings) runs when `lab360_data.json` is loaded or changed on disk (`mtime_ns`).
- Duplicate `family.id` or `offering.id` values are rejected.
- `color` / `darkColor` values must be valid 3- or 6-digit hex codes (`#RGB` or `#RRGGBB`).
- Unknown optional fields (`description`, `status`) are stored as absent and **omitted** from API JSON responses rather than sending placeholder text.

---

## 2. Live Website vs POC Data Reconciliation

Only verbatim content confirmed from the live four-family text supplied from `deeplabs-pi.com` is served by the API:

| Family | Exact Live `intro` | Offerings Kept | Removed / Changed from Dummy POC |
|---|---|---|---|
| **DeepSchool** | `Grows people and founders with purpose, through learning paths, public sessions and university partnerships.` | `Learning paths`, `Public sessions`, `University partnerships` (3) | Removed `Founder Development` (not listed as a separate offering in live text); removed unverified `description` strings. |
| **Deeplabs Presents** | `Builds products that create or replace a space: DeepScrum, DeepCloud, DeepWiki, DeepHealth and Physical AI.` | `DeepScrum`, `DeepCloud`, `DeepWiki`, `DeepHealth`, `Physical AI` (5) | Replaced modified POC `intro` with live text; removed unverified `description` strings and `status` values (`In use internally`, `Status to confirm`, `Research from 2027`). |
| **Fuelling Deeplabs** | `Earns the revenue that keeps the mission independent: Trillium, Service 360, Integration Technology & Exchange.` | `Trillium`, `Service 360`, `Integration Technology & Exchange` (3) | Replaced modified POC `intro` with live text; removed unverified `description` strings and `status` values (`Client platform`, `Client offering`). |
| **Building Deeplabs** | `Builds the capability to endure: the Lab Model, SOPs and SOWs, and GCC-level readiness.` | `the Lab Model`, `SOPs`, `SOWs`, `GCC-level readiness` (4) | Replaced modified POC `intro` with live text; aligned names to exact live wording; removed unverified `description` strings. |

### Open Verification Items (exposed via `GET /api/lab360/meta`)

1. **15 vs 17 labs count:** This live 4-family summary lists **15** items (`3 + 5 + 3 + 4`), while indexed text on `deeplabs-pi.com` refers to *"seventeen labs across four families"*. Confirm the missing lab(s) directly inside the interactive `#labs-360` view.
2. **Per-offering descriptions:** Not present in the four-family live text; omitted until approved copy is supplied.
3. **Product statuses:** Not present in the four-family live text; omitted until confirmed (per frontend README: *"do not invent it"*).
4. **Presentation colors / short labels:** `shortName`, `letter`, `color`, and `darkColor` are optional UI fields retained for compatibility with the frontend explorer; confirm against official brand guidelines if needed.

---

## 3. API Reference

**Base URL (local):** `http://127.0.0.1:5000`  
**Browsable DRF API:** Visit any endpoint in a browser (e.g., `http://127.0.0.1:5000/api/lab360/families`)

### `GET /health`

Health check with loaded record counts.

```json
{
  "status": "ok",
  "service": "lab360-api-django",
  "version": "1.0.0",
  "familiesCount": 4,
  "offeringsCount": 15,
  "productsCount": 8
}
```

### `GET /api/lab360/families`

Returns all families and their offerings in the frontend contract envelope.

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

### `GET /api/lab360/families/{family_id}`

Returns one family by stable ID, or `404` if not found.

### `GET /api/lab360/products`

Returns ecosystem orbit products derived from `families[].offerings[]`.  
Supports optional query parameter `?group=<name>` (case-insensitive), e.g.:
- `GET /api/lab360/products?group=Deeplabs%20Presents` → 5 products
- `GET /api/lab360/products?group=Fuelling%20Deeplabs` → 3 products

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

> `status` and `description` are intentionally omitted when unverified. When approved values are added to `data/lab360_data.json`, they automatically appear in API responses without code changes.

### `GET /api/lab360/products/{product_id}`

Returns one product by stable ID, or `404` if not found.

### `GET /api/lab360/meta`

Returns dataset source URL, verification date, content policy, and pending verification items.

### Error Envelope (`404`, `500`, etc.)

```json
{
  "success": false,
  "message": "Family 'unknown' not found."
}
```

---

## 4. CORS & Configuration

| Env Variable | Default | Purpose |
|---|---|---|
| `DJANGO_DEBUG` | `true` | Django debug mode (`false` in production) |
| `DJANGO_SECRET_KEY` | dev-only key | Required strong random secret in production |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,testserver` | Comma-separated allowed hosts |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed frontend origins |
| `LAB360_DATA_FILE` | `backend/data/lab360_data.json` | Optional custom path to the JSON dataset |

Only `GET` and `OPTIONS` methods are enabled, with `allow_credentials=False` as required by the frontend POC.

---

## 5. Quick Verification (cURL)

```bash
curl -s http://localhost:5000/health
curl -s http://localhost:5000/api/lab360/families
curl -s http://localhost:5000/api/lab360/products
curl -s "http://localhost:5000/api/lab360/products?group=Fuelling%20Deeplabs"
curl -s http://localhost:5000/api/lab360/meta
```

---

## 6. Frontend Integration Status (Updated)

All four integration notes identified during the initial code review have been resolved:

1. **Schema keys normalized:** Backend returns `shortName` and `darkColor` (matching `src/App.jsx` and root `README.md`) instead of the POC's `short` / `dark`.
2. **Orbit ring grouping fixed (`src/App.jsx`):** Products are now partitioned by `item.group` so all 5 `Deeplabs Presents` items (including **Physical AI**) sit on the inner solid ring and all 3 `Fuelling Deeplabs` items sit on the outer dashed ring.
3. **Optional `description` / `status` handled cleanly:** Missing `description`, `status`, and `group` values are no longer rendered as empty tags or orphan dots.
4. **Build configuration added (`vite.config.js`):** `@vitejs/plugin-react` is registered and `npm run build` succeeds cleanly.
