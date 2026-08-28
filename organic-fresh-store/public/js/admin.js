/**
 * Organic Fresh - Admin Dashboard Script
 * Authentication, Order Management, Product CRUD, Statistics & Settings
 */

const ADMIN_TOKEN_KEY = 'organic_fresh_admin_token';
let adminToken = localStorage.getItem(ADMIN_TOKEN_KEY) || null;
let allOrders = [];
let allAdminProducts = [];

// =========================================================================
// 1. AUTHENTICATION & LOGIN
// =========================================================================
async function checkAuth() {
  const loginView = document.getElementById('adminLoginView');
  const dashboardView = document.getElementById('adminDashboardView');

  if (!adminToken) {
    if (loginView) loginView.style.display = 'flex';
    if (dashboardView) dashboardView.style.display = 'none';
    return false;
  }

  try {
    const res = await fetch('/api/admin/verify', {
      headers: { 'Authorization': `Bearer ${adminToken}` }
    });
    const data = await res.json();
    if (data.authenticated) {
      if (loginView) loginView.style.display = 'none';
      if (dashboardView) dashboardView.style.display = 'block';
      loadDashboardData();
      return true;
    } else {
      logoutAdmin();
      return false;
    }
  } catch (err) {
    console.error("Auth check failed", err);
    return false;
  }
}

