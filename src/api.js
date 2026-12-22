const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

async function request(path, { signal } = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "GET",
    headers: { Accept: "application/json" },
    signal
  });

  const contentType = response.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    if (isJson) {
      try {
        const body = await response.json();
        message = body?.message || body?.error || message;
      } catch {
        // Keep the HTTP status message when error JSON is malformed.
      }
    }
    throw new Error(message);
  }

  if (!isJson) {
    throw new Error(
      `Expected JSON from ${API_BASE_URL}${path}. Check VITE_API_BASE_URL in .env.`
    );
  }

  return response.json();
}

function unwrap(payload) {
  if (Array.isArray(payload)) return payload;
  if (payload && typeof payload === "object") {
    if (payload.success === false) {
      throw new Error(payload.message || payload.error || "API returned an unsuccessful response.");
    }
    if (Array.isArray(payload.data)) return payload.data;
  }
  throw new Error("Unexpected API response. Expected an array or { success: true, data: [] }.");
}

/*
 * Expected API responses:
 * GET /api/lab360/families
 * { "success": true, "data": [{ id, name, shortName, letter, color,
 *   darkColor, intro, offerings: [{ id, name, description? }] }] }
 *
 * GET /api/lab360/products
 * { "success": true, "data": [{ id, name, group?, status?, color?, description? }] }
 */
export async function getFamilies({ signal } = {}) {
  const payload = await request("/api/lab360/families", { signal });
  return unwrap(payload);
}

export async function getProducts({ signal } = {}) {
  const payload = await request("/api/lab360/products", { signal });
  return unwrap(payload);
}

export { API_BASE_URL };
