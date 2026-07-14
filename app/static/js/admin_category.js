/**
 * admin_category.js
 * Xử lý logic cho trang quản lý danh mục (admin/category_manage.html):
 * hiển thị bảng danh mục dạng phẳng kèm cột danh mục cha, CRUD danh
 * mục, và nạp dropdown danh mục cha khả dụng trong form (loại trừ
 * chính danh mục đang sửa để tránh tự tham chiếu).
 */

import { apiClient, ApiError, escapeHtml } from './api_client.js';

let categoriesCache = [];

const STATUS_LABELS = {
    active: 'Hiển thị',
    inactive: 'Đã ẩn',
};

/**
 * Tìm tên của một danh mục theo id, dùng để hiển thị cột "Danh mục cha".
 *
 * @param {number|null} parentId - Id danh mục cha, có thể là null.
 * @returns {string} Tên danh mục cha, hoặc '-' nếu không có.
 */
function findCategoryName(parentId) {
    if (!parentId) {
        return '-';
    }

    const parent = categoriesCache.find((category) => category.id === parentId);
    return parent ? parent.name : '-';
}

/**
 * Dựng một phần tử DOM dòng danh mục trong bảng quản trị từ template.
 *
 * @param {object} category - Đối tượng Category từ API.
 * @returns {HTMLElement} Phần tử <tr> đã điền đầy đủ dữ liệu.
 */
function buildCategoryRowElement(category) {
    const template = document.getElementById('admin-category-row-template');
    const node = template.content.cloneNode(true);

    const row = node.querySelector('tr');
    row.dataset.categoryId = category.id;

    node.querySelector('.admin-category-name').textContent = category.name;
    node.querySelector('.admin-category-slug').textContent = category.slug;
    node.querySelector('.admin-category-parent').textContent = findCategoryName(category.parent_id);

    const statusBadge = node.querySelector('.admin-category-status');
    const statusKey = category.is_active ? 'active' : 'inactive';
    statusBadge.textContent = STATUS_LABELS[statusKey];
    statusBadge.classList.add(`badge-status-${statusKey}`);

    return node;
}

/**
 * Tải toàn bộ danh sách danh mục và render vào bảng.
 */
async function loadCategories() {
    const tbody = document.getElementById('admin-category-tbody');
    const loadingEl = document.getElementById('admin-category-loading');
    const emptyEl = document.getElementById('admin-category-empty');

    loadingEl.classList.remove('hidden');
    emptyEl.classList.add('hidden');
    tbody.innerHTML = '';

    try {
        const { data: categories } = await apiClient.get('/admin/categories');
        categoriesCache = categories;

        loadingEl.classList.add('hidden');

        if (categories.length === 0) {
            emptyEl.classList.remove('hidden');
            return;
        }

        categories.forEach((category) => {
            tbody.appendChild(buildCategoryRowElement(category));
        });

        populateParentDropdown();
    } catch (error) {
        loadingEl.classList.add('hidden');
        tbody.innerHTML = '<tr><td colspan="5" class="text-muted text-center">Không thể tải danh sách danh mục.</td></tr>';
    }
}

/**
 * Nạp dropdown "Danh mục cha" trong form, loại trừ danh mục đang được
 * chỉnh sửa (nếu có) để tránh tự tham chiếu.
 *
 * @param {number|null} excludeId - Id danh mục cần loại trừ.
 */
function populateParentDropdown(excludeId = null) {
    const select = document.getElementById('category-form-parent');
    const currentValue = select.value;

    const options = categoriesCache
        .filter((category) => category.id !== excludeId)
        .map((category) => `<option value="${category.id}">${escapeHtml(category.name)}</option>`)
        .join('');

    select.innerHTML = `<option value="">Không có (danh mục gốc)</option>${options}`;
    select.value = currentValue;
}

/**
 * Mở modal danh mục ở chế độ thêm mới (form trống).
 */
