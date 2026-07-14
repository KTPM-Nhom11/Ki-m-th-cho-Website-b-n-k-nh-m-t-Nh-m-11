/**
 * product.js
 * Xử lý logic cho trang danh sách sản phẩm (product/list.html): tìm
 * kiếm, lọc theo danh mục/thương hiệu/giá/giới tính/hình dáng gọng,
 * sắp xếp, phân trang. Cũng xử lý việc nạp danh mục/thương hiệu vào
 * sidebar bộ lọc.
 */

import { apiClient, formatCurrency, escapeHtml, debounce, getQueryParam } from './api_client.js';

const PRODUCTS_PER_PAGE = 20;

/** Trạng thái bộ lọc hiện tại, đồng bộ với query string trên URL. */
const filterState = {
    keyword: '',
    category_id: '',
    brand_id: '',
    min_price: '',
    max_price: '',
    gender: '',
    frame_shape: [],
    sort_by: 'created_at',
    sort_direction: 'desc',
    page: 1,
};

/**
 * Đọc trạng thái bộ lọc ban đầu từ query string của URL hiện tại.
 */
function readFilterStateFromUrl() {
    filterState.keyword = getQueryParam('keyword') || '';
    filterState.category_id = getQueryParam('category_id') || '';
    filterState.brand_id = getQueryParam('brand_id') || '';
    filterState.min_price = getQueryParam('min_price') || '';
    filterState.max_price = getQueryParam('max_price') || '';
    filterState.gender = getQueryParam('gender') || '';
    filterState.page = Number(getQueryParam('page')) || 1;

    const sortBy = getQueryParam('sort_by');
    const sortDirection = getQueryParam('sort_direction');

    if (sortBy) {
        filterState.sort_by = sortBy;
    }

    if (sortDirection) {
        filterState.sort_direction = sortDirection;
    }
}

/**
 * Đồng bộ trạng thái bộ lọc hiện tại lên query string của URL (không
 * tải lại trang), giúp người dùng có thể chia sẻ/refresh link kết quả.
 */
function syncUrlWithFilterState() {
    const params = new URLSearchParams();

    Object.entries(filterState).forEach(([key, value]) => {
        if (Array.isArray(value)) {
            value.forEach((item) => params.append(key, item));
        } else if (value !== '' && value !== null && value !== undefined) {
            params.set(key, value);
        }
    });

    const newUrl = `${window.location.pathname}?${params.toString()}`;
    window.history.replaceState({}, '', newUrl);
}

/**
 * Nạp danh sách danh mục vào sidebar bộ lọc (dạng checkbox).
 */
async function loadCategoryFilterOptions() {
    const container = document.getElementById('filter-category-list');

    if (!container) {
        return;
    }

    try {
        const { data: categories } = await apiClient.get('/categories');

        container.innerHTML = categories
            .map((category) => `
                <label class="filter-checkbox-option">
                    <input type="radio" name="category_id" value="${category.id}"
                        ${String(category.id) === filterState.category_id ? 'checked' : ''}>
                    <span>${escapeHtml(category.name)}</span>
                </label>
            `)
            .join('');
    } catch (error) {
        container.innerHTML = '<p class="text-muted">Không thể tải danh mục.</p>';
    }
}

/**
 * Nạp danh sách thương hiệu vào sidebar bộ lọc (dạng checkbox).
 */
async function loadBrandFilterOptions() {
    const container = document.getElementById('filter-brand-list');

    if (!container) {
        return;
    }

    try {
        const { data: brands } = await apiClient.get('/brands');

        container.innerHTML = brands
            .map((brand) => `
                <label class="filter-checkbox-option">
                    <input type="radio" name="brand_id" value="${brand.id}"
                        ${String(brand.id) === filterState.brand_id ? 'checked' : ''}>
                    <span>${escapeHtml(brand.name)}</span>
                </label>
            `)
            .join('');
    } catch (error) {
        container.innerHTML = '<p class="text-muted">Không thể tải thương hiệu.</p>';
    }
}

