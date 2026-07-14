/**
 * admin_product.js
 * Xử lý logic cho trang quản lý sản phẩm (admin/product_manage.html):
 * tìm kiếm/lọc, CRUD sản phẩm, và quản lý ảnh sản phẩm (thêm, đặt ảnh
 * chính, xóa) thông qua modal riêng.
 */

import { apiClient, ApiError, formatCurrency, escapeHtml, debounce } from './api_client.js';
import { renderPagination } from './product.js';

let currentPage = 1;
let categoriesCache = [];
let brandsCache = [];

const STATUS_LABELS = {
    active: 'Đang bán',
    inactive: 'Ngừng bán',
};

/* ============================================================
   NẠP DANH MỤC / THƯƠNG HIỆU CHO BỘ LỌC VÀ FORM
   ============================================================ */

/**
 * Nạp danh sách danh mục và thương hiệu, dùng cho cả bộ lọc trên
 * toolbar và các dropdown trong form thêm/sửa sản phẩm.
 */
async function loadCategoriesAndBrands() {
    try {
        const [categoriesRes, brandsRes] = await Promise.all([
            apiClient.get('/admin/categories'),
            apiClient.get('/admin/brands'),
        ]);

        categoriesCache = categoriesRes.data;
        brandsCache = brandsRes.data;

        const categoryFilterOptions = categoriesCache
            .map((category) => `<option value="${category.id}">${escapeHtml(category.name)}</option>`)
            .join('');
        document.getElementById('admin-product-category-filter').insertAdjacentHTML('beforeend', categoryFilterOptions);
        document.getElementById('product-form-category').innerHTML = categoryFilterOptions;

        const brandFilterOptions = brandsCache
            .map((brand) => `<option value="${brand.id}">${escapeHtml(brand.name)}</option>`)
            .join('');
        document.getElementById('admin-product-brand-filter').insertAdjacentHTML('beforeend', brandFilterOptions);
        document.getElementById('product-form-brand').innerHTML = brandFilterOptions;
    } catch (error) {
        // Bỏ qua lỗi tải danh mục/thương hiệu, bảng sản phẩm vẫn hoạt động được
    }
}

/* ============================================================
   BẢNG DANH SÁCH SẢN PHẨM
   ============================================================ */

/**
 * Dựng một phần tử DOM dòng sản phẩm trong bảng quản trị từ template.
 *
 * @param {object} product - Đối tượng Product từ API.
 * @returns {HTMLElement} Phần tử <tr> đã điền đầy đủ dữ liệu.
 */
function buildProductRowElement(product) {
    const template = document.getElementById('admin-product-row-template');
    const node = template.content.cloneNode(true);

    const row = node.querySelector('tr');
    row.dataset.productId = product.id;

    const thumb = node.querySelector('.admin-product-thumb');
    thumb.src = product.primary_image_url || '/static/images/placeholder-product.png';
    thumb.alt = product.name;

    node.querySelector('.admin-product-name').textContent = product.name;
    node.querySelector('.admin-product-sku').textContent = product.sku;

    const category = categoriesCache.find((c) => c.id === product.category_id);
    const brand = brandsCache.find((b) => b.id === product.brand_id);
    node.querySelector('.admin-product-category').textContent = category ? category.name : '-';
    node.querySelector('.admin-product-brand').textContent = brand ? brand.name : '-';

    node.querySelector('.admin-product-price').textContent = formatCurrency(product.current_price ?? product.price);
    node.querySelector('.admin-product-stock').textContent = product.stock_quantity;

    const statusBadge = node.querySelector('.admin-product-status');
    const statusKey = product.is_active ? 'active' : 'inactive';
    statusBadge.textContent = STATUS_LABELS[statusKey];
    statusBadge.classList.add(`badge-status-${statusKey}`);

    return node;
}

/**
 * Tải danh sách sản phẩm theo bộ lọc và trang hiện tại.
 */
