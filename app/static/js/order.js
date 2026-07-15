/**
 * order.js
 * Xử lý logic cho 2 trang: order/history.html và order/detail.html.
 * Chỉ một trong các hàm init tương ứng sẽ chạy, tùy vào phần tử nào
 * tồn tại trên trang hiện tại.
 */

import { apiClient, ApiError, formatCurrency, formatDate, escapeHtml, showToast, getLastPathSegment } from './api_client.js';
import { renderPagination } from './product.js';

const STATUS_LABELS = {
    pending: 'Chờ xác nhận',
    confirmed: 'Đã xác nhận',
    shipping: 'Đang giao',
    completed: 'Hoàn thành',
    cancelled: 'Đã hủy',
};

const TIMELINE_STEPS = ['pending', 'confirmed', 'shipping', 'completed'];

let historyCurrentStatus = '';
let historyCurrentPage = 1;

/* ============================================================
   TRANG LỊCH SỬ ĐƠN HÀNG (order/history.html)
   ============================================================ */

/**
 * Dựng một phần tử DOM dòng đơn hàng từ template.
 *
 * @param {object} order - Đối tượng Order từ API.
 * @returns {HTMLElement} Phần tử <li> đã điền đầy đủ dữ liệu.
 */
function buildOrderHistoryItemElement(order) {
    const template = document.getElementById('order-history-item-template');
    const node = template.content.cloneNode(true);

    node.querySelector('.order-history-item-code').textContent = order.order_code;
    node.querySelector('.order-history-item-date').textContent = formatDate(order.created_at);

    const statusBadge = node.querySelector('.order-history-item-status');
    statusBadge.textContent = STATUS_LABELS[order.status] || order.status;
    statusBadge.classList.add(`badge-status-${order.status}`);

    node.querySelector('.order-history-item-total').textContent = formatCurrency(order.total_amount);

    const detailLink = node.querySelector('.order-history-item-detail-link');
    detailLink.href = `/orders/${order.id}`;

    if (order.is_cancellable) {
        const cancelBtn = node.querySelector('.order-history-item-cancel-btn');
        cancelBtn.classList.remove('hidden');
        cancelBtn.dataset.orderId = order.id;
    }

    return node;
}

/**
 * Tải danh sách đơn hàng theo trạng thái và trang hiện tại, render
 * vào danh sách.
 */
async function loadOrderHistory() {
    const listEl = document.getElementById('order-history-list');
    const loadingEl = document.getElementById('order-history-loading');
    const emptyEl = document.getElementById('order-history-empty');
    const paginationEl = document.getElementById('order-history-pagination');

    loadingEl.classList.remove('hidden');
    emptyEl.classList.add('hidden');
    listEl.innerHTML = '';

    try {
        const { data: orders, meta } = await apiClient.get('/orders', {
            status: historyCurrentStatus,
            page: historyCurrentPage,
            per_page: 10,
        });

        loadingEl.classList.add('hidden');

        if (orders.length === 0) {
            emptyEl.classList.remove('hidden');
            return;
        }

        orders.forEach((order) => {
            listEl.appendChild(buildOrderHistoryItemElement(order));
        });

        paginationEl.innerHTML = renderPagination(meta);
        bindHistoryPaginationEvents(paginationEl);
    } catch (error) {
        loadingEl.classList.add('hidden');
        showToast('Không thể tải lịch sử đơn hàng.', 'danger');
    }
}

/**
 * Gắn sự kiện phân trang cho lịch sử đơn hàng.
 *
 * @param {HTMLElement} container - Container chứa nút phân trang.
 */
function bindHistoryPaginationEvents(container) {
    container.addEventListener('click', (event) => {
        const button = event.target.closest('.pagination-btn');

        if (!button || button.disabled) {
            return;
        }

        historyCurrentPage = Number(button.dataset.page);
        loadOrderHistory();
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }, { once: true });
}

/**
 * Gắn sự kiện chuyển tab trạng thái đơn hàng.
 */
function bindHistoryStatusTabs() {
    const tabs = document.querySelectorAll('.order-status-tab');

    tabs.forEach((tab) => {
        tab.addEventListener('click', () => {
            tabs.forEach((t) => {
                t.classList.remove('active');
                t.setAttribute('aria-selected', 'false');
            });

            tab.classList.add('active');
            tab.setAttribute('aria-selected', 'true');

            historyCurrentStatus = tab.dataset.status;
            historyCurrentPage = 1;
            loadOrderHistory();
        });
    });
}

