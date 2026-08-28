/**
 * Organic Fresh - Shared Application Script
 * Cart Management, Drawer, Global State, and UI Helpers
 */

const APP_CONFIG = {
  currencySymbol: '₹',
  deliveryFee: 30.00,
  freeDeliveryThreshold: 499.00,
  whatsappNumber: '919876543210',
  storeName: 'Organic Fresh'
};

// =========================================================================
// 1. CONFIG LOADER
// =========================================================================
async function initStoreConfig() {
  try {
    const res = await fetch('/api/config');
    const data = await res.json();
    if (data.success) {
      APP_CONFIG.currencySymbol = data.currency_symbol || '₹';
      APP_CONFIG.deliveryFee = Number(data.delivery_fee) || 30;
      APP_CONFIG.freeDeliveryThreshold = Number(data.free_delivery_threshold) || 499;
      APP_CONFIG.whatsappNumber = data.whatsapp || '919876543210';
      APP_CONFIG.storeName = data.store_name || 'Organic Fresh';

      // Update currency symbols in DOM where marked
      document.querySelectorAll('.currency-symbol').forEach(el => {
        el.textContent = APP_CONFIG.currencySymbol;
      });
      document.querySelectorAll('.free-threshold-text').forEach(el => {
        el.textContent = `${APP_CONFIG.currencySymbol}${APP_CONFIG.freeDeliveryThreshold}`;
      });
    }
  } catch (err) {
    console.warn("Could not fetch remote config, using defaults", err);
  }
}

// =========================================================================
// 2. SHOPPING CART SYSTEM (LocalStorage)
// =========================================================================
const CART_STORAGE_KEY = 'organic_fresh_cart_v1';

function getCart() {
  try {
    const cartJson = localStorage.getItem(CART_STORAGE_KEY);
    return cartJson ? JSON.parse(cartJson) : [];
  } catch (e) {
    console.error("Failed to parse cart JSON", e);
    return [];
  }
}

function saveCart(cart) {
  localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(cart));
  updateCartUI();
}

function addToCart(product, quantity = 1) {
  const qty = parseInt(quantity, 10);
  if (isNaN(qty) || qty <= 0) return;

  const cart = getCart();
  const existingIndex = cart.findIndex(item => item.id === product.id);

  if (existingIndex > -1) {
    cart[existingIndex].quantity += qty;
  } else {
    cart.push({
      id: product.id,
      name: product.name,
      price: parseFloat(product.price),
      unit: product.unit || '1 kg',
      image_url: product.image_url || '',
      quantity: qty
    });
  }

  saveCart(cart);
  showToast(`Added ${qty} × ${product.name} to cart! 🛒`);
  openCartDrawer();
}

function updateCartQuantity(productId, newQty) {
  const qty = parseInt(newQty, 10);
  let cart = getCart();

  if (qty <= 0) {
    removeFromCart(productId);
    return;
  }

  const item = cart.find(i => i.id === productId);
  if (item) {
    item.quantity = qty;
    saveCart(cart);
  }
}

function removeFromCart(productId) {
  let cart = getCart();
  const item = cart.find(i => i.id === productId);
  const itemName = item ? item.name : "Item";
  cart = cart.filter(i => i.id !== productId);
  saveCart(cart);
  showToast(`Removed ${itemName} from cart`, 'error');
}

function clearCart() {
  localStorage.removeItem(CART_STORAGE_KEY);
  updateCartUI();
}

function calculateCartTotals() {
  const cart = getCart();
  let subtotal = 0;
  let itemCount = 0;

  cart.forEach(item => {
    subtotal += item.price * item.quantity;
    itemCount += item.quantity;
  });

  const isFreeDelivery = subtotal >= APP_CONFIG.freeDeliveryThreshold || subtotal === 0;
  const deliveryFee = (subtotal > 0 && !isFreeDelivery) ? APP_CONFIG.deliveryFee : 0;
  const grandTotal = subtotal + deliveryFee;
  const freeShippingRemaining = Math.max(0, APP_CONFIG.freeDeliveryThreshold - subtotal);
  const freeShippingPercent = Math.min(100, Math.round((subtotal / APP_CONFIG.freeDeliveryThreshold) * 100));

  return {
    subtotal: Math.round(subtotal * 100) / 100,
    deliveryFee: Math.round(deliveryFee * 100) / 100,
    grandTotal: Math.round(grandTotal * 100) / 100,
    itemCount,
    isFreeDelivery,
    freeShippingRemaining: Math.round(freeShippingRemaining * 100) / 100,
    freeShippingPercent
  };
}

function formatMoney(amount) {
  return `${APP_CONFIG.currencySymbol}${Number(amount).toFixed(2)}`;
}

// =========================================================================
// 3. CART UI & DRAWER SYNC
// =========================================================================
function updateCartUI() {
  const totals = calculateCartTotals();
  const cart = getCart();

  // 1. Update all cart count badges in header
  document.querySelectorAll('.cart-badge').forEach(badge => {
    badge.textContent = totals.itemCount;
    badge.style.display = totals.itemCount > 0 ? 'flex' : 'none';
  });

  // 2. Render Cart Drawer if present
  renderCartDrawer(cart, totals);

  // 3. Trigger Custom Event for dedicated pages (like cart.html or checkout.html)
  window.dispatchEvent(new CustomEvent('cartUpdated', { detail: { cart, totals } }));
}

