/**
 * admin_dashboard.js
 * Xử lý logic cho trang Dashboard quản trị (admin/dashboard.html):
 * tải số liệu thống kê tổng quan, biểu đồ tỷ lệ trạng thái đơn hàng,
 * sản phẩm bán chạy, và bảng đơn hàng gần đây.
 */

import { apiClient, formatCurrency, formatDateTime, escapeHtml } from './api_client.js';

const STATUS_LABELS = {
    pending: 'Chờ xác nhận',
    confirmed: 'Đã xác nhận',
    shipping: 'Đang giao',
    completed: 'Hoàn thành',
    cancelled: 'Đã hủy',
};

/**
 * Tải số liệu thống kê tổng quan Dashboard theo số ngày được chọn.
 *
 * @param {number} days - Số ngày gần nhất cần thống kê.
 */
async function loadDashboardSummary(days) {
    const loadingEl = document.getElementById('dashboard-loading');
    const contentEl = document.getElementById('admin-dashboard-content');

    loadingEl.classList.remove('hidden');
    contentEl.classList.add('hidden');

    try {
        const { data } = await apiClient.get('/admin/dashboard/summary', { days });

        document.getElementById('stat-total-revenue').textContent = formatCurrency(data.total_revenue);
        document.getElementById('stat-revenue-period').textContent = `${days} ngày gần nhất`;
        document.getElementById('stat-pending-orders').textContent = data.orders.pending;
        document.getElementById('stat-shipping-orders').textContent = data.orders.shipping;
        document.getElementById('stat-completed-orders').textContent = data.orders.completed;
        document.getElementById('stat-cancelled-orders').textContent = data.orders.cancelled;
        document.getElementById('stat-pending-contacts').textContent = data.pending_contact_count;

        renderOrderStatusChart(data.orders);

        loadingEl.classList.add('hidden');
        contentEl.classList.remove('hidden');
    } catch (error) {
        loadingEl.innerHTML = '<p class="text-muted">Không thể tải số liệu thống kê.</p>';
    }
}

/**
 * Render biểu đồ thanh ngang tỷ lệ trạng thái đơn hàng.
 *
 * @param {object} orders - Số lượng đơn hàng theo từng trạng thái.
 */
function renderOrderStatusChart(orders) {
    const container = document.getElementById('admin-order-status-chart');
    const template = document.getElementById('admin-order-status-bar-template');

    const total = Object.values(orders).reduce((sum, count) => sum + count, 0);

    container.innerHTML = '';

    Object.entries(orders).forEach(([status, count]) => {
        const node = template.content.cloneNode(true);
        const percent = total > 0 ? (count / total) * 100 : 0;

        node.querySelector('.admin-order-status-bar-label').textContent = STATUS_LABELS[status] || status;
        node.querySelector('.admin-order-status-bar-fill').style.width = `${percent}%`;
        node.querySelector('.admin-order-status-bar-value').textContent = count;

        container.appendChild(node);
    });
}

/**
 * Tải và render danh sách sản phẩm bán chạy nhất.
 */
async function loadBestSellers() {
    const listEl = document.getElementById('admin-best-seller-list');
    const template = document.getElementById('admin-best-seller-item-template');

    try {
        const { data: bestSellers } = await apiClient.get('/products/best-sellers', { limit: 5 });

        if (bestSellers.length === 0) {
            listEl.innerHTML = '<p class="text-muted">Chưa có dữ liệu.</p>';
            return;
        }

        listEl.innerHTML = '';

        bestSellers.forEach((item) => {
            const node = template.content.cloneNode(true);

            const image = node.querySelector('.admin-best-seller-image');
            image.src = item.product.primary_image_url || '/static/images/placeholder-product.png';
            image.alt = item.product.name;

            node.querySelector('.admin-best-seller-name').textContent = item.product.name;
            node.querySelector('.admin-best-seller-sold').textContent = `Đã bán ${item.total_sold}`;

            listEl.appendChild(node);
        });
    } catch (error) {
        listEl.innerHTML = '<p class="text-muted">Không thể tải dữ liệu.</p>';
    }
}

/**
 * Tải và render bảng đơn hàng gần đây nhất.
 */
async function loadRecentOrders() {
    const tbody = document.getElementById('admin-recent-orders-tbody');

    try {
        const { data: orders } = await apiClient.get('/admin/orders', { page: 1, per_page: 8 });

        if (orders.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="text-muted text-center">Chưa có đơn hàng nào.</td></tr>';
            return;
        }

        tbody.innerHTML = orders
            .map((order) => `
                <tr>
                    <td class="text-mono"><a href="/admin/orders">${escapeHtml(order.order_code)}</a></td>
                    <td>${escapeHtml(order.recipient_name)}</td>
                    <td>${formatDateTime(order.created_at)}</td>
                    <td class="text-mono">${formatCurrency(order.total_amount)}</td>
                    <td><span class="badge badge-status-${order.status}">${STATUS_LABELS[order.status] || order.status}</span></td>
                </tr>
            `)
            .join('');
    } catch (error) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-muted text-center">Không thể tải đơn hàng gần đây.</td></tr>';
    }
}

/**
 * Gắn sự kiện thay đổi khoảng thời gian thống kê.
 */
function bindPeriodSelector() {
    const select = document.getElementById('dashboard-period-select');

    select.addEventListener('change', () => {
        loadDashboardSummary(Number(select.value));
    });
}

/**
 * Điểm khởi chạy cho trang Dashboard.
 */
function initDashboardPage() {
    const contentEl = document.getElementById('admin-dashboard-content');

    if (!contentEl) {
        return;
    }

    bindPeriodSelector();
    loadDashboardSummary(30);
    loadBestSellers();
    loadRecentOrders();
}

document.addEventListener('DOMContentLoaded', initDashboardPage);