const API_BASE =
  window.location.protocol.startsWith("http") && window.location.port === "8000"
    ? ""
    : window.location.protocol.startsWith("http") && window.location.hostname === "127.0.0.1" && !window.location.port
    ? ""
    : window.location.origin.includes("8000")
    ? ""
    : "http://127.0.0.1:8000";

const DEMO_API_KEY = "dev-secret-change-me";
const API_KEY_STORAGE = "equiprent_api_key";

const state = {
  equipment: [],
  bookings: [],
  dashboard: null,
  inventoryView: "cards",
  bookingFilter: "",
};

const SECTION_META = {
  dashboard: {
    title: "Dashboard",
    subtitle: "Overview of equipment stock, active rentals, and recent bookings",
  },
  inventory: {
    title: "Equipment Inventory",
    subtitle: "Browse, search, edit, or remove rental equipment items",
  },
  "add-equipment": {
    title: "Add Equipment",
    subtitle: "Register new rental equipment into the SQLite inventory",
  },
  "book-equipment": {
    title: "Book Equipment",
    subtitle: "Create a customer reservation with real-time stock and date validation",
  },
  bookings: {
    title: "Manage Bookings",
    subtitle: "Review all rental bookings and cancel reservations to restore stock",
  },
  availability: {
    title: "Check Availability",
    subtitle: "Verify available units and estimated rental cost for specific dates",
  },
};

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatMoney(amount) {
  const num = Number(amount || 0);
  return `$${num.toFixed(2)}`;
}

function addDaysISO(baseDate, days) {
  const copy = new Date(baseDate);
  copy.setDate(copy.getDate() + days);
  return copy.toISOString().split("T")[0];
}

function getApiKey() {
  return document.getElementById("apiKeyInput").value.trim();
}

function setApiKey(key) {
  document.getElementById("apiKeyInput").value = key;
  localStorage.setItem(API_KEY_STORAGE, key);
}

async function apiRequest(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const method = (options.method || "GET").toUpperCase();

  if (options.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    const apiKey = getApiKey();
    if (apiKey) {
      headers["X-API-Key"] = apiKey;
    }
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const errObj = data?.error || {};
    const err = new Error(errObj.message || `Request failed with status ${response.status}`);
    err.status = response.status;
    err.code = errObj.code || `HTTP_${response.status}`;
    err.details = errObj.details || null;
    throw err;
  }

  return data;
}

function showToast(message, type = "success") {
  const container = document.getElementById("toastContainer");
  const bgClass =
    type === "success"
      ? "text-bg-success"
      : type === "warning"
      ? "text-bg-warning"
      : "text-bg-danger";

  const toastEl = document.createElement("div");
  toastEl.className = `toast align-items-center ${bgClass} border-0`;
  toastEl.role = "alert";
  toastEl.innerHTML = `
    <div class="d-flex">
      <div class="toast-body">${escapeHtml(message)}</div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
    </div>
  `;
  container.appendChild(toastEl);
  const toast = new bootstrap.Toast(toastEl, { delay: 4000 });
  toast.show();
  toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
}

function showInlineAlert(containerId, errOrMsg, type = "danger") {
  const el = document.getElementById(containerId);
  if (!el) return;
  if (!errOrMsg) {
    el.innerHTML = "";
    return;
  }

  let title = "";
  let message = "";
  let extra = "";

  if (typeof errOrMsg === "string") {
    message = errOrMsg;
  } else {
    title = `${errOrMsg.code || "ERROR"} (HTTP ${errOrMsg.status || 400})`;
    message = errOrMsg.message;
    if (errOrMsg.details && typeof errOrMsg.details === "object" && !Array.isArray(errOrMsg.details)) {
      const parts = Object.entries(errOrMsg.details).map(
        ([k, v]) => `${k.replaceAll("_", " ")}: ${v}`
      );
      extra = `<div class="small mt-1 opacity-75">${escapeHtml(parts.join(" | "))}</div>`;
    } else if (Array.isArray(errOrMsg.details) && errOrMsg.details.length > 0) {
      extra = `<ul class="small mb-0 mt-1 ps-3">${errOrMsg.details
        .map((d) => `<li>${escapeHtml(d.message)}</li>`)
        .join("")}</ul>`;
    }
  }

  el.innerHTML = `
    <div class="alert alert-${type} alert-dismissible fade show" role="alert">
      ${title ? `<strong>${escapeHtml(title)}:</strong> ` : ""}${escapeHtml(message)}
      ${extra}
      <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    </div>
  `;
}

