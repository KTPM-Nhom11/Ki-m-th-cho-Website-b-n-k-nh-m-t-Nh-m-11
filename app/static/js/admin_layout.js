/**
 * admin_layout.js
 * Xử lý các thành phần dùng chung trên mọi trang quản trị: xác thực
 * quyền truy cập (chỉ admin/staff), hiển thị thông tin tài khoản ở
 * topbar, toggle sidebar, đánh dấu mục điều hướng đang active, và
 * badge số lượng liên hệ chưa xử lý. Được nạp bởi layouts/admin_base.html.
 */

import { apiClient } from './api_client.js';

/**
 * Bản đồ ánh xạ giữa đoạn đầu tiên của đường dẫn URL và data-nav-key
 * tương ứng trong sidebar, dùng để tự động highlight mục đang active.
 */
const PATH_TO_NAV_KEY = {
    '/admin/dashboard': 'dashboard',
    '/admin/products': 'products',
    '/admin/categories': 'categories',
    '/admin/brands': 'brands',
    '/admin/orders': 'orders',
    '/admin/reviews': 'reviews',
    '/admin/news': 'news',
    '/admin/banners': 'banners',
    '/admin/contacts': 'contacts',
    '/admin/users': 'users',
};

/**
 * Kiểm tra người dùng hiện tại đã đăng nhập và có vai trò admin/staff
 * hay không. Nếu không hợp lệ, tự động chuyển hướng ra khỏi khu vực
 * quản trị.
 *
 * @returns {Promise<object|null>} Thông tin người dùng nếu hợp lệ,
 *     null nếu không (đã bị chuyển hướng).
 */
async function verifyAdminAccess() {
    try {
        const { data: user } = await apiClient.get('/auth/me');

        if (user.role_name !== 'admin' && user.role_name !== 'staff') {
            window.location.href = '/';
            return null;
        }

        return user;
    } catch (error) {
        window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
        return null;
    }
}

/**
 * Cập nhật khu vực hiển thị thông tin tài khoản trên topbar.
 *
 * @param {object} user - Thông tin người dùng đang đăng nhập.
 */
function renderAccountInfo(user) {
    const avatarEl = document.getElementById('admin-account-avatar');
    const nameEl = document.getElementById('admin-account-name');

    if (avatarEl) {
        avatarEl.textContent = (user.full_name || user.email || '?').charAt(0).toUpperCase();
    }

    if (nameEl) {
        nameEl.textContent = user.full_name;
    }
}

/**
 * Gắn sự kiện mở/đóng dropdown menu tài khoản và xử lý đăng xuất.
 */
function bindAccountMenuEvents() {
    const trigger = document.getElementById('admin-account-trigger');
    const dropdown = document.getElementById('admin-account-dropdown');
    const logoutBtn = document.getElementById('admin-logout-btn');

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
                // Bỏ qua lỗi phía server, vẫn chuyển hướng người dùng ra khỏi khu vực quản trị
            }

            window.location.href = '/login';
        });
    }
}

/**
 * Tự động đánh dấu mục điều hướng trong sidebar tương ứng với trang
 * hiện tại là "đang active", dựa trên đường dẫn URL.
 */
function highlightActiveNavLink() {
    const currentPath = window.location.pathname;

    const matchedEntry = Object.entries(PATH_TO_NAV_KEY).find(([pathPrefix]) =>
        currentPath.startsWith(pathPrefix)
    );

    if (!matchedEntry) {
        return;
    }

    const [, navKey] = matchedEntry;
    const activeLink = document.querySelector(`.admin-nav-link[data-nav-key="${navKey}"]`);

    if (activeLink) {
        activeLink.classList.add('is-active');
    }
}

/**
 * Gắn sự kiện toggle sidebar trên các màn hình nhỏ.
 */
function bindSidebarToggle() {
    const toggleBtn = document.getElementById('admin-sidebar-toggle');
    const sidebar = document.getElementById('admin-sidebar');

    if (!toggleBtn || !sidebar) {
        return;
    }

    toggleBtn.addEventListener('click', () => {
        const isOpen = sidebar.classList.toggle('is-open');
        toggleBtn.setAttribute('aria-expanded', String(isOpen));
    });
}

/**
 * Nạp số lượng liên hệ chưa xử lý và hiển thị badge trên topbar.
 * Sử dụng Dashboard summary API vì đã có sẵn số liệu này, tránh gọi
 * thêm một endpoint riêng không cần thiết.
 */
async function loadPendingContactBadge() {
    const badge = document.getElementById('admin-pending-contact-badge');

    if (!badge) {
        return;
    }

    try {
        const { data } = await apiClient.get('/admin/dashboard/summary');

        if (data.pending_contact_count > 0) {
            badge.textContent = `${data.pending_contact_count} liên hệ mới`;
            badge.classList.remove('hidden');
        }
    } catch (error) {
        badge.classList.add('hidden');
    }
}

/**
 * Điểm khởi chạy của admin_layout.js — được gọi ngay khi module được nạp.
 */
async function initAdminLayout() {
    const user = await verifyAdminAccess();

    if (!user) {
        return;
    }

    renderAccountInfo(user);
    bindAccountMenuEvents();
    highlightActiveNavLink();
    bindSidebarToggle();
    loadPendingContactBadge();
}

document.addEventListener('DOMContentLoaded', initAdminLayout);