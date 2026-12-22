# Lab360 Interactive Explorer — API-integrated frontend

This React/Vite frontend does **not** contain Lab360 family, offering, product, description or status content. It loads that content from the backend API.

## Run locally

```bash
npm install
cp .env.example .env
npm run dev
```

Set `VITE_API_BASE_URL` in `.env` to the backend server origin. Example: `http://localhost:5000`.

## API contract for backend integration

The frontend expects these two read-only endpoints:

- `GET /api/lab360/families`
- `GET /api/lab360/products`

Both may return either a raw array or the recommended envelope `{ "success": true, "data": [] }`.

### `GET /api/lab360/families`

```json
{
  "success": true,
  "data": [
    {
      "id": "engineering",
      "name": "Engineering Labs",
      "shortName": "Engineering",
      "letter": "E",
      "color": "#1F6BFF",
      "darkColor": "#0F4BC4",
      "intro": "Family introduction text from backend",
      "offerings": [
        {
          "id": "ai-engineering",
          "name": "AI Engineering",
          "description": "Offering description from backend"
        }
      ]
    }
  ]
}
```

Return all four families and each family's offerings in the same response. Use stable unique IDs (not array indexes) for families and offerings. `color` and `darkColor` are optional presentation fields; the UI has neutral fallbacks.

### `GET /api/lab360/products`

```json
{
  "success": true,
  "data": [
    {
      "id": "deep-scrum",
      "name": "DeepScrum",
      "group": "Deeplabs Presents",
      "status": "In use internally",
      "color": "#5BA0FF",
      "description": "Product description from backend"
    }
  ]
}
```

Product `status`, `color` and `group` should be supplied by the backend if they are part of the approved content. `status` can be omitted if unknown; do not invent it.

## CORS / local development

If frontend and backend run on different origins, backend must allow the frontend origin, for example `http://localhost:5173`. The frontend sends GET requests and does not require credentials in this POC.

## Integration checklist

1. Backend developer implements the two endpoints and populates the database/structured data.
2. Agree on the final field names and response envelope. If backend uses different names, update `src/api.js` or normalize there.
3. Set `VITE_API_BASE_URL` to the backend URL.
4. Verify both endpoints in Postman/browser.
5. Run frontend and test loading, empty data, error/retry, family switching, offering switching and product orbit.
6. Run `npm run build` before merging/deployment.

## Important

No local fallback/mock content is provided. If the API is unavailable, the UI displays an error state instead of silently showing stale or dummy information.