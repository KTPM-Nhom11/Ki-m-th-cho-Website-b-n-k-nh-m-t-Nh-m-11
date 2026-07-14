/**
 * admin_news.js
 * Xử lý logic cho trang quản lý bài viết (admin/news_manage.html):
 * lọc theo trạng thái xuất bản, CRUD bài viết, và toggle xuất bản/gỡ.
 */

import { apiClient, ApiError, formatDate, escapeHtml } from './api_client.js';
import { renderPagination } from './product.js';

let currentPage = 1;
let newsCache = [];

const STATUS_LABELS = {
    published: 'Đã xuất bản',
    draft: 'Bản nháp',
};

/**
 * Dựng một phần tử DOM dòng bài viết trong bảng quản trị từ template.
 *
 * @param {object} news - Đối tượng News từ API.
 * @returns {HTMLElement} Phần tử <tr> đã điền đầy đủ dữ liệu.
 */
function buildNewsRowElement(news) {
    const template = document.getElementById('admin-news-row-template');
    const node = template.content.cloneNode(true);

    const row = node.querySelector('tr');
    row.dataset.newsId = news.id;

    const thumb = node.querySelector('.admin-news-thumb');
    thumb.src = news.thumbnail_url || '/static/images/placeholder-news.png';
    thumb.alt = news.title;

    node.querySelector('.admin-news-title').textContent = news.title;
    node.querySelector('.admin-news-author').textContent = news.author_name || '-';
    node.querySelector('.admin-news-date').textContent = formatDate(news.created_at);

    const statusBadge = node.querySelector('.admin-news-status');
    const statusKey = news.is_published ? 'published' : 'draft';
    statusBadge.textContent = STATUS_LABELS[statusKey];
    statusBadge.classList.add(`badge-status-${statusKey}`);

    const toggleBtn = node.querySelector('.admin-news-toggle-publish-btn');
    toggleBtn.textContent = news.is_published ? 'Gỡ xuất bản' : 'Xuất bản';
    toggleBtn.dataset.currentlyPublished = String(news.is_published);

    return node;
}

/**
 * Tải danh sách bài viết theo bộ lọc trạng thái và trang hiện tại.
 */
async function loadNews() {
    const tbody = document.getElementById('admin-news-tbody');
    const loadingEl = document.getElementById('admin-news-loading');
    const emptyEl = document.getElementById('admin-news-empty');
    const paginationEl = document.getElementById('admin-news-pagination');

    loadingEl.classList.remove('hidden');
    emptyEl.classList.add('hidden');
    tbody.innerHTML = '';

    const statusFilter = document.getElementById('admin-news-status-filter').value;

    try {
        const { data: newsItems, meta } = await apiClient.get('/admin/news', {
            is_published: statusFilter,
            page: currentPage,
            per_page: 15,
        });

        newsCache = newsItems;
        loadingEl.classList.add('hidden');

        if (newsItems.length === 0) {
            emptyEl.classList.remove('hidden');
            return;
        }

        newsItems.forEach((news) => {
            tbody.appendChild(buildNewsRowElement(news));
        });

        paginationEl.innerHTML = renderPagination(meta);
        bindPaginationEvents(paginationEl);
    } catch (error) {
        loadingEl.classList.add('hidden');
        tbody.innerHTML = '<tr><td colspan="6" class="text-muted text-center">Không thể tải danh sách bài viết.</td></tr>';
    }
}

/**
 * Gắn sự kiện phân trang cho bảng bài viết.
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
        loadNews();
    }, { once: true });
}

/**
 * Gắn sự kiện cho bộ lọc trạng thái xuất bản.
 */
function bindFilterEvents() {
    document.getElementById('admin-news-status-filter').addEventListener('change', () => {
        currentPage = 1;
        loadNews();
    });
}

/**
 * Mở modal bài viết ở chế độ viết mới (form trống).
 */
function openNewsModalForCreate() {
    document.getElementById('news-modal-title').textContent = 'Viết bài mới';
    document.getElementById('news-form').reset();
    document.getElementById('news-id-input').value = '';
    document.getElementById('news-form-error-alert').classList.add('hidden');
    document.getElementById('news-modal').classList.remove('hidden');
}

/**
 * Mở modal bài viết ở chế độ chỉnh sửa, điền sẵn dữ liệu hiện có.
 *
 * @param {string} newsId - Id bài viết cần sửa.
 */
