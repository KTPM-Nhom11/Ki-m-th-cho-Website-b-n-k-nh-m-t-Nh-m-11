/**
 * product_detail.js
 * Xử lý logic cho trang chi tiết sản phẩm (product/detail.html):
 * hiển thị thông tin, gallery ảnh, thêm vào giỏ hàng, tab mô tả/đánh
 * giá, viết đánh giá, và sản phẩm liên quan.
 */

import { apiClient, ApiError, formatCurrency, escapeHtml, formatDate, showToast, getLastPathSegment } from './api_client.js';
import { renderProductCard, renderPagination } from './product.js';
import { updateCartBadge } from './layout.js';

let currentProduct = null;
let currentUser = null;
let reviewCurrentPage = 1;

/**
 * Lấy slug sản phẩm hiện tại từ đường dẫn URL.
 *
 * @returns {string} Slug sản phẩm.
 */
function getProductSlugFromUrl() {
    return getLastPathSegment();
}

/**
 * Kiểm tra trạng thái đăng nhập hiện tại (dùng để quyết định hiển thị
 * form viết đánh giá).
 */
async function checkCurrentUser() {
    try {
        const { data: user } = await apiClient.get('/auth/me');
        currentUser = user;
    } catch (error) {
        currentUser = null;
    }
}

/**
 * Render breadcrumb dựa trên thông tin sản phẩm.
 *
 * @param {object} product - Đối tượng sản phẩm.
 */
function renderBreadcrumb(product) {
    const container = document.getElementById('product-breadcrumb');

    if (!container) {
        return;
    }

    container.innerHTML = `
        <a href="/">Trang chủ</a>
        <span aria-hidden="true">/</span>
        <a href="/products">Sản phẩm</a>
        <span aria-hidden="true">/</span>
        <span>${escapeHtml(product.name)}</span>
    `;
}

/**
 * Render gallery ảnh sản phẩm (ảnh chính + thumbnail).
 *
 * @param {Array<object>} images - Danh sách ảnh sản phẩm.
 */
function renderGallery(images) {
    const mainImageEl = document.getElementById('product-gallery-main-image');
    const thumbsContainer = document.getElementById('product-gallery-thumbs');

    const galleryImages = images.length > 0
        ? images
        : [{ id: 0, image_url: '/static/images/placeholder-product.png' }];

    mainImageEl.src = galleryImages[0].image_url;
    mainImageEl.alt = currentProduct.name;

    thumbsContainer.innerHTML = galleryImages
        .map((image, index) => `
            <button type="button" class="product-gallery-thumb ${index === 0 ? 'active' : ''}" data-image-url="${escapeHtml(image.image_url)}">
                <img src="${escapeHtml(image.image_url)}" alt="Ảnh ${index + 1}">
            </button>
        `)
        .join('');

    thumbsContainer.querySelectorAll('.product-gallery-thumb').forEach((thumb) => {
        thumb.addEventListener('click', () => {
            mainImageEl.src = thumb.dataset.imageUrl;
            thumbsContainer.querySelectorAll('.product-gallery-thumb').forEach((t) => t.classList.remove('active'));
            thumb.classList.add('active');
        });
    });
}

/**
 * Render toàn bộ thông tin cơ bản của sản phẩm vào DOM.
 *
 * @param {object} product - Đối tượng sản phẩm.
 */
