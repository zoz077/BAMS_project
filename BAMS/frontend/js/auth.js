function decodeTokenPayload(token) {
  try {
    const payload = token.split(".")[1];
    return JSON.parse(atob(payload));
  } catch {
    return null;
  }
}

async function login(email, password) {
  const data = await apiRequest("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  setToken(data.access_token);
  return data;
}

function logout() {
  clearToken();
  window.location.href = "login.html";
}

function requireAuth() {
  if (!getToken()) {
    window.location.href = "login.html";
  }
}

function redirectByRole() {
  const payload = decodeTokenPayload(getToken());
  const role = payload?.role;
  const pages = {
    student: "student_dashboard.html",
    instructor: "instructor_dashboard.html",
    admin: "admin_dashboard.html",
    committee: "committee_dashboard.html",
  };
  window.location.href = pages[role] || "login.html";
}