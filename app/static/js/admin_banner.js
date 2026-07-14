/**
 * admin_banner.js
 * Xử lý logic cho trang quản lý banner (admin/banner_manage.html):
 * lọc theo vị trí, CRUD banner với khoảng thời gian hiển thị.
 */

import { apiClient, ApiError, formatDateTime, escapeHtml } from './api_client.js';
import { renderPagination } from './product.js';

let currentPage = 1;
let bannersCache = [];

const POSITION_LABELS = {
    home_slider: 'Slider trang chủ',
    home_middle: 'Giữa trang chủ',
    sidebar: 'Thanh bên',
};

const STATUS_LABELS = {
    active: 'Kích hoạt',
    inactive: 'Đã tắt',
};

/**
 * Chuyển đổi một chuỗi ISO datetime sang định dạng phù hợp cho input
 * type="datetime-local" (YYYY-MM-DDTHH:mm).
 *
 * @param {string} isoString - Chuỗi ngày ISO 8601, có thể là null.
 * @returns {string} Chuỗi định dạng datetime-local, hoặc rỗng.
 */
function toDatetimeLocalValue(isoString) {
    if (!isoString) {
        return '';
    }

    const date = new Date(isoString);

    if (Number.isNaN(date.getTime())) {
        return '';
    }

    const pad = (num) => String(num).padStart(2, '0');

    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

/**
 * Dựng chuỗi hiển thị khoảng thời gian hiển thị banner.
 *
 * @param {object} banner - Đối tượng Banner từ API.
 * @returns {string} Chuỗi mô tả khoảng thời gian.
 */
function renderPeriodText(banner) {
    if (!banner.start_date && !banner.end_date) {
        return 'Không giới hạn';
    }

    const start = banner.start_date ? formatDateTime(banner.start_date) : '...';
    const end = banner.end_date ? formatDateTime(banner.end_date) : '...';

    return `${start} - ${end}`;
}

/**
 * Dựng một phần tử DOM dòng banner trong bảng quản trị từ template.
 *
 * @param {object} banner - Đối tượng Banner từ API.
 * @returns {HTMLElement} Phần tử <tr> đã điền đầy đủ dữ liệu.
 */
function buildBannerRowElement(banner) {
    const template = document.getElementById('admin-banner-row-template');
    const node = template.content.cloneNode(true);

    const row = node.querySelector('tr');
    row.dataset.bannerId = banner.id;

    const thumb = node.querySelector('.admin-banner-thumb');
    thumb.src = banner.image_url;
    thumb.alt = banner.title;

    node.querySelector('.admin-banner-title').textContent = banner.title;
    node.querySelector('.admin-banner-position').textContent = POSITION_LABELS[banner.position] || banner.position;
    node.querySelector('.admin-banner-sort-order').textContent = banner.sort_order;
    node.querySelector('.admin-banner-period').textContent = renderPeriodText(banner);

    const statusBadge = node.querySelector('.admin-banner-status');
    const statusKey = banner.is_active ? 'active' : 'inactive';
    statusBadge.textContent = STATUS_LABELS[statusKey];
    statusBadge.classList.add(`badge-status-${statusKey}`);

    return node;
}

/**
 * Tải danh sách banner theo bộ lọc vị trí và trang hiện tại.
 */
async function loadBanners() {
    const tbody = document.getElementById('admin-banner-tbody');
    const loadingEl = document.getElementById('admin-banner-loading');
    const emptyEl = document.getElementById('admin-banner-empty');
    const paginationEl = document.getElementById('admin-banner-pagination');

    loadingEl.classList.remove('hidden');
    emptyEl.classList.add('hidden');
    tbody.innerHTML = '';

    const positionFilter = document.getElementById('admin-banner-position-filter').value;

    try {
        const { data: banners, meta } = await apiClient.get('/admin/banners', {
            position: positionFilter,
            page: currentPage,
            per_page: 15,
        });

        bannersCache = banners;
        loadingEl.classList.add('hidden');

        if (banners.length === 0) {
            emptyEl.classList.remove('hidden');
            return;
        }

        banners.forEach((banner) => {
            tbody.appendChild(buildBannerRowElement(banner));
        });

        paginationEl.innerHTML = renderPagination(meta);
        bindPaginationEvents(paginationEl);
    } catch (error) {
        loadingEl.classList.add('hidden');
        tbody.innerHTML = '<tr><td colspan="7" class="text-muted text-center">Không thể tải danh sách banner.</td></tr>';
    }
}

/**
 * Gắn sự kiện phân trang cho bảng banner.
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
        loadBanners();
    }, { once: true });
}

/**
 * Gắn sự kiện cho bộ lọc vị trí banner.
 */
function bindFilterEvents() {
    document.getElementById('admin-banner-position-filter').addEventListener('change', () => {
        currentPage = 1;
        loadBanners();
    });
}

/**
 * Mở modal banner ở chế độ thêm mới (form trống).
 */
function openBannerModalForCreate() {
    document.getElementById('banner-modal-title').textContent = 'Thêm banner mới';
    document.getElementById('banner-form').reset();
    document.getElementById('banner-id-input').value = '';
    document.getElementById('banner-form-error-alert').classList.add('hidden');
    document.getElementById('banner-modal').classList.remove('hidden');
}

/**
 * Mở modal banner ở chế độ chỉnh sửa, điền sẵn dữ liệu hiện có.
 *
 * @param {string} bannerId - Id banner cần sửa.
 */
function openBannerModalForEdit(bannerId) {
    const banner = bannersCache.find((item) => String(item.id) === String(bannerId));

    if (!banner) {
        return;
    }

    document.getElementById('banner-modal-title').textContent = 'Chỉnh sửa banner';
    document.getElementById('banner-id-input').value = banner.id;
    document.getElementById('banner-form-title').value = banner.title;
    document.getElementById('banner-form-image-url').value = banner.image_url;
    document.getElementById('banner-form-link-url').value = banner.link_url || '';
    document.getElementById('banner-form-position').value = banner.position;
    document.getElementById('banner-form-sort-order').value = banner.sort_order;
    document.getElementById('banner-form-start-date').value = toDatetimeLocalValue(banner.start_date);
    document.getElementById('banner-form-end-date').value = toDatetimeLocalValue(banner.end_date);
    document.getElementById('banner-form-is-active').checked = banner.is_active;
    document.getElementById('banner-form-error-alert').classList.add('hidden');

    document.getElementById('banner-modal').classList.remove('hidden');
}

/**
 * Gắn sự kiện cho modal banner (mở, đóng, submit thêm/sửa).
 */
function bindBannerModalEvents() {
    const modal = document.getElementById('banner-modal');
    const openBtn = document.getElementById('open-add-banner-modal-btn');
    const closeBtn = document.getElementById('banner-modal-close');
    const overlay = document.getElementById('banner-modal-overlay');
    const form = document.getElementById('banner-form');
    const submitBtn = document.getElementById('banner-form-submit-btn');
    const errorAlert = document.getElementById('banner-form-error-alert');

    const closeModal = () => modal.classList.add('hidden');

    openBtn.addEventListener('click', openBannerModalForCreate);
    closeBtn.addEventListener('click', closeModal);
    overlay.addEventListener('click', closeModal);

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        errorAlert.classList.add('hidden');

        const bannerId = document.getElementById('banner-id-input').value;
        const formData = new FormData(form);

        const startDateValue = formData.get('start_date');
        const endDateValue = formData.get('end_date');

        const payload = {
            title: formData.get('title'),
            image_url: formData.get('image_url'),
            link_url: formData.get('link_url') || null,
            position: formData.get('position'),
            sort_order: Number(formData.get('sort_order')) || 0,
            start_date: startDateValue ? `${startDateValue}:00` : null,
            end_date: endDateValue ? `${endDateValue}:00` : null,
            is_active: formData.get('is_active') === 'on',
        };

        submitBtn.disabled = true;

        try {
            if (bannerId) {
                await apiClient.put(`/admin/banners/${bannerId}`, payload);
            } else {
                await apiClient.post('/admin/banners', payload);
            }

            closeModal();
            loadBanners();
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể lưu banner.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
        } finally {
            submitBtn.disabled = false;
        }
    });
}

/**
 * Gắn sự kiện ủy quyền cho bảng banner (sửa, xóa).
 */
function bindTableActionEvents() {
    const tbody = document.getElementById('admin-banner-tbody');

    tbody.addEventListener('click', async (event) => {
        const row = event.target.closest('tr');

        if (!row) {
            return;
        }

        const bannerId = row.dataset.bannerId;

        if (event.target.closest('.admin-banner-edit-btn')) {
            openBannerModalForEdit(bannerId);
        } else if (event.target.closest('.admin-banner-delete-btn')) {
            const confirmed = window.confirm('Bạn có chắc chắn muốn xóa banner này?');

            if (!confirmed) {
                return;
            }

            try {
                await apiClient.delete(`/admin/banners/${bannerId}`);
                loadBanners();
            } catch (error) {
                window.alert('Không thể xóa banner.');
            }
        }
    });
}

/**
 * Điểm khởi chạy cho trang quản lý banner.
 */
function initAdminBannerPage() {
    const tbody = document.getElementById('admin-banner-tbody');

    if (!tbody) {
        return;
    }

    bindFilterEvents();
    bindBannerModalEvents();
    bindTableActionEvents();
    loadBanners();
}

document.addEventListener('DOMContentLoaded', initAdminBannerPage);