/**
 * checkout.js
 * Xử lý logic cho trang đặt hàng (order/checkout.html): tải giỏ hàng
 * hiện tại, chọn/thêm địa chỉ giao hàng, chọn phương thức thanh toán,
 * tính toán tóm tắt đơn hàng, và gửi yêu cầu tạo đơn hàng.
 */

import { apiClient, ApiError, formatCurrency, escapeHtml, showToast } from './api_client.js';
import { updateCartBadge } from './layout.js';

let cartData = null;

/**
 * Kiểm tra người dùng đã đăng nhập hay chưa; nếu chưa, chuyển hướng
 * về trang đăng nhập kèm tham số next để quay lại checkout sau khi
 * đăng nhập thành công.
 *
 * @returns {Promise<boolean>} True nếu đã đăng nhập.
 */
async function ensureAuthenticated() {
    try {
        await apiClient.get('/auth/me');
        return true;
    } catch (error) {
        window.location.href = `/login?next=${encodeURIComponent('/checkout')}`;
        return false;
    }
}

/**
 * Dựng một phần tử DOM lựa chọn địa chỉ từ template.
 *
 * @param {object} address - Đối tượng ShippingAddress từ API.
 * @returns {HTMLElement} Phần tử <label> đã điền đầy đủ dữ liệu.
 */
function buildAddressOptionElement(address) {
    const template = document.getElementById('checkout-address-item-template');
    const node = template.content.cloneNode(true);

    const input = node.querySelector('input');
    input.value = address.id;
    input.checked = address.is_default;

    node.querySelector('.checkout-address-recipient').textContent = `${address.recipient_name} - ${address.recipient_phone}`;
    node.querySelector('.checkout-address-phone').textContent = '';
    node.querySelector('.checkout-address-full').textContent = address.full_address;

    if (address.is_default) {
        node.querySelector('.checkout-address-default-badge').classList.remove('hidden');
    }

    return node;
}

/**
 * Tải danh sách địa chỉ giao hàng của người dùng và render vào form.
 */
async function loadAddresses() {
    const listContainer = document.getElementById('checkout-address-list');
    const emptyContainer = document.getElementById('checkout-address-empty');

    try {
        const { data: addresses } = await apiClient.get('/users/me/addresses');

        if (addresses.length === 0) {
            emptyContainer.classList.remove('hidden');
            return;
        }

        listContainer.innerHTML = '';
        addresses.forEach((address) => {
            listContainer.appendChild(buildAddressOptionElement(address));
        });
    } catch (error) {
        showToast('Không thể tải danh sách địa chỉ.', 'danger');
    }
}

/**
 * Dựng một phần tử DOM dòng sản phẩm tóm tắt từ template.
 *
 * @param {object} item - Đối tượng CartItem từ API.
 * @returns {HTMLElement} Phần tử <li> đã điền đầy đủ dữ liệu.
 */
function buildSummaryItemElement(item) {
    const template = document.getElementById('checkout-summary-item-template');
    const node = template.content.cloneNode(true);

    const image = node.querySelector('.checkout-summary-item-image');
    image.src = item.product_image || '/static/images/placeholder-product.png';
    image.alt = item.product_name || '';

    node.querySelector('.checkout-summary-item-name').textContent = item.product_name;
    node.querySelector('.checkout-summary-item-qty').textContent = `x${item.quantity}`;
    node.querySelector('.checkout-summary-item-price').textContent = formatCurrency(item.line_total);

    return node;
}

/**
 * Ngưỡng miễn phí vận chuyển và phí vận chuyển tiêu chuẩn, phải khớp
 * với giá trị đã định nghĩa tại OrderService (FREE_SHIPPING_THRESHOLD,
 * STANDARD_SHIPPING_FEE) để hiển thị ước tính chính xác cho người
 * dùng trước khi đặt hàng. Giá trị cuối cùng luôn được backend tính
 * lại chính thức khi tạo đơn hàng.
 */
const FREE_SHIPPING_THRESHOLD = 2000000;
const STANDARD_SHIPPING_FEE = 30000;
const DISCOUNT_THRESHOLD = 5000000;
const DISCOUNT_AMOUNT = 200000;

/**
 * Tính toán và render tóm tắt tài chính đơn hàng (tạm tính, phí vận
 * chuyển ước tính, giảm giá ước tính, tổng cộng).
 */
