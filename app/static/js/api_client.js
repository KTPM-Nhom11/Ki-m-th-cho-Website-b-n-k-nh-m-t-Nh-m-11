/**
 * api_client.js
 * Module bọc Fetch API, dùng chung cho toàn bộ Frontend.
 * Chuẩn hóa cách gọi API, xử lý lỗi, và tự động đính kèm cookie session
 * (Flask-Login dùng cookie session, không dùng Bearer token).
 */

const API_BASE_URL = '/api';

/**
 * Lớp lỗi tùy chỉnh đại diện cho lỗi trả về từ API.
 * Cho phép các module gọi API bắt riêng loại lỗi này để hiển thị
 * thông báo phù hợp cho người dùng.
 */
export class ApiError extends Error {
    constructor(message, statusCode, errors) {
        super(message);
        this.name = 'ApiError';
        this.statusCode = statusCode;
        this.errors = errors;
    }
}

/**
 * Thực hiện một request HTTP tới API backend.
 *
 * @param {string} endpoint - Đường dẫn API (VD: '/products', '/auth/login').
 * @param {object} options - Tùy chọn request.
 * @param {string} [options.method='GET'] - Phương thức HTTP.
 * @param {object|FormData} [options.body] - Dữ liệu gửi lên (JSON object hoặc FormData).
 * @param {object} [options.query] - Tham số query string.
 * @returns {Promise<object>} Dữ liệu JSON trả về từ API (trường 'data' và 'meta').
 * @throws {ApiError} Khi API trả về lỗi (success: false hoặc status không phải 2xx).
 */
async function request(endpoint, options = {}) {
    const { method = 'GET', body, query } = options;

    let url = `${API_BASE_URL}${endpoint}`;

    if (query) {
        const searchParams = new URLSearchParams();
        Object.entries(query).forEach(([key, value]) => {
            if (value !== undefined && value !== null && value !== '') {
                searchParams.append(key, value);
            }
        });
        const queryString = searchParams.toString();
        if (queryString) {
            url += `?${queryString}`;
        }
    }

    const isFormData = body instanceof FormData;

    const fetchOptions = {
        method,
        credentials: 'include',
        headers: {},
    };

    if (body !== undefined) {
        if (isFormData) {
            fetchOptions.body = body;
        } else {
            fetchOptions.headers['Content-Type'] = 'application/json';
            fetchOptions.body = JSON.stringify(body);
        }
    }

    let response;

    try {
        response = await fetch(url, fetchOptions);
    } catch (networkError) {
        throw new ApiError('Không thể kết nối tới máy chủ. Vui lòng kiểm tra kết nối mạng.', 0, null);
    }

    let payload;

    try {
        payload = await response.json();
    } catch (parseError) {
        throw new ApiError('Máy chủ trả về dữ liệu không hợp lệ.', response.status, null);
    }

    if (!response.ok || payload.success === false) {
        throw new ApiError(
            payload.message || 'Đã xảy ra lỗi không xác định.',
            response.status,
            payload.errors || null
        );
    }

    return payload;
}

/**
 * Đối tượng apiClient - điểm truy cập chính cho mọi module khác.
 */
export const apiClient = {
    get(endpoint, query) {
        return request(endpoint, { method: 'GET', query });
    },

    post(endpoint, body) {
        return request(endpoint, { method: 'POST', body });
    },

    put(endpoint, body) {
        return request(endpoint, { method: 'PUT', body });
    },

    delete(endpoint, body) {
        return request(endpoint, { method: 'DELETE', body });
    },
};

/**
 * Định dạng một số tiền theo chuẩn VND.
 *
 * @param {number} amount - Số tiền cần định dạng.
 * @returns {string} Chuỗi đã định dạng (VD: '1.234.000₫').
 */
export function formatCurrency(amount) {
    const numericAmount = Number(amount) || 0;
    return `${numericAmount.toLocaleString('vi-VN')}₫`;
}

