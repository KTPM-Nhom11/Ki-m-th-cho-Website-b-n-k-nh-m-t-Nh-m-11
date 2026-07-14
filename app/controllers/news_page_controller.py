"""Controller trả về trang HTML cho danh sách và chi tiết bài viết."""

from flask import Blueprint, render_template

news_page_bp = Blueprint('news', __name__)


@news_page_bp.route('/news', methods=['GET'])
def list_news():
    """Hiển thị trang danh sách bài viết."""

    return render_template('news/list.html')


@news_page_bp.route('/news/<string:slug>', methods=['GET'])
def detail(slug):
    """Hiển thị trang chi tiết một bài viết theo slug.

    Args:
        slug: Định danh URL của bài viết, được news.js đọc lại từ
            đường dẫn để gọi API tương ứng.
    """

    return render_template('news/detail.html')