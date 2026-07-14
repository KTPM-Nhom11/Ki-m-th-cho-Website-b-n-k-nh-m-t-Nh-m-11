/**
 * admin_contact.js
 * Xử lý logic cho trang quản lý liên hệ (admin/contact_manage.html):
 * lọc theo trạng thái xử lý, xem chi tiết qua modal, cập nhật trạng
 * thái xử lý, và xóa liên hệ.
 */

import { apiClient, ApiError, formatDateTime, escapeHtml } from './api_client.js';
import { renderPagination } from './product.js';

let currentPage = 1;
let currentContactId = null;

const STATUS_LABELS = {
    new: 'Mới gửi',
    processing: 'Đang xử lý',
    resolved: 'Đã xử lý',
};

/**
 * Sơ đồ chuyển trạng thái hợp lệ, phải khớp với
 * ALLOWED_CONTACT_STATUS_TRANSITIONS đã định nghĩa tại ContactService,
 * dùng để giới hạn lựa chọn hợp lệ trong dropdown cập nhật.
 */
const ALLOWED_STATUS_TRANSITIONS = {
    new: ['new', 'processing', 'resolved'],
    processing: ['processing', 'resolved', 'new'],
    resolved: ['resolved', 'processing'],
};

/**
 * Dựng một phần tử DOM dòng liên hệ trong bảng quản trị từ template.
 *
 * @param {object} contact - Đối tượng Contact từ API.
 * @returns {HTMLElement} Phần tử <tr> đã điền đầy đủ dữ liệu.
 */
function buildContactRowElement(contact) {
    const template = document.getElementById('admin-contact-row-template');
    const node = template.content.cloneNode(true);

    const row = node.querySelector('tr');
    row.dataset.contactId = contact.id;

    node.querySelector('.admin-contact-full-name').textContent = contact.full_name;
    node.querySelector('.admin-contact-email').textContent = contact.email;
    node.querySelector('.admin-contact-subject').textContent = contact.subject || '(Không có tiêu đề)';
    node.querySelector('.admin-contact-date').textContent = formatDateTime(contact.created_at);

    const statusBadge = node.querySelector('.admin-contact-status');
    statusBadge.textContent = STATUS_LABELS[contact.status] || contact.status;
    statusBadge.classList.add(`badge-status-${contact.status}`);

    return node;
}

/**
 * Tải danh sách liên hệ theo bộ lọc trạng thái và trang hiện tại.
 */
async function loadContacts() {
    const tbody = document.getElementById('admin-contact-tbody');
    const loadingEl = document.getElementById('admin-contact-loading');
    const emptyEl = document.getElementById('admin-contact-empty');
    const paginationEl = document.getElementById('admin-contact-pagination');

    loadingEl.classList.remove('hidden');
    emptyEl.classList.add('hidden');
    tbody.innerHTML = '';

    const statusFilter = document.getElementById('admin-contact-status-filter').value;

    try {
        const { data: contacts, meta } = await apiClient.get('/admin/contacts', {
            status: statusFilter,
            page: currentPage,
            per_page: 15,
        });

        loadingEl.classList.add('hidden');

        if (contacts.length === 0) {
            emptyEl.classList.remove('hidden');
            return;
        }

        contacts.forEach((contact) => {
            tbody.appendChild(buildContactRowElement(contact));
        });

        paginationEl.innerHTML = renderPagination(meta);
        bindPaginationEvents(paginationEl);
    } catch (error) {
        loadingEl.classList.add('hidden');
        tbody.innerHTML = '<tr><td colspan="6" class="text-muted text-center">Không thể tải danh sách liên hệ.</td></tr>';
    }
}

/**
 * Gắn sự kiện phân trang cho bảng liên hệ.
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
        loadContacts();
    }, { once: true });
}

/**
 * Gắn sự kiện cho bộ lọc trạng thái.
 */
function bindFilterEvents() {
    document.getElementById('admin-contact-status-filter').addEventListener('change', () => {
        currentPage = 1;
        loadContacts();
    });
}

/**
 * Cập nhật dropdown trạng thái để chỉ hiển thị các lựa chọn hợp lệ
 * tiếp theo dựa trên trạng thái hiện tại của liên hệ.
 *
 * @param {string} currentStatus - Trạng thái hiện tại của liên hệ.
 */
