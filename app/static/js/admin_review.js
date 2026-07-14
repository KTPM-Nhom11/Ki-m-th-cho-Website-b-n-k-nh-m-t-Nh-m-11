/**
 * admin_review.js
 * Xử lý logic cho trang kiểm duyệt đánh giá (admin/review_manage.html):
 * lọc theo trạng thái hiển thị, ẩn/hiện đánh giá vi phạm, xóa vĩnh viễn.
 */

import { apiClient, ApiError, formatDate, escapeHtml } from './api_client.js';
import { renderPagination } from './product.js';

let currentPage = 1;

const VISIBILITY_LABELS = {
    visible: 'Đang hiển thị',
    hidden: 'Đã ẩn',
};

/**
 * Dựng chuỗi HTML biểu diễn số sao tĩnh.
 *
 * @param {number} rating - Điểm đánh giá (1-5).
 * @returns {string} Chuỗi HTML ký tự sao.
 */
function renderStars(rating) {
    let starsHtml = '';

    for (let i = 1; i <= 5; i += 1) {
        starsHtml += i <= rating ? '&#9733;' : '&#9734;';
    }

    return `<span class="star-rating">${starsHtml}</span>`;
}

/**
 * Dựng một phần tử DOM dòng đánh giá trong bảng quản trị từ template.
 *
 * @param {object} review - Đối tượng Review từ API.
 * @returns {HTMLElement} Phần tử <tr> đã điền đầy đủ dữ liệu.
 */
function buildReviewRowElement(review) {
    const template = document.getElementById('admin-review-row-template');
    const node = template.content.cloneNode(true);

    const row = node.querySelector('tr');
    row.dataset.reviewId = review.id;

    node.querySelector('.admin-review-product').textContent = `Sản phẩm #${review.product_id}`;
    node.querySelector('.admin-review-reviewer').textContent = review.reviewer_name || 'Ẩn danh';
    node.querySelector('.admin-review-rating').innerHTML = renderStars(review.rating);
    node.querySelector('.admin-review-comment').textContent = review.comment || '(Không có nội dung)';
    node.querySelector('.admin-review-date').textContent = formatDate(review.created_at);

    const statusBadge = node.querySelector('.admin-review-status');
    const statusKey = review.is_visible ? 'visible' : 'hidden';
    statusBadge.textContent = VISIBILITY_LABELS[statusKey];
    statusBadge.classList.add(`badge-status-${statusKey}`);

    const toggleBtn = node.querySelector('.admin-review-toggle-visibility-btn');
    toggleBtn.textContent = review.is_visible ? 'Ẩn' : 'Hiện';
    toggleBtn.dataset.currentlyVisible = String(review.is_visible);

    return node;
}

/**
 * Tải danh sách đánh giá theo bộ lọc trạng thái và trang hiện tại.
 */
async function loadReviews() {
    const tbody = document.getElementById('admin-review-tbody');
    const loadingEl = document.getElementById('admin-review-loading');
    const emptyEl = document.getElementById('admin-review-empty');
    const paginationEl = document.getElementById('admin-review-pagination');

    loadingEl.classList.remove('hidden');
    emptyEl.classList.add('hidden');
    tbody.innerHTML = '';

    const visibilityFilter = document.getElementById('admin-review-visibility-filter').value;

    try {
        const { data: reviews, meta } = await apiClient.get('/admin/reviews', {
            is_visible: visibilityFilter,
            page: currentPage,
            per_page: 15,
        });

        loadingEl.classList.add('hidden');

        if (reviews.length === 0) {
            emptyEl.classList.remove('hidden');
            return;
        }

        reviews.forEach((review) => {
            tbody.appendChild(buildReviewRowElement(review));
        });

        paginationEl.innerHTML = renderPagination(meta);
        bindPaginationEvents(paginationEl);
    } catch (error) {
        loadingEl.classList.add('hidden');
        tbody.innerHTML = '<tr><td colspan="7" class="text-muted text-center">Không thể tải danh sách đánh giá.</td></tr>';
    }
}

/**
 * Gắn sự kiện phân trang cho bảng đánh giá.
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
        loadReviews();
    }, { once: true });
}

/**
 * Gắn sự kiện cho bộ lọc trạng thái hiển thị.
 */
function bindFilterEvents() {
    document.getElementById('admin-review-visibility-filter').addEventListener('change', () => {
        currentPage = 1;
        loadReviews();
    });
}

/**
 * Gắn sự kiện ủy quyền cho bảng đánh giá (ẩn/hiện, xóa).
 */
function bindTableActionEvents() {
    const tbody = document.getElementById('admin-review-tbody');

    tbody.addEventListener('click', async (event) => {
        const row = event.target.closest('tr');

        if (!row) {
            return;
        }

        const reviewId = row.dataset.reviewId;

        if (event.target.closest('.admin-review-toggle-visibility-btn')) {
            const toggleBtn = event.target.closest('.admin-review-toggle-visibility-btn');
            const isCurrentlyVisible = toggleBtn.dataset.currentlyVisible === 'true';

            try {
                if (isCurrentlyVisible) {
                    await apiClient.put(`/admin/reviews/${reviewId}/hide`);
                } else {
                    await apiClient.put(`/admin/reviews/${reviewId}/show`);
                }

                loadReviews();
            } catch (error) {
                const message = error instanceof ApiError ? error.message : 'Không thể thay đổi trạng thái đánh giá.';
                window.alert(message);
            }
        } else if (event.target.closest('.admin-review-delete-btn')) {
            const confirmed = window.confirm('Bạn có chắc chắn muốn xóa vĩnh viễn đánh giá này?');

            if (!confirmed) {
                return;
            }

            try {
                await apiClient.delete(`/admin/reviews/${reviewId}`);
                loadReviews();
            } catch (error) {
                const message = error instanceof ApiError ? error.message : 'Không thể xóa đánh giá.';
                window.alert(message);
            }
        }
    });
}

/**
 * Điểm khởi chạy cho trang kiểm duyệt đánh giá.
 */
function initAdminReviewPage() {
    const tbody = document.getElementById('admin-review-tbody');

    if (!tbody) {
        return;
    }

    bindFilterEvents();
    bindTableActionEvents();
    loadReviews();
}

document.addEventListener('DOMContentLoaded', initAdminReviewPage);