function renderCartDrawer(cart, totals) {
  const container = document.getElementById('cartDrawerItems');
  const footer = document.getElementById('cartDrawerFooter');
  const progressBar = document.getElementById('drawerFreeShippingBar');
  const shippingText = document.getElementById('drawerShippingText');

  if (!container) return;

  if (cart.length === 0) {
    container.innerHTML = `
      <div class="cart-empty-state">
        <div class="cart-empty-icon">🥬</div>
        <h4 style="font-weight: 700; margin-bottom: 8px;">Your cart is empty</h4>
        <p style="color: var(--text-muted); font-size: 0.9rem; margin-bottom: 20px;">
          Add delicious fresh organic vegetables from our farm!
        </p>
        <a href="products.html" class="btn btn-primary btn-sm" onclick="closeCartDrawer()">Start Shopping</a>
      </div>
    `;
    if (footer) footer.style.display = 'none';
    if (progressBar) progressBar.style.width = '0%';
    if (shippingText) shippingText.textContent = `Add ${formatMoney(APP_CONFIG.freeDeliveryThreshold)} for FREE delivery`;
    return;
  }

  if (footer) footer.style.display = 'block';

  // Free shipping progress
  if (progressBar) progressBar.style.width = `${totals.freeShippingPercent}%`;
  if (shippingText) {
    if (totals.isFreeDelivery) {
      shippingText.innerHTML = `🎉 <strong>Congratulations! You unlocked FREE Delivery!</strong>`;
    } else {
      shippingText.innerHTML = `Add <strong>${formatMoney(totals.freeShippingRemaining)}</strong> more for <strong>FREE Delivery</strong>!`;
    }
  }

  // Render items
  let html = '';
  cart.forEach(item => {
    const lineTotal = item.price * item.quantity;
    html += `
      <div class="cart-item-row">
        <img src="${item.image_url || 'https://images.unsplash.com/photo-1540420773420-3366772f4999?auto=format&fit=crop&w=150&q=80'}" alt="${item.name}" class="cart-item-img">
        <div>
          <div class="cart-item-name">${item.name}</div>
          <div class="cart-item-unit-price">${formatMoney(item.price)} / ${item.unit}</div>
          <div class="qty-control" style="max-width: 95px;">
            <button class="qty-btn" onclick="updateCartQuantity(${item.id}, ${item.quantity - 1})" title="Decrease">-</button>
            <span class="qty-input">${item.quantity}</span>
            <button class="qty-btn" onclick="updateCartQuantity(${item.id}, ${item.quantity + 1})" title="Increase">+</button>
          </div>
        </div>
        <div style="text-align: right;">
          <div class="cart-item-total">${formatMoney(lineTotal)}</div>
          <button class="cart-item-remove" onclick="removeFromCart(${item.id})" title="Remove item">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>
          </button>
        </div>
      </div>
    `;
  });
  container.innerHTML = html;

  // Render summary in drawer footer
  const subtotalEl = document.getElementById('drawerSubtotal');
  const deliveryEl = document.getElementById('drawerDeliveryFee');
  const totalEl = document.getElementById('drawerTotal');

  if (subtotalEl) subtotalEl.textContent = formatMoney(totals.subtotal);
  if (deliveryEl) deliveryEl.textContent = totals.deliveryFee === 0 ? 'FREE' : formatMoney(totals.deliveryFee);
  if (totalEl) totalEl.textContent = formatMoney(totals.grandTotal);
}

function openCartDrawer() {
  const drawer = document.getElementById('cartDrawer');
  const overlay = document.getElementById('cartDrawerOverlay');
  if (drawer && overlay) {
    drawer.classList.add('active');
    overlay.classList.add('active');
    document.body.style.overflow = 'hidden';
  }
}

function closeCartDrawer() {
  const drawer = document.getElementById('cartDrawer');
  const overlay = document.getElementById('cartDrawerOverlay');
  if (drawer && overlay) {
    drawer.classList.remove('active');
    overlay.classList.remove('active');
    document.body.style.overflow = '';
  }
}

// =========================================================================
// 4. TOAST NOTIFICATIONS
// =========================================================================
function showToast(message, type = 'success') {
  let container = document.getElementById('toastContainer');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toastContainer';
    container.className = 'toast-container';
    document.body.appendChild(container);
  }

  const toast = document.createElement('div');
  toast.className = `toast ${type === 'error' ? 'toast-error' : 'toast-success'}`;
  toast.innerHTML = `
    <span>${message}</span>
  `;

  container.appendChild(toast);
  setTimeout(() => {
    toast.style.animation = 'slideIn 0.3s ease reverse forwards';
    setTimeout(() => toast.remove(), 300);
  }, 3000);
}

// =========================================================================
// 5. GLOBAL INITIALIZATION & EVENT LISTENERS
// =========================================================================
document.addEventListener('DOMContentLoaded', () => {
  initStoreConfig();
  updateCartUI();

  // Mobile navigation drawer toggle
  const mobileToggle = document.getElementById('mobileMenuToggle');
  const navMenu = document.getElementById('navMenu');
  if (mobileToggle && navMenu) {
    mobileToggle.addEventListener('click', () => {
      navMenu.classList.toggle('active');
    });
  }

  // Header Cart trigger buttons
  document.querySelectorAll('.trigger-cart-drawer').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      openCartDrawer();
    });
  });

  // Close Drawer elements
  const closeBtn = document.getElementById('closeCartDrawerBtn');
  const overlay = document.getElementById('cartDrawerOverlay');
  if (closeBtn) closeBtn.addEventListener('click', closeCartDrawer);
  if (overlay) overlay.addEventListener('click', closeCartDrawer);

  // Header scroll shadow effect
  const siteHeader = document.querySelector('.site-header');
  if (siteHeader) {
    window.addEventListener('scroll', () => {
      if (window.scrollY > 20) {
        siteHeader.classList.add('scrolled');
      } else {
        siteHeader.classList.remove('scrolled');
      }
    });
  }
});
