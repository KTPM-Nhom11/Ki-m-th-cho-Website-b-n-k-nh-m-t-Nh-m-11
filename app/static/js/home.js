/**
 * home.js
 * Xử lý logic cho trang chủ (home/index.html): hero slider, danh mục
 * nhanh, sản phẩm bán chạy, sản phẩm mới, banner giữa trang, dải
 * thương hiệu, và bài viết mới nhất.
 */

import { apiClient, formatDate, escapeHtml } from './api_client.js';
import { renderProductCard } from './product.js';

const HERO_SLIDE_INTERVAL_MS = 5000;

let heroSlideTimer = null;
let currentHeroSlideIndex = 0;

/**
 * Nạp và render hero slider từ banner vị trí 'home_slider'.
 */
async function loadHeroSlider() {
    const container = document.getElementById('hero-slider');

    if (!container) {
        return;
    }

    try {
        const { data: banners } = await apiClient.get('/banners', { position: 'home_slider' });

        if (banners.length === 0) {
            container.innerHTML = '';
            return;
        }

        const slidesHtml = banners
            .map((banner, index) => `
                <div class="hero-slide ${index === 0 ? 'active' : ''}" data-slide-index="${index}">
                    <img src="${escapeHtml(banner.image_url)}" alt="${escapeHtml(banner.title)}" class="hero-slide-image">
                    <div class="hero-slide-overlay"></div>
                    <div class="hero-slide-content">
                        <div class="hero-slide-content-inner">
                            <h2>${escapeHtml(banner.title)}</h2>
                            ${banner.link_url ? `<a href="${escapeHtml(banner.link_url)}" class="btn btn-accent">Khám phá ngay</a>` : ''}
                        </div>
                    </div>
                </div>
            `)
            .join('');

        const dotsHtml = banners
            .map((_, index) => `<span class="hero-slide-dot ${index === 0 ? 'active' : ''}" data-dot-index="${index}"></span>`)
            .join('');

        container.innerHTML = `
            ${slidesHtml}
            ${banners.length > 1 ? `
                <button type="button" class="hero-slide-nav-btn hero-slide-nav-prev" aria-label="Banner trước">&larr;</button>
                <button type="button" class="hero-slide-nav-btn hero-slide-nav-next" aria-label="Banner sau">&rarr;</button>
                <div class="hero-slide-dots">${dotsHtml}</div>
            ` : ''}
        `;

        if (banners.length > 1) {
            bindHeroSliderControls(banners.length);
            startHeroAutoplay(banners.length);
        }
    } catch (error) {
        container.innerHTML = '';
    }
}

/**
 * Chuyển hero slider tới một slide cụ thể theo chỉ số.
 *
 * @param {number} index - Chỉ số slide cần hiển thị.
 * @param {number} totalSlides - Tổng số slide hiện có.
 */
function goToHeroSlide(index, totalSlides) {
    currentHeroSlideIndex = ((index % totalSlides) + totalSlides) % totalSlides;

    document.querySelectorAll('.hero-slide').forEach((slide) => {
        slide.classList.toggle('active', Number(slide.dataset.slideIndex) === currentHeroSlideIndex);
    });

    document.querySelectorAll('.hero-slide-dot').forEach((dot) => {
        dot.classList.toggle('active', Number(dot.dataset.dotIndex) === currentHeroSlideIndex);
    });
}

/**
 * Gắn sự kiện cho nút điều hướng và dot của hero slider.
 *
 * @param {number} totalSlides - Tổng số slide hiện có.
 */
function bindHeroSliderControls(totalSlides) {
    const prevBtn = document.querySelector('.hero-slide-nav-prev');
    const nextBtn = document.querySelector('.hero-slide-nav-next');

    if (prevBtn) {
        prevBtn.addEventListener('click', () => {
            goToHeroSlide(currentHeroSlideIndex - 1, totalSlides);
            restartHeroAutoplay(totalSlides);
        });
    }

    if (nextBtn) {
        nextBtn.addEventListener('click', () => {
            goToHeroSlide(currentHeroSlideIndex + 1, totalSlides);
            restartHeroAutoplay(totalSlides);
        });
    }

    document.querySelectorAll('.hero-slide-dot').forEach((dot) => {
        dot.addEventListener('click', () => {
            goToHeroSlide(Number(dot.dataset.dotIndex), totalSlides);
            restartHeroAutoplay(totalSlides);
        });
    });
}

/**
 * Bắt đầu tự động chuyển slide theo chu kỳ.
 *
 * @param {number} totalSlides - Tổng số slide hiện có.
 */
function startHeroAutoplay(totalSlides) {
    heroSlideTimer = setInterval(() => {
        goToHeroSlide(currentHeroSlideIndex + 1, totalSlides);
    }, HERO_SLIDE_INTERVAL_MS);
}

/**
 * Khởi động lại bộ đếm tự động chuyển slide (dùng sau khi người dùng
 * tương tác thủ công, tránh chuyển slide ngay lập tức sau đó).
 *
 * @param {number} totalSlides - Tổng số slide hiện có.
 */
