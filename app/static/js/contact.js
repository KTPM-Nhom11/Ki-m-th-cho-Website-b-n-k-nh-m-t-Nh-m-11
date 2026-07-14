/**
 * contact.js
 * Xử lý logic cho trang liên hệ (contact/contact.html): gửi form liên
 * hệ (hỗ trợ cả khách vãng lai và người dùng đã đăng nhập), và hiển
 * thị lịch sử liên hệ nếu đã đăng nhập.
 */

import { apiClient, ApiError, formatDate, escapeHtml } from './api_client.js';

const CONTACT_STATUS_LABELS = {
    new: 'Mới gửi',
    processing: 'Đang xử lý',
    resolved: 'Đã xử lý',
};

/**
 * Kiểm tra trạng thái đăng nhập, nếu đã đăng nhập thì tải và hiển thị
 * lịch sử liên hệ trước đó; đồng thời điền sẵn email vào form.
 */
async function loadUserContextAndHistory() {
    const historyContainer = document.getElementById('contact-history-block');

    try {
        const { data: user } = await apiClient.get('/auth/me');

        document.getElementById('contact-full-name').value = user.full_name;
        document.getElementById('contact-email').value = user.email;

        if (user.phone) {
            document.getElementById('contact-phone').value = user.phone;
        }

        await loadContactHistory(historyContainer);
    } catch (error) {
        historyContainer.innerHTML = '';
    }
}

/**
 * Tải và render lịch sử liên hệ của người dùng đang đăng nhập.
 *
 * @param {HTMLElement} container - Phần tử chứa danh sách lịch sử.
 */
async function loadContactHistory(container) {
    try {
        const { data: contacts } = await apiClient.get('/contacts/me');

        if (contacts.length === 0) {
            return;
        }

        const template = document.getElementById('contact-history-item-template');
        const heading = document.createElement('h4');
        heading.textContent = 'Lịch sử liên hệ của bạn';
        heading.classList.add('mb-4');

        container.innerHTML = '';
        container.appendChild(heading);

        contacts.forEach((contact) => {
            const node = template.content.cloneNode(true);

            node.querySelector('.contact-history-item-subject').textContent = contact.subject || 'Không có tiêu đề';

            const statusBadge = node.querySelector('.contact-history-item-status');
            statusBadge.textContent = CONTACT_STATUS_LABELS[contact.status] || contact.status;
            statusBadge.classList.add(`badge-status-${contact.status}`);

            node.querySelector('.contact-history-item-date').textContent = formatDate(contact.created_at);

            container.appendChild(node);
        });
    } catch (error) {
        // Bỏ qua lỗi tải lịch sử, không chặn hiển thị form liên hệ chính
    }
}

/**
 * Gắn sự kiện submit cho form gửi liên hệ.
 */
function bindContactFormEvents() {
    const form = document.getElementById('contact-form');
    const successAlert = document.getElementById('contact-success-alert');
    const errorAlert = document.getElementById('contact-error-alert');
    const submitBtn = document.getElementById('contact-submit-btn');

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        successAlert.classList.add('hidden');
        errorAlert.classList.add('hidden');

        const formData = new FormData(form);

        submitBtn.disabled = true;
        submitBtn.textContent = 'Đang gửi...';

        try {
            await apiClient.post('/contacts', {
                full_name: formData.get('full_name'),
                email: formData.get('email'),
                phone: formData.get('phone') || null,
                subject: formData.get('subject') || null,
                message: formData.get('message'),
            });

            successAlert.textContent = 'Gửi liên hệ thành công! Chúng tôi sẽ phản hồi trong thời gian sớm nhất.';
            successAlert.classList.remove('hidden');

            const messageField = document.getElementById('contact-message');
            const subjectField = document.getElementById('contact-subject');
            messageField.value = '';
            subjectField.value = '';
        } catch (error) {
            const message = error instanceof ApiError ? error.message : 'Không thể gửi liên hệ. Vui lòng thử lại.';
            errorAlert.textContent = message;
            errorAlert.classList.remove('hidden');
        } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Gửi liên hệ';
        }
    });
}

/**
 * Điểm khởi chạy cho trang liên hệ.
 */
function initContactPage() {
    const form = document.getElementById('contact-form');

    if (!form) {
        return;
    }

    loadUserContextAndHistory();
    bindContactFormEvents();
}

document.addEventListener('DOMContentLoaded', initContactPage);