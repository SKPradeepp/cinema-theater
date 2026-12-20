const API_BASE = "http://127.0.0.1:5000";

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

function extractList(data, key) {
  if (Array.isArray(data)) return data;
  if (data && Array.isArray(data[key])) return data[key];
  return [];
}

function showBanner(el, message, isError = false) {
  if (!el) return;
  el.textContent = message;
  el.className = `banner show ${isError ? "err" : "ok"}`;
}