/**
 * Gắn sự kiện ủy quyền cho nút "Hủy đơn hàng" trong danh sách lịch sử.
 */
function bindHistoryCancelEvents() {
    const listEl = document.getElementById('order-history-list');

    listEl.addEventListener('click', async (event) => {
        const cancelBtn = event.target.closest('.order-history-item-cancel-btn');

        if (!cancelBtn) {
            return;
        }

        const confirmed = window.confirm('Bạn có chắc chắn muốn hủy đơn hàng này?');

        if (!confirmed) {
            return;
        }

        try {
            await apiClient.post(`/orders/${cancelBtn.dataset.orderId}/cancel`);
            showToast('Đã hủy đơn hàng thành công.', 'success');
            loadOrderHistory();
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể hủy đơn hàng.';
            showToast(message, 'danger');
        }
    });
}

/**
 * Điểm khởi chạy cho trang lịch sử đơn hàng.
 */
function initOrderHistoryPage() {
    const listEl = document.getElementById('order-history-list');

    if (!listEl) {
        return;
    }

    bindHistoryStatusTabs();
    bindHistoryCancelEvents();
    loadOrderHistory();
}

/* ============================================================
   TRANG CHI TIẾT ĐƠN HÀNG (order/detail.html)
   ============================================================ */

/**
 * Render timeline trạng thái đơn hàng dựa trên trạng thái hiện tại.
 *
 * @param {string} currentStatus - Trạng thái hiện tại của đơn hàng.
 */
function renderStatusTimeline(currentStatus) {
    const container = document.getElementById('order-status-timeline');
    const template = document.getElementById('order-status-timeline-step-template');

    if (currentStatus === 'cancelled') {
        container.innerHTML = `
            <li class="order-status-timeline-step completed">
                <span class="order-status-timeline-dot" style="background-color: var(--color-danger)"></span>
                <span class="order-status-timeline-label">Đơn hàng đã bị hủy</span>
            </li>
        `;
        return;
    }

    const currentIndex = TIMELINE_STEPS.indexOf(currentStatus);

    container.innerHTML = '';

    TIMELINE_STEPS.forEach((step, index) => {
        const node = template.content.cloneNode(true);
        const stepEl = node.querySelector('.order-status-timeline-step');

        stepEl.querySelector('.order-status-timeline-label').textContent = STATUS_LABELS[step];

        if (index < currentIndex) {
            stepEl.classList.add('completed');
        } else if (index === currentIndex) {
            stepEl.classList.add('current');
        }

        container.appendChild(node);
    });
}

/**
 * Dựng một phần tử DOM dòng sản phẩm trong chi tiết đơn hàng.
 *
 * @param {object} item - Đối tượng OrderItem từ API.
 * @returns {HTMLElement} Phần tử <li> đã điền đầy đủ dữ liệu.
 */
function buildOrderDetailProductElement(item) {
    const template = document.getElementById('order-detail-product-item-template');
    const node = template.content.cloneNode(true);

    node.querySelector('.order-detail-product-name').textContent = item.product_name_snapshot;
    node.querySelector('.order-detail-product-qty').textContent = `x${item.quantity}`;
    node.querySelector('.order-detail-product-unit-price').textContent = formatCurrency(item.unit_price);
    node.querySelector('.order-detail-product-line-total').textContent = formatCurrency(item.line_total);

    if (!item.is_reviewed && item.product_slug) {
        const reviewBtn = node.querySelector('.order-detail-product-review-btn');
        reviewBtn.href = `/products/${item.product_slug}#review-form-block`;
        reviewBtn.classList.remove('hidden');
    }

    return node;
}

/**
 * Render thông tin giao hàng vào khối định nghĩa (dl/dt/dd).
 *
 * @param {object} order - Đối tượng Order từ API.
 */
function renderShippingInfo(order) {
    document.getElementById('order-detail-shipping-info').innerHTML = `
        <dt>Người nhận</dt>
        <dd>${escapeHtml(order.recipient_name)}</dd>
        <dt>Số điện thoại</dt>
        <dd>${escapeHtml(order.recipient_phone)}</dd>
        <dt>Địa chỉ</dt>
        <dd>${escapeHtml(order.full_address_snapshot)}</dd>
    `;
}