function renderFinancialSummary() {
    const subtotal = cartData.total_amount;
    const shippingFee = subtotal >= FREE_SHIPPING_THRESHOLD ? 0 : STANDARD_SHIPPING_FEE;
    const discount = subtotal >= DISCOUNT_THRESHOLD ? DISCOUNT_AMOUNT : 0;
    const total = subtotal + shippingFee - discount;

    document.getElementById('checkout-subtotal').textContent = formatCurrency(subtotal);
    document.getElementById('checkout-shipping-fee').textContent = formatCurrency(shippingFee);
    document.getElementById('checkout-discount').textContent = `-${formatCurrency(discount)}`;
    document.getElementById('checkout-total').textContent = formatCurrency(total);
}

/**
 * Tải giỏ hàng hiện tại, render danh sách sản phẩm tóm tắt và tính
 * toán tài chính. Nếu giỏ hàng trống, chuyển hướng về trang giỏ hàng.
 */
async function loadCartSummary() {
    try {
        const { data } = await apiClient.get('/cart');
        cartData = data;

        if (cartData.items.length === 0) {
            window.location.href = '/cart';
            return;
        }

        const listContainer = document.getElementById('checkout-summary-item-list');
        listContainer.innerHTML = '';
        cartData.items.forEach((item) => {
            listContainer.appendChild(buildSummaryItemElement(item));
        });

        renderFinancialSummary();
    } catch (error) {
        showToast('Không thể tải giỏ hàng.', 'danger');
    }
}

/**
 * Gắn sự kiện mở/đóng modal thêm địa chỉ mới.
 */
function bindAddressModalEvents() {
    const modal = document.getElementById('add-address-modal');
    const openBtn = document.getElementById('add-new-address-btn');
    const closeBtn = document.getElementById('add-address-modal-close');
    const overlay = document.getElementById('add-address-modal-overlay');

    const openModal = () => modal.classList.remove('hidden');
    const closeModal = () => modal.classList.add('hidden');

    openBtn.addEventListener('click', openModal);
    closeBtn.addEventListener('click', closeModal);
    overlay.addEventListener('click', closeModal);

    const form = document.getElementById('add-address-form');
    const errorAlert = document.getElementById('add-address-error-alert');

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        errorAlert.classList.add('hidden');

        const formData = new FormData(form);

        try {
            await apiClient.post('/users/me/addresses', {
                recipient_name: formData.get('recipient_name'),
                recipient_phone: formData.get('recipient_phone'),
                province: formData.get('province'),
                district: formData.get('district'),
                ward: formData.get('ward'),
                detail_address: formData.get('detail_address'),
                is_default: formData.get('is_default') === 'on',
            });

            showToast('Thêm địa chỉ thành công!', 'success');
            form.reset();
            closeModal();

            document.getElementById('checkout-address-empty').classList.add('hidden');
            await loadAddresses();
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể thêm địa chỉ.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
        }
    });
}

/**
 * Gắn sự kiện cho nút "Đặt hàng".
 */
function bindPlaceOrderButton() {
    const placeOrderBtn = document.getElementById('place-order-btn');
    const errorAlert = document.getElementById('checkout-error-alert');

    placeOrderBtn.addEventListener('click', async () => {
        errorAlert.classList.add('hidden');

        const selectedAddressInput = document.querySelector('input[name="shipping_address_id"]:checked');

        if (!selectedAddressInput) {
            errorAlert.textContent = 'Vui lòng chọn địa chỉ giao hàng.';
            errorAlert.classList.remove('hidden');
            return;
        }

        const paymentMethod = document.querySelector('input[name="payment_method"]:checked').value;
        const note = document.getElementById('checkout-note').value.trim();

        placeOrderBtn.disabled = true;
        placeOrderBtn.textContent = 'Đang xử lý...';

        try {
            const { data: order } = await apiClient.post('/orders', {
                shipping_address_id: Number(selectedAddressInput.value),
                payment_method: paymentMethod,
                note: note || null,
            });

            updateCartBadge(0);
            window.location.href = `/orders/${order.id}`;
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Đặt hàng thất bại. Vui lòng thử lại.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
            placeOrderBtn.disabled = false;
            placeOrderBtn.textContent = 'Đặt hàng';
        }
    });
}

/**
 * Điểm khởi chạy cho trang đặt hàng.
 */
async function initCheckoutPage() {
    const layoutEl = document.getElementById('checkout-layout');

    if (!layoutEl) {
        return;
    }

    const isAuthenticated = await ensureAuthenticated();

    if (!isAuthenticated) {
        return;
    }

    const loadingEl = document.getElementById('checkout-loading');

    await Promise.all([loadAddresses(), loadCartSummary()]);

    loadingEl.classList.add('hidden');
    layoutEl.classList.remove('hidden');

    bindAddressModalEvents();
    bindPlaceOrderButton();
}

document.addEventListener('DOMContentLoaded', initCheckoutPage);