/**
 * Dựng HTML cho một thẻ sản phẩm (product card), dùng chung cho danh
 * sách sản phẩm, sản phẩm liên quan, sản phẩm bán chạy...
 *
 * @param {object} product - Đối tượng sản phẩm từ API.
 * @returns {string} Chuỗi HTML của thẻ sản phẩm.
 */
export function renderProductCard(product) {
    const hasDiscount = product.sale_price && product.sale_price < product.price;
    const discountPercent = hasDiscount
        ? Math.round((1 - product.sale_price / product.price) * 100)
        : 0;

    return `
        <a href="/products/${escapeHtml(product.slug)}" class="product-card">
            <div class="product-card-image-wrap">
                <img src="${escapeHtml(product.primary_image_url || '/static/images/placeholder-product.png')}"
                     alt="${escapeHtml(product.name)}" class="product-card-image" loading="lazy">
                ${hasDiscount ? `<span class="badge badge-danger product-card-badge">-${discountPercent}%</span>` : ''}
            </div>
            <div class="product-card-body">
                <span class="product-card-name">${escapeHtml(product.name)}</span>
                <div class="product-card-price-row">
                    <span class="product-card-price-current text-mono">${formatCurrency(product.current_price ?? product.price)}</span>
                    ${hasDiscount ? `<span class="product-card-price-original text-mono">${formatCurrency(product.price)}</span>` : ''}
                </div>
            </div>
        </a>
    `;
}

/**
 * Dựng HTML phân trang dựa trên metadata trả về từ API.
 *
 * @param {object} meta - Metadata phân trang (page, total_pages, ...).
 * @param {Function} onPageClick - Callback được gọi khi người dùng chọn trang.
 * @returns {string} Chuỗi HTML phân trang.
 */
export function renderPagination(meta, onPageClickId) {
    if (!meta || meta.total_pages <= 1) {
        return '';
    }

    const buttons = [];
    const current = meta.page;
    const total = meta.total_pages;

    buttons.push(`<button type="button" class="pagination-btn" data-page="${current - 1}" ${!meta.has_prev ? 'disabled' : ''}>&laquo;</button>`);

    for (let pageNumber = 1; pageNumber <= total; pageNumber += 1) {
        if (pageNumber === 1 || pageNumber === total || Math.abs(pageNumber - current) <= 1) {
            buttons.push(`<button type="button" class="pagination-btn ${pageNumber === current ? 'active' : ''}" data-page="${pageNumber}">${pageNumber}</button>`);
        } else if (Math.abs(pageNumber - current) === 2) {
            buttons.push('<span class="pagination-ellipsis">...</span>');
        }
    }

    buttons.push(`<button type="button" class="pagination-btn" data-page="${current + 1}" ${!meta.has_next ? 'disabled' : ''}>&raquo;</button>`);

    return buttons.join('');
}

/**
 * Gắn sự kiện click cho các nút phân trang bên trong một container,
 * gọi lại callback với số trang tương ứng.
 *
 * @param {HTMLElement} container - Phần tử chứa các nút phân trang.
 * @param {Function} onPageChange - Callback nhận vào số trang mới.
 */
function bindPaginationEvents(container, onPageChange) {
    container.addEventListener('click', (event) => {
        const button = event.target.closest('.pagination-btn');

        if (!button || button.disabled) {
            return;
        }

        onPageChange(Number(button.dataset.page));
    });
}

/**
 * Tải danh sách sản phẩm từ API dựa trên filterState hiện tại, và
 * render kết quả ra lưới sản phẩm.
 */