function renderProductInfo(product) {
    document.getElementById('product-name').textContent = product.name;
    document.title = `${product.name} - Eyewear Shop`;

    document.getElementById('product-price-current').textContent = formatCurrency(product.current_price);

    const hasDiscount = product.sale_price && product.sale_price < product.price;
    const originalPriceEl = document.getElementById('product-price-original');
    const discountBadge = document.getElementById('product-discount-badge');

    if (hasDiscount) {
        originalPriceEl.textContent = formatCurrency(product.price);
        originalPriceEl.classList.remove('hidden');

        const percent = Math.round((1 - product.sale_price / product.price) * 100);
        discountBadge.textContent = `-${percent}%`;
        discountBadge.classList.remove('hidden');
    }

    const stockStatusEl = document.getElementById('product-stock-status');
    if (product.is_in_stock) {
        stockStatusEl.textContent = `Còn hàng (${product.stock_quantity} sản phẩm)`;
        stockStatusEl.classList.add('in-stock');
    } else {
        stockStatusEl.textContent = 'Tạm hết hàng';
        stockStatusEl.classList.add('out-of-stock');
    }

    const genderLabels = { male: 'Nam', female: 'Nữ', unisex: 'Unisex' };

    document.getElementById('product-attributes').innerHTML = `
        <div class="product-attribute-item">
            <span class="product-attribute-label">Mã sản phẩm</span>
            <span class="product-attribute-value text-mono">${escapeHtml(product.sku)}</span>
        </div>
        <div class="product-attribute-item">
            <span class="product-attribute-label">Giới tính</span>
            <span class="product-attribute-value">${genderLabels[product.gender] || product.gender}</span>
        </div>
        ${product.frame_shape ? `
        <div class="product-attribute-item">
            <span class="product-attribute-label">Hình dáng gọng</span>
            <span class="product-attribute-value">${escapeHtml(product.frame_shape)}</span>
        </div>` : ''}
        ${product.frame_material ? `
        <div class="product-attribute-item">
            <span class="product-attribute-label">Chất liệu</span>
            <span class="product-attribute-value">${escapeHtml(product.frame_material)}</span>
        </div>` : ''}
    `;

    document.getElementById('product-description-content').innerHTML = product.description
        ? `<p>${escapeHtml(product.description).replace(/\n/g, '<br>')}</p>`
        : '<p class="text-muted">Chưa có mô tả cho sản phẩm này.</p>';

    if (!product.is_in_stock) {
        document.getElementById('add-to-cart-btn').disabled = true;
        document.getElementById('buy-now-btn').disabled = true;
    }
}

/**
 * Render tổng quan đánh giá (dùng cho cả header và tab đánh giá).
 *
 * @param {object} summary - Dữ liệu tổng quan từ API rating summary.
 */
function renderRatingSummary(summary) {
    const headerContainer = document.getElementById('product-rating-summary');
    const tabContainer = document.getElementById('review-summary-block');

    const starsHtml = renderStaticStars(summary.average_rating);

    headerContainer.innerHTML = `
        <span class="star-rating">${starsHtml}</span>
        <span>${summary.average_rating.toFixed(1)} (${summary.total_reviews} đánh giá)</span>
    `;

    const distributionRows = [5, 4, 3, 2, 1]
        .map((star) => {
            const count = summary.rating_distribution[star] || 0;
            const percent = summary.total_reviews > 0 ? (count / summary.total_reviews) * 100 : 0;

            return `
                <div class="review-summary-bar-row">
                    <span>${star} sao</span>
                    <div class="review-summary-bar-track">
                        <div class="review-summary-bar-fill" style="width: ${percent}%"></div>
                    </div>
                    <span>${count}</span>
                </div>
            `;
        })
        .join('');

    tabContainer.innerHTML = `
        <div class="review-summary-average">
            <span class="review-summary-average-value">${summary.average_rating.toFixed(1)}</span>
            <span class="star-rating">${starsHtml}</span>
            <p class="text-muted">${summary.total_reviews} đánh giá</p>
        </div>
        <div class="review-summary-distribution">${distributionRows}</div>
    `;
}

/**
 * Render chuỗi HTML biểu diễn số sao tĩnh (dùng cho hiển thị, không
 * phải input).
 *
 * @param {number} rating - Điểm đánh giá trung bình (có thể lẻ).
 * @returns {string} Chuỗi HTML ký tự sao.
 */
function renderStaticStars(rating) {
    const roundedRating = Math.round(rating);
    let starsHtml = '';

    for (let i = 1; i <= 5; i += 1) {
        starsHtml += i <= roundedRating ? '&#9733;' : '&#9734;';
    }

    return starsHtml;
}

/**
 * Render form viết đánh giá nếu người dùng đã đăng nhập. Việc kiểm
 * tra điều kiện "đã mua hàng" thực sự do backend đảm nhiệm; ở đây chỉ
 * hiển thị form cho người dùng đã đăng nhập, lỗi "chưa mua hàng" sẽ
 * được hiển thị khi submit nếu backend từ chối.
 */