function updateStatusSelectOptions(currentStatus) {
    const select = document.getElementById('contact-status-update-select');
    const allowedStatuses = ALLOWED_STATUS_TRANSITIONS[currentStatus] || [currentStatus];

    Array.from(select.options).forEach((option) => {
        option.disabled = !allowedStatuses.includes(option.value);
    });

    select.value = currentStatus;
}

/**
 * Mở modal chi tiết liên hệ và nạp toàn bộ dữ liệu.
 *
 * @param {string} contactId - Id của liên hệ cần xem.
 */
async function openContactDetailModal(contactId) {
    currentContactId = contactId;

    const modal = document.getElementById('contact-detail-modal');
    modal.classList.remove('hidden');

    document.getElementById('contact-status-update-error-alert').classList.add('hidden');

    try {
        const { data: contact } = await apiClient.get(`/admin/contacts/${contactId}`);

        document.getElementById('contact-detail-info').innerHTML = `
            <dt>Họ tên</dt>
            <dd>${escapeHtml(contact.full_name)}</dd>
            <dt>Email</dt>
            <dd>${escapeHtml(contact.email)}</dd>
            <dt>Số điện thoại</dt>
            <dd>${escapeHtml(contact.phone || 'Không cung cấp')}</dd>
            <dt>Chủ đề</dt>
            <dd>${escapeHtml(contact.subject || '(Không có tiêu đề)')}</dd>
            <dt>Nội dung</dt>
            <dd>${escapeHtml(contact.message)}</dd>
            <dt>Thời gian gửi</dt>
            <dd>${formatDateTime(contact.created_at)}</dd>
        `;

        updateStatusSelectOptions(contact.status);
    } catch (error) {
        modal.classList.add('hidden');
        window.alert('Không thể tải chi tiết liên hệ.');
    }
}

/**
 * Gắn sự kiện cho modal chi tiết liên hệ (đóng, cập nhật trạng thái, xóa).
 */
function bindContactDetailModalEvents() {
    const modal = document.getElementById('contact-detail-modal');
    const closeBtn = document.getElementById('contact-detail-modal-close');
    const overlay = document.getElementById('contact-detail-modal-overlay');
    const updateBtn = document.getElementById('contact-status-update-btn');
    const deleteBtn = document.getElementById('contact-detail-delete-btn');
    const errorAlert = document.getElementById('contact-status-update-error-alert');

    const closeModal = () => modal.classList.add('hidden');

    closeBtn.addEventListener('click', closeModal);
    overlay.addEventListener('click', closeModal);

    updateBtn.addEventListener('click', async () => {
        errorAlert.classList.add('hidden');

        const newStatus = document.getElementById('contact-status-update-select').value;

        updateBtn.disabled = true;

        try {
            await apiClient.put(`/admin/contacts/${currentContactId}/status`, { status: newStatus });
            closeModal();
            loadContacts();
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể cập nhật trạng thái.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
        } finally {
            updateBtn.disabled = false;
        }
    });

    deleteBtn.addEventListener('click', async () => {
        const confirmed = window.confirm('Bạn có chắc chắn muốn xóa liên hệ này?');

        if (!confirmed) {
            return;
        }

        try {
            await apiClient.delete(`/admin/contacts/${currentContactId}`);
            closeModal();
            loadContacts();
        } catch (error) {
            window.alert('Không thể xóa liên hệ.');
        }
    });
}

/**
 * Gắn sự kiện ủy quyền cho bảng liên hệ (mở modal chi tiết).
 */
function bindTableActionEvents() {
    const tbody = document.getElementById('admin-contact-tbody');

    tbody.addEventListener('click', (event) => {
        const viewBtn = event.target.closest('.admin-contact-view-btn');

        if (!viewBtn) {
            return;
        }

        const row = event.target.closest('tr');
        openContactDetailModal(row.dataset.contactId);
    });
}

/**
 * Điểm khởi chạy cho trang quản lý liên hệ.
 */
function initAdminContactPage() {
    const tbody = document.getElementById('admin-contact-tbody');

    if (!tbody) {
        return;
    }

    bindFilterEvents();
    bindContactDetailModalEvents();
    bindTableActionEvents();
    loadContacts();
}

document.addEventListener('DOMContentLoaded', initAdminContactPage);