/**
 * Organic Fresh - Products Catalog & Featured Loader
 * Dynamic product rendering, live filters, search, and quantity management
 */

let allProductsList = [];
let currentCategory = 'all';
let currentSearchQuery = '';
let currentSortOption = 'default';

// Local quantity tracker for cards before adding to cart: productId -> qty
const cardQuantities = {};

async function fetchProducts(options = {}) {
  try {
    let url = '/api/products';
    const params = new URLSearchParams();
    if (options.category && options.category !== 'all') {
      params.append('category', options.category);
    }
    if (options.search) {
      params.append('search', options.search);
    }
    if (options.featured) {
      params.append('featured', '1');
    }

    const queryString = params.toString();
    if (queryString) url += `?${queryString}`;

    const res = await fetch(url);
    const data = await res.json();
    if (data.success) {
      return data.products;
    }
    return [];
  } catch (err) {
    console.error("Failed to load products from API", err);
    return [];
  }
}

function renderProductCard(product) {
  const qty = cardQuantities[product.id] || 1;
  const isFeaturedBadge = product.is_featured ? `<span class="badge-featured">⭐ Popular</span>` : '';

  return `
    <div class="product-card" data-id="${product.id}" data-category="${product.category}">
      <div class="product-image-container">
        <img src="${product.image_url}" alt="${product.name}" class="product-image" loading="lazy" onerror="this.src='https://images.unsplash.com/photo-1540420773420-3366772f4999?auto=format&fit=crop&w=600&q=80'">
        <div class="product-badges">
          <span class="badge-organic">100% Organic</span>
          ${isFeaturedBadge}
        </div>
      </div>
      <div class="product-body">
        <div class="product-category">${product.category}</div>
        <h3 class="product-title">${product.name}</h3>
        <p class="product-desc">${product.description}</p>
        
        <div class="product-meta">
          <div class="product-price-wrapper">
            <span class="product-price">${formatMoney(product.price)}</span>
            <span class="product-unit">/ ${product.unit}</span>
          </div>
        </div>

        <div class="product-actions">
          <div class="qty-control">
            <button class="qty-btn" onclick="changeCardQty(${product.id}, -1)" aria-label="Decrease quantity">-</button>
            <span class="qty-input" id="qty-display-${product.id}">${qty}</span>
            <button class="qty-btn" onclick="changeCardQty(${product.id}, 1)" aria-label="Increase quantity">+</button>
          </div>
          <button class="btn-add-cart" onclick="handleAddProductToCart(${product.id})">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="9" cy="21" r="1"></circle><circle cx="20" cy="21" r="1"></circle><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"></path></svg>
            Add
          </button>
        </div>
      </div>
    </div>
  `;
}

function changeCardQty(productId, delta) {
  const current = cardQuantities[productId] || 1;
  const newQty = Math.max(1, current + delta);
  cardQuantities[productId] = newQty;
  const display = document.getElementById(`qty-display-${productId}`);
  if (display) display.textContent = newQty;
}

function handleAddProductToCart(productId) {
  const product = allProductsList.find(p => p.id === productId);
  if (!product) return;
  const qty = cardQuantities[productId] || 1;
  addToCart(product, qty);
  // Reset card quantity back to 1
  cardQuantities[productId] = 1;
  const display = document.getElementById(`qty-display-${productId}`);
  if (display) display.textContent = 1;
}

// Filter and sort products on client side
function filterAndSortProducts() {
  let list = [...allProductsList];

  // Category filter
  if (currentCategory && currentCategory !== 'all') {
    list = list.filter(p => p.category.toLowerCase() === currentCategory.toLowerCase());
  }

  // Search filter
  if (currentSearchQuery.trim()) {
    const q = currentSearchQuery.toLowerCase().trim();
    list = list.filter(p => p.name.toLowerCase().includes(q) || p.description.toLowerCase().includes(q));
  }

  // Sort
  if (currentSortOption === 'price-low') {
    list.sort((a, b) => a.price - b.price);
  } else if (currentSortOption === 'price-high') {
    list.sort((a, b) => b.price - a.price);
  } else if (currentSortOption === 'name-az') {
    list.sort((a, b) => a.name.localeCompare(b.name));
  }

  return list;
}

function displayProducts(containerId = 'productsGrid') {
  const container = document.getElementById(containerId);
  if (!container) return;

  const filtered = filterAndSortProducts();

  if (filtered.length === 0) {
    container.innerHTML = `
      <div style="grid-column: 1 / -1; text-align: center; padding: 60px 20px; background: white; border-radius: var(--radius-md); border: 1px solid var(--border-light);">
        <div style="font-size: 3rem; margin-bottom: 12px;">🥦</div>
        <h3 style="font-size: 1.3rem; font-weight: 700; margin-bottom: 6px;">No vegetables found</h3>
        <p style="color: var(--text-muted); font-size: 0.95rem;">Try changing your search term or category filter.</p>
      </div>
    `;
    return;
  }

  container.innerHTML = filtered.map(renderProductCard).join('');
}

// Initializer for Homepage (Featured Vegetables)
async function initFeaturedProducts() {
  const container = document.getElementById('featuredProductsGrid');
  if (!container) return;

  container.innerHTML = `<div style="grid-column: 1 / -1; text-align: center; padding: 40px;">Loading farm fresh vegetables...</div>`;
  const products = await fetchProducts({ featured: true });
  allProductsList = products;

  if (products.length === 0) {
    // If no featured flag, fetch all products
    allProductsList = await fetchProducts();
  }
  displayProducts('featuredProductsGrid');
}

// Initializer for Products Catalog Page
async function initProductsPage() {
  const container = document.getElementById('productsGrid');
  if (!container) return;

  container.innerHTML = `<div style="grid-column: 1 / -1; text-align: center; padding: 40px;">Harvesting catalog from organic farms...</div>`;
  allProductsList = await fetchProducts();
  displayProducts('productsGrid');

  // Category filter tabs
  document.querySelectorAll('.category-tab').forEach(tab => {
    tab.addEventListener('click', (e) => {
      e.preventDefault();
      document.querySelectorAll('.category-tab').forEach(t => t.classList.remove('active'));
      tab.classList.add('active');
      currentCategory = tab.dataset.category || 'all';
      displayProducts('productsGrid');
    });
  });

  // Search input
  const searchInput = document.getElementById('productSearchInput');
  if (searchInput) {
    searchInput.addEventListener('input', (e) => {
      currentSearchQuery = e.target.value;
      displayProducts('productsGrid');
    });
  }

  // Sort selector
  const sortSelect = document.getElementById('productSortSelect');
  if (sortSelect) {
    sortSelect.addEventListener('change', (e) => {
      currentSortOption = e.target.value;
      displayProducts('productsGrid');
    });
  }
}

document.addEventListener('DOMContentLoaded', () => {
  initFeaturedProducts();
  initProductsPage();
});
