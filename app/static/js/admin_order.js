/**
 * admin_order.js
 * Xử lý logic cho trang quản lý đơn hàng (admin/order_manage.html):
 * lọc theo trạng thái/khoảng ngày, xem chi tiết đơn hàng qua modal,
 * và cập nhật trạng thái đơn hàng theo đúng luồng chuyển trạng thái
 * hợp lệ đã định nghĩa ở OrderService.
 */

import { apiClient, ApiError, formatCurrency, formatDateTime, escapeHtml } from './api_client.js';
import { renderPagination } from './product.js';

let currentPage = 1;
let currentOrderId = null;

const STATUS_LABELS = {
    pending: 'Chờ xác nhận',
    confirmed: 'Đã xác nhận',
    shipping: 'Đang giao',
    completed: 'Hoàn thành',
    cancelled: 'Đã hủy',
};

const PAYMENT_LABELS = {
    cod: 'COD',
    bank_transfer: 'Chuyển khoản',
};

/**
 * Sơ đồ chuyển trạng thái hợp lệ, phải khớp với
 * ALLOWED_STATUS_TRANSITIONS đã định nghĩa tại Order Model, dùng để
 * giới hạn các lựa chọn hợp lệ trong dropdown cập nhật trạng thái
 * ngay tại giao diện, tránh gửi yêu cầu chắc chắn bị backend từ chối.
 */
const ALLOWED_STATUS_TRANSITIONS = {
    pending: ['pending', 'confirmed', 'cancelled'],
    confirmed: ['confirmed', 'shipping', 'cancelled'],
    shipping: ['shipping', 'completed', 'cancelled'],
    completed: ['completed'],
    cancelled: ['cancelled'],
};

/* ============================================================
   BẢNG DANH SÁCH ĐƠN HÀNG
   ============================================================ */

/**
 * Dựng một phần tử DOM dòng đơn hàng trong bảng quản trị từ template.
 *
 * @param {object} order - Đối tượng Order từ API.
 * @returns {HTMLElement} Phần tử <tr> đã điền đầy đủ dữ liệu.
 */
function buildOrderRowElement(order) {
    const template = document.getElementById('admin-order-row-template');
    const node = template.content.cloneNode(true);

    const row = node.querySelector('tr');
    row.dataset.orderId = order.id;

    node.querySelector('.admin-order-code').textContent = order.order_code;
    node.querySelector('.admin-order-customer').textContent = order.recipient_name;
    node.querySelector('.admin-order-date').textContent = formatDateTime(order.created_at);
    node.querySelector('.admin-order-total').textContent = formatCurrency(order.total_amount);
    node.querySelector('.admin-order-payment-method').textContent = PAYMENT_LABELS[order.payment_method] || order.payment_method;

    const statusBadge = node.querySelector('.admin-order-status');
    statusBadge.textContent = STATUS_LABELS[order.status] || order.status;
    statusBadge.classList.add(`badge-status-${order.status}`);

    return node;
}

/**
 * Tải danh sách đơn hàng theo bộ lọc và trang hiện tại.
 */
async function loadOrders() {
    const tbody = document.getElementById('admin-order-tbody');
    const loadingEl = document.getElementById('admin-order-loading');
    const emptyEl = document.getElementById('admin-order-empty');
    const paginationEl = document.getElementById('admin-order-pagination');

    loadingEl.classList.remove('hidden');
    emptyEl.classList.add('hidden');
    tbody.innerHTML = '';

    const statusFilter = document.getElementById('admin-order-status-filter').value;
    const startDate = document.getElementById('admin-order-start-date').value;
    const endDate = document.getElementById('admin-order-end-date').value;

    try {
        const { data: orders, meta } = await apiClient.get('/admin/orders', {
            status: statusFilter,
            start_date: startDate ? `${startDate}T00:00:00` : '',
            end_date: endDate ? `${endDate}T23:59:59` : '',
            page: currentPage,
            per_page: 15,
        });

        loadingEl.classList.add('hidden');

        if (orders.length === 0) {
            emptyEl.classList.remove('hidden');
            return;
        }

        orders.forEach((order) => {
            tbody.appendChild(buildOrderRowElement(order));
        });

        paginationEl.innerHTML = renderPagination(meta);
        bindPaginationEvents(paginationEl);
    } catch (error) {
        loadingEl.classList.add('hidden');
        tbody.innerHTML = '<tr><td colspan="7" class="text-muted text-center">Không thể tải danh sách đơn hàng.</td></tr>';
    }
}

/**
 * Gắn sự kiện phân trang cho bảng đơn hàng.
 *
 * @param {HTMLElement} container - Container chứa nút phân trang.
 */
function bindPaginationEvents(container) {
    container.addEventListener('click', (event) => {
        const button = event.target.closest('.pagination-btn');

        if (!button || button.disabled) {
            return;
        }

        currentPage = Number(button.dataset.page);
        loadOrders();
    }, { once: true });
}

/**
 * Gắn sự kiện cho thanh lọc (trạng thái, khoảng ngày).
 */
function bindFilterEvents() {
    document.getElementById('admin-order-filter-btn').addEventListener('click', () => {
        currentPage = 1;
        loadOrders();
    });
}

