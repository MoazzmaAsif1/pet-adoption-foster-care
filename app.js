const API_BASE = "http://127.0.0.1:5000";

const state = {
  page: 1,
  limit: 10,
  petType: "",
  status: "",
  totalPages: 1
};

function getTheme() {
  const saved = localStorage.getItem("theme");
  return saved === "light" ? "light" : "dark";
}

function applyTheme(theme) {
  const normalized = theme === "light" ? "light" : "dark";
  localStorage.setItem("theme", normalized);
  document.documentElement.dataset.theme = normalized;

  const toggleBtn = document.getElementById("themeToggleBtn");
  if (toggleBtn) {
    toggleBtn.textContent = normalized === "dark" ? "Light Mode" : "Dark Mode";
    toggleBtn.setAttribute(
      "aria-label",
      normalized === "dark" ? "Switch to light mode" : "Switch to dark mode"
    );
  }
}

function toggleTheme() {
  const current = getTheme();
  applyTheme(current === "dark" ? "light" : "dark");
}

function getToken() {
  return localStorage.getItem("token");
}

function getUser() {
  try {
    return JSON.parse(localStorage.getItem("user") || "null");
  } catch {
    return null;
  }
}

function saveAuth(token, user) {
  localStorage.setItem("token", token);
  localStorage.setItem("user", JSON.stringify(user));
}

function clearAuth() {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
}

function showAlert(message, type = "success") {
  const box = document.getElementById("alertBox");
  if (!box) return;
  box.textContent = message;
  box.className = `alert show alert-${type}`;
}

function clearAlert() {
  const box = document.getElementById("alertBox");
  if (!box) return;
  box.className = "alert";
  box.textContent = "";
}

async function apiRequest(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {})
  };

  const token = getToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const errMsg = data.error || data.message || `Request failed (${res.status})`;
    throw new Error(errMsg);
  }
  return data;
}

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function statusBadge(status) {
  const s = status || "Available";
  const cls =
    s === "Adopted"
      ? "badge-adopted"
      : s === "Fostered"
      ? "badge-fostered"
      : "badge-available";
  return `<span class="badge ${cls}">${escapeHtml(s)}</span>`;
}

function renderNavbar() {
  const nav = document.getElementById("navLinks");
  if (!nav) return;

  const page = document.body.dataset.page;
  const user = getUser();

  const link = (href, label, key) =>
    `<a href="${href}" class="${page === key ? "active" : ""}">${label}</a>`;

  let html = link("index.html", "Home", "home") + link("pets.html", "Pets", "pets");

  if (user) {
    html += `<span class="meta" style="margin:0 0.25rem;">Hi, ${escapeHtml(user.name)} (${escapeHtml(user.role || "user")})</span>`;
    html += `<button type="button" class="btn btn-sm" id="logoutBtn">Logout</button>`;
  } else {
    html += link("login.html", "Login", "login") + link("signup.html", "Sign Up", "signup");
  }

  html += `<button type="button" class="btn btn-sm" id="themeToggleBtn">Light Mode</button>`;

  nav.innerHTML = html;
  applyTheme(getTheme());

  const themeBtn = document.getElementById("themeToggleBtn");
  if (themeBtn) {
    themeBtn.addEventListener("click", toggleTheme);
  }

  const logoutBtn = document.getElementById("logoutBtn");
  if (logoutBtn) {
    logoutBtn.addEventListener("click", () => {
      clearAuth();
      window.location.href = "login.html";
    });
  }
}

// ---------------- HOME PAGE ----------------

async function initHome() {
  const healthText = document.getElementById("healthText");
  const refreshBtn = document.getElementById("checkHealthBtn");

  const check = async () => {
    healthText.textContent = "Checking connection...";
    try {
      const data = await apiRequest("/api/health");
      healthText.textContent = data.message || "Connected";
    } catch (err) {
      healthText.textContent = `Error: ${err.message}`;
    }
  };

  if (refreshBtn) refreshBtn.addEventListener("click", check);
  await check();
}

// ---------------- AUTH PAGES ----------------