async function handleAdminLogin(e) {
  e.preventDefault();
  const usernameInput = document.getElementById('adminUsername');
  const passwordInput = document.getElementById('adminPassword');
  const alertBox = document.getElementById('loginAlert');
  const submitBtn = document.getElementById('btnLoginSubmit');

  const username = usernameInput.value.trim();
  const password = passwordInput.value;

  if (!username || !password) {
    showLoginAlert("Please enter both username and password");
    return;
  }

  submitBtn.disabled = true;
  submitBtn.textContent = "Authenticating...";

  try {
    const res = await fetch('/api/admin/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });
    const data = await res.json();

    if (data.success) {
      adminToken = data.token;
      localStorage.setItem(ADMIN_TOKEN_KEY, adminToken);
      document.getElementById('loggedAdminUsername').textContent = data.username;
      checkAuth();
    } else {
      showLoginAlert(data.error || "Invalid username or password");
    }
  } catch (err) {
    showLoginAlert("Server connection error. Please ensure server is running.");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Login to Dashboard";
  }
}

function showLoginAlert(msg) {
  const alertBox = document.getElementById('loginAlert');
  if (alertBox) {
    alertBox.textContent = msg;
    alertBox.classList.add('error');
    alertBox.style.display = 'block';
  }
}

async function logoutAdmin() {
  if (adminToken) {
    try {
      await fetch('/api/admin/logout', {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${adminToken}` }
      });
    } catch (e) {}
  }
  adminToken = null;
  localStorage.removeItem(ADMIN_TOKEN_KEY);
  const loginView = document.getElementById('adminLoginView');
  const dashboardView = document.getElementById('adminDashboardView');
  if (loginView) loginView.style.display = 'flex';
  if (dashboardView) dashboardView.style.display = 'none';
}

// =========================================================================
// 2. DASHBOARD DATA & TABS
// =========================================================================
function switchTab(tabId) {
  document.querySelectorAll('.admin-tab-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.tab === tabId);
  });
  document.querySelectorAll('.tab-pane').forEach(pane => {
    pane.classList.toggle('active', pane.id === `tab-${tabId}`);
  });

  if (tabId === 'orders') loadOrders();
  if (tabId === 'products') loadProductsTable();
  if (tabId === 'inquiries') loadInquiries();
  if (tabId === 'settings') loadAdminSettings();
}

async function loadDashboardData() {
  await loadStats();
  await loadOrders();
  await loadProductsTable();
  await loadAdminSettings();
}

async function loadStats() {
  try {
    const res = await fetch('/api/admin/stats', {
      headers: { 'Authorization': `Bearer ${adminToken}` }
    });
    const data = await res.json();
    if (data.success) {
      const stats = data.stats;
      document.getElementById('statTotalOrders').textContent = stats.total_orders;
      document.getElementById('statPendingOrders').textContent = stats.pending_orders;
      document.getElementById('statTotalRevenue').textContent = formatMoney(stats.total_revenue);
      document.getElementById('statTotalProducts').textContent = `${stats.active_products} / ${stats.total_products}`;

      renderRecentOrders(data.recent_orders);
    }
  } catch (err) {
    console.error("Failed to load stats", err);
  }
}

function renderRecentOrders(orders) {
  const container = document.getElementById('recentOrdersTableBody');
  if (!container) return;
  if (!orders || orders.length === 0) {
    container.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--text-muted);">No recent orders.</td></tr>`;
    return;
  }

  container.innerHTML = orders.map(o => `
    <tr>
      <td><strong>${o.order_number}</strong></td>
      <td>${o.customer_name}</td>
      <td>${formatMoney(o.total_amount)}</td>
      <td><span class="status-badge status-${o.status.replace(/ /g, '-')}">${o.status}</span></td>
      <td><button class="btn-action btn-action-view" onclick="viewOrderDetails(${o.id})">Details</button></td>
    </tr>
  `).join('');
}

// =========================================================================
// 3. ORDER MANAGEMENT
// =========================================================================
async function loadOrders() {
  const tableBody = document.getElementById('ordersTableBody');
  if (!tableBody) return;

  const statusFilter = document.getElementById('orderStatusFilter') ? document.getElementById('orderStatusFilter').value : 'all';
  const searchQuery = document.getElementById('orderSearchInput') ? document.getElementById('orderSearchInput').value : '';

  tableBody.innerHTML = `<tr><td colspan="7" style="text-align: center; padding: 20px;">Loading orders...</td></tr>`;

  try {
    const params = new URLSearchParams();
    if (statusFilter !== 'all') params.append('status', statusFilter);
    if (searchQuery) params.append('search', searchQuery);

    const res = await fetch(`/api/orders?${params.toString()}`, {
      headers: { 'Authorization': `Bearer ${adminToken}` }
    });
    const data = await res.json();

    if (data.success) {
      allOrders = data.orders;
      renderOrdersTable(data.orders);
    }
  } catch (err) {
    tableBody.innerHTML = `<tr><td colspan="7" style="text-align: center; color: var(--danger);">Failed to load orders.</td></tr>`;
  }
}

function renderOrdersTable(orders) {
  const tableBody = document.getElementById('ordersTableBody');
  if (!tableBody) return;

  if (orders.length === 0) {
    tableBody.innerHTML = `<tr><td colspan="7" style="text-align: center; padding: 30px; color: var(--text-muted);">No orders found matching criteria.</td></tr>`;
    return;
  }

  tableBody.innerHTML = orders.map(o => `
    <tr>
      <td><strong>${o.order_number}</strong></td>
      <td>
        <div style="font-weight: 700;">${o.customer_name}</div>
        <div style="font-size: 0.8rem; color: var(--text-muted);">${o.city}</div>
      </td>
      <td>
        <div>${o.phone}</div>
        <a href="https://wa.me/${o.whatsapp_number.replace(/\D/g,'')}" target="_blank" style="font-size: 0.78rem; color: var(--whatsapp-dark); font-weight: 600;">Chat WhatsApp</a>
      </td>
      <td><strong>${formatMoney(o.total_amount)}</strong></td>
      <td><span class="status-badge status-${o.status.replace(/ /g, '-')}">${o.status}</span></td>
      <td style="font-size: 0.85rem; color: var(--text-muted);">${new Date(o.created_at).toLocaleString()}</td>
      <td>
        <button class="btn-action btn-action-view" onclick="viewOrderDetails(${o.id})">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>
          View / Update
        </button>
      </td>
    </tr>
  `).join('');
}

async function viewOrderDetails(orderId) {
  try {
    const res = await fetch(`/api/orders/${orderId}`, {
      headers: { 'Authorization': `Bearer ${adminToken}` }
    });
    const data = await res.json();
    if (!data.success) {
      showToast("Could not load order details", "error");
      return;
    }

    const order = data.order;
    const modal = document.getElementById('orderDetailsModal');
    if (!modal) return;

    document.getElementById('modalOrderNumber').textContent = order.order_number;
    document.getElementById('modalCustName').textContent = order.customer_name;
    document.getElementById('modalCustPhone').textContent = order.phone;
    document.getElementById('modalCustWhatsApp').textContent = order.whatsapp_number;
    document.getElementById('modalCustAddress').textContent = `${order.address}, ${order.city} - ${order.pincode}`;
    document.getElementById('modalOrderNotes').textContent = order.notes || 'None';
    document.getElementById('modalOrderDate').textContent = new Date(order.created_at).toLocaleString();
    document.getElementById('modalOrderStatusSelect').value = order.status;
    document.getElementById('modalOrderId').value = order.id;

    // Direct WhatsApp chat link
    const waLink = document.getElementById('modalCustomerWhatsAppLink');
    if (waLink) {
      const cleanWa = order.whatsapp_number.replace(/\D/g, '');
      waLink.href = `https://wa.me/${cleanWa}?text=${encodeURIComponent(`Hi ${order.customer_name}, regarding your Organic Fresh order #${order.order_number}: `)}`;
    }

    // Render items list
    const itemsBody = document.getElementById('modalOrderItemsBody');
    itemsBody.innerHTML = order.items.map(item => `
      <tr>
        <td>${item.product_name}</td>
        <td>${item.unit}</td>
        <td>${formatMoney(item.price)}</td>
        <td><strong>${item.quantity}</strong></td>
        <td style="text-align: right;"><strong>${formatMoney(item.line_total)}</strong></td>
      </tr>
    `).join('');

    document.getElementById('modalOrderSubtotal').textContent = formatMoney(order.subtotal);
    document.getElementById('modalOrderDelivery').textContent = order.delivery_fee === 0 ? 'FREE' : formatMoney(order.delivery_fee);
    document.getElementById('modalOrderGrandTotal').textContent = formatMoney(order.total_amount);

    modal.classList.add('active');
  } catch (err) {
    showToast("Error loading order", "error");
  }
}

async function handleUpdateOrderStatus() {
  const orderId = document.getElementById('modalOrderId').value;
  const newStatus = document.getElementById('modalOrderStatusSelect').value;

  try {
    const res = await fetch(`/api/orders/${orderId}/status`, {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${adminToken}`
      },
      body: JSON.stringify({ status: newStatus })
    });
    const data = await res.json();
    if (data.success) {
      showToast(`Order status updated to: ${newStatus}`);
      closeModal('orderDetailsModal');
      loadOrders();
      loadStats();
    } else {
      showToast(data.error || "Failed to update status", "error");
    }
  } catch (err) {
    showToast("Network error updating status", "error");
  }
}

// =========================================================================
// 4. PRODUCT MANAGEMENT (CRUD)
// =========================================================================
async function loadProductsTable() {
  const tableBody = document.getElementById('productsAdminTableBody');
  if (!tableBody) return;

  tableBody.innerHTML = `<tr><td colspan="7" style="text-align: center; padding: 20px;">Loading catalog products...</td></tr>`;

  try {
    const res = await fetch('/api/products/all', {
      headers: { 'Authorization': `Bearer ${adminToken}` }
    });
    const data = await res.json();
    if (data.success) {
      allAdminProducts = data.products;
      renderAdminProducts(data.products);
    }
  } catch (err) {
    tableBody.innerHTML = `<tr><td colspan="7" style="text-align: center; color: var(--danger);">Failed to load products.</td></tr>`;
  }
}

function renderAdminProducts(products) {
  const tableBody = document.getElementById('productsAdminTableBody');
  if (!tableBody) return;

  if (products.length === 0) {
    tableBody.innerHTML = `<tr><td colspan="7" style="text-align: center; padding: 30px; color: var(--text-muted);">No products found in database.</td></tr>`;
    return;
  }

  tableBody.innerHTML = products.map(p => `
    <tr>
      <td>
        <img src="${p.image_url}" alt="${p.name}" class="product-row-thumb" onerror="this.src='https://images.unsplash.com/photo-1540420773420-3366772f4999?auto=format&fit=crop&w=100&q=80'">
      </td>
      <td>
        <div style="font-weight: 700;">${p.name}</div>
        <div style="font-size: 0.8rem; color: var(--text-muted);">${p.description ? p.description.substring(0, 45) + '...' : ''}</div>
      </td>
      <td><span class="category-tab active" style="padding: 4px 10px; font-size: 0.75rem;">${p.category}</span></td>
      <td><strong>${formatMoney(p.price)}</strong> / ${p.unit}</td>
      <td>
        <button class="stock-toggle-btn ${p.is_available ? 'in-stock' : 'out-of-stock'}" onclick="toggleProductStock(${p.id})">
          ${p.is_available ? '✓ In Stock' : '✗ Out of Stock'}
        </button>
      </td>
      <td>${p.is_featured ? '⭐ Yes' : 'No'}</td>
      <td>
        <div style="display: flex; gap: 8px;">
          <button class="btn-action btn-action-edit" onclick="openEditProductModal(${p.id})">Edit</button>
          <button class="btn-action btn-action-delete" onclick="deleteProduct(${p.id}, '${p.name.replace(/'/g, "\\'")}')">Delete</button>
        </div>
      </td>
    </tr>
  `).join('');
}

async function toggleProductStock(productId) {
  try {
    const res = await fetch(`/api/products/${productId}/toggle`, {
      method: 'PATCH',
      headers: { 'Authorization': `Bearer ${adminToken}` }
    });
    const data = await res.json();
    if (data.success) {
      showToast(data.message);
      loadProductsTable();
      loadStats();
    }
  } catch (err) {
    showToast("Error updating product availability", "error");
  }
}

function openAddProductModal() {
  document.getElementById('productModalTitle').textContent = "Add New Organic Vegetable";
  document.getElementById('productId').value = "";
  document.getElementById('prodName').value = "";
  document.getElementById('prodCategory').value = "Daily Essentials";
  document.getElementById('prodPrice').value = "";
  document.getElementById('prodUnit').value = "1 kg";
  document.getElementById('prodImage').value = "";
  document.getElementById('prodDescription').value = "";
  document.getElementById('prodAvailable').checked = true;
  document.getElementById('prodFeatured').checked = false;

  document.getElementById('productFormModal').classList.add('active');
}

function openEditProductModal(productId) {
  const p = allAdminProducts.find(item => item.id === productId);
  if (!p) return;

  document.getElementById('productModalTitle').textContent = `Edit Product: ${p.name}`;
  document.getElementById('productId').value = p.id;
  document.getElementById('prodName').value = p.name;
  document.getElementById('prodCategory').value = p.category;
  document.getElementById('prodPrice').value = p.price;
  document.getElementById('prodUnit').value = p.unit;
  document.getElementById('prodImage').value = p.image_url;
  document.getElementById('prodDescription').value = p.description || "";
  document.getElementById('prodAvailable').checked = Boolean(p.is_available);
  document.getElementById('prodFeatured').checked = Boolean(p.is_featured);

  document.getElementById('productFormModal').classList.add('active');
}

async function handleSaveProduct(e) {
  e.preventDefault();
  const id = document.getElementById('productId').value;
  const name = document.getElementById('prodName').value.trim();
  const category = document.getElementById('prodCategory').value;
  const price = parseFloat(document.getElementById('prodPrice').value);
  const unit = document.getElementById('prodUnit').value.trim();
  const image_url = document.getElementById('prodImage').value.trim();
  const description = document.getElementById('prodDescription').value.trim();
  const is_available = document.getElementById('prodAvailable').checked ? 1 : 0;
  const is_featured = document.getElementById('prodFeatured').checked ? 1 : 0;

  if (!name || isNaN(price) || price <= 0 || !unit) {
    showToast("Please provide product name, valid price and unit", "error");
    return;
  }

  const payload = { name, category, price, unit, image_url, description, is_available, is_featured };
  const method = id ? 'PUT' : 'POST';
  const url = id ? `/api/products/${id}` : '/api/products';

  try {
    const res = await fetch(url, {
      method,
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${adminToken}`
      },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (data.success) {
      showToast(id ? "Product updated successfully!" : "New vegetable product added!");
      closeModal('productFormModal');
      loadProductsTable();
      loadStats();
    } else {
      showToast(data.error || "Failed to save product", "error");
    }
  } catch (err) {
    showToast("Error saving product to database", "error");
  }
}

async function deleteProduct(productId, productName) {
  if (!confirm(`Are you sure you want to delete "${productName}"? This action cannot be undone.`)) {
    return;
  }

  try {
    const res = await fetch(`/api/products/${productId}`, {
      method: 'DELETE',
      headers: { 'Authorization': `Bearer ${adminToken}` }
    });
    const data = await res.json();
    if (data.success) {
      showToast("Product deleted successfully");
      loadProductsTable();
      loadStats();
    } else {
      showToast(data.error || "Failed to delete product", "error");
    }
  } catch (err) {
    showToast("Error deleting product", "error");
  }
}

// =========================================================================
// 5. INQUIRIES & CONTACTS
// =========================================================================
async function loadInquiries() {
  const tableBody = document.getElementById('inquiriesTableBody');
  if (!tableBody) return;

  tableBody.innerHTML = `<tr><td colspan="5" style="text-align: center; padding: 20px;">Loading customer messages...</td></tr>`;

  try {
    const res = await fetch('/api/contacts', {
      headers: { 'Authorization': `Bearer ${adminToken}` }
    });
    const data = await res.json();
    if (data.success) {
      if (data.contacts.length === 0) {
        tableBody.innerHTML = `<tr><td colspan="5" style="text-align: center; padding: 30px; color: var(--text-muted);">No inquiries yet.</td></tr>`;
        return;
      }
      tableBody.innerHTML = data.contacts.map(c => `
        <tr>
          <td><strong>${c.name}</strong></td>
          <td>${c.email}<br><small style="color: var(--text-muted);">${c.phone || ''}</small></td>
          <td style="max-width: 320px;">${c.message}</td>
          <td style="font-size: 0.85rem; color: var(--text-muted);">${new Date(c.created_at).toLocaleString()}</td>
          <td>
            <a href="mailto:${c.email}" class="btn-action btn-action-view">Reply Email</a>
          </td>
        </tr>
      `).join('');
    }
  } catch (err) {
    tableBody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--danger);">Failed to load inquiries.</td></tr>`;
  }
}

// =========================================================================
// 6. STORE SETTINGS & PASSWORD
// =========================================================================
async function loadAdminSettings() {
  if (!adminToken) return;

  try {
    const res = await fetch('/api/admin/settings', {
      headers: { 'Authorization': `Bearer ${adminToken}` }
    });
    const data = await res.json();
    if (data.success) {
      const s = data.settings || {};
      const setVal = (id, val) => {
        const el = document.getElementById(id);
        if (el && val !== undefined) el.value = val;
      };

      setVal('settingStoreName', s.store_name);
      setVal('settingTagline', s.tagline);
      setVal('settingWhatsApp', s.whatsapp);
      setVal('settingPhone', s.phone);
      setVal('settingEmail', s.email);
      setVal('settingAddress', s.address);
      setVal('settingDeliveryFee', s.delivery_fee);
      setVal('settingFreeThreshold', s.free_delivery_threshold);
    }
  } catch (err) {
    console.error("Failed to load store settings", err);
  }
}

async function handleSaveStoreSettings(e) {
  e.preventDefault();
  const btn = document.getElementById('btnSaveStoreSettings');
  const originalText = btn.innerHTML;

  const payload = {
    store_name: document.getElementById('settingStoreName').value.trim(),
    tagline: document.getElementById('settingTagline').value.trim(),
    whatsapp: document.getElementById('settingWhatsApp').value.trim(),
    phone: document.getElementById('settingPhone').value.trim(),
    email: document.getElementById('settingEmail').value.trim(),
    address: document.getElementById('settingAddress').value.trim(),
    delivery_fee: parseFloat(document.getElementById('settingDeliveryFee').value) || 0,
    free_delivery_threshold: parseFloat(document.getElementById('settingFreeThreshold').value) || 0
  };

  btn.disabled = true;
  btn.textContent = "Saving Settings...";

  try {
    const res = await fetch('/api/admin/settings', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${adminToken}`
      },
      body: JSON.stringify(payload)
    });
    const data = await res.json();

    if (data.success) {
      showToast("Store & WhatsApp settings updated successfully! 🌿");
      initStoreConfig(); // Refresh global app config in UI
    } else {
      showToast(data.error || "Failed to save settings", "error");
    }
  } catch (err) {
    showToast("Network error saving settings", "error");
  } finally {
    btn.disabled = false;
    btn.innerHTML = originalText;
  }
}

async function handleChangeAdminPassword(e) {
  e.preventDefault();
  const currentPassword = document.getElementById('currentPassword').value;
  const newPassword = document.getElementById('newPassword').value;
  const confirmPassword = document.getElementById('confirmPassword').value;
  const btn = document.getElementById('btnChangePassword');

  if (newPassword !== confirmPassword) {
    showToast("New passwords do not match!", "error");
    return;
  }

  if (newPassword.length < 6) {
    showToast("New password must be at least 6 characters", "error");
    return;
  }

  btn.disabled = true;
  btn.textContent = "Updating Password...";

  try {
    const res = await fetch('/api/admin/change-password', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${adminToken}`
      },
      body: JSON.stringify({ current_password: currentPassword, new_password: newPassword })
    });
    const data = await res.json();

    if (data.success) {
      showToast("Admin password changed successfully! 🔐");
      document.getElementById('changePasswordForm').reset();
    } else {
      showToast(data.error || "Failed to change password", "error");
    }
  } catch (err) {
    showToast("Network error updating password", "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "🔑 Update Password";
  }
}

// =========================================================================
// 7. MODAL HELPERS
// =========================================================================
function closeModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) modal.classList.remove('active');
}

