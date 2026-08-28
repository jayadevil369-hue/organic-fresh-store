/**
 * Organic Fresh - Checkout & WhatsApp Order Engine
 * Form validation, order database submission, WhatsApp redirect, and order receipt
 */

let currentOrderData = null;

function renderCheckoutSummary() {
  const cart = getCart();
  const totals = calculateCartTotals();
  const itemsContainer = document.getElementById('checkoutSummaryItems');
  const subtotalEl = document.getElementById('checkoutSubtotal');
  const deliveryEl = document.getElementById('checkoutDeliveryFee');
  const totalEl = document.getElementById('checkoutTotal');
  const emptyNotice = document.getElementById('checkoutEmptyNotice');
  const formCard = document.getElementById('checkoutFormCard');

  if (!itemsContainer) return;

  if (cart.length === 0) {
    if (emptyNotice) emptyNotice.style.display = 'block';
    if (formCard) formCard.style.opacity = '0.5';
    if (formCard) formCard.style.pointerEvents = 'none';
    itemsContainer.innerHTML = `<p style="color: var(--text-muted); font-size: 0.95rem; text-align: center; padding: 20px;">No items in your cart.</p>`;
    if (subtotalEl) subtotalEl.textContent = formatMoney(0);
    if (deliveryEl) deliveryEl.textContent = formatMoney(0);
    if (totalEl) totalEl.textContent = formatMoney(0);
    return;
  }

  if (emptyNotice) emptyNotice.style.display = 'none';
  if (formCard) formCard.style.opacity = '1';
  if (formCard) formCard.style.pointerEvents = 'all';

  let itemsHtml = '';
  cart.forEach(item => {
    const lineTotal = item.price * item.quantity;
    itemsHtml += `
      <div style="display: flex; justify-content: space-between; align-items: center; padding: 12px 0; border-bottom: 1px solid var(--border-light); font-size: 0.95rem;">
        <div style="display: flex; gap: 12px; align-items: center;">
          <img src="${item.image_url}" alt="${item.name}" style="width: 48px; height: 48px; border-radius: var(--radius-xs); object-fit: cover;">
          <div>
            <div style="font-weight: 700; color: var(--text-main);">${item.name}</div>
            <div style="font-size: 0.82rem; color: var(--text-muted);">${formatMoney(item.price)} × ${item.quantity} (${item.unit})</div>
          </div>
        </div>
        <div style="font-weight: 800; color: var(--primary-dark);">${formatMoney(lineTotal)}</div>
      </div>
    `;
  });

  itemsContainer.innerHTML = itemsHtml;
  if (subtotalEl) subtotalEl.textContent = formatMoney(totals.subtotal);
  if (deliveryEl) deliveryEl.textContent = totals.deliveryFee === 0 ? 'FREE' : formatMoney(totals.deliveryFee);
  if (totalEl) totalEl.textContent = formatMoney(totals.grandTotal);
}

// WhatsApp sync checkbox handler
function setupWhatsAppSync() {
  const phoneInput = document.getElementById('custPhone');
  const whatsappInput = document.getElementById('custWhatsApp');
  const syncCheck = document.getElementById('sameAsPhoneCheck');

  if (!phoneInput || !whatsappInput || !syncCheck) return;

  syncCheck.addEventListener('change', (e) => {
    if (e.target.checked) {
      whatsappInput.value = phoneInput.value;
      whatsappInput.readOnly = true;
      whatsappInput.style.backgroundColor = 'var(--bg-muted)';
    } else {
      whatsappInput.readOnly = false;
      whatsappInput.style.backgroundColor = 'var(--bg-surface)';
    }
  });

  phoneInput.addEventListener('input', () => {
    if (syncCheck.checked) {
      whatsappInput.value = phoneInput.value;
    }
  });
}