/**
 * Định dạng một chuỗi ngày ISO thành định dạng dễ đọc (dd/mm/yyyy).
 *
 * @param {string} isoString - Chuỗi ngày dạng ISO 8601.
 * @returns {string} Ngày đã định dạng, hoặc chuỗi rỗng nếu không hợp lệ.
 */
export function formatDate(isoString) {
    if (!isoString) {
        return '';
    }

    const date = new Date(isoString);

    if (Number.isNaN(date.getTime())) {
        return '';
    }

    const day = String(date.getDate()).padStart(2, '0');
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const year = date.getFullYear();

    return `${day}/${month}/${year}`;
}

/**
 * Định dạng một chuỗi ngày ISO thành định dạng đầy đủ kèm giờ.
 *
 * @param {string} isoString - Chuỗi ngày dạng ISO 8601.
 * @returns {string} Ngày giờ đã định dạng (dd/mm/yyyy HH:mm).
 */
export function formatDateTime(isoString) {
    if (!isoString) {
        return '';
    }

    const date = new Date(isoString);

    if (Number.isNaN(date.getTime())) {
        return '';
    }

    const datePart = formatDate(isoString);
    const hours = String(date.getHours()).padStart(2, '0');
    const minutes = String(date.getMinutes()).padStart(2, '0');

    return `${datePart} ${hours}:${minutes}`;
}

/**
 * Escape các ký tự HTML đặc biệt để chống XSS khi chèn dữ liệu động
 * vào DOM thông qua innerHTML.
 *
 * @param {string} text - Chuỗi văn bản gốc, có thể chứa ký tự HTML.
 * @returns {string} Chuỗi đã được escape an toàn.
 */
export function escapeHtml(text) {
    if (text === null || text === undefined) {
        return '';
    }

    const div = document.createElement('div');
    div.textContent = String(text);
    return div.innerHTML;
}

/**
 * Hiển thị một thông báo toast (thành công/lỗi) ở góc màn hình.
 *
 * @param {string} message - Nội dung thông báo.
 * @param {'success'|'danger'} [type='success'] - Loại thông báo.
 * @param {number} [duration=3500] - Thời gian hiển thị (mili giây).
 */
export function showToast(message, type = 'success', duration = 3500) {
    const container = document.getElementById('toast-container');

    if (!container) {
        return;
    }

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.setAttribute('role', 'status');
    toast.textContent = message;

    container.appendChild(toast);

    setTimeout(() => {
        toast.remove();
    }, duration);
}

/**
 * Debounce một hàm — trì hoãn thực thi cho đến khi ngừng gọi trong
 * một khoảng thời gian nhất định. Dùng cho ô tìm kiếm, tránh gọi API
 * liên tục khi người dùng đang gõ.
 *
 * @param {Function} fn - Hàm cần debounce.
 * @param {number} [delay=400] - Thời gian trì hoãn (mili giây).
 * @returns {Function} Hàm đã được bọc debounce.
 */
export function debounce(fn, delay = 400) {
    let timeoutId = null;

    return function debounced(...args) {
        clearTimeout(timeoutId);
        timeoutId = setTimeout(() => fn.apply(this, args), delay);
    };
}

/**
 * Lấy giá trị một tham số từ query string của URL hiện tại.
 *
 * @param {string} key - Tên tham số cần lấy.
 * @returns {string|null} Giá trị tham số, hoặc null nếu không tồn tại.
 */
export function getQueryParam(key) {
    const params = new URLSearchParams(window.location.search);
    return params.get(key);
}

/**
 * Lấy id tài nguyên từ URL dạng /resource/<id> hoặc /resource/<slug>.
 * Dùng cho các trang chi tiết (product/detail, news/detail, order/detail).
 *
 * @returns {string} Đoạn cuối cùng của đường dẫn URL.
 */
export function getLastPathSegment() {
    const segments = window.location.pathname.split('/').filter(Boolean);
    return segments[segments.length - 1] || '';
}