function renderReviewForm() {
    const container = document.getElementById('review-form-block');

    if (!currentUser) {
        container.innerHTML = `
            <p class="text-muted">Vui lòng <a href="/login" class="auth-link">đăng nhập</a> để viết đánh giá cho sản phẩm này.</p>
        `;
        return;
    }

    container.innerHTML = `
        <h4>Viết đánh giá của bạn</h4>
        <div class="star-rating-input" id="review-star-input">
            ${[1, 2, 3, 4, 5].map((star) => `<button type="button" class="star-btn" data-star="${star}">&#9733;</button>`).join('')}
        </div>
        <input type="hidden" id="review-rating-value" value="0">
        <div class="form-group">
            <label for="review-comment-input" class="sr-only">Nội dung đánh giá</label>
            <textarea id="review-comment-input" class="form-control" rows="3" placeholder="Chia sẻ trải nghiệm của bạn về sản phẩm..."></textarea>
        </div>
        <div class="alert alert-danger hidden" id="review-form-error"></div>
        <button type="button" class="btn btn-primary btn-sm" id="submit-review-btn">Gửi đánh giá</button>
    `;

    bindReviewFormEvents();
}

/**
 * Gắn sự kiện cho form viết đánh giá (chọn sao, submit).
 */
function bindReviewFormEvents() {
    const starButtons = document.querySelectorAll('#review-star-input .star-btn');
    const ratingInput = document.getElementById('review-rating-value');

    starButtons.forEach((button) => {
        button.addEventListener('click', () => {
            const selectedStar = Number(button.dataset.star);
            ratingInput.value = selectedStar;

            starButtons.forEach((btn) => {
                btn.classList.toggle('active', Number(btn.dataset.star) <= selectedStar);
            });
        });
    });

    document.getElementById('submit-review-btn').addEventListener('click', async () => {
        const errorAlert = document.getElementById('review-form-error');
        errorAlert.classList.add('hidden');

        const rating = Number(ratingInput.value);
        const comment = document.getElementById('review-comment-input').value.trim();

        if (rating === 0) {
            errorAlert.textContent = 'Vui lòng chọn số sao đánh giá.';
            errorAlert.classList.remove('hidden');
            return;
        }

        try {
            await apiClient.post('/reviews', {
                product_id: currentProduct.id,
                rating,
                comment: comment || null,
            });

            showToast('Cảm ơn bạn đã gửi đánh giá!', 'success');
            loadReviews(1);
            loadRatingSummary();
            renderReviewForm();
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể gửi đánh giá.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
        }
    });
}

/**
 * Tải và render tổng quan đánh giá.
 */
async function loadRatingSummary() {
    try {
        const { data: summary } = await apiClient.get(`/products/${currentProduct.id}/reviews/summary`);
        renderRatingSummary(summary);
    } catch (error) {
        // Bỏ qua lỗi tải tổng quan đánh giá, không chặn hiển thị trang
    }
}

/**
 * Tải và render danh sách đánh giá của sản phẩm, có phân trang.
 *
 * @param {number} page - Số trang cần tải.
 */
async function loadReviews(page = 1) {
    reviewCurrentPage = page;

    const listContainer = document.getElementById('review-list-block');
    const paginationContainer = document.getElementById('review-pagination');

    try {
        const { data: reviews, meta } = await apiClient.get(`/products/${currentProduct.id}/reviews`, {
            page,
            per_page: 5,
        });

        listContainer.innerHTML = reviews.length > 0
            ? reviews.map((review) => `
                <div class="review-item">
                    <div class="review-item-header">
                        <span class="review-item-reviewer">${escapeHtml(review.reviewer_name || 'Ẩn danh')}</span>
                        <span class="star-rating">${renderStaticStars(review.rating)}</span>
                        <span class="review-item-date">${formatDate(review.created_at)}</span>
                        ${review.is_verified_purchase ? '<span class="badge badge-success review-item-verified-badge">Đã mua hàng</span>' : ''}
                    </div>
                    <p>${escapeHtml(review.comment || '')}</p>
                </div>
            `).join('')
            : '<p class="text-muted">Chưa có đánh giá nào cho sản phẩm này. Hãy là người đầu tiên!</p>';

        paginationContainer.innerHTML = renderPagination(meta);

        bindReviewPaginationEvents(paginationContainer);
    } catch (error) {
        listContainer.innerHTML = '<p class="text-muted">Không thể tải đánh giá.</p>';
    }
}

/**
 * Gắn sự kiện phân trang cho danh sách đánh giá.
 *
 * @param {HTMLElement} container - Container chứa nút phân trang.
 */
function bindReviewPaginationEvents(container) {
    container.addEventListener('click', (event) => {
        const button = event.target.closest('.pagination-btn');

        if (!button || button.disabled) {
            return;
        }

        loadReviews(Number(button.dataset.page));
    }, { once: true });
}

/**
 * Tải và render sản phẩm liên quan.
 */
async function loadRelatedProducts() {
    const grid = document.getElementById('related-product-grid');

    try {
        const { data: relatedProducts } = await apiClient.get(`/products/${currentProduct.id}/related`, { limit: 8 });

        grid.innerHTML = relatedProducts.length > 0
            ? relatedProducts.map(renderProductCard).join('')
            : '<p class="text-muted">Chưa có sản phẩm liên quan.</p>';
    } catch (error) {
        grid.innerHTML = '';
    }
}

/**
 * Gắn sự kiện cho bộ đếm số lượng.
 */
function bindQuantityStepper() {
    const input = document.getElementById('product-quantity-input');
    const decreaseBtn = document.getElementById('quantity-decrease-btn');
    const increaseBtn = document.getElementById('quantity-increase-btn');

    decreaseBtn.addEventListener('click', () => {
        const currentValue = Number(input.value) || 1;
        input.value = Math.max(1, currentValue - 1);
    });

    increaseBtn.addEventListener('click', () => {
        const currentValue = Number(input.value) || 1;
        input.value = Math.min(20, currentValue + 1);
    });
}

/**
 * Thêm sản phẩm hiện tại vào giỏ hàng.
 *
 * @param {boolean} redirectToCart - Nếu True, chuyển thẳng tới trang
 *     giỏ hàng sau khi thêm thành công (dùng cho nút "Mua ngay").
 */
async function addCurrentProductToCart(redirectToCart) {
    if (!currentUser) {
        window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
        return;
    }

    const quantity = Number(document.getElementById('product-quantity-input').value) || 1;

    try {
        const { data: cartItem } = await apiClient.post('/cart/items', {
            product_id: currentProduct.id,
            quantity,
        });

        const { data: cartSummary } = await apiClient.get('/cart');
        updateCartBadge(cartSummary.total_quantity);

        if (redirectToCart) {
            window.location.href = '/cart';
        } else {
            showToast('Đã thêm sản phẩm vào giỏ hàng!', 'success');
        }
    } catch (error) {
        const message = error instanceof ApiError ? error.message : 'Không thể thêm vào giỏ hàng.';
        showToast(message, 'danger');
    }
}

/**
 * Gắn sự kiện chuyển tab (mô tả / đánh giá).
 */
function bindTabEvents() {
    const descriptionTrigger = document.getElementById('tab-trigger-description');
    const reviewsTrigger = document.getElementById('tab-trigger-reviews');
    const descriptionPanel = document.getElementById('tab-panel-description');
    const reviewsPanel = document.getElementById('tab-panel-reviews');

    descriptionTrigger.addEventListener('click', () => {
        descriptionTrigger.classList.add('active');
        reviewsTrigger.classList.remove('active');
        descriptionPanel.classList.remove('hidden');
        reviewsPanel.classList.add('hidden');
    });

    reviewsTrigger.addEventListener('click', () => {
        reviewsTrigger.classList.add('active');
        descriptionTrigger.classList.remove('active');
        reviewsPanel.classList.remove('hidden');
        descriptionPanel.classList.add('hidden');
    });
}

/**
 * Điểm khởi chạy cho trang chi tiết sản phẩm.
 */
async function initProductDetailPage() {
    const layoutContainer = document.getElementById('product-detail-layout');

    if (!layoutContainer) {
        return;
    }

    const loadingEl = document.getElementById('product-detail-loading');
    const notFoundEl = document.getElementById('product-detail-not-found');
    const tabsEl = document.getElementById('product-detail-tabs');

    const slug = getProductSlugFromUrl();

    await checkCurrentUser();

    try {
        const { data: product } = await apiClient.get(`/products/${slug}`);
        currentProduct = product;

        renderBreadcrumb(product);
        renderGallery(product.images || []);
        renderProductInfo(product);
        renderReviewForm();

        loadingEl.classList.add('hidden');
        layoutContainer.classList.remove('hidden');
        tabsEl.classList.remove('hidden');

        bindQuantityStepper();
        bindTabEvents();

        document.getElementById('add-to-cart-btn').addEventListener('click', () => addCurrentProductToCart(false));
        document.getElementById('buy-now-btn').addEventListener('click', () => addCurrentProductToCart(true));

        loadRatingSummary();
        loadReviews(1);
        loadRelatedProducts();
    } catch (error) {
        loadingEl.classList.add('hidden');
        notFoundEl.classList.remove('hidden');
    }
}

document.addEventListener('DOMContentLoaded', initProductDetailPage);