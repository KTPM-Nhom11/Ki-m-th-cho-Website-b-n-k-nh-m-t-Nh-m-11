/**
 * admin_user.js
 * Xử lý logic cho trang quản lý người dùng (admin/user_manage.html):
 * tìm kiếm/lọc khách hàng, khóa/mở khóa tài khoản, và đổi vai trò.
 */

import { apiClient, ApiError, formatDate, escapeHtml, debounce } from './api_client.js';
import { renderPagination } from './product.js';

let currentPage = 1;

const STATUS_LABELS = {
    active: 'Đang hoạt động',
    inactive: 'Đã khóa',
};

/**
 * Dựng một phần tử DOM dòng người dùng trong bảng quản trị từ template.
 *
 * @param {object} user - Đối tượng User từ API.
 * @returns {HTMLElement} Phần tử <tr> đã điền đầy đủ dữ liệu.
 */
function buildUserRowElement(user) {
    const template = document.getElementById('admin-user-row-template');
    const node = template.content.cloneNode(true);

    const row = node.querySelector('tr');
    row.dataset.userId = user.id;
    row.dataset.userFullName = user.full_name;

    node.querySelector('.admin-user-full-name').textContent = user.full_name;
    node.querySelector('.admin-user-email').textContent = user.email;
    node.querySelector('.admin-user-phone').textContent = user.phone || '-';
    node.querySelector('.admin-user-created-at').textContent = formatDate(user.created_at);

    const statusBadge = node.querySelector('.admin-user-status');
    const statusKey = user.is_active ? 'active' : 'inactive';
    statusBadge.textContent = STATUS_LABELS[statusKey];
    statusBadge.classList.add(`badge-status-${statusKey}`);

    const lockBtn = node.querySelector('.admin-user-toggle-lock-btn');
    lockBtn.textContent = user.is_active ? 'Khóa' : 'Mở khóa';
    lockBtn.dataset.currentlyActive = String(user.is_active);

    return node;
}

/**
 * Tải danh sách khách hàng theo bộ lọc và trang hiện tại.
 */
async function loadUsers() {
    const tbody = document.getElementById('admin-user-tbody');
    const loadingEl = document.getElementById('admin-user-loading');
    const emptyEl = document.getElementById('admin-user-empty');
    const paginationEl = document.getElementById('admin-user-pagination');

    loadingEl.classList.remove('hidden');
    emptyEl.classList.add('hidden');
    tbody.innerHTML = '';

    const keyword = document.getElementById('admin-user-search').value.trim();
    const statusFilter = document.getElementById('admin-user-status-filter').value;

    try {
        const { data: users, meta } = await apiClient.get('/admin/users', {
            keyword,
            is_active: statusFilter,
            page: currentPage,
            per_page: 15,
        });

        loadingEl.classList.add('hidden');

        if (users.length === 0) {
            emptyEl.classList.remove('hidden');
            return;
        }

        users.forEach((user) => {
            tbody.appendChild(buildUserRowElement(user));
        });

        paginationEl.innerHTML = renderPagination(meta);
        bindPaginationEvents(paginationEl);
    } catch (error) {
        loadingEl.classList.add('hidden');
        tbody.innerHTML = '<tr><td colspan="6" class="text-muted text-center">Không thể tải danh sách người dùng.</td></tr>';
    }
}

/**
 * Gắn sự kiện phân trang cho bảng người dùng.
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
        loadUsers();
    }, { once: true });
}

/**
 * Gắn sự kiện cho thanh tìm kiếm/lọc.
 */
function bindFilterEvents() {
    const searchInput = document.getElementById('admin-user-search');
    const statusFilter = document.getElementById('admin-user-status-filter');

    const reload = () => {
        currentPage = 1;
        loadUsers();
    };

    searchInput.addEventListener('input', debounce(reload, 400));
    statusFilter.addEventListener('change', reload);
}

/**
 * Mở modal đổi vai trò cho một người dùng cụ thể.
 *
 * @param {string} userId - Id người dùng cần đổi vai trò.
 * @param {string} userFullName - Họ tên người dùng, hiển thị trong modal.
 */
function openRoleModal(userId, userFullName) {
    document.getElementById('user-role-target-id').value = userId;
    document.getElementById('user-role-target-name').textContent = userFullName;
    document.getElementById('user-role-error-alert').classList.add('hidden');
    document.getElementById('user-role-modal').classList.remove('hidden');
}

/**
 * Gắn sự kiện cho modal đổi vai trò (đóng, submit).
 */
function bindRoleModalEvents() {
    const modal = document.getElementById('user-role-modal');
    const closeBtn = document.getElementById('user-role-modal-close');
    const overlay = document.getElementById('user-role-modal-overlay');
    const form = document.getElementById('user-role-form');
    const submitBtn = document.getElementById('user-role-submit-btn');
    const errorAlert = document.getElementById('user-role-error-alert');

    const closeModal = () => modal.classList.add('hidden');

    closeBtn.addEventListener('click', closeModal);
    overlay.addEventListener('click', closeModal);

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        errorAlert.classList.add('hidden');

        const userId = document.getElementById('user-role-target-id').value;
        const roleName = document.getElementById('user-role-select').value;

        submitBtn.disabled = true;

        try {
            await apiClient.put(`/admin/users/${userId}/role`, { role_name: roleName });
            closeModal();
            loadUsers();
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể cập nhật vai trò.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
        } finally {
            submitBtn.disabled = false;
        }
    });
}

/**
 * Gắn sự kiện ủy quyền cho bảng người dùng (đổi vai trò, khóa/mở khóa).
 */
function bindTableActionEvents() {
    const tbody = document.getElementById('admin-user-tbody');

    tbody.addEventListener('click', async (event) => {
        const row = event.target.closest('tr');

        if (!row) {
            return;
        }

        const userId = row.dataset.userId;

        if (event.target.closest('.admin-user-role-btn')) {
            openRoleModal(userId, row.dataset.userFullName);
        } else if (event.target.closest('.admin-user-toggle-lock-btn')) {
            const toggleBtn = event.target.closest('.admin-user-toggle-lock-btn');
            const isCurrentlyActive = toggleBtn.dataset.currentlyActive === 'true';

            const confirmMessage = isCurrentlyActive
                ? 'Bạn có chắc chắn muốn khóa tài khoản này?'
                : 'Bạn có chắc chắn muốn mở khóa tài khoản này?';

            const confirmed = window.confirm(confirmMessage);

            if (!confirmed) {
                return;
            }

            try {
                if (isCurrentlyActive) {
                    await apiClient.put(`/admin/users/${userId}/lock`);
                } else {
                    await apiClient.put(`/admin/users/${userId}/unlock`);
                }

                loadUsers();
            } catch (error) {
                window.alert('Không thể thay đổi trạng thái tài khoản.');
            }
        }
    });
}

/**
 * Điểm khởi chạy cho trang quản lý người dùng.
 */
function initAdminUserPage() {
    const tbody = document.getElementById('admin-user-tbody');

    if (!tbody) {
        return;
    }

    bindFilterEvents();
    bindRoleModalEvents();
    bindTableActionEvents();
    loadUsers();
}

document.addEventListener('DOMContentLoaded', initAdminUserPage);