/**
 * cart.js
 * Xử lý logic cho trang giỏ hàng (cart/cart.html): hiển thị danh sách
 * sản phẩm, cập nhật số lượng, xóa sản phẩm, làm trống giỏ hàng, và
 * tính toán lại tổng tiền theo thời gian thực.
 */

import { apiClient, ApiError, formatCurrency, escapeHtml, showToast } from './api_client.js';
import { updateCartBadge } from './layout.js';

/**
 * Dựng một phần tử DOM dòng sản phẩm trong giỏ hàng từ template.
 *
 * @param {object} item - Đối tượng CartItem từ API.
 * @returns {HTMLElement} Phần tử <li> đã điền đầy đủ dữ liệu.
 */
function buildCartItemElement(item) {
    const template = document.getElementById('cart-item-template');
    const node = template.content.cloneNode(true);
    const listItem = node.querySelector('.cart-item');

    listItem.dataset.cartItemId = item.id;
    listItem.dataset.productId = item.product_id;

    const image = node.querySelector('.cart-item-image');
    image.src = item.product_image || '/static/images/placeholder-product.png';
    image.alt = item.product_name || '';

    const nameLink = node.querySelector('.cart-item-name');
    nameLink.textContent = item.product_name;
    nameLink.href = `/products/${item.product_slug}`;

    node.querySelector('.cart-item-unit-price').textContent = formatCurrency(item.unit_price);

    const quantityInput = node.querySelector('.cart-item-quantity-input');
    quantityInput.value = item.quantity;

    node.querySelector('.cart-item-line-total').textContent = formatCurrency(item.line_total);

    return listItem;
}

/**
 * Cập nhật toàn bộ số liệu tóm tắt (số lượng sản phẩm, tạm tính, tổng
 * cộng) trên panel tóm tắt đơn hàng.
 *
 * @param {object} cartData - Dữ liệu giỏ hàng đầy đủ từ API.
 */
function renderSummary(cartData) {
    document.getElementById('cart-item-count').textContent = cartData.items.length;
    document.getElementById('cart-summary-quantity').textContent = cartData.total_quantity;
    document.getElementById('cart-summary-subtotal').textContent = formatCurrency(cartData.total_amount);
    document.getElementById('cart-summary-total').textContent = formatCurrency(cartData.total_amount);
}

/**
 * Tải dữ liệu giỏ hàng từ API và render toàn bộ giao diện (danh sách
 * sản phẩm, tóm tắt, hoặc trạng thái trống).
 */
async function loadCart() {
    const loadingEl = document.getElementById('cart-loading');
    const emptyStateEl = document.getElementById('cart-empty-state');
    const layoutEl = document.getElementById('cart-layout');
    const listEl = document.getElementById('cart-item-list');

    loadingEl.classList.remove('hidden');
    emptyStateEl.classList.add('hidden');
    layoutEl.classList.add('hidden');

    try {
        const { data: cartData } = await apiClient.get('/cart');

        loadingEl.classList.add('hidden');

        if (cartData.items.length === 0) {
            emptyStateEl.classList.remove('hidden');
            updateCartBadge(0);
            return;
        }

        listEl.innerHTML = '';
        cartData.items.forEach((item) => {
            listEl.appendChild(buildCartItemElement(item));
        });

        renderSummary(cartData);
        layoutEl.classList.remove('hidden');

        updateCartBadge(cartData.total_quantity);
    } catch (error) {
        loadingEl.classList.add('hidden');
        showToast('Không thể tải giỏ hàng. Vui lòng thử lại.', 'danger');
    }
}

/**
 * Cập nhật số lượng của một dòng sản phẩm trong giỏ hàng.
 *
 * @param {string} cartItemId - Id của dòng sản phẩm cần cập nhật.
 * @param {number} newQuantity - Số lượng mới.
 */
async function updateItemQuantity(cartItemId, newQuantity) {
    try {
        await apiClient.put(`/cart/items/${cartItemId}`, { quantity: newQuantity });
        await loadCart();
    } catch (error) {
        const message = error instanceof ApiError ? error.message : 'Không thể cập nhật số lượng.';
        showToast(message, 'danger');
        await loadCart();
    }
}

/**
 * Xóa một dòng sản phẩm khỏi giỏ hàng.
 *
 * @param {string} cartItemId - Id của dòng sản phẩm cần xóa.
 */
async function removeItem(cartItemId) {
    try {
        await apiClient.delete(`/cart/items/${cartItemId}`);
        showToast('Đã xóa sản phẩm khỏi giỏ hàng.', 'success');
        await loadCart();
    } catch (error) {
        const message = error instanceof ApiError ? error.message : 'Không thể xóa sản phẩm.';
        showToast(message, 'danger');
    }
}

/**
 * Gắn sự kiện ủy quyền (event delegation) cho toàn bộ danh sách sản
 * phẩm trong giỏ hàng — xử lý tăng/giảm số lượng, nhập trực tiếp, và
 * xóa sản phẩm.
 */
function bindCartItemListEvents() {
    const listEl = document.getElementById('cart-item-list');

    listEl.addEventListener('click', (event) => {
        const cartItem = event.target.closest('.cart-item');

        if (!cartItem) {
            return;
        }

        const cartItemId = cartItem.dataset.cartItemId;
        const quantityInput = cartItem.querySelector('.cart-item-quantity-input');

        if (event.target.closest('.cart-item-increase-btn')) {
            const newQuantity = Math.min(20, Number(quantityInput.value) + 1);
            updateItemQuantity(cartItemId, newQuantity);
        } else if (event.target.closest('.cart-item-decrease-btn')) {
            const newQuantity = Math.max(1, Number(quantityInput.value) - 1);
            updateItemQuantity(cartItemId, newQuantity);
        } else if (event.target.closest('.cart-item-remove-btn')) {
            removeItem(cartItemId);
        }
    });

    listEl.addEventListener('change', (event) => {
        if (!event.target.classList.contains('cart-item-quantity-input')) {
            return;
        }

        const cartItem = event.target.closest('.cart-item');
        const cartItemId = cartItem.dataset.cartItemId;
        const newQuantity = Math.max(1, Math.min(20, Number(event.target.value) || 1));

        updateItemQuantity(cartItemId, newQuantity);
    });
}

/**
 * Gắn sự kiện cho nút "Xóa toàn bộ giỏ hàng".
 */
function bindClearCartButton() {
    const clearBtn = document.getElementById('clear-cart-btn');

    if (!clearBtn) {
        return;
    }

    clearBtn.addEventListener('click', async () => {
        const confirmed = window.confirm('Bạn có chắc chắn muốn xóa toàn bộ giỏ hàng?');

        if (!confirmed) {
            return;
        }

        try {
            await apiClient.delete('/cart');
            showToast('Đã làm trống giỏ hàng.', 'success');
            await loadCart();
        } catch (error) {
            showToast('Không thể làm trống giỏ hàng.', 'danger');
        }
    });
}

/**
 * Điểm khởi chạy cho trang giỏ hàng.
 */
function initCartPage() {
    const layoutEl = document.getElementById('cart-layout');

    if (!layoutEl) {
        return;
    }

    bindCartItemListEvents();
    bindClearCartButton();
    loadCart();
}

document.addEventListener('DOMContentLoaded', initCartPage);