function restartHeroAutoplay(totalSlides) {
    clearInterval(heroSlideTimer);
    startHeroAutoplay(totalSlides);
}

/**
 * Nạp danh sách danh mục vào lưới danh mục nhanh trên trang chủ.
 */
async function loadCategoryQuickGrid() {
    const container = document.getElementById('category-quick-grid');

    if (!container) {
        return;
    }

    try {
        const { data: categories } = await apiClient.get('/categories');
        const topLevelCategories = categories.slice(0, 10);

        container.innerHTML = topLevelCategories
            .map((category) => `
                <a href="/products?category_id=${category.id}" class="category-quick-item">
                    <span class="category-quick-icon">
                        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                            <circle cx="9" cy="12" r="5"></circle><circle cx="17" cy="12" r="4"></circle>
                        </svg>
                    </span>
                    <span class="category-quick-name">${escapeHtml(category.name)}</span>
                </a>
            `)
            .join('');
    } catch (error) {
        container.innerHTML = '';
    }
}

/**
 * Nạp danh sách sản phẩm bán chạy nhất.
 */
async function loadBestSellers() {
    const grid = document.getElementById('best-seller-grid');

    if (!grid) {
        return;
    }

    try {
        const { data: bestSellers } = await apiClient.get('/products/best-sellers', { limit: 8 });

        grid.innerHTML = bestSellers.length > 0
            ? bestSellers.map((item) => renderProductCard(item.product)).join('')
            : '<p class="text-muted">Chưa có dữ liệu sản phẩm bán chạy.</p>';
    } catch (error) {
        grid.innerHTML = '<p class="text-muted">Không thể tải sản phẩm bán chạy.</p>';
    }
}

/**
 * Nạp danh sách sản phẩm mới nhất.
 */
async function loadNewArrivals() {
    const grid = document.getElementById('new-arrival-grid');

    if (!grid) {
        return;
    }

    try {
        const { data: products } = await apiClient.get('/products', {
            sort_by: 'created_at',
            sort_direction: 'desc',
            per_page: 8,
        });

        grid.innerHTML = products.map(renderProductCard).join('');
    } catch (error) {
        grid.innerHTML = '<p class="text-muted">Không thể tải sản phẩm mới.</p>';
    }
}

/**
 * Nạp banner ở vị trí giữa trang chủ.
 */
async function loadHomeMiddleBanner() {
    const container = document.getElementById('home-middle-banner-container');

    if (!container) {
        return;
    }

    try {
        const { data: banners } = await apiClient.get('/banners', { position: 'home_middle' });

        if (banners.length === 0) {
            return;
        }

        const banner = banners[0];

        container.innerHTML = banner.link_url
            ? `<a href="${escapeHtml(banner.link_url)}"><img src="${escapeHtml(banner.image_url)}" alt="${escapeHtml(banner.title)}"></a>`
            : `<img src="${escapeHtml(banner.image_url)}" alt="${escapeHtml(banner.title)}">`;
    } catch (error) {
        container.innerHTML = '';
    }
}

/**
 * Nạp dải logo thương hiệu.
 */
async function loadBrandStrip() {
    const container = document.getElementById('brand-strip');

    if (!container) {
        return;
    }

    try {
        const { data: brands } = await apiClient.get('/brands');

        container.innerHTML = brands
            .filter((brand) => brand.logo_url)
            .map((brand) => `
                <img src="${escapeHtml(brand.logo_url)}" alt="${escapeHtml(brand.name)}" class="brand-strip-item">
            `)
            .join('');
    } catch (error) {
        container.innerHTML = '';
    }
}

/**
 * Nạp danh sách bài viết mới nhất.
 */
async function loadNewsPreview() {
    const grid = document.getElementById('news-preview-grid');

    if (!grid) {
        return;
    }

    try {
        const { data: newsItems } = await apiClient.get('/news/recent', { limit: 3 });

        grid.innerHTML = newsItems
            .map((news) => `
                <article class="news-card card card-hover">
                    <a href="/news/${escapeHtml(news.slug)}" class="news-card-link">
                        <div class="news-card-thumb">
                            <img src="${escapeHtml(news.thumbnail_url || '/static/images/placeholder-news.png')}"
                                 alt="${escapeHtml(news.title)}" class="news-card-image" loading="lazy">
                        </div>
                        <div class="card-body">
                            <span class="text-muted news-card-date">${formatDate(news.published_at)}</span>
                            <h3 class="news-card-title">${escapeHtml(news.title)}</h3>
                            <p class="text-muted news-card-summary">${escapeHtml(news.summary || '')}</p>
                        </div>
                    </a>
                </article>
            `)
            .join('');
    } catch (error) {
        grid.innerHTML = '';
    }
}

/**
 * Điểm khởi chạy cho trang chủ.
 */
function initHomePage() {
    const heroSlider = document.getElementById('hero-slider');

    if (!heroSlider) {
        return;
    }

    loadHeroSlider();
    loadCategoryQuickGrid();
    loadBestSellers();
    loadNewArrivals();
    loadHomeMiddleBanner();
    loadBrandStrip();
    loadNewsPreview();
}

document.addEventListener('DOMContentLoaded', initHomePage);