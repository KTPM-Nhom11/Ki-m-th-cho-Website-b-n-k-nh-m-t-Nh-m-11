/**
 * user.js
 * Xử lý logic cho 3 trang: user/profile.html, user/addresses.html,
 * user/change_password.html. Cũng chịu trách nhiệm render sidebar
 * thông tin tài khoản dùng chung cho cả 3 trang (và order/history.html
 * thông qua cùng cấu trúc #account-sidebar-user).
 */

import { apiClient, ApiError, escapeHtml, showToast } from './api_client.js';

/* ============================================================
   SIDEBAR TÀI KHOẢN (dùng chung nhiều trang)
   ============================================================ */

/**
 * Tải thông tin người dùng hiện tại và render vào sidebar tài khoản.
 * Nếu chưa đăng nhập, chuyển hướng về trang đăng nhập.
 *
 * @returns {Promise<object|null>} Thông tin người dùng nếu hợp lệ.
 */
async function loadAndRenderAccountSidebar() {
    const nameEl = document.getElementById('account-sidebar-name');

    if (!nameEl) {
        return null;
    }

    try {
        const { data: user } = await apiClient.get('/auth/me');

        document.getElementById('account-avatar-lg').textContent = (user.full_name || '?').charAt(0).toUpperCase();
        nameEl.textContent = user.full_name;
        document.getElementById('account-sidebar-email').textContent = user.email;

        return user;
    } catch (error) {
        window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
        return null;
    }
}

/* ============================================================
   TRANG HỒ SƠ CÁ NHÂN (user/profile.html)
   ============================================================ */

/**
 * Điền dữ liệu người dùng vào form hồ sơ cá nhân.
 *
 * @param {object} user - Thông tin người dùng.
 */
function fillProfileForm(user) {
    document.getElementById('profile-avatar-preview').textContent = (user.full_name || '?').charAt(0).toUpperCase();
    document.getElementById('profile-avatar-url').value = user.avatar_url || '';
    document.getElementById('profile-full-name').value = user.full_name || '';
    document.getElementById('profile-email').value = user.email || '';
    document.getElementById('profile-phone').value = user.phone || '';
    document.getElementById('profile-date-of-birth').value = user.date_of_birth || '';

    if (user.gender) {
        const genderInput = document.querySelector(`input[name="gender"][value="${user.gender}"]`);
        if (genderInput) {
            genderInput.checked = true;
        }
    }
}

/**
 * Gắn sự kiện submit cho form cập nhật hồ sơ cá nhân.
 */
function bindProfileFormEvents() {
    const form = document.getElementById('profile-form');
    const submitBtn = document.getElementById('profile-submit-btn');
    const successAlert = document.getElementById('profile-success-alert');
    const errorAlert = document.getElementById('profile-error-alert');

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        successAlert.classList.add('hidden');
        errorAlert.classList.add('hidden');

        const formData = new FormData(form);
        submitBtn.disabled = true;

        try {
            await apiClient.put('/users/me', {
                full_name: formData.get('full_name'),
                phone: formData.get('phone') || null,
                gender: formData.get('gender') || null,
                date_of_birth: formData.get('date_of_birth') || null,
                avatar_url: formData.get('avatar_url') || null,
            });

            successAlert.textContent = 'Cập nhật hồ sơ thành công!';
            successAlert.classList.remove('hidden');
            showToast('Đã lưu thay đổi.', 'success');
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể cập nhật hồ sơ.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
        } finally {
            submitBtn.disabled = false;
        }
    });
}

/**
 * Điểm khởi chạy cho trang hồ sơ cá nhân.
 *
 * @param {object} user - Thông tin người dùng hiện tại.
 */
function initProfilePage(user) {
    const form = document.getElementById('profile-form');
    const loadingEl = document.getElementById('profile-loading');

    if (!form) {
        return;
    }

    fillProfileForm(user);

    loadingEl.classList.add('hidden');
    form.classList.remove('hidden');

    bindProfileFormEvents();
}

/* ============================================================
   TRANG ĐỊA CHỈ GIAO HÀNG (user/addresses.html)
   ============================================================ */

/**
 * Dựng một phần tử DOM thẻ địa chỉ từ template.
 *
 * @param {object} address - Đối tượng ShippingAddress từ API.
 * @returns {HTMLElement} Phần tử thẻ địa chỉ đã điền đầy đủ dữ liệu.
 */