document.addEventListener('DOMContentLoaded', () => {
  // Login Form
  const loginForm = document.getElementById('adminLoginForm');
  if (loginForm) loginForm.addEventListener('submit', handleAdminLogin);

  // Logout Button
  const logoutBtn = document.getElementById('btnLogoutAdmin');
  if (logoutBtn) logoutBtn.addEventListener('click', logoutAdmin);

  // Tabs
  document.querySelectorAll('.admin-tab-btn').forEach(btn => {
    btn.addEventListener('click', () => switchTab(btn.dataset.tab));
  });

  // Orders filters
  const statusFilter = document.getElementById('orderStatusFilter');
  if (statusFilter) statusFilter.addEventListener('change', loadOrders);
  const searchInput = document.getElementById('orderSearchInput');
  if (searchInput) searchInput.addEventListener('input', loadOrders);

  // Product Save Form
  const productForm = document.getElementById('productForm');
  if (productForm) productForm.addEventListener('submit', handleSaveProduct);

  // Product Search in Admin Table
  const prodSearch = document.getElementById('adminProductSearch');
  if (prodSearch) {
    prodSearch.addEventListener('input', (e) => {
      const q = e.target.value.toLowerCase().trim();
      const filtered = allAdminProducts.filter(p => p.name.toLowerCase().includes(q) || p.category.toLowerCase().includes(q));
      renderAdminProducts(filtered);
    });
  }

  // Update Status Button in Modal
  const btnSaveStatus = document.getElementById('btnSaveOrderStatus');
  if (btnSaveStatus) btnSaveStatus.addEventListener('click', handleUpdateOrderStatus);

  // Store Settings Form
  const settingsForm = document.getElementById('storeSettingsForm');
  if (settingsForm) settingsForm.addEventListener('submit', handleSaveStoreSettings);

  // Change Password Form
  const passwordForm = document.getElementById('changePasswordForm');
  if (passwordForm) passwordForm.addEventListener('submit', handleChangeAdminPassword);

  // Initialize
  checkAuth();
});