function initLogin() {
  const form = document.getElementById("loginForm");
  if (!form) return;

  clearAuth();

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearAlert();

    const email = document.getElementById("loginEmail").value.trim().toLowerCase();
    const password = document.getElementById("loginPassword").value;
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    if (!email || !emailRegex.test(email)) {
      showAlert("Please enter a valid email address.", "error");
      return;
    }

    if (!password) {
      showAlert("Password is required.", "error");
      return;
    }

    try {
      const data = await apiRequest("/api/login", {
        method: "POST",
        body: JSON.stringify({ email, password })
      });

      if (!data.token || !data.user) {
        throw new Error("Invalid login response from server.");
      }

      saveAuth(data.token, data.user);
      showAlert("Login successful! Redirecting...", "success");
      setTimeout(() => {
        window.location.href = "pets.html";
      }, 600);
    } catch (err) {
      clearAuth();
      showAlert(err.message || "Invalid email or password.", "error");
    }
  });
}

function initSignup() {
  const form = document.getElementById("signupForm");
  if (!form) return;

  const nameInput = document.getElementById("signupName");

  if (nameInput) {
    nameInput.addEventListener("input", () => {
      nameInput.value = nameInput.value.replace(/[^A-Za-z\s]/g, "");
    });
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearAlert();

    const name = nameInput ? nameInput.value.trim().replace(/\s+/g, " ") : "";
    const email = document.getElementById("signupEmail").value.trim().toLowerCase();
    const password = document.getElementById("signupPassword").value;

    const onlyAlphabets = /^[A-Za-z]+(?:\s[A-Za-z]+)*$/;
    if (!name) {
      showAlert("Please enter your full name.", "error");
      return;
    }
    if (name.length < 2 || !onlyAlphabets.test(name)) {
      showAlert("Name mein sirf alphabets (A-Z) likhein, 123 ya numbers allowed nahi hain.", "error");
      return;
    }

    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!email || !emailRegex.test(email)) {
      showAlert("Please enter a valid email address.", "error");
      return;
    }

    if (!password || password.length < 6) {
      showAlert("Password must be at least 6 characters long.", "error");
      return;
    }

    try {
      await apiRequest("/api/signup", {
        method: "POST",
        body: JSON.stringify({ name, email, password })
      });
      showAlert("Signup successful! Redirecting to login...", "success");
      setTimeout(() => {
        window.location.href = "login.html";
      }, 800);
    } catch (err) {
      showAlert(err.message, "error");
    }
  });
}

// ---------------- PETS & ADMIN PAGE ----------------

async function loadPets() {
  const grid = document.getElementById("petsGrid");
  const pageInfo = document.getElementById("pageInfo");
  const prevBtn = document.getElementById("prevPageBtn");
  const nextBtn = document.getElementById("nextPageBtn");
  if (!grid) return;

  const params = new URLSearchParams({
    page: String(state.page),
    limit: String(state.limit)
  });
  if (state.petType) params.set("petType", state.petType);
  if (state.status) params.set("status", state.status);

  grid.innerHTML = `<p class="meta">Loading pets...</p>`;

  try {
    const data = await apiRequest(`/api/pets?${params.toString()}`);
    const list = data.pets || [];
    const total = data.total ?? list.length;
    state.totalPages = Math.max(1, Math.ceil(total / state.limit));

    pageInfo.textContent = `Page ${state.page} of ${state.totalPages} (${total} total)`;
    prevBtn.disabled = state.page <= 1;
    nextBtn.disabled = state.page >= state.totalPages;

    if (list.length === 0) {
      grid.innerHTML = `<p class="meta">No pets found for the selected filters.</p>`;
      return;
    }

    const user = getUser();
    const isAdmin = user && user.role === "admin";
    const isLoggedIn = Boolean(user && getToken());

    grid.innerHTML = list
      .map((pet) => {
        const id = pet._id || pet.id;
        const canRequest = isLoggedIn && pet.status === "Available";

        let actions = "";
        if (canRequest) {
          actions += `<button class="btn btn-primary btn-sm" data-action="adopt" data-id="${escapeHtml(id)}">Adopt</button>`;
          actions += `<button class="btn btn-accent btn-sm" data-action="foster" data-id="${escapeHtml(id)}">Foster</button>`;
        } else if (!isLoggedIn && pet.status === "Available") {
          actions += `<a class="btn btn-sm" href="login.html">Login to Adopt/Foster</a>`;
        }

        if (isAdmin) {
          actions += `<button class="btn btn-sm" data-action="edit" data-pet='${escapeHtml(JSON.stringify({ ...pet, _id: id }))}'>Edit</button>`;
          actions += `<button class="btn btn-danger btn-sm" data-action="delete" data-id="${escapeHtml(id)}">Delete</button>`;
        }

        return `
          <div class="card">
            ${statusBadge(pet.status)}
            <h3>${escapeHtml(pet.name)}</h3>
            <p class="meta">
              Type: <strong>${escapeHtml(pet.petType)}</strong><br/>
              Breed: ${escapeHtml(pet.breed)}<br/>
              Age: ${escapeHtml(pet.age)}
            </p>
            <div class="card-actions">${actions}</div>
          </div>
        `;
      })
      .join("");
  } catch (err) {
    grid.innerHTML = `<p class="meta">Failed to load pets: ${escapeHtml(err.message)}</p>`;
  }
}