function buildAddressCardElement(address) {
    const template = document.getElementById('address-card-template');
    const node = template.content.cloneNode(true);

    const card = node.querySelector('.address-card');
    card.dataset.addressId = address.id;

    if (address.is_default) {
        node.querySelector('.address-card-default-badge').classList.remove('hidden');
    }

    node.querySelector('.address-card-recipient').textContent = `${address.recipient_name} - ${address.recipient_phone}`;
    node.querySelector('.address-card-phone').textContent = '';
    node.querySelector('.address-card-full').textContent = address.full_address;

    if (address.is_default) {
        node.querySelector('.address-card-set-default-btn').remove();
    }

    return node;
}

/**
 * Tải danh sách địa chỉ giao hàng và render vào lưới thẻ.
 */
async function loadAddresses() {
    const gridEl = document.getElementById('address-card-grid');
    const loadingEl = document.getElementById('address-loading');
    const emptyEl = document.getElementById('address-empty-state');
    const countEl = document.getElementById('address-count');

    loadingEl.classList.remove('hidden');
    emptyEl.classList.add('hidden');
    gridEl.innerHTML = '';

    try {
        const { data: addresses } = await apiClient.get('/users/me/addresses');

        loadingEl.classList.add('hidden');
        countEl.textContent = addresses.length;

        if (addresses.length === 0) {
            emptyEl.classList.remove('hidden');
            return;
        }

        addresses.forEach((address) => {
            gridEl.appendChild(buildAddressCardElement(address));
        });
    } catch (error) {
        loadingEl.classList.add('hidden');
        showToast('Không thể tải danh sách địa chỉ.', 'danger');
    }
}

/**
 * Mở modal địa chỉ ở chế độ thêm mới (form trống).
 */
function openAddressModalForCreate() {
    document.getElementById('address-modal-title').textContent = 'Thêm địa chỉ giao hàng';
    document.getElementById('address-form').reset();
    document.getElementById('address-id-input').value = '';
    document.getElementById('address-form-error-alert').classList.add('hidden');
    document.getElementById('address-modal').classList.remove('hidden');
}

/**
 * Mở modal địa chỉ ở chế độ chỉnh sửa, điền sẵn dữ liệu hiện có.
 *
 * @param {string} addressId - Id của địa chỉ cần sửa.
 */
async function openAddressModalForEdit(addressId) {
    try {
        const { data: addresses } = await apiClient.get('/users/me/addresses');
        const address = addresses.find((item) => String(item.id) === String(addressId));

        if (!address) {
            showToast('Không tìm thấy địa chỉ.', 'danger');
            return;
        }

        document.getElementById('address-modal-title').textContent = 'Chỉnh sửa địa chỉ';
        document.getElementById('address-id-input').value = address.id;
        document.getElementById('address-form-recipient-name').value = address.recipient_name;
        document.getElementById('address-form-recipient-phone').value = address.recipient_phone;
        document.getElementById('address-form-province').value = address.province;
        document.getElementById('address-form-district').value = address.district;
        document.getElementById('address-form-ward').value = address.ward;
        document.getElementById('address-form-detail').value = address.detail_address;
        document.getElementById('address-form-is-default').checked = address.is_default;
        document.getElementById('address-form-error-alert').classList.add('hidden');

        document.getElementById('address-modal').classList.remove('hidden');
    } catch (error) {
        showToast('Không thể tải thông tin địa chỉ.', 'danger');
    }
}

/**
 * Gắn sự kiện cho modal địa chỉ (đóng modal, submit form thêm/sửa).
 */
function bindAddressModalEvents() {
    const modal = document.getElementById('address-modal');
    const closeBtn = document.getElementById('address-modal-close');
    const overlay = document.getElementById('address-modal-overlay');
    const openBtn = document.getElementById('open-add-address-modal-btn');
    const form = document.getElementById('address-form');
    const errorAlert = document.getElementById('address-form-error-alert');

    const closeModal = () => modal.classList.add('hidden');

    openBtn.addEventListener('click', openAddressModalForCreate);
    closeBtn.addEventListener('click', closeModal);
    overlay.addEventListener('click', closeModal);

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        errorAlert.classList.add('hidden');

        const addressId = document.getElementById('address-id-input').value;
        const formData = new FormData(form);

        const payload = {
            recipient_name: formData.get('recipient_name'),
            recipient_phone: formData.get('recipient_phone'),
            province: formData.get('province'),
            district: formData.get('district'),
            ward: formData.get('ward'),
            detail_address: formData.get('detail_address'),
        };

        try {
            if (addressId) {
                await apiClient.put(`/users/me/addresses/${addressId}`, payload);
            } else {
                payload.is_default = formData.get('is_default') === 'on';
                await apiClient.post('/users/me/addresses', payload);
            }

            showToast('Lưu địa chỉ thành công!', 'success');
            closeModal();
            loadAddresses();
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể lưu địa chỉ.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
        }
    });
}