async function loadProducts() {
    const tbody = document.getElementById('admin-product-tbody');
    const loadingEl = document.getElementById('admin-product-loading');
    const emptyEl = document.getElementById('admin-product-empty');
    const paginationEl = document.getElementById('admin-product-pagination');

    loadingEl.classList.remove('hidden');
    emptyEl.classList.add('hidden');
    tbody.innerHTML = '';

    try {
        const { data: products, meta } = await apiClient.get('/admin/products', {
            keyword: document.getElementById('admin-product-search').value.trim(),
            category_id: document.getElementById('admin-product-category-filter').value,
            brand_id: document.getElementById('admin-product-brand-filter').value,
            page: currentPage,
            per_page: 15,
        });

        loadingEl.classList.add('hidden');

        if (products.length === 0) {
            emptyEl.classList.remove('hidden');
            return;
        }

        products.forEach((product) => {
            tbody.appendChild(buildProductRowElement(product));
        });

        paginationEl.innerHTML = renderPagination(meta);
        bindPaginationEvents(paginationEl);
    } catch (error) {
        loadingEl.classList.add('hidden');
        tbody.innerHTML = '<tr><td colspan="9" class="text-muted text-center">Không thể tải danh sách sản phẩm.</td></tr>';
    }
}

/**
 * Gắn sự kiện phân trang cho bảng sản phẩm.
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
        loadProducts();
    }, { once: true });
}

/**
 * Gắn sự kiện cho toolbar tìm kiếm/lọc sản phẩm.
 */
function bindToolbarEvents() {
    const searchInput = document.getElementById('admin-product-search');
    const categoryFilter = document.getElementById('admin-product-category-filter');
    const brandFilter = document.getElementById('admin-product-brand-filter');

    const reload = () => {
        currentPage = 1;
        loadProducts();
    };

    searchInput.addEventListener('input', debounce(reload, 400));
    categoryFilter.addEventListener('change', reload);
    brandFilter.addEventListener('change', reload);
}

/* ============================================================
   MODAL THÊM/SỬA SẢN PHẨM
   ============================================================ */

/**
 * Mở modal sản phẩm ở chế độ thêm mới (form trống).
 */
function openProductModalForCreate() {
    document.getElementById('product-modal-title').textContent = 'Thêm sản phẩm mới';
    document.getElementById('product-form').reset();
    document.getElementById('product-id-input').value = '';
    document.getElementById('product-form-error-alert').classList.add('hidden');
    document.getElementById('product-modal').classList.remove('hidden');
}

/**
 * Mở modal sản phẩm ở chế độ chỉnh sửa, điền sẵn dữ liệu hiện có.
 *
 * Lưu ý: hệ thống chưa có endpoint GET /admin/products/<id> riêng lẻ,
 * nên phải lấy chi tiết sản phẩm thông qua danh sách đầy đủ từ
 * GET /admin/products?per_page=1000. Với quy mô hiện tại (~50 sản
 * phẩm demo) đây vẫn là cách chấp nhận được; nếu số lượng sản phẩm
 * tăng lên đáng kể trong tương lai, nên bổ sung endpoint chi tiết
 * riêng để tránh tải toàn bộ danh sách chỉ để lấy một bản ghi.
 *
 * @param {string} productId - Id sản phẩm cần sửa.
 */
async function openProductModalForEdit(productId) {
    try {
        const { data: products } = await apiClient.get('/admin/products', { per_page: 1000 });
        const product = products.find((item) => String(item.id) === String(productId));

        if (!product) {
            window.alert('Không tìm thấy sản phẩm.');
            return;
        }

        fillProductForm(product);
        document.getElementById('product-modal-title').textContent = 'Chỉnh sửa sản phẩm';
        document.getElementById('product-modal').classList.remove('hidden');
    } catch (error) {
        window.alert('Không thể tải thông tin sản phẩm để chỉnh sửa.');
    }
}

/**
 * Điền dữ liệu sản phẩm vào form thêm/sửa.
 *
 * @param {object} product - Đối tượng Product đầy đủ.
 */
function fillProductForm(product) {
    document.getElementById('product-id-input').value = product.id;
    document.getElementById('product-form-name').value = product.name;
    document.getElementById('product-form-sku').value = product.sku;
    document.getElementById('product-form-category').value = product.category_id;
    document.getElementById('product-form-brand').value = product.brand_id;
    document.getElementById('product-form-price').value = product.price;
    document.getElementById('product-form-sale-price').value = product.sale_price || '';
    document.getElementById('product-form-stock').value = product.stock_quantity;
    document.getElementById('product-form-gender').value = product.gender;
    document.getElementById('product-form-frame-shape').value = product.frame_shape || '';
    document.getElementById('product-form-frame-material').value = product.frame_material || '';
    document.getElementById('product-form-description').value = product.description || '';
    document.getElementById('product-form-is-active').checked = product.is_active;
    document.getElementById('product-form-error-alert').classList.add('hidden');
}

