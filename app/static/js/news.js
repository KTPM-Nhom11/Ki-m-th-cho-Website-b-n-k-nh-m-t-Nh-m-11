/**
 * news.js
 * Xử lý logic cho 2 trang: news/list.html và news/detail.html.
 * Chỉ một trong các hàm init tương ứng sẽ chạy, tùy vào phần tử nào
 * tồn tại trên trang hiện tại.
 */

import { apiClient, formatDate, escapeHtml, getLastPathSegment } from './api_client.js';
import { renderPagination } from './product.js';

let newsListCurrentPage = 1;

/* ============================================================
   TRANG DANH SÁCH BÀI VIẾT (news/list.html)
   ============================================================ */

/**
 * Dựng một phần tử DOM thẻ bài viết từ template.
 *
 * @param {object} news - Đối tượng News từ API.
 * @returns {HTMLElement} Phần tử <article> đã điền đầy đủ dữ liệu.
 */
function buildNewsCardElement(news) {
    const template = document.getElementById('news-card-template');
    const node = template.content.cloneNode(true);

    const link = node.querySelector('.news-card-link');
    link.href = `/news/${news.slug}`;

    const image = node.querySelector('.news-card-image');
    image.src = news.thumbnail_url || '/static/images/placeholder-news.png';
    image.alt = news.title;

    node.querySelector('.news-card-date').textContent = formatDate(news.published_at);
    node.querySelector('.news-card-title').textContent = news.title;
    node.querySelector('.news-card-summary').textContent = news.summary || '';

    return node;
}

/**
 * Tải danh sách bài viết đã xuất bản theo trang hiện tại.
 */
async function loadNewsList() {
    const gridEl = document.getElementById('news-list-grid');
    const loadingEl = document.getElementById('news-list-loading');
    const emptyEl = document.getElementById('news-list-empty');
    const paginationEl = document.getElementById('news-list-pagination');

    loadingEl.classList.remove('hidden');
    emptyEl.classList.add('hidden');
    gridEl.innerHTML = '';

    try {
        const { data: newsItems, meta } = await apiClient.get('/news', {
            page: newsListCurrentPage,
            per_page: 9,
        });

        loadingEl.classList.add('hidden');

        if (newsItems.length === 0) {
            emptyEl.classList.remove('hidden');
            return;
        }

        newsItems.forEach((news) => {
            gridEl.appendChild(buildNewsCardElement(news));
        });

        paginationEl.innerHTML = renderPagination(meta);
        bindNewsListPaginationEvents(paginationEl);
    } catch (error) {
        loadingEl.classList.add('hidden');
        gridEl.innerHTML = '<p class="text-muted">Không thể tải danh sách bài viết.</p>';
    }
}

/**
 * Gắn sự kiện phân trang cho danh sách bài viết.
 *
 * @param {HTMLElement} container - Container chứa nút phân trang.
 */
function bindNewsListPaginationEvents(container) {
    container.addEventListener('click', (event) => {
        const button = event.target.closest('.pagination-btn');

        if (!button || button.disabled) {
            return;
        }

        newsListCurrentPage = Number(button.dataset.page);
        loadNewsList();
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }, { once: true });
}

/**
 * Điểm khởi chạy cho trang danh sách bài viết.
 */
function initNewsListPage() {
    const gridEl = document.getElementById('news-list-grid');

    if (!gridEl) {
        return;
    }

    loadNewsList();
}

/* ============================================================
   TRANG CHI TIẾT BÀI VIẾT (news/detail.html)
   ============================================================ */

/**
 * Render các nút chia sẻ mạng xã hội dựa trên URL hiện tại.
 *
 * @param {string} title - Tiêu đề bài viết, dùng làm nội dung chia sẻ.
 */
function renderShareButtons(title) {
    const container = document.getElementById('news-detail-share-buttons');
    const currentUrl = encodeURIComponent(window.location.href);
    const encodedTitle = encodeURIComponent(title);

    container.innerHTML = `
        <a href="https://www.facebook.com/sharer/sharer.php?u=${currentUrl}" target="_blank" rel="noopener noreferrer" aria-label="Chia sẻ lên Facebook">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M22 12a10 10 0 1 0-11.5 9.9v-7H8v-2.9h2.5V9.8c0-2.5 1.5-3.9 3.8-3.9 1.1 0 2.2.2 2.2.2v2.5h-1.3c-1.2 0-1.6.8-1.6 1.6v1.9h2.8L15.9 15h-2.3v7A10 10 0 0 0 22 12z"></path></svg>
        </a>
        <a href="https://twitter.com/intent/tweet?url=${currentUrl}&text=${encodedTitle}" target="_blank" rel="noopener noreferrer" aria-label="Chia sẻ lên Twitter/X">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M18.9 2H22l-7.6 8.7L23 22h-6.9l-5.4-6.6L4.3 22H1.2l8.1-9.3L1 2h7l4.9 6z"></path></svg>
        </a>
    `;
}

/**
 * Tải và render danh sách bài viết khác (gợi ý ở cuối trang).
 *
 * @param {string} excludeSlug - Slug của bài viết hiện tại, tránh
 *     hiển thị lại chính nó trong danh sách gợi ý.
 */
async function loadRecentNews(excludeSlug) {
    const gridEl = document.getElementById('news-recent-grid');

    try {
        const { data: newsItems } = await apiClient.get('/news/recent', { limit: 4 });
        const filteredItems = newsItems.filter((news) => news.slug !== excludeSlug).slice(0, 3);

        gridEl.innerHTML = '';
        filteredItems.forEach((news) => {
            gridEl.appendChild(buildNewsCardElement(news));
        });
    } catch (error) {
        gridEl.innerHTML = '';
    }
}

/**
 * Tải chi tiết bài viết theo slug lấy từ URL và render toàn bộ giao diện.
 */
async function loadNewsDetail() {
    const loadingEl = document.getElementById('news-detail-loading');
    const notFoundEl = document.getElementById('news-detail-not-found');
    const articleEl = document.getElementById('news-detail-article');

    const slug = getLastPathSegment();

    try {
        const { data: news } = await apiClient.get(`/news/${slug}`);

        document.title = `${news.title} - Eyewear Shop`;
        document.getElementById('news-detail-breadcrumb-title').textContent = news.title;
        document.getElementById('news-detail-date').textContent = formatDate(news.published_at);
        document.getElementById('news-detail-title').textContent = news.title;
        document.getElementById('news-detail-author').textContent = `Đăng bởi ${news.author_name || 'Eyewear Shop'}`;

        const thumbImage = document.getElementById('news-detail-thumb-image');
        thumbImage.src = news.thumbnail_url || '/static/images/placeholder-news.png';
        thumbImage.alt = news.title;

        document.getElementById('news-detail-content').innerHTML = escapeHtml(news.content).replace(/\n/g, '<br>');

        renderShareButtons(news.title);

        loadingEl.classList.add('hidden');
        articleEl.classList.remove('hidden');

        loadRecentNews(news.slug);
    } catch (error) {
        loadingEl.classList.add('hidden');
        notFoundEl.classList.remove('hidden');
    }
}

/**
 * Điểm khởi chạy cho trang chi tiết bài viết.
 */
function initNewsDetailPage() {
    const articleEl = document.getElementById('news-detail-article');

    if (!articleEl) {
        return;
    }

    loadNewsDetail();
}

/* ============================================================
   ĐIỂM KHỞI CHẠY CHUNG
   ============================================================ */
function initNewsPages() {
    initNewsListPage();
    initNewsDetailPage();
}

document.addEventListener('DOMContentLoaded', initNewsPages);