async function loadAdminDashboard() {
  const user = getUser();
  const section = document.getElementById("adminSection");
  const statsEl = document.getElementById("dashboardStats");
  if (!section || !user || user.role !== "admin") return;

  section.style.display = "block";

  try {
    const data = await apiRequest("/api/admin/dashboard");
    const items = data.statusReport || [];
    const pills = [
      `<div class="stat-pill">Total Pets: <strong>${data.totalPets ?? 0}</strong></div>`,
      ...items.map(
        (row) => `<div class="stat-pill">${escapeHtml(row._id)}: <strong>${row.totalPets}</strong></div>`
      )
    ];
    statsEl.innerHTML = pills.join("");
  } catch (err) {
    statsEl.innerHTML = `<span class="meta">Dashboard error: ${escapeHtml(err.message)}</span>`;
  }
}

function resetPetForm() {
  document.getElementById("editPetId").value = "";
  document.getElementById("petName").value = "";
  document.getElementById("petType").value = "Dog";
  document.getElementById("petAge").value = "";
  document.getElementById("petBreed").value = "";
  document.getElementById("petStatus").value = "Available";
  document.getElementById("petStatusGroup").style.display = "none";
  document.getElementById("petFormTitle").textContent = "Add New Pet";
  document.getElementById("petSubmitBtn").textContent = "Add Pet";
  document.getElementById("cancelEditBtn").style.display = "none";
}

function populateEditForm(pet) {
  document.getElementById("editPetId").value = pet._id || "";
  document.getElementById("petName").value = pet.name || "";
  document.getElementById("petType").value = pet.petType || "Dog";
  document.getElementById("petAge").value = pet.age ?? "";
  document.getElementById("petBreed").value = pet.breed || "";
  document.getElementById("petStatus").value = pet.status || "Available";
  document.getElementById("petStatusGroup").style.display = "block";
  document.getElementById("petFormTitle").textContent = "Edit Pet";
  document.getElementById("petSubmitBtn").textContent = "Update Pet";
  document.getElementById("cancelEditBtn").style.display = "inline-block";
  document.getElementById("petForm").scrollIntoView({ behavior: "smooth" });
}