/**
 * Gắn sự kiện ủy quyền cho lưới thẻ địa chỉ (sửa, đặt mặc định, xóa).
 */
function bindAddressGridEvents() {
    const gridEl = document.getElementById('address-card-grid');

    gridEl.addEventListener('click', async (event) => {
        const card = event.target.closest('.address-card');

        if (!card) {
            return;
        }

        const addressId = card.dataset.addressId;

        if (event.target.closest('.address-card-edit-btn')) {
            openAddressModalForEdit(addressId);
        } else if (event.target.closest('.address-card-set-default-btn')) {
            try {
                await apiClient.put(`/users/me/addresses/${addressId}/default`);
                showToast('Đã đặt làm địa chỉ mặc định.', 'success');
                loadAddresses();
            } catch (error) {
                showToast('Không thể đặt địa chỉ mặc định.', 'danger');
            }
        } else if (event.target.closest('.address-card-delete-btn')) {
            const confirmed = window.confirm('Bạn có chắc chắn muốn xóa địa chỉ này?');

            if (!confirmed) {
                return;
            }

            try {
                await apiClient.delete(`/users/me/addresses/${addressId}`);
                showToast('Đã xóa địa chỉ.', 'success');
                loadAddresses();
            } catch (error) {
                const message = error instanceof ApiError ? error.message : 'Không thể xóa địa chỉ.';
                showToast(message, 'danger');
            }
        }
    });
}

/**
 * Điểm khởi chạy cho trang địa chỉ giao hàng.
 */
function initAddressesPage() {
    const gridEl = document.getElementById('address-card-grid');

    if (!gridEl) {
        return;
    }

    bindAddressModalEvents();
    bindAddressGridEvents();
    loadAddresses();
}

/* ============================================================
   TRANG ĐỔI MẬT KHẨU (user/change_password.html)
   ============================================================ */

/**
 * Điểm khởi chạy cho trang đổi mật khẩu.
 */
function initChangePasswordPage() {
    const form = document.getElementById('change-password-form');

    if (!form) {
        return;
    }

    const successAlert = document.getElementById('change-password-success-alert');
    const errorAlert = document.getElementById('change-password-error-alert');
    const submitBtn = document.getElementById('change-password-submit-btn');

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        successAlert.classList.add('hidden');
        errorAlert.classList.add('hidden');

        const currentPassword = document.getElementById('current-password').value;
        const newPassword = document.getElementById('new-password').value;
        const confirmNewPassword = document.getElementById('confirm-new-password').value;

        if (newPassword.length < 8) {
            errorAlert.textContent = 'Mật khẩu mới phải có tối thiểu 8 ký tự.';
            errorAlert.classList.remove('hidden');
            return;
        }

        if (newPassword !== confirmNewPassword) {
            errorAlert.textContent = 'Mật khẩu xác nhận không khớp.';
            errorAlert.classList.remove('hidden');
            return;
        }

        submitBtn.disabled = true;

        try {
            await apiClient.post('/auth/change-password', {
                current_password: currentPassword,
                new_password: newPassword,
                confirm_new_password: confirmNewPassword,
            });

            successAlert.textContent = 'Đổi mật khẩu thành công!';
            successAlert.classList.remove('hidden');
            form.reset();
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể đổi mật khẩu.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
        } finally {
            submitBtn.disabled = false;
        }
    });
}

/* ============================================================
   ĐIỂM KHỞI CHẠY CHUNG
   ============================================================ */
async function initUserPages() {
    const user = await loadAndRenderAccountSidebar();

    if (!user) {
        return;
    }

    initProfilePage(user);
    initAddressesPage();
    initChangePasswordPage();
}

document.addEventListener('DOMContentLoaded', initUserPages);