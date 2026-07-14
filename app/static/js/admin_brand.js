/**
 * admin_brand.js
 * Xử lý logic cho trang quản lý thương hiệu (admin/brand_manage.html):
 * hiển thị bảng thương hiệu và CRUD thương hiệu.
 */

import { apiClient, ApiError, escapeHtml } from './api_client.js';

let brandsCache = [];

const STATUS_LABELS = {
    active: 'Hiển thị',
    inactive: 'Đã ẩn',
};

/**
 * Dựng một phần tử DOM dòng thương hiệu trong bảng quản trị từ template.
 *
 * @param {object} brand - Đối tượng Brand từ API.
 * @returns {HTMLElement} Phần tử <tr> đã điền đầy đủ dữ liệu.
 */
function buildBrandRowElement(brand) {
    const template = document.getElementById('admin-brand-row-template');
    const node = template.content.cloneNode(true);

    const row = node.querySelector('tr');
    row.dataset.brandId = brand.id;

    const logo = node.querySelector('.admin-brand-logo');
    logo.src = brand.logo_url || '/static/images/placeholder-brand.png';
    logo.alt = brand.name;

    node.querySelector('.admin-brand-name').textContent = brand.name;
    node.querySelector('.admin-brand-slug').textContent = brand.slug;

    const statusBadge = node.querySelector('.admin-brand-status');
    const statusKey = brand.is_active ? 'active' : 'inactive';
    statusBadge.textContent = STATUS_LABELS[statusKey];
    statusBadge.classList.add(`badge-status-${statusKey}`);

    return node;
}

/**
 * Tải toàn bộ danh sách thương hiệu và render vào bảng.
 */
async function loadBrands() {
    const tbody = document.getElementById('admin-brand-tbody');
    const loadingEl = document.getElementById('admin-brand-loading');
    const emptyEl = document.getElementById('admin-brand-empty');

    loadingEl.classList.remove('hidden');
    emptyEl.classList.add('hidden');
    tbody.innerHTML = '';

    try {
        const { data: brands } = await apiClient.get('/admin/brands');
        brandsCache = brands;

        loadingEl.classList.add('hidden');

        if (brands.length === 0) {
            emptyEl.classList.remove('hidden');
            return;
        }

        brands.forEach((brand) => {
            tbody.appendChild(buildBrandRowElement(brand));
        });
    } catch (error) {
        loadingEl.classList.add('hidden');
        tbody.innerHTML = '<tr><td colspan="5" class="text-muted text-center">Không thể tải danh sách thương hiệu.</td></tr>';
    }
}

/**
 * Mở modal thương hiệu ở chế độ thêm mới (form trống).
 */
function openBrandModalForCreate() {
    document.getElementById('brand-modal-title').textContent = 'Thêm thương hiệu mới';
    document.getElementById('brand-form').reset();
    document.getElementById('brand-id-input').value = '';
    document.getElementById('brand-form-error-alert').classList.add('hidden');
    document.getElementById('brand-modal').classList.remove('hidden');
}

/**
 * Mở modal thương hiệu ở chế độ chỉnh sửa, điền sẵn dữ liệu hiện có.
 *
 * @param {string} brandId - Id thương hiệu cần sửa.
 */
function openBrandModalForEdit(brandId) {
    const brand = brandsCache.find((item) => String(item.id) === String(brandId));

    if (!brand) {
        return;
    }

    document.getElementById('brand-modal-title').textContent = 'Chỉnh sửa thương hiệu';
    document.getElementById('brand-id-input').value = brand.id;
    document.getElementById('brand-form-name').value = brand.name;
    document.getElementById('brand-form-logo-url').value = brand.logo_url || '';
    document.getElementById('brand-form-description').value = brand.description || '';
    document.getElementById('brand-form-is-active').checked = brand.is_active;
    document.getElementById('brand-form-error-alert').classList.add('hidden');

    document.getElementById('brand-modal').classList.remove('hidden');
}

/**
 * Gắn sự kiện cho modal thương hiệu (mở, đóng, submit thêm/sửa).
 */
function bindBrandModalEvents() {
    const modal = document.getElementById('brand-modal');
    const openBtn = document.getElementById('open-add-brand-modal-btn');
    const closeBtn = document.getElementById('brand-modal-close');
    const overlay = document.getElementById('brand-modal-overlay');
    const form = document.getElementById('brand-form');
    const submitBtn = document.getElementById('brand-form-submit-btn');
    const errorAlert = document.getElementById('brand-form-error-alert');

    const closeModal = () => modal.classList.add('hidden');

    openBtn.addEventListener('click', openBrandModalForCreate);
    closeBtn.addEventListener('click', closeModal);
    overlay.addEventListener('click', closeModal);

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        errorAlert.classList.add('hidden');

        const brandId = document.getElementById('brand-id-input').value;
        const formData = new FormData(form);

        const payload = {
            name: formData.get('name'),
            logo_url: formData.get('logo_url') || null,
            description: formData.get('description') || null,
            is_active: formData.get('is_active') === 'on',
        };

        submitBtn.disabled = true;

        try {
            if (brandId) {
                await apiClient.put(`/admin/brands/${brandId}`, payload);
            } else {
                await apiClient.post('/admin/brands', payload);
            }

            closeModal();
            loadBrands();
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể lưu thương hiệu.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
        } finally {
            submitBtn.disabled = false;
        }
    });
}

/**
 * Gắn sự kiện ủy quyền cho bảng thương hiệu (sửa, xóa).
 */
function bindTableActionEvents() {
    const tbody = document.getElementById('admin-brand-tbody');

    tbody.addEventListener('click', async (event) => {
        const row = event.target.closest('tr');

        if (!row) {
            return;
        }

        const brandId = row.dataset.brandId;

        if (event.target.closest('.admin-brand-edit-btn')) {
            openBrandModalForEdit(brandId);
        } else if (event.target.closest('.admin-brand-delete-btn')) {
            const confirmed = window.confirm('Bạn có chắc chắn muốn xóa thương hiệu này?');

            if (!confirmed) {
                return;
            }

            try {
                await apiClient.delete(`/admin/brands/${brandId}`);
                loadBrands();
            } catch (error) {
                const message = error instanceof ApiError ? error.message : 'Không thể xóa thương hiệu.';
                window.alert(message);
            }
        }
    });
}

/**
 * Điểm khởi chạy cho trang quản lý thương hiệu.
 */
function initAdminBrandPage() {
    const tbody = document.getElementById('admin-brand-tbody');

    if (!tbody) {
        return;
    }

    bindBrandModalEvents();
    bindTableActionEvents();
    loadBrands();
}

document.addEventListener('DOMContentLoaded', initAdminBrandPage);