function initPets() {
  const grid = document.getElementById("petsGrid");
  if (!grid) return;

  const filterType = document.getElementById("filterType");
  const filterStatus = document.getElementById("filterStatus");
  const filterLimit = document.getElementById("filterLimit");
  const resetBtn = document.getElementById("resetFiltersBtn");
  const prevBtn = document.getElementById("prevPageBtn");
  const nextBtn = document.getElementById("nextPageBtn");

  filterType.addEventListener("change", () => {
    state.petType = filterType.value;
    state.page = 1;
    loadPets();
  });

  filterStatus.addEventListener("change", () => {
    state.status = filterStatus.value;
    state.page = 1;
    loadPets();
  });

  filterLimit.addEventListener("change", () => {
    state.limit = Number(filterLimit.value) || 10;
    state.page = 1;
    loadPets();
  });

  resetBtn.addEventListener("click", () => {
    filterType.value = "";
    filterStatus.value = "";
    filterLimit.value = "10";
    state.petType = "";
    state.status = "";
    state.limit = 10;
    state.page = 1;
    loadPets();
  });

  prevBtn.addEventListener("click", () => {
    if (state.page > 1) {
      state.page -= 1;
      loadPets();
    }
  });

  nextBtn.addEventListener("click", () => {
    if (state.page < state.totalPages) {
      state.page += 1;
      loadPets();
    }
  });

  grid.addEventListener("click", async (e) => {
    const btn = e.target.closest("button[data-action]");
    if (!btn) return;
    clearAlert();

    const action = btn.dataset.action;
    const petId = btn.dataset.id;

    try {
      if (action === "adopt") {
        const res = await apiRequest(`/api/pets/${petId}/adopt`, { method: "POST" });
        showAlert(res.message || "Adoption successful!", "success");
        await loadPets();
        await loadAdminDashboard();
      } else if (action === "foster") {
        const res = await apiRequest(`/api/pets/${petId}/foster`, { method: "POST" });
        showAlert(res.message || "Foster request submitted!", "success");
      } else if (action === "edit") {
        const petData = JSON.parse(btn.dataset.pet);
        populateEditForm(petData);
      } else if (action === "delete") {
        if (!confirm("Delete this pet?")) return;
        const res = await apiRequest(`/api/pets/${petId}`, { method: "DELETE" });
        showAlert(res.message || "Pet deleted.", "success");
        await loadPets();
        await loadAdminDashboard();
      }
    } catch (err) {
      showAlert(err.message, "error");
    }
  });

  const petForm = document.getElementById("petForm");
  if (petForm) {
    petForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      clearAlert();

      const editId = document.getElementById("editPetId").value.trim();
      const payload = {
        name: document.getElementById("petName").value.trim(),
        petType: document.getElementById("petType").value,
        age: Number(document.getElementById("petAge").value),
        breed: document.getElementById("petBreed").value.trim()
      };

      if (editId) {
        payload.status = document.getElementById("petStatus").value;
      }

      try {
        if (editId) {
          await apiRequest(`/api/pets/${editId}`, {
            method: "PUT",
            body: JSON.stringify(payload)
          });
          showAlert("Pet updated successfully.", "success");
        } else {
          await apiRequest("/api/pets", {
            method: "POST",
            body: JSON.stringify(payload)
          });
          showAlert("Pet added successfully.", "success");
        }
        resetPetForm();
        await loadPets();
        await loadAdminDashboard();
      } catch (err) {
        showAlert(err.message, "error");
      }
    });
  }

  const cancelEditBtn = document.getElementById("cancelEditBtn");
  if (cancelEditBtn) {
    cancelEditBtn.addEventListener("click", resetPetForm);
  }

  const rollbackBtn = document.getElementById("runRollbackBtn");
  if (rollbackBtn) {
    rollbackBtn.addEventListener("click", async () => {
      clearAlert();
      try {
        const res = await apiRequest("/api/admin/transaction-test", { method: "POST" });
        showAlert(res.message || "Rollback test finished.", "success");
      } catch (err) {
        showAlert(err.message, "error");
      }
    });
  }

  loadPets();
  loadAdminDashboard();
}

// ---------------- BOOTSTRAP ----------------

applyTheme(getTheme());

document.addEventListener("DOMContentLoaded", () => {
  applyTheme(getTheme());
  renderNavbar();
  const page = document.body.dataset.page;
  if (page === "home") initHome();
  else if (page === "login") initLogin();
  else if (page === "signup") initSignup();
  else if (page === "pets") initPets();
});
