const API_BASE = "http://127.0.0.1:5000";
const HISTORY_KEY = "cinebook_recent_bookings";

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
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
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
  el.className = `banner show ${isError ? "err" : "ok"}`;
}

function clearBanner(el) {
  if (!el) return;
  el.className = "banner";
  el.textContent = "";
}
