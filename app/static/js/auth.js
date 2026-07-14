/**
 * auth.js
 * Xử lý logic cho 3 trang: login.html, register.html,
 * forgot_password.html. Chỉ một trong các hàm init tương ứng sẽ chạy,
 * tùy vào việc form nào tồn tại trên trang hiện tại (module này được
 * nạp chung bởi cả 3 trang qua {% block extra_js %}).
 */

import { apiClient, ApiError, showToast } from './api_client.js';

/**
 * Bật/tắt trạng thái loading cho nút submit của một form.
 *
 * @param {HTMLButtonElement} button - Nút submit cần cập nhật trạng thái.
 * @param {boolean} isLoading - Trạng thái loading cần thiết lập.
 */
function setButtonLoading(button, isLoading) {
    if (!button) {
        return;
    }

    button.disabled = isLoading;
    button.classList.toggle('is-loading', isLoading);
}

/**
 * Hiển thị lỗi tổng quát trong khối alert của form.
 *
 * @param {HTMLElement} alertEl - Phần tử alert cần hiển thị.
 * @param {string} message - Nội dung lỗi.
 */
function showFormError(alertEl, message) {
    if (!alertEl) {
        return;
    }

    alertEl.textContent = message;
    alertEl.classList.remove('hidden');
}

/**
 * Ẩn khối alert của form.
 *
 * @param {HTMLElement} alertEl - Phần tử alert cần ẩn.
 */
function hideFormError(alertEl) {
    if (alertEl) {
        alertEl.classList.add('hidden');
    }
}

/**
 * Toggle hiện/ẩn nội dung một trường mật khẩu.
 *
 * @param {string} inputId - Id của input mật khẩu.
 * @param {string} toggleBtnId - Id của nút toggle.
 */
function bindPasswordToggle(inputId, toggleBtnId) {
    const input = document.getElementById(inputId);
    const toggleBtn = document.getElementById(toggleBtnId);

    if (!input || !toggleBtn) {
        return;
    }

    toggleBtn.addEventListener('click', () => {
        input.type = input.type === 'password' ? 'text' : 'password';
    });
}

/**
 * Khởi tạo logic cho trang đăng nhập.
 */
function initLoginPage() {
    const form = document.getElementById('login-form');

    if (!form) {
        return;
    }

    bindPasswordToggle('login-password', 'login-password-toggle');

    const errorAlert = document.getElementById('login-error-alert');
    const submitBtn = document.getElementById('login-submit-btn');

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        hideFormError(errorAlert);

        const email = document.getElementById('login-email').value.trim();
        const password = document.getElementById('login-password').value;
        const remember = document.getElementById('login-remember').checked;

        setButtonLoading(submitBtn, true);

        try {
            await apiClient.post('/auth/login', { email, password, remember });

            const nextUrl = new URLSearchParams(window.location.search).get('next');
            window.location.href = nextUrl || '/';
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Đăng nhập thất bại. Vui lòng thử lại.';
            showFormError(errorAlert, message);
        } finally {
            setButtonLoading(submitBtn, false);
        }
    });
}

/**
 * Kiểm tra một địa chỉ email có đúng định dạng cơ bản hay không.
 *
 * @param {string} email - Địa chỉ email cần kiểm tra.
 * @returns {boolean} True nếu email hợp lệ.
 */
function isValidEmail(email) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

/**
 * Khởi tạo logic cho trang đăng ký.
 */
function initRegisterPage() {
    const form = document.getElementById('register-form');

    if (!form) {
        return;
    }

    bindPasswordToggle('register-password', 'register-password-toggle');

    const errorAlert = document.getElementById('register-error-alert');
    const successAlert = document.getElementById('register-success-alert');
    const submitBtn = document.getElementById('register-submit-btn');

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        hideFormError(errorAlert);
        successAlert.classList.add('hidden');

        const fullName = document.getElementById('register-full-name').value.trim();
        const email = document.getElementById('register-email').value.trim();
        const phone = document.getElementById('register-phone').value.trim();
        const password = document.getElementById('register-password').value;
        const confirmPassword = document.getElementById('register-confirm-password').value;

        if (!isValidEmail(email)) {
            showFormError(errorAlert, 'Địa chỉ email không hợp lệ.');
            return;
        }

        if (password.length < 8) {
            showFormError(errorAlert, 'Mật khẩu phải có tối thiểu 8 ký tự.');
            return;
        }

        if (password !== confirmPassword) {
            showFormError(errorAlert, 'Mật khẩu xác nhận không khớp.');
            return;
        }

        setButtonLoading(submitBtn, true);

        try {
            await apiClient.post('/auth/register', {
                full_name: fullName,
                email,
                phone: phone || null,
                password,
                confirm_password: confirmPassword,
            });

            successAlert.textContent = 'Đăng ký thành công! Đang chuyển tới trang đăng nhập...';
            successAlert.classList.remove('hidden');
            form.reset();

            setTimeout(() => {
                window.location.href = '/login';
            }, 1500);
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Đăng ký thất bại. Vui lòng thử lại.';
            showFormError(errorAlert, message);
        } finally {
            setButtonLoading(submitBtn, false);
        }
    });
}

/**
 * Khởi tạo logic cho trang quên mật khẩu.
 */
function initForgotPasswordPage() {
    const form = document.getElementById('forgot-password-form');

    if (!form) {
        return;
    }

    const errorAlert = document.getElementById('forgot-password-error-alert');
    const successAlert = document.getElementById('forgot-password-success-alert');
    const submitBtn = document.getElementById('forgot-password-submit-btn');

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        hideFormError(errorAlert);
        successAlert.classList.add('hidden');

        const email = document.getElementById('forgot-password-email').value.trim();

        setButtonLoading(submitBtn, true);

        try {
            await apiClient.post('/auth/forgot-password', {
                email,
                reset_url_base: `${window.location.origin}/reset-password`,
            });

            successAlert.textContent = 'Liên kết đặt lại mật khẩu đã được gửi tới email của bạn. Vui lòng kiểm tra hộp thư.';
            successAlert.classList.remove('hidden');
            form.reset();
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể gửi yêu cầu. Vui lòng thử lại.';
            showFormError(errorAlert, message);
        } finally {
            setButtonLoading(submitBtn, false);
        }
    });
}

/**
 * Điểm khởi chạy của auth.js — kiểm tra form nào tồn tại trên trang
 * hiện tại rồi khởi tạo logic tương ứng.
 */
function initAuthPages() {
    initLoginPage();
    initRegisterPage();
    initForgotPasswordPage();
}

document.addEventListener('DOMContentLoaded', initAuthPages);