function openCategoryModalForCreate() {
    document.getElementById('category-modal-title').textContent = 'Thêm danh mục mới';
    document.getElementById('category-form').reset();
    document.getElementById('category-id-input').value = '';
    document.getElementById('category-form-error-alert').classList.add('hidden');
    populateParentDropdown();
    document.getElementById('category-modal').classList.remove('hidden');
}

/**
 * Mở modal danh mục ở chế độ chỉnh sửa, điền sẵn dữ liệu hiện có.
 *
 * @param {string} categoryId - Id danh mục cần sửa.
 */
function openCategoryModalForEdit(categoryId) {
    const category = categoriesCache.find((item) => String(item.id) === String(categoryId));

    if (!category) {
        return;
    }

    document.getElementById('category-modal-title').textContent = 'Chỉnh sửa danh mục';
    document.getElementById('category-id-input').value = category.id;
    document.getElementById('category-form-name').value = category.name;
    document.getElementById('category-form-description').value = category.description || '';
    document.getElementById('category-form-is-active').checked = category.is_active;
    document.getElementById('category-form-error-alert').classList.add('hidden');

    populateParentDropdown(category.id);
    document.getElementById('category-form-parent').value = category.parent_id || '';

    document.getElementById('category-modal').classList.remove('hidden');
}

/**
 * Gắn sự kiện cho modal danh mục (mở, đóng, submit thêm/sửa).
 */
function bindCategoryModalEvents() {
    const modal = document.getElementById('category-modal');
    const openBtn = document.getElementById('open-add-category-modal-btn');
    const closeBtn = document.getElementById('category-modal-close');
    const overlay = document.getElementById('category-modal-overlay');
    const form = document.getElementById('category-form');
    const submitBtn = document.getElementById('category-form-submit-btn');
    const errorAlert = document.getElementById('category-form-error-alert');

    const closeModal = () => modal.classList.add('hidden');

    openBtn.addEventListener('click', openCategoryModalForCreate);
    closeBtn.addEventListener('click', closeModal);
    overlay.addEventListener('click', closeModal);

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        errorAlert.classList.add('hidden');

        const categoryId = document.getElementById('category-id-input').value;
        const formData = new FormData(form);
        const parentIdValue = formData.get('parent_id');

        const payload = {
            name: formData.get('name'),
            description: formData.get('description') || null,
            parent_id: parentIdValue ? Number(parentIdValue) : (categoryId ? -1 : null),
            is_active: formData.get('is_active') === 'on',
        };

        submitBtn.disabled = true;

        try {
            if (categoryId) {
                await apiClient.put(`/admin/categories/${categoryId}`, payload);
            } else {
                await apiClient.post('/admin/categories', payload);
            }

            closeModal();
            loadCategories();
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể lưu danh mục.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
        } finally {
            submitBtn.disabled = false;
        }
    });
}

/**
 * Gắn sự kiện ủy quyền cho bảng danh mục (sửa, xóa).
 */
function bindTableActionEvents() {
    const tbody = document.getElementById('admin-category-tbody');

    tbody.addEventListener('click', async (event) => {
        const row = event.target.closest('tr');

        if (!row) {
            return;
        }

        const categoryId = row.dataset.categoryId;

        if (event.target.closest('.admin-category-edit-btn')) {
            openCategoryModalForEdit(categoryId);
        } else if (event.target.closest('.admin-category-delete-btn')) {
            const confirmed = window.confirm('Bạn có chắc chắn muốn xóa danh mục này?');

            if (!confirmed) {
                return;
            }

            try {
                await apiClient.delete(`/admin/categories/${categoryId}`);
                loadCategories();
            } catch (error) {
                const message = error instanceof ApiError ? error.message : 'Không thể xóa danh mục.';
                window.alert(message);
            }
        }
    });
}

/**
 * Điểm khởi chạy cho trang quản lý danh mục.
 */
function initAdminCategoryPage() {
    const tbody = document.getElementById('admin-category-tbody');

    if (!tbody) {
        return;
    }

    bindCategoryModalEvents();
    bindTableActionEvents();
    loadCategories();
}

document.addEventListener('DOMContentLoaded', initAdminCategoryPage);