function openNewsModalForEdit(newsId) {
    const news = newsCache.find((item) => String(item.id) === String(newsId));

    if (!news) {
        return;
    }

    document.getElementById('news-modal-title').textContent = 'Chỉnh sửa bài viết';
    document.getElementById('news-id-input').value = news.id;
    document.getElementById('news-form-title').value = news.title;
    document.getElementById('news-form-thumbnail').value = news.thumbnail_url || '';
    document.getElementById('news-form-summary').value = news.summary || '';
    document.getElementById('news-form-content').value = news.content || '';
    document.getElementById('news-form-error-alert').classList.add('hidden');

    const publishCheckbox = document.getElementById('news-form-publish-immediately');
    publishCheckbox.parentElement.classList.add('hidden');

    document.getElementById('news-modal').classList.remove('hidden');
}

/**
 * Gắn sự kiện cho modal bài viết (mở, đóng, submit thêm/sửa).
 */
function bindNewsModalEvents() {
    const modal = document.getElementById('news-modal');
    const openBtn = document.getElementById('open-add-news-modal-btn');
    const closeBtn = document.getElementById('news-modal-close');
    const overlay = document.getElementById('news-modal-overlay');
    const form = document.getElementById('news-form');
    const submitBtn = document.getElementById('news-form-submit-btn');
    const errorAlert = document.getElementById('news-form-error-alert');
    const publishCheckboxWrapper = document.getElementById('news-form-publish-immediately').parentElement;

    const closeModal = () => {
        modal.classList.add('hidden');
        publishCheckboxWrapper.classList.remove('hidden');
    };

    openBtn.addEventListener('click', openNewsModalForCreate);
    closeBtn.addEventListener('click', closeModal);
    overlay.addEventListener('click', closeModal);

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        errorAlert.classList.add('hidden');

        const newsId = document.getElementById('news-id-input').value;
        const formData = new FormData(form);

        submitBtn.disabled = true;

        try {
            if (newsId) {
                await apiClient.put(`/admin/news/${newsId}`, {
                    title: formData.get('title'),
                    thumbnail_url: formData.get('thumbnail_url') || null,
                    summary: formData.get('summary') || null,
                    content: formData.get('content'),
                });
            } else {
                await apiClient.post('/admin/news', {
                    title: formData.get('title'),
                    thumbnail_url: formData.get('thumbnail_url') || null,
                    summary: formData.get('summary') || null,
                    content: formData.get('content'),
                    publish_immediately: formData.get('publish_immediately') === 'on',
                });
            }

            closeModal();
            loadNews();
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể lưu bài viết.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
        } finally {
            submitBtn.disabled = false;
        }
    });
}

/**
 * Gắn sự kiện ủy quyền cho bảng bài viết (xuất bản/gỡ, sửa, xóa).
 */
function bindTableActionEvents() {
    const tbody = document.getElementById('admin-news-tbody');

    tbody.addEventListener('click', async (event) => {
        const row = event.target.closest('tr');

        if (!row) {
            return;
        }

        const newsId = row.dataset.newsId;

        if (event.target.closest('.admin-news-toggle-publish-btn')) {
            const toggleBtn = event.target.closest('.admin-news-toggle-publish-btn');
            const isCurrentlyPublished = toggleBtn.dataset.currentlyPublished === 'true';

            try {
                if (isCurrentlyPublished) {
                    await apiClient.put(`/admin/news/${newsId}/unpublish`);
                } else {
                    await apiClient.put(`/admin/news/${newsId}/publish`);
                }

                loadNews();
            } catch (error) {
                window.alert('Không thể thay đổi trạng thái xuất bản.');
            }
        } else if (event.target.closest('.admin-news-edit-btn')) {
            openNewsModalForEdit(newsId);
        } else if (event.target.closest('.admin-news-delete-btn')) {
            const confirmed = window.confirm('Bạn có chắc chắn muốn xóa bài viết này?');

            if (!confirmed) {
                return;
            }

            try {
                await apiClient.delete(`/admin/news/${newsId}`);
                loadNews();
            } catch (error) {
                window.alert('Không thể xóa bài viết.');
            }
        }
    });
}

/**
 * Điểm khởi chạy cho trang quản lý bài viết.
 */
function initAdminNewsPage() {
    const tbody = document.getElementById('admin-news-tbody');

    if (!tbody) {
        return;
    }

    bindFilterEvents();
    bindNewsModalEvents();
    bindTableActionEvents();
    loadNews();
}

document.addEventListener('DOMContentLoaded', initAdminNewsPage);