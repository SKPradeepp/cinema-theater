const API_BASE = "http://127.0.0.1:5000";
const HISTORY_KEY = "cinebook_recent_bookings";
const TOKEN_KEY = "cinebook_access_token";

function getAccessToken() {
  return localStorage.getItem(TOKEN_KEY) || "";
}

function setAccessToken(token) {
  const cleaned = String(token || "").replace(/^Bearer\s+/i, "").trim();
  if (cleaned) {
    localStorage.setItem(TOKEN_KEY, cleaned);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

function authHeaders(extra = {}) {
  const token = getAccessToken();
  return token
    ? { ...extra, Authorization: `Bearer ${token}` }
    : { ...extra };
}

function getSavedBookings() {
  try {
    return JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
  } catch {
    return [];
  }
}

function saveBookingId(id) {
  if (!id) return;
  const next = [Number(id), ...getSavedBookings().filter((x) => Number(x) !== Number(id))].slice(0, 15);
  localStorage.setItem(HISTORY_KEY, JSON.stringify(next));
}

async function apiRequest(path, options = {}) {
  const { auth = false, headers: customHeaders = {}, body: reqBody, ...rest } = options;
  const headers = {
    ...(reqBody != null ? { "Content-Type": "application/json" } : {}),
    ...(auth ? authHeaders() : {}),
    ...customHeaders,
  };

  const res = await fetch(`${API_BASE}${path}`, {
    ...rest,
    headers,
    ...(reqBody != null
      ? { body: typeof reqBody === "string" ? reqBody : JSON.stringify(reqBody) }
      : {}),
  });

  let body = null;
  try {
    body = await res.json();
  } catch {
    body = null;
  }
    return { status: res.status, body };
}

function showBanner(el, message, isError = false) {
  if (!el) return;
  el.textContent = message;
  el.className = isError ? "banner error show" : "banner show";
}

function clearBanner(el) {
  if (!el) return;
  el.textContent = "";
  el.className = "banner";
}