/**
 * Render thông tin thanh toán vào khối định nghĩa (dl/dt/dd).
 *
 * @param {object} order - Đối tượng Order từ API.
 */
function renderPaymentInfo(order) {
    const paymentLabel = order.payment_method === 'cod' ? 'Thanh toán khi nhận hàng (COD)' : 'Chuyển khoản ngân hàng';

    document.getElementById('order-detail-payment-info').innerHTML = `
        <dt>Phương thức</dt>
        <dd>${paymentLabel}</dd>
        <dt>Mã đơn hàng</dt>
        <dd class="text-mono">${escapeHtml(order.order_code)}</dd>
        <dt>Ngày đặt</dt>
        <dd>${formatDate(order.created_at)}</dd>
    `;
}

/**
 * Tải chi tiết một đơn hàng theo id lấy từ URL và render toàn bộ giao diện.
 */
async function loadOrderDetail() {
    const loadingEl = document.getElementById('order-detail-loading');
    const notFoundEl = document.getElementById('order-detail-not-found');
    const layoutEl = document.getElementById('order-detail-layout');

    const orderId = getLastPathSegment();

    try {
        const { data: order } = await apiClient.get(`/orders/${orderId}`);

        document.getElementById('order-detail-code').textContent = order.order_code;
        document.title = `Đơn hàng ${order.order_code} - Eyewear Shop`;

        const statusBadge = document.getElementById('order-detail-status-badge');
        statusBadge.textContent = STATUS_LABELS[order.status] || order.status;
        statusBadge.classList.add(`badge-status-${order.status}`);

        renderStatusTimeline(order.status);

        const productListEl = document.getElementById('order-detail-product-list');
        productListEl.innerHTML = '';
        order.items.forEach((item) => {
            productListEl.appendChild(buildOrderDetailProductElement(item));
        });

        renderShippingInfo(order);
        renderPaymentInfo(order);

        document.getElementById('order-detail-subtotal').textContent = formatCurrency(order.subtotal_amount);
        document.getElementById('order-detail-shipping-fee').textContent = formatCurrency(order.shipping_fee);
        document.getElementById('order-detail-discount').textContent = `-${formatCurrency(order.discount_amount)}`;
        document.getElementById('order-detail-total').textContent = formatCurrency(order.total_amount);

        if (order.note) {
            document.getElementById('order-detail-note').textContent = order.note;
            document.getElementById('order-detail-note-card').classList.remove('hidden');
        }

        if (order.is_cancellable) {
            const cancelBtn = document.getElementById('order-detail-cancel-btn');
            cancelBtn.classList.remove('hidden');
            cancelBtn.addEventListener('click', () => cancelOrder(order.id));
        }

        loadingEl.classList.add('hidden');
        layoutEl.classList.remove('hidden');
    } catch (error) {
        loadingEl.classList.add('hidden');
        notFoundEl.classList.remove('hidden');
    }
}

/**
 * Hủy đơn hàng hiện tại đang xem, sau khi xác nhận từ người dùng.
 *
 * @param {string} orderId - Id của đơn hàng cần hủy.
 */
async function cancelOrder(orderId) {
    const confirmed = window.confirm('Bạn có chắc chắn muốn hủy đơn hàng này?');

    if (!confirmed) {
        return;
    }

    try {
        await apiClient.post(`/orders/${orderId}/cancel`);
        showToast('Đã hủy đơn hàng thành công.', 'success');
        loadOrderDetail();
    } catch (error) {
        const message = error instanceof ApiError ? error.message : 'Không thể hủy đơn hàng.';
        showToast(message, 'danger');
    }
}

/**
 * Điểm khởi chạy cho trang chi tiết đơn hàng.
 */
function initOrderDetailPage() {
    const layoutEl = document.getElementById('order-detail-layout');

    if (!layoutEl) {
        return;
    }

    loadOrderDetail();
}

/* ============================================================
   ĐIỂM KHỞI CHẠY CHUNG
   ============================================================ */
function initOrderPages() {
    initOrderHistoryPage();
    initOrderDetailPage();
}

document.addEventListener('DOMContentLoaded', initOrderPages);