// Order Submission Process
async function handlePlaceOrder(e) {
  e.preventDefault();

  const cart = getCart();
  if (cart.length === 0) {
    showToast("Your cart is empty! Please add products first.", "error");
    return;
  }

  const nameInput = document.getElementById('custName');
  const phoneInput = document.getElementById('custPhone');
  const whatsappInput = document.getElementById('custWhatsApp');
  const addressInput = document.getElementById('custAddress');
  const cityInput = document.getElementById('custCity');
  const pincodeInput = document.getElementById('custPincode');
  const notesInput = document.getElementById('custNotes');
  const submitBtn = document.getElementById('btnPlaceOrder');

  const customer_name = nameInput.value.trim();
  const phone = phoneInput.value.trim();
  const whatsapp_number = whatsappInput.value.trim() || phone;
  const address = addressInput.value.trim();
  const city = cityInput.value.trim();
  const pincode = pincodeInput.value.trim();
  const notes = notesInput ? notesInput.value.trim() : '';

  // 1. Validation
  if (!customer_name) {
    showToast("Please enter your full name", "error");
    nameInput.focus();
    return;
  }
  if (!phone || phone.length < 10) {
    showToast("Please enter a valid 10-digit mobile number", "error");
    phoneInput.focus();
    return;
  }
  if (!address || address.length < 5) {
    showToast("Please enter your complete delivery street address", "error");
    addressInput.focus();
    return;
  }
  if (!city) {
    showToast("Please enter your delivery city", "error");
    cityInput.focus();
    return;
  }
  if (!pincode || pincode.length < 5) {
    showToast("Please enter a valid pincode", "error");
    pincodeInput.focus();
    return;
  }

  // Disable button & show spinner
  const originalBtnText = submitBtn.innerHTML;
  submitBtn.disabled = true;
  submitBtn.innerHTML = `
    <svg style="animation: spin 1s linear infinite; width: 20px; height: 20px; margin-right: 8px;" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><path d="M12 2a10 10 0 0 1 10 10"></path></svg>
    Placing Order...
  `;

  try {
    const payload = {
      customer_name,
      phone,
      whatsapp_number,
      address,
      city,
      pincode,
      notes,
      items: cart.map(item => ({
        product_id: item.id,
        name: item.name,
        price: item.price,
        unit: item.unit,
        quantity: item.quantity
      }))
    };

    const response = await fetch('/api/orders', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    const result = await response.json();

    if (result.success) {
      currentOrderData = result;
      
      // Clear Cart
      clearCart();

      // Show Success Modal
      showOrderSuccessModal(result);

      // Open WhatsApp in new tab automatically
      if (result.whatsapp_url) {
        setTimeout(() => {
          window.open(result.whatsapp_url, '_blank');
        }, 600);
      }
    } else {
      showToast(result.error || "Failed to place order. Please try again.", "error");
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalBtnText;
    }
  } catch (err) {
    console.error("Order submission error", err);
    showToast("Network error. Please check your connection and try again.", "error");
    submitBtn.disabled = false;
    submitBtn.innerHTML = originalBtnText;
  }
}

function showOrderSuccessModal(orderData) {
  const modal = document.getElementById('orderSuccessModal');
  if (!modal) return;

  document.getElementById('successOrderNumber').textContent = orderData.order_number;
  document.getElementById('successTotalAmount').textContent = formatMoney(orderData.total_amount);
  
  const waBtn = document.getElementById('btnOpenWhatsAppSuccess');
  if (waBtn && orderData.whatsapp_url) {
    waBtn.href = orderData.whatsapp_url;
  }

  modal.classList.add('active');
}

document.addEventListener('DOMContentLoaded', () => {
  renderCheckoutSummary();
  setupWhatsAppSync();

  const checkoutForm = document.getElementById('checkoutForm');
  if (checkoutForm) {
    checkoutForm.addEventListener('submit', handlePlaceOrder);
  }

  window.addEventListener('cartUpdated', () => {
    renderCheckoutSummary();
  });
});