function switchSection(sectionId) {
  document.querySelectorAll(".app-section").forEach((sec) => {
    sec.classList.toggle("active", sec.id === `section-${sectionId}`);
  });
  document.querySelectorAll("#sidebarNav .nav-link").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.section === sectionId);
  });

  const meta = SECTION_META[sectionId] || SECTION_META.dashboard;
  document.getElementById("pageTitle").textContent = meta.title;
  document.getElementById("pageSubtitle").textContent = meta.subtitle;

  document.getElementById("sidebar").classList.remove("open");
}

function statusBadge(item) {
  if (item.availability_status === "maintenance") {
    return '<span class="badge text-bg-warning">Maintenance</span>';
  }
  if (item.availability_status === "unavailable") {
    return '<span class="badge text-bg-secondary">Unavailable</span>';
  }
  if (item.available_stock <= 0) {
    return '<span class="badge text-bg-danger">Fully Booked Today</span>';
  }
  return '<span class="badge text-bg-success">Available</span>';
}

function bookingStatusBadge(status) {
  if (status === "confirmed") {
    return '<span class="badge bg-success-subtle text-success border border-success-subtle">Confirmed</span>';
  }
  return '<span class="badge bg-secondary-subtle text-secondary border border-secondary-subtle">Cancelled</span>';
}

async function checkHealth() {
  const dot = document.getElementById("healthDot");
  const text = document.getElementById("healthText");
  try {
    await apiRequest("/health");
    dot.className = "status-dot bg-success";
    text.textContent = "API Online";
  } catch {
    dot.className = "status-dot bg-danger";
    text.textContent = "API Offline";
  }
}

async function loadAllData() {
  try {
    const [dashboard, equipment, bookings] = await Promise.all([
      apiRequest("/dashboard"),
      apiRequest("/equipment"),
      apiRequest("/bookings"),
    ]);
    state.dashboard = dashboard;
    state.equipment = equipment;
    state.bookings = bookings;

    renderDashboard();
    renderInventoryFilters();
    renderInventory();
    populateEquipmentSelects();
    renderBookingsTable();
    updateBookingEstimate();
  } catch (err) {
    showToast(`Failed to load data: ${err.message}`, "danger");
  }
}