/**
 * Gắn sự kiện cho modal sản phẩm (mở, đóng, submit thêm/sửa).
 */
function bindProductModalEvents() {
    const modal = document.getElementById('product-modal');
    const openBtn = document.getElementById('open-add-product-modal-btn');
    const closeBtn = document.getElementById('product-modal-close');
    const overlay = document.getElementById('product-modal-overlay');
    const form = document.getElementById('product-form');
    const submitBtn = document.getElementById('product-form-submit-btn');
    const errorAlert = document.getElementById('product-form-error-alert');

    const closeModal = () => modal.classList.add('hidden');

    openBtn.addEventListener('click', openProductModalForCreate);
    closeBtn.addEventListener('click', closeModal);
    overlay.addEventListener('click', closeModal);

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        errorAlert.classList.add('hidden');

        const productId = document.getElementById('product-id-input').value;
        const formData = new FormData(form);

        const payload = {
            name: formData.get('name'),
            sku: formData.get('sku'),
            category_id: Number(formData.get('category_id')),
            brand_id: Number(formData.get('brand_id')),
            price: Number(formData.get('price')),
            sale_price: formData.get('sale_price') ? Number(formData.get('sale_price')) : null,
            stock_quantity: Number(formData.get('stock_quantity')),
            gender: formData.get('gender'),
            frame_shape: formData.get('frame_shape') || null,
            frame_material: formData.get('frame_material') || null,
            description: formData.get('description') || null,
            is_active: formData.get('is_active') === 'on',
        };

        submitBtn.disabled = true;

        try {
            if (productId) {
                await apiClient.put(`/admin/products/${productId}`, payload);
            } else {
                await apiClient.post('/admin/products', payload);
            }

            closeModal();
            loadProducts();
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể lưu sản phẩm.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
        } finally {
            submitBtn.disabled = false;
        }
    });
}

/* ============================================================
   MODAL QUẢN LÝ ẢNH SẢN PHẨM
   ============================================================ */

/**
 * Mở modal quản lý ảnh cho một sản phẩm cụ thể, tải danh sách ảnh
 * hiện có.
 *
 * @param {string} productId - Id sản phẩm cần quản lý ảnh.
 */
async function openImageModal(productId) {
    document.getElementById('product-image-target-id').value = productId;
    document.getElementById('product-image-modal').classList.remove('hidden');
    document.getElementById('product-image-error-alert').classList.add('hidden');
    await loadProductImages(productId);
}

/**
 * Tải và render danh sách ảnh hiện có của một sản phẩm.
 *
 * @param {string} productId - Id sản phẩm cần tải ảnh.
 */
async function loadProductImages(productId) {
    const grid = document.getElementById('product-image-manage-grid');
    const template = document.getElementById('admin-product-image-item-template');

    try {
        const { data: product } = await apiClient.get(`/products/${productId}`).catch(() => ({ data: null }));

        const images = product && product.images ? product.images : [];

        if (images.length === 0) {
            grid.innerHTML = '<p class="text-muted">Sản phẩm chưa có ảnh nào.</p>';
            return;
        }

        grid.innerHTML = '';

        images.forEach((image) => {
            const node = template.content.cloneNode(true);
            const item = node.querySelector('.product-image-manage-item');
            item.dataset.imageId = image.id;

            const thumb = node.querySelector('.product-image-manage-thumb');
            thumb.src = image.image_url;
            thumb.alt = '';

            if (image.is_primary) {
                node.querySelector('.product-image-manage-primary-badge').classList.remove('hidden');
                node.querySelector('.product-image-set-primary-btn').remove();
            }

            grid.appendChild(node);
        });
    } catch (error) {
        grid.innerHTML = '<p class="text-muted">Không thể tải danh sách ảnh.</p>';
    }
}

/**
 * Gắn sự kiện cho modal quản lý ảnh (mở/đóng, upload, đặt chính, xóa).
 */
