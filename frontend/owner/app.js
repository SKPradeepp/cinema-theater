const API_BASE = "http://127.0.0.1:5000";
const HISTORY_KEY = "cinebook_recent_bookings";
const TOKEN_KEY = "cinebook_access_token";
const USER_KEY = "cinebook_user";

function getAccessToken() {
  return localStorage.getItem(TOKEN_KEY) || "";
}

function setAccessToken(token) {
  const cleaned = String(token || "").replace(/^Bearer\s+/i, "").trim();
  if (cleaned) {
    localStorage.setItem(TOKEN_KEY, cleaned);
  } else {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }
  syncOwnerAuthUi();
}

function getSavedUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || "null");
  } catch {
    return null;
  }
}

function setSavedUser(user) {
  if (user) {
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  } else {
    localStorage.removeItem(USER_KEY);
  }
  syncOwnerAuthUi();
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

  const banner = document.getElementById("banner");
  if (auth && res.status === 401) {
    setAccessToken("");
    showBanner(banner, body?.message || "Session expired or missing token. Sign in again.", true);
  } else if (auth && res.status === 403) {
    showBanner(banner, body?.message || "Owner or admin role required for this action.", true);
  } else if (!res.ok) {
    showBanner(banner, body?.message || `Request failed (${res.status}).`, true);
  }

  return { status: res.status, body };
}

async function ownerLogin(email, password) {
  const { status, body } = await apiRequest("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });

  const token = body?.data?.access_token;
  if (status === 200 && token) {
    setAccessToken(token);
    setSavedUser(body?.data?.user || { email });
    clearBanner(document.getElementById("banner"));
    showBanner(document.getElementById("banner"), `Signed in as ${email}`);
    return true;
  }
  return false;
}

function ownerLogout() {
  setAccessToken("");
  showBanner(document.getElementById("banner"), "Signed out.");
}

function syncOwnerAuthUi() {
  const token = getAccessToken();
  const user = getSavedUser();
  const statusEl = document.getElementById("authStatus");
  const logoutBtn = document.getElementById("logoutBtn");
  const writeButtons = document.querySelectorAll(
    "#movieForm button, #showForm button, #seatGenForm button"
  );

  if (statusEl) {
    statusEl.textContent = token
      ? `Signed in: ${user?.email || "token active"}${user?.role ? ` (${user.role})` : ""}`
      : "Not signed in (read-only)";
  }
  if (logoutBtn) logoutBtn.disabled = !token;
  writeButtons.forEach((btn) => {
    btn.disabled = !token;
  });
}

function extractList(data, key) {
  if (Array.isArray(data)) return data;
  if (data && Array.isArray(data[key])) return data[key];
  return [];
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

document.addEventListener("DOMContentLoaded", () => {
  const loginForm = document.getElementById("loginForm");
  const logoutBtn = document.getElementById("logoutBtn");

  if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const email = document.getElementById("loginEmail")?.value.trim() || "";
      const password = document.getElementById("loginPassword")?.value || "";
      await ownerLogin(email, password);
    });
  }

  if (logoutBtn) {
    logoutBtn.addEventListener("click", ownerLogout);
  }

  syncOwnerAuthUi();
});