/* ============================================================
   MODAL CHI TIẾT ĐƠN HÀNG
   ============================================================ */

/**
 * Cập nhật dropdown trạng thái để chỉ hiển thị các lựa chọn hợp lệ
 * tiếp theo dựa trên trạng thái hiện tại của đơn hàng.
 *
 * @param {string} currentStatus - Trạng thái hiện tại của đơn hàng.
 */
function updateStatusSelectOptions(currentStatus) {
    const select = document.getElementById('order-status-update-select');
    const allowedStatuses = ALLOWED_STATUS_TRANSITIONS[currentStatus] || [currentStatus];

    Array.from(select.options).forEach((option) => {
        option.disabled = !allowedStatuses.includes(option.value);
    });

    select.value = currentStatus;
}

/**
 * Mở modal chi tiết đơn hàng và nạp toàn bộ dữ liệu.
 *
 * @param {string} orderId - Id của đơn hàng cần xem.
 */
async function openOrderDetailModal(orderId) {
    currentOrderId = orderId;

    const modal = document.getElementById('order-detail-modal');
    modal.classList.remove('hidden');

    document.getElementById('order-status-update-error-alert').classList.add('hidden');

    try {
        const { data: order } = await apiClient.get(`/admin/orders/${orderId}`);

        document.getElementById('order-detail-modal-title').textContent = `Chi tiết đơn hàng ${order.order_code}`;

        document.getElementById('admin-order-detail-shipping-info').innerHTML = `
            <dt>Người nhận</dt>
            <dd>${escapeHtml(order.recipient_name)}</dd>
            <dt>Số điện thoại</dt>
            <dd>${escapeHtml(order.recipient_phone)}</dd>
            <dt>Địa chỉ</dt>
            <dd>${escapeHtml(order.full_address_snapshot)}</dd>
            ${order.note ? `<dt>Ghi chú</dt><dd>${escapeHtml(order.note)}</dd>` : ''}
        `;

        document.getElementById('admin-order-detail-items-tbody').innerHTML = order.items
            .map((item) => `
                <tr>
                    <td>${escapeHtml(item.product_name_snapshot)}</td>
                    <td>${item.quantity}</td>
                    <td class="text-mono">${formatCurrency(item.unit_price)}</td>
                    <td class="text-mono">${formatCurrency(item.line_total)}</td>
                </tr>
            `)
            .join('');

        document.getElementById('admin-order-detail-totals').innerHTML = `
            <div class="flex-between"><span class="text-muted">Tạm tính</span><span class="text-mono">${formatCurrency(order.subtotal_amount)}</span></div>
            <div class="flex-between"><span class="text-muted">Phí vận chuyển</span><span class="text-mono">${formatCurrency(order.shipping_fee)}</span></div>
            <div class="flex-between"><span class="text-muted">Giảm giá</span><span class="text-mono">-${formatCurrency(order.discount_amount)}</span></div>
            <div class="flex-between checkout-summary-total"><span>Tổng cộng</span><span class="text-mono">${formatCurrency(order.total_amount)}</span></div>
        `;

        updateStatusSelectOptions(order.status);
    } catch (error) {
        modal.classList.add('hidden');
        window.alert('Không thể tải chi tiết đơn hàng.');
    }
}

/**
 * Gắn sự kiện cho modal chi tiết đơn hàng (đóng modal, cập nhật trạng thái).
 */
function bindOrderDetailModalEvents() {
    const modal = document.getElementById('order-detail-modal');
    const closeBtn = document.getElementById('order-detail-modal-close');
    const overlay = document.getElementById('order-detail-modal-overlay');
    const updateBtn = document.getElementById('order-status-update-btn');
    const errorAlert = document.getElementById('order-status-update-error-alert');

    const closeModal = () => modal.classList.add('hidden');

    closeBtn.addEventListener('click', closeModal);
    overlay.addEventListener('click', closeModal);

    updateBtn.addEventListener('click', async () => {
        errorAlert.classList.add('hidden');

        const newStatus = document.getElementById('order-status-update-select').value;

        updateBtn.disabled = true;

        try {
            await apiClient.put(`/admin/orders/${currentOrderId}/status`, { status: newStatus });
            closeModal();
            loadOrders();
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể cập nhật trạng thái đơn hàng.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
        } finally {
            updateBtn.disabled = false;
        }
    });
}

/**
 * Gắn sự kiện ủy quyền cho bảng đơn hàng (mở modal chi tiết).
 */
function bindTableActionEvents() {
    const tbody = document.getElementById('admin-order-tbody');

    tbody.addEventListener('click', (event) => {
        const viewBtn = event.target.closest('.admin-order-view-btn');

        if (!viewBtn) {
            return;
        }

        const row = event.target.closest('tr');
        openOrderDetailModal(row.dataset.orderId);
    });
}

/**
 * Điểm khởi chạy cho trang quản lý đơn hàng.
 */
function initAdminOrderPage() {
    const tbody = document.getElementById('admin-order-tbody');

    if (!tbody) {
        return;
    }

    bindFilterEvents();
    bindOrderDetailModalEvents();
    bindTableActionEvents();
    loadOrders();
}

document.addEventListener('DOMContentLoaded', initAdminOrderPage);