function renderDashboard() {
  const d = state.dashboard;
  if (!d) return;

  document.getElementById("statTotalEquipment").textContent = d.total_equipment;
  document.getElementById("statTotalUnits").textContent = `${d.total_stock_units} total stock units`;
  document.getElementById("statTotalBookings").textContent = d.total_bookings;
  document.getElementById("statConfirmedCount").textContent = `${d.confirmed_bookings} confirmed / ${d.cancelled_bookings} cancelled`;
  document.getElementById("statAvailableEquipment").textContent = d.available_equipment_count;
  document.getElementById("statBookedUnits").textContent = d.currently_booked_units;
  document.getElementById("statRevenue").textContent = `${formatMoney(d.total_confirmed_revenue)} confirmed revenue`;

  const recentBody = document.getElementById("recentBookingsBody");
  if (!d.recent_bookings.length) {
    recentBody.innerHTML = '<tr><td colspan="7" class="text-center py-4 text-muted">No bookings yet.</td></tr>';
  } else {
    recentBody.innerHTML = d.recent_bookings
      .map(
        (b) => `
      <tr>
        <td class="fw-semibold">#${b.id}</td>
        <td>
          <div class="fw-medium">${escapeHtml(b.customer_name)}</div>
          ${b.customer_email ? `<div class="small text-muted">${escapeHtml(b.customer_email)}</div>` : ""}
        </td>
        <td>${escapeHtml(b.equipment_name || `Equipment #${b.equipment_id}`)}</td>
        <td class="small text-nowrap">${escapeHtml(b.start_date)} &rarr; ${escapeHtml(b.end_date)}</td>
        <td>${b.quantity}</td>
        <td class="fw-semibold">${formatMoney(b.total_amount)}</td>
        <td>${bookingStatusBadge(b.status)}</td>
      </tr>`
      )
      .join("");
  }

  const invList = document.getElementById("dashboardInventoryList");
  if (!state.equipment.length) {
    invList.innerHTML = '<li class="list-group-item text-center text-muted py-3">No equipment registered.</li>';
  } else {
    invList.innerHTML = state.equipment
      .slice(0, 5)
      .map(
        (item) => `
      <li class="list-group-item d-flex justify-content-between align-items-center py-2 px-3">
        <div class="me-2 text-truncate">
          <div class="fw-semibold small text-truncate">${escapeHtml(item.name)}</div>
          <div class="text-muted" style="font-size: 0.75rem;">${escapeHtml(item.category)} &bull; ${formatMoney(item.daily_rate)}/day</div>
        </div>
        <span class="badge rounded-pill text-bg-light border">
          ${item.available_stock}/${item.total_stock} free
        </span>
      </li>`
      )
      .join("");
  }
}

function renderInventoryFilters() {
  const select = document.getElementById("inventoryCategoryFilter");
  const current = select.value;
  const categories = [...new Set(state.equipment.map((e) => e.category))].sort();
  select.innerHTML = '<option value="">All Categories</option>';
  categories.forEach((cat) => {
    const opt = document.createElement("option");
    opt.value = cat;
    opt.textContent = cat;
    if (cat === current) opt.selected = true;
    select.appendChild(opt);
  });
}

function getFilteredEquipment() {
  const search = document.getElementById("inventorySearchInput").value.trim().toLowerCase();
  const category = document.getElementById("inventoryCategoryFilter").value;

  return state.equipment.filter((item) => {
    const matchesCat = !category || item.category === category;
    const matchesSearch =
      !search ||
      item.name.toLowerCase().includes(search) ||
      item.category.toLowerCase().includes(search) ||
      (item.description || "").toLowerCase().includes(search);
    return matchesCat && matchesSearch;
  });
}

function renderInventory() {
  const items = getFilteredEquipment();
  const cardsContainer = document.getElementById("inventoryCardsContainer");
  const tableContainer = document.getElementById("inventoryTableContainer");
  const tableBody = document.getElementById("inventoryTableBody");

  if (state.inventoryView === "cards") {
    cardsContainer.classList.remove("d-none");
    tableContainer.classList.add("d-none");
  } else {
    cardsContainer.classList.add("d-none");
    tableContainer.classList.remove("d-none");
  }

  if (!items.length) {
    cardsContainer.innerHTML = `
      <div class="col-12">
        <div class="card border-0 shadow-sm p-5 text-center text-muted">
          <i class="bi bi-inbox display-5 mb-2"></i>
          <p class="mb-0">No equipment matched your filter.</p>
        </div>
      </div>`;
    tableBody.innerHTML = '<tr><td colspan="8" class="text-center py-4 text-muted">No equipment matched your filter.</td></tr>';
    return;
  }

  cardsContainer.innerHTML = items
    .map(
      (item) => `
    <div class="col-12 col-md-6 col-xl-4">
      <div class="card equipment-card shadow-sm h-100">
        <div class="card-body d-flex flex-column justify-content-between">
          <div>
            <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
              <span class="equipment-category-pill">${escapeHtml(item.category)}</span>
              ${statusBadge(item)}
            </div>
            <h3 class="h6 fw-bold mb-1">#${item.id} &mdash; ${escapeHtml(item.name)}</h3>
            <p class="small text-muted mb-3">${escapeHtml(item.description || "No description provided.")}</p>
          </div>
          <div>
            <div class="row g-2 text-center bg-light rounded-3 p-2 mb-3">
              <div class="col-4 border-end">
                <div class="text-muted" style="font-size: 0.72rem;">Daily Rate</div>
                <div class="fw-bold text-primary">${formatMoney(item.daily_rate)}</div>
              </div>
              <div class="col-4 border-end">
                <div class="text-muted" style="font-size: 0.72rem;">Total Stock</div>
                <div class="fw-bold">${item.total_stock}</div>
              </div>
              <div class="col-4">
                <div class="text-muted" style="font-size: 0.72rem;">Available</div>
                <div class="fw-bold text-success">${item.available_stock}</div>
              </div>
            </div>
            <div class="d-flex gap-2">
              <button class="btn btn-sm btn-primary flex-fill" onclick="quickBook(${item.id})">
                <i class="bi bi-calendar-plus me-1"></i>Book
              </button>
              <button class="btn btn-sm btn-outline-secondary" onclick="quickCheckAvailability(${item.id})" title="Check Availability">
                <i class="bi bi-search"></i>
              </button>
              <button class="btn btn-sm btn-outline-primary" onclick="openEditEquipmentModal(${item.id})" title="Edit Equipment">
                <i class="bi bi-pencil"></i>
              </button>
              <button class="btn btn-sm btn-outline-danger" onclick="handleDeleteEquipment(${item.id})" title="Delete Equipment">
                <i class="bi bi-trash"></i>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>`
    )
    .join("");

  tableBody.innerHTML = items
    .map(
      (item) => `
    <tr>
      <td class="fw-semibold">#${item.id}</td>
      <td>
        <div class="fw-semibold">${escapeHtml(item.name)}</div>
        <div class="small text-muted text-truncate" style="max-width: 260px;">${escapeHtml(item.description)}</div>
      </td>
      <td><span class="equipment-category-pill">${escapeHtml(item.category)}</span></td>
      <td class="fw-semibold text-primary">${formatMoney(item.daily_rate)}</td>
      <td>${item.total_stock}</td>
      <td class="fw-semibold">${item.available_stock}</td>
      <td>${statusBadge(item)}</td>
      <td class="text-end text-nowrap">
        <button class="btn btn-sm btn-outline-primary me-1" onclick="openEditEquipmentModal(${item.id})">
          <i class="bi bi-pencil me-1"></i>Edit
        </button>
        <button class="btn btn-sm btn-outline-danger" onclick="handleDeleteEquipment(${item.id})">
          <i class="bi bi-trash me-1"></i>Delete
        </button>
      </td>
    </tr>`
    )
    .join("");
}

function populateEquipmentSelects() {
  const selects = [
    document.getElementById("bookEquipmentId"),
    document.getElementById("availEquipmentId"),
  ];

  selects.forEach((select) => {
    const prev = select.value;
    select.innerHTML = '<option value="">Choose equipment...</option>';
    state.equipment.forEach((item) => {
      const opt = document.createElement("option");
      opt.value = String(item.id);
      opt.textContent = `#${item.id} ${item.name} (${formatMoney(item.daily_rate)}/day, Stock: ${item.total_stock})`;
      if (String(item.id) === prev) opt.selected = true;
      select.appendChild(opt);
    });
  });
}