async function loadProductList() {
    const grid = document.getElementById('product-list-grid');
    const emptyState = document.getElementById('product-list-empty-state');
    const resultCountEl = document.getElementById('product-result-count');
    const paginationContainer = document.getElementById('product-pagination');

    if (!grid) {
        return;
    }

    grid.innerHTML = '<div class="product-card-skeleton skeleton"></div>'.repeat(8);
    emptyState.classList.add('hidden');

    try {
        const query = {
            keyword: filterState.keyword,
            category_id: filterState.category_id,
            brand_id: filterState.brand_id,
            min_price: filterState.min_price,
            max_price: filterState.max_price,
            gender: filterState.gender,
            sort_by: filterState.sort_by,
            sort_direction: filterState.sort_direction,
            page: filterState.page,
            per_page: PRODUCTS_PER_PAGE,
        };

        filterState.frame_shape.forEach((shape, index) => {
            query[`frame_shape_${index}`] = shape;
        });

        const { data: products, meta } = await apiClient.get('/products', query);

        if (products.length === 0) {
            grid.innerHTML = '';
            emptyState.classList.remove('hidden');
        } else {
            grid.innerHTML = products.map(renderProductCard).join('');
        }

        if (resultCountEl) {
            resultCountEl.textContent = `Tìm thấy ${meta.total_items} sản phẩm`;
        }

        paginationContainer.innerHTML = renderPagination(meta);

        syncUrlWithFilterState();
    } catch (error) {
        grid.innerHTML = '<p class="text-muted">Không thể tải danh sách sản phẩm. Vui lòng thử lại.</p>';
    }
}

/**
 * Gắn sự kiện cho toàn bộ form bộ lọc (submit, thay đổi sắp xếp, reset).
 */
function bindFilterEvents() {
    const filterForm = document.getElementById('product-filter-form');
    const sortSelect = document.getElementById('product-sort-select');
    const resetBtn = document.getElementById('filter-reset-btn');
    const emptyResetBtn = document.getElementById('empty-state-reset-btn');
    const paginationContainer = document.getElementById('product-pagination');
    const mobileToggle = document.getElementById('product-filter-mobile-toggle');
    const sidebar = document.getElementById('product-filter-sidebar');

    if (filterForm) {
        filterForm.addEventListener('submit', (event) => {
            event.preventDefault();

            const formData = new FormData(filterForm);

            filterState.keyword = formData.get('keyword')?.trim() || '';
            filterState.category_id = formData.get('category_id') || '';
            filterState.brand_id = formData.get('brand_id') || '';
            filterState.min_price = formData.get('min_price') || '';
            filterState.max_price = formData.get('max_price') || '';
            filterState.gender = formData.get('gender') || '';
            filterState.frame_shape = formData.getAll('frame_shape');
            filterState.page = 1;

            loadProductList();
            sidebar.classList.remove('is-open');
        });
    }

    if (sortSelect) {
        sortSelect.value = `${filterState.sort_by}-${filterState.sort_direction}`;

        sortSelect.addEventListener('change', () => {
            const [sortBy, sortDirection] = sortSelect.value.split('-');
            filterState.sort_by = sortBy;
            filterState.sort_direction = sortDirection;
            filterState.page = 1;
            loadProductList();
        });
    }

    const resetFilters = () => {
        filterState.keyword = '';
        filterState.category_id = '';
        filterState.brand_id = '';
        filterState.min_price = '';
        filterState.max_price = '';
        filterState.gender = '';
        filterState.frame_shape = [];
        filterState.page = 1;

        if (filterForm) {
            filterForm.reset();
        }

        loadProductList();
    };

    if (resetBtn) {
        resetBtn.addEventListener('click', resetFilters);
    }

    if (emptyResetBtn) {
        emptyResetBtn.addEventListener('click', resetFilters);
    }

    if (paginationContainer) {
        bindPaginationEvents(paginationContainer, (page) => {
            filterState.page = page;
            loadProductList();
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });
    }

    if (mobileToggle && sidebar) {
        mobileToggle.addEventListener('click', () => {
            sidebar.classList.add('is-open');
        });
    }
}

/**
 * Điểm khởi chạy cho trang danh sách sản phẩm.
 */
function initProductListPage() {
    const grid = document.getElementById('product-list-grid');

    if (!grid) {
        return;
    }

    readFilterStateFromUrl();
    loadCategoryFilterOptions();
    loadBrandFilterOptions();
    bindFilterEvents();
    loadProductList();
}

document.addEventListener('DOMContentLoaded', initProductListPage);