function bindImageModalEvents() {
    const modal = document.getElementById('product-image-modal');
    const closeBtn = document.getElementById('product-image-modal-close');
    const overlay = document.getElementById('product-image-modal-overlay');
    const uploadForm = document.getElementById('product-image-upload-form');
    const errorAlert = document.getElementById('product-image-error-alert');
    const grid = document.getElementById('product-image-manage-grid');

    const closeModal = () => modal.classList.add('hidden');

    closeBtn.addEventListener('click', closeModal);
    overlay.addEventListener('click', closeModal);

    uploadForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        errorAlert.classList.add('hidden');

        const productId = document.getElementById('product-image-target-id').value;
        const fileInput = document.getElementById('product-image-file-input');
        const isPrimary = document.getElementById('product-image-is-primary').checked;

        if (!fileInput.files[0]) {
            errorAlert.textContent = 'Vui lòng chọn một file ảnh.';
            errorAlert.classList.remove('hidden');
            return;
        }

        const formData = new FormData();
        formData.append('image', fileInput.files[0]);
        formData.append('is_primary', isPrimary ? 'true' : 'false');

        try {
            await apiClient.post(`/admin/products/${productId}/images`, formData);
            uploadForm.reset();
            await loadProductImages(productId);
            loadProducts();
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể tải ảnh lên.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
        }
    });

    grid.addEventListener('click', async (event) => {
        const item = event.target.closest('.product-image-manage-item');

        if (!item) {
            return;
        }

        const productId = document.getElementById('product-image-target-id').value;
        const imageId = item.dataset.imageId;

        if (event.target.closest('.product-image-set-primary-btn')) {
            try {
                await apiClient.put(`/admin/products/${productId}/images/${imageId}/primary`);
                await loadProductImages(productId);
                loadProducts();
            } catch (error) {
                errorAlert.textContent = 'Không thể đặt ảnh chính.';
                errorAlert.classList.remove('hidden');
            }
        } else if (event.target.closest('.product-image-delete-btn')) {
            const confirmed = window.confirm('Bạn có chắc chắn muốn xóa ảnh này?');

            if (!confirmed) {
                return;
            }

            try {
                await apiClient.delete(`/admin/products/${productId}/images/${imageId}`);
                await loadProductImages(productId);
                loadProducts();
            } catch (error) {
                errorAlert.textContent = 'Không thể xóa ảnh.';
                errorAlert.classList.remove('hidden');
            }
        }
    });
}

/* ============================================================
   SỰ KIỆN ỦY QUYỀN CHO BẢNG SẢN PHẨM (Sửa/Xóa/Ảnh)
   ============================================================ */

/**
 * Gắn sự kiện ủy quyền cho bảng sản phẩm (mở modal sửa, xóa, mở modal ảnh).
 */
function bindTableActionEvents() {
    const tbody = document.getElementById('admin-product-tbody');

    tbody.addEventListener('click', async (event) => {
        const row = event.target.closest('tr');

        if (!row) {
            return;
        }

        const productId = row.dataset.productId;

        if (event.target.closest('.admin-product-edit-btn')) {
            openProductModalForEdit(productId);
        } else if (event.target.closest('.admin-product-image-btn')) {
            openImageModal(productId);
        } else if (event.target.closest('.admin-product-delete-btn')) {
            const confirmed = window.confirm('Bạn có chắc chắn muốn xóa sản phẩm này?');

            if (!confirmed) {
                return;
            }

            try {
                await apiClient.delete(`/admin/products/${productId}`);
                loadProducts();
            } catch (error) {
                const message = error instanceof ApiError ? error.message : 'Không thể xóa sản phẩm.';
                window.alert(message);
            }
        }
    });
}

/**
 * Điểm khởi chạy cho trang quản lý sản phẩm.
 */
async function initAdminProductPage() {
    const tbody = document.getElementById('admin-product-tbody');

    if (!tbody) {
        return;
    }

    await loadCategoriesAndBrands();
    bindToolbarEvents();
    bindProductModalEvents();
    bindImageModalEvents();
    bindTableActionEvents();
    loadProducts();
}

document.addEventListener('DOMContentLoaded', initAdminProductPage);