function renderBookingsTable() {
  const tbody = document.getElementById("bookingsTableBody");
  const filtered = state.bookingFilter
    ? state.bookings.filter((b) => b.status === state.bookingFilter)
    : state.bookings;

  if (!filtered.length) {
    tbody.innerHTML = '<tr><td colspan="9" class="text-center py-4 text-muted">No bookings found for this filter.</td></tr>';
    return;
  }

  tbody.innerHTML = [...filtered]
    .reverse()
    .map(
      (b) => `
    <tr>
      <td class="fw-semibold">#${b.id}</td>
      <td>
        <div class="fw-semibold">${escapeHtml(b.customer_name)}</div>
        ${b.customer_email ? `<div class="small text-muted">${escapeHtml(b.customer_email)}</div>` : ""}
      </td>
      <td>${escapeHtml(b.equipment_name || `Equipment #${b.equipment_id}`)}</td>
      <td>${b.quantity}</td>
      <td class="text-nowrap">${escapeHtml(b.start_date)}</td>
      <td class="text-nowrap">${escapeHtml(b.end_date)}</td>
      <td class="fw-semibold text-primary">${formatMoney(b.total_amount)}</td>
      <td>${bookingStatusBadge(b.status)}</td>
      <td class="text-end">
        ${
          b.status === "confirmed"
            ? `<button class="btn btn-sm btn-outline-danger" onclick="handleCancelBooking(${b.id})">
                 <i class="bi bi-x-circle me-1"></i>Cancel Booking
               </button>`
            : '<span class="small text-muted">Closed</span>'
        }
      </td>
    </tr>`
    )
    .join("");
}

function updateBookingEstimate() {
  const eqId = Number(document.getElementById("bookEquipmentId").value);
  const qty = Math.max(1, Number(document.getElementById("bookQuantity").value || 1));
  const start = document.getElementById("bookStartDate").value;
  const end = document.getElementById("bookEndDate").value;

  const item = state.equipment.find((e) => e.id === eqId);
  document.getElementById("estEquipmentName").textContent = item ? item.name : "—";
  document.getElementById("estDailyRate").textContent = item ? formatMoney(item.daily_rate) : "$0.00";
  document.getElementById("estQty").textContent = String(qty);

  let days = 0;
  if (start && end) {
    const diff = (new Date(end) - new Date(start)) / (1000 * 60 * 60 * 24);
    days = diff > 0 ? Math.round(diff) : 0;
  }
  document.getElementById("estDays").textContent = `${days} day${days === 1 ? "" : "s"}`;

  const total = item ? days * item.daily_rate * qty : 0;
  document.getElementById("estTotalAmount").textContent = formatMoney(total);
}

window.quickBook = function (equipmentId) {
  document.getElementById("bookEquipmentId").value = String(equipmentId);
  updateBookingEstimate();
  switchSection("book-equipment");
};

window.quickCheckAvailability = function (equipmentId) {
  document.getElementById("availEquipmentId").value = String(equipmentId);
  switchSection("availability");
  document.getElementById("availabilityForm").requestSubmit();
};

window.openEditEquipmentModal = function (equipmentId) {
  const item = state.equipment.find((e) => e.id === equipmentId);
  if (!item) return;

  showInlineAlert("editEquipmentAlert", "");
  document.getElementById("editEqId").value = item.id;
  document.getElementById("editEqName").value = item.name;
  document.getElementById("editEqCategory").value = item.category;
  document.getElementById("editEqDesc").value = item.description || "";
  document.getElementById("editEqStock").value = item.total_stock;
  document.getElementById("editEqRate").value = item.daily_rate;
  document.getElementById("editEqStatus").value = item.availability_status || "available";

  const modal = bootstrap.Modal.getOrCreateInstance(document.getElementById("editEquipmentModal"));
  modal.show();
};

window.handleDeleteEquipment = async function (equipmentId) {
  const item = state.equipment.find((e) => e.id === equipmentId);
  const label = item ? `"${item.name}"` : `#${equipmentId}`;
  if (!confirm(`Are you sure you want to delete equipment ${label}?`)) return;

  try {
    const res = await apiRequest(`/equipment/${equipmentId}`, { method: "DELETE" });
    showToast(res.message || "Equipment deleted.", "success");
    await loadAllData();
  } catch (err) {
    showToast(`${err.code}: ${err.message}`, "danger");
  }
};

window.handleCancelBooking = async function (bookingId) {
  if (!confirm(`Cancel booking #${bookingId} and restore reserved stock?`)) return;

  try {
    await apiRequest(`/bookings/${bookingId}/cancel`, { method: "POST" });
    showToast(`Booking #${bookingId} cancelled. Stock has been restored.`, "success");
    await loadAllData();
  } catch (err) {
    showToast(`${err.code}: ${err.message}`, "danger");
  }
};

function setupEventHandlers() {
  // Sidebar navigation
  document.querySelectorAll("#sidebarNav .nav-link").forEach((btn) => {
    btn.addEventListener("click", () => switchSection(btn.dataset.section));
  });
  document.querySelectorAll("[data-goto]").forEach((btn) => {
    btn.addEventListener("click", () => switchSection(btn.dataset.goto));
  });

  // Mobile sidebar toggle
  document.getElementById("openSidebarBtn").addEventListener("click", () => {
    document.getElementById("sidebar").classList.add("open");
  });
  document.getElementById("closeSidebarBtn").addEventListener("click", () => {
    document.getElementById("sidebar").classList.remove("open");
  });

  // API key controls
  const keyInput = document.getElementById("apiKeyInput");
  keyInput.value = localStorage.getItem(API_KEY_STORAGE) ?? DEMO_API_KEY;
  keyInput.addEventListener("input", () => {
    localStorage.setItem(API_KEY_STORAGE, keyInput.value.trim());
  });

  document.getElementById("toggleApiKeyBtn").addEventListener("click", () => {
    const isPassword = keyInput.type === "password";
    keyInput.type = isPassword ? "text" : "password";
    document.getElementById("toggleApiKeyBtn").innerHTML = isPassword
      ? '<i class="bi bi-eye-slash"></i>'
      : '<i class="bi bi-eye"></i>';
  });

  document.getElementById("demoKeyBtn").addEventListener("click", () => {
    setApiKey(DEMO_API_KEY);
    showToast("Demo API key applied for local write operations.", "success");
  });

  document.getElementById("refreshAllBtn").addEventListener("click", async () => {
    await checkHealth();
    await loadAllData();
    showToast("Dashboard and inventory refreshed.", "success");
  });

  // Inventory search, filter, view toggle
  document.getElementById("inventorySearchInput").addEventListener("input", renderInventory);
  document.getElementById("inventoryCategoryFilter").addEventListener("change", renderInventory);
  document.getElementById("viewCardsBtn").addEventListener("click", () => {
    state.inventoryView = "cards";
    document.getElementById("viewCardsBtn").classList.add("active");
    document.getElementById("viewTableBtn").classList.remove("active");
    renderInventory();
  });
  document.getElementById("viewTableBtn").addEventListener("click", () => {
    state.inventoryView = "table";
    document.getElementById("viewTableBtn").classList.add("active");
    document.getElementById("viewCardsBtn").classList.remove("active");
    renderInventory();
  });

  // Add equipment form
  document.getElementById("addEquipmentForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    showInlineAlert("addEquipmentAlert", "");
    const payload = {
      name: document.getElementById("addEqName").value.trim(),
      category: document.getElementById("addEqCategory").value.trim(),
      description: document.getElementById("addEqDesc").value.trim(),
      total_stock: Number(document.getElementById("addEqStock").value),
      daily_rate: Number(document.getElementById("addEqRate").value),
      availability_status: document.getElementById("addEqStatus").value,
    };

    try {
      const created = await apiRequest("/equipment", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      e.target.reset();
      showInlineAlert(
        "addEquipmentAlert",
        `Equipment "${created.name}" (#${created.id}) added successfully!`,
        "success"
      );
      showToast(`Added "${created.name}" to inventory.`, "success");
      await loadAllData();
    } catch (err) {
      showInlineAlert("addEquipmentAlert", err, "danger");
    }
  });

  // Edit equipment form
  document.getElementById("editEquipmentForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    showInlineAlert("editEquipmentAlert", "");
    const id = Number(document.getElementById("editEqId").value);
    const payload = {
      name: document.getElementById("editEqName").value.trim(),
      category: document.getElementById("editEqCategory").value.trim(),
      description: document.getElementById("editEqDesc").value.trim(),
      total_stock: Number(document.getElementById("editEqStock").value),
      daily_rate: Number(document.getElementById("editEqRate").value),
      availability_status: document.getElementById("editEqStatus").value,
    };

    try {
      const updated = await apiRequest(`/equipment/${id}`, {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      bootstrap.Modal.getInstance(document.getElementById("editEquipmentModal")).hide();
      showToast(`Updated "${updated.name}" (#${updated.id}).`, "success");
      await loadAllData();
    } catch (err) {
      showInlineAlert("editEquipmentAlert", err, "danger");
    }
  });

  // Booking form estimate listeners
  ["bookEquipmentId", "bookQuantity", "bookStartDate", "bookEndDate"].forEach((id) => {
    document.getElementById(id).addEventListener("change", updateBookingEstimate);
    document.getElementById(id).addEventListener("input", updateBookingEstimate);
  });

  // Verify stock button inside booking form
  document.getElementById("previewAvailabilityBtn").addEventListener("click", async () => {
    const eqId = document.getElementById("bookEquipmentId").value;
    const start = document.getElementById("bookStartDate").value;
    const end = document.getElementById("bookEndDate").value;
    const qty = document.getElementById("bookQuantity").value;
    const hint = document.getElementById("liveStockHint");

    if (!eqId || !start || !end) {
      hint.innerHTML = '<div class="alert alert-warning py-2 small mb-0">Select equipment and dates first.</div>';
      return;
    }
    try {
      const res = await apiRequest(
        `/availability?equipment_id=${eqId}&start_date=${start}&end_date=${end}&quantity=${qty}`
      );
      if (res.is_available) {
        hint.innerHTML = `<div class="alert alert-success py-2 small mb-0">
          <i class="bi bi-check-circle-fill me-1"></i>
          <strong>Available!</strong> ${res.available_quantity} of ${res.total_stock} units free for these dates.
        </div>`;
      } else {
        hint.innerHTML = `<div class="alert alert-danger py-2 small mb-0">
          <i class="bi bi-exclamation-triangle-fill me-1"></i>
          <strong>Insufficient stock:</strong> Only ${res.available_quantity} of ${res.total_stock} units available (requested ${res.requested_quantity}).
        </div>`;
      }
    } catch (err) {
      hint.innerHTML = `<div class="alert alert-danger py-2 small mb-0">${escapeHtml(err.message)}</div>`;
    }
  });

  // Submit booking
  document.getElementById("bookingForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    showInlineAlert("bookingFormAlert", "");
    document.getElementById("bookingConfirmationCard").classList.add("d-none");

    const payload = {
      equipment_id: Number(document.getElementById("bookEquipmentId").value),
      customer_name: document.getElementById("bookCustomerName").value.trim(),
      customer_email: document.getElementById("bookCustomerEmail").value.trim(),
      quantity: Number(document.getElementById("bookQuantity").value),
      start_date: document.getElementById("bookStartDate").value,
      end_date: document.getElementById("bookEndDate").value,
    };

    try {
      const booking = await apiRequest("/bookings", {
        method: "POST",
        body: JSON.stringify(payload),
      });

      showToast(`Booking #${booking.id} confirmed!`, "success");
      const confCard = document.getElementById("bookingConfirmationCard");
      const confBody = document.getElementById("bookingConfirmationBody");
      confBody.innerHTML = `
        <p class="mb-2">Booking <strong>#${booking.id}</strong> has been created for <strong>${escapeHtml(booking.customer_name)}</strong>.</p>
        <ul class="list-unstyled small mb-0">
          <li><strong>Equipment:</strong> ${escapeHtml(booking.equipment_name)}</li>
          <li><strong>Dates:</strong> ${escapeHtml(booking.start_date)} to ${escapeHtml(booking.end_date)} (${booking.days} days)</li>
          <li><strong>Quantity:</strong> ${booking.quantity}</li>
          <li><strong>Total Amount:</strong> ${formatMoney(booking.total_amount)}</li>
          <li><strong>Status:</strong> <span class="badge bg-success">${escapeHtml(booking.status)}</span></li>
        </ul>
      `;
      confCard.classList.remove("d-none");
      document.getElementById("liveStockHint").innerHTML = "";
      await loadAllData();
    } catch (err) {
      showInlineAlert("bookingFormAlert", err, "danger");
      showToast(`${err.code}: ${err.message}`, "danger");
    }
  });

  // Booking status filter
  document.querySelectorAll("#bookingStatusFilter button").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#bookingStatusFilter button").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.bookingFilter = btn.dataset.status;
      renderBookingsTable();
    });
  });

  // Availability form
  document.getElementById("availabilityForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    showInlineAlert("availabilityAlert", "");
    const eqId = document.getElementById("availEquipmentId").value;
    const start = document.getElementById("availStartDate").value;
    const end = document.getElementById("availEndDate").value;
    const qty = document.getElementById("availQuantity").value;

    try {
      const res = await apiRequest(
        `/availability?equipment_id=${eqId}&start_date=${start}&end_date=${end}&quantity=${qty}`
      );
      const container = document.getElementById("availabilityResultContainer");
      const badgeClass = res.is_available ? "bg-success" : "bg-danger";
      const verdictText = res.is_available ? "Available for Booking" : "Insufficient Stock";

      container.innerHTML = `
        <div class="p-2">
          <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
            <div>
              <h3 class="h5 fw-bold mb-1">${escapeHtml(res.equipment_name)}</h3>
              <div class="small text-muted">${escapeHtml(res.start_date)} to ${escapeHtml(res.end_date)} (${res.days} days)</div>
            </div>
            <span class="badge ${badgeClass} fs-6 px-3 py-2">${verdictText}</span>
          </div>
          <div class="row g-3 mb-4">
            <div class="col-6 col-md-3">
              <div class="p-3 bg-light rounded-3 text-center">
                <div class="small text-muted">Total Stock</div>
                <div class="h4 fw-bold mb-0">${res.total_stock}</div>
              </div>
            </div>
            <div class="col-6 col-md-3">
              <div class="p-3 bg-light rounded-3 text-center">
                <div class="small text-muted">Booked</div>
                <div class="h4 fw-bold text-warning mb-0">${res.booked_quantity}</div>
              </div>
            </div>
            <div class="col-6 col-md-3">
              <div class="p-3 bg-light rounded-3 text-center">
                <div class="small text-muted">Available</div>
                <div class="h4 fw-bold text-success mb-0">${res.available_quantity}</div>
              </div>
            </div>
            <div class="col-6 col-md-3">
              <div class="p-3 bg-light rounded-3 text-center">
                <div class="small text-muted">Est. Total</div>
                <div class="h4 fw-bold text-primary mb-0">${formatMoney(res.estimated_total_amount)}</div>
              </div>
            </div>
          </div>
          ${
            res.is_available
              ? `<button class="btn btn-primary" onclick="proceedToBookFromAvailability(${res.equipment_id}, '${res.start_date}', '${res.end_date}', ${res.requested_quantity})">
                   <i class="bi bi-calendar-plus me-1"></i>Proceed to Book (${res.requested_quantity} unit${res.requested_quantity > 1 ? "s" : ""})
                 </button>`
              : `<div class="alert alert-warning mb-0">
                   Requested <strong>${res.requested_quantity}</strong> unit(s), but only <strong>${res.available_quantity}</strong> unit(s) remain available during this date range.
                 </div>`
          }
        </div>
      `;
    } catch (err) {
      showInlineAlert("availabilityAlert", err, "danger");
    }
  });
}

window.proceedToBookFromAvailability = function (equipmentId, startDate, endDate, quantity) {
  document.getElementById("bookEquipmentId").value = String(equipmentId);
  document.getElementById("bookStartDate").value = startDate;
  document.getElementById("bookEndDate").value = endDate;
  document.getElementById("bookQuantity").value = String(quantity);
  updateBookingEstimate();
  switchSection("book-equipment");
};

function initDefaultDates() {
  const today = new Date();
  const tomorrow = addDaysISO(today, 1);
  const plusFour = addDaysISO(today, 4);

  document.getElementById("bookStartDate").value = tomorrow;
  document.getElementById("bookEndDate").value = plusFour;
  document.getElementById("availStartDate").value = tomorrow;
  document.getElementById("availEndDate").value = plusFour;
}

document.addEventListener("DOMContentLoaded", async () => {
  initDefaultDates();
  setupEventHandlers();
  await checkHealth();
  await loadAllData();
});
