/**
 * layout.js
 * Xử lý các thành phần dùng chung trên mọi trang: dropdown danh mục
 * trong header, trạng thái đăng nhập/menu tài khoản, số lượng giỏ
 * hàng, toggle menu mobile, và toggle bộ lọc sản phẩm trên mobile.
 * Được nạp bởi layouts/base.html trên toàn bộ trang công khai.
 */

import { apiClient, escapeHtml } from './api_client.js';

/**
 * Nạp danh sách danh mục vào dropdown trong header.
 */
async function loadHeaderCategories() {
    const panel = document.getElementById('category-dropdown-panel');

    if (!panel) {
        return;
    }

    try {
        const { data: categories } = await apiClient.get('/categories');

        panel.innerHTML = categories
            .map((category) => `
                <a href="/products?category_id=${category.id}" class="site-nav-dropdown-link">
                    ${escapeHtml(category.name)}
                </a>
            `)
            .join('');
    } catch (error) {
        panel.innerHTML = '';
    }
}

/**
 * Nạp trạng thái đăng nhập hiện tại và cập nhật khu vực tài khoản
 * trong header (thay thế nút "Đăng nhập" bằng menu tài khoản nếu đã
 * đăng nhập).
 */
async function loadAuthState() {
    const accountContainer = document.getElementById('site-header-account');

    if (!accountContainer) {
        return null;
    }

    try {
        const { data: user } = await apiClient.get('/auth/me');

        const initial = (user.full_name || user.email || '?').charAt(0);

        accountContainer.innerHTML = `
            <button type="button" class="account-menu-trigger" id="account-menu-trigger" aria-haspopup="true" aria-expanded="false">
                <span class="account-menu-avatar">${escapeHtml(initial)}</span>
                <span class="text-sm">${escapeHtml(user.full_name)}</span>
            </button>
            <div class="account-menu-dropdown hidden" id="account-menu-dropdown">
                <a href="/account/profile">Hồ sơ cá nhân</a>
                <a href="/orders">Đơn hàng của tôi</a>
                ${(user.role_name === 'admin' || user.role_name === 'staff')
                    ? '<a href="/admin/dashboard">Trang quản trị</a>'
                    : ''}
                <button type="button" id="header-logout-btn">Đăng xuất</button>
            </div>
        `;

        bindAccountMenuEvents();

        return user;
    } catch (error) {
        accountContainer.innerHTML = `
            <a href="/login" class="btn btn-outline btn-sm">Đăng nhập</a>
        `;

        return null;
    }
}

/**
 * Gắn sự kiện mở/đóng dropdown menu tài khoản và xử lý đăng xuất.
 */
function bindAccountMenuEvents() {
    const trigger = document.getElementById('account-menu-trigger');
    const dropdown = document.getElementById('account-menu-dropdown');
    const logoutBtn = document.getElementById('header-logout-btn');

    if (trigger && dropdown) {
        trigger.addEventListener('click', () => {
            const isOpen = !dropdown.classList.contains('hidden');
            dropdown.classList.toggle('hidden', isOpen);
            trigger.setAttribute('aria-expanded', String(!isOpen));
        });

        document.addEventListener('click', (event) => {
            if (!trigger.contains(event.target) && !dropdown.contains(event.target)) {
                dropdown.classList.add('hidden');
                trigger.setAttribute('aria-expanded', 'false');
            }
        });
    }

    if (logoutBtn) {
        logoutBtn.addEventListener('click', async () => {
            try {
                await apiClient.post('/auth/logout');
            } catch (error) {
                // Bỏ qua lỗi đăng xuất phía server, vẫn chuyển hướng người dùng
            }

            window.location.href = '/';
        });
    }
}

/**
 * Nạp số lượng sản phẩm trong giỏ hàng và cập nhật badge trên icon
 * giỏ hàng ở header. Chỉ gọi khi người dùng đã đăng nhập, vì giỏ hàng
 * gắn liền với tài khoản.
 *
 * @param {boolean} isAuthenticated - Người dùng đã đăng nhập hay chưa.
 */
async function loadCartBadge(isAuthenticated) {
    const badge = document.getElementById('cart-count-badge');

    if (!badge || !isAuthenticated) {
        return;
    }

    try {
        const { data } = await apiClient.get('/cart');
        updateCartBadge(data.total_quantity);
    } catch (error) {
        badge.classList.add('hidden');
    }
}

/**
 * Cập nhật hiển thị badge số lượng giỏ hàng. Được export để các
 * module khác (cart.js, product_detail.js) có thể gọi cập nhật ngay
 * sau khi thêm/xóa sản phẩm mà không cần tải lại trang.
 *
 * @param {number} quantity - Tổng số lượng sản phẩm trong giỏ hàng.
 */
export function updateCartBadge(quantity) {
    const badge = document.getElementById('cart-count-badge');

    if (!badge) {
        return;
    }

    if (quantity > 0) {
        badge.textContent = quantity > 99 ? '99+' : String(quantity);
        badge.classList.remove('hidden');
    } else {
        badge.classList.add('hidden');
    }
}

/**
 * Gắn sự kiện toggle menu điều hướng trên mobile (hamburger menu).
 */
function bindMobileNavToggle() {
    const toggleBtn = document.getElementById('site-nav-toggle');
    const nav = document.getElementById('site-nav');

    if (!toggleBtn || !nav) {
        return;
    }

    toggleBtn.addEventListener('click', () => {
        const isOpen = nav.classList.toggle('is-open');
        toggleBtn.setAttribute('aria-expanded', String(isOpen));
    });
}

/**
 * Gắn sự kiện submit cho form tìm kiếm trong header, điều hướng sang
 * trang danh sách sản phẩm kèm từ khóa.
 */
function bindHeaderSearchForm() {
    const form = document.getElementById('site-search-form');

    if (!form) {
        return;
    }

    form.addEventListener('submit', (event) => {
        event.preventDefault();

        const input = document.getElementById('site-search-input');
        const keyword = input ? input.value.trim() : '';

        const targetUrl = keyword
            ? `/products?keyword=${encodeURIComponent(keyword)}`
            : '/products';

        window.location.href = targetUrl;
    });
}

/**
 * Điểm khởi chạy của layout.js — được gọi ngay khi module được nạp.
 */
async function initLayout() {
    loadHeaderCategories();
    bindMobileNavToggle();
    bindHeaderSearchForm();

    const user = await loadAuthState();
    await loadCartBadge(Boolean(user));
}

document.addEventListener('DOMContentLoaded', initLayout);