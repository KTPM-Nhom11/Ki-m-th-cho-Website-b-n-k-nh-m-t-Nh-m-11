"""Service xử lý toàn bộ business logic liên quan đến bài viết tin tức.

Bao gồm: tạo/sửa/xóa bài viết, sinh slug tự động, xuất bản/gỡ xuất
bản, và các truy vấn hỗ trợ hiển thị (bài viết mới nhất, danh sách
công khai có phân trang).
"""

import re
import unicodedata

from app.models.news_model import News
from app.repositories.news_repository import NewsRepository
from app.repositories.user_repository import UserRepository

# Số lần thử tối đa khi sinh slug duy nhất bằng cách thêm hậu tố số
SLUG_SUFFIX_MAX_ATTEMPTS = 20

# Các vai trò được phép đứng tên tác giả bài viết
ALLOWED_AUTHOR_ROLES = ('admin', 'staff')


class NewsServiceError(Exception):
    """Lớp ngoại lệ cơ sở cho mọi lỗi nghiệp vụ thuộc NewsService."""


class NewsNotFoundError(NewsServiceError):
    """Được ném ra khi không tìm thấy bài viết với id hoặc slug được
    cung cấp."""


class DuplicateSlugError(NewsServiceError):
    """Được ném ra khi không thể sinh được slug duy nhất sau nhiều lần thử."""


class InvalidAuthorError(NewsServiceError):
    """Được ném ra khi tác giả được chỉ định không tồn tại hoặc không
    có vai trò phù hợp (admin/staff) để đăng bài viết."""


class NewsService:
    """Service chứa toàn bộ business logic liên quan đến bài viết tin tức."""

    @staticmethod
    def _slugify(text_value):
        """Chuyển đổi một chuỗi văn bản thành slug hợp lệ.

        Args:
            text_value: Chuỗi văn bản gốc cần chuyển đổi (VD: tiêu đề
                bài viết).

        Returns:
            str: Slug hợp lệ tương ứng.
        """

        normalized = unicodedata.normalize('NFKD', text_value)
        without_accents = ''.join(
            char for char in normalized if not unicodedata.combining(char)
        )
        without_accents = without_accents.replace('đ', 'd').replace('Đ', 'D')

        lowered = without_accents.lower().strip()
        slug = re.sub(r'[^a-z0-9]+', '-', lowered)
        slug = re.sub(r'-+', '-', slug).strip('-')

        return slug

    @staticmethod
    def _generate_unique_slug(title, exclude_id=None):
        """Sinh một slug duy nhất dựa trên tiêu đề bài viết.

        Args:
            title: Tiêu đề bài viết dùng làm cơ sở sinh slug.
            exclude_id: Id bài viết cần loại trừ khi kiểm tra trùng.

        Returns:
            str: Slug duy nhất trong hệ thống.

        Raises:
            DuplicateSlugError: Khi không thể sinh được slug duy nhất
                sau SLUG_SUFFIX_MAX_ATTEMPTS lần thử.
        """

        base_slug = NewsService._slugify(title)

        if not NewsRepository.exists_by_slug(base_slug, exclude_id=exclude_id):
            return base_slug

        for attempt in range(2, SLUG_SUFFIX_MAX_ATTEMPTS + 2):
            candidate_slug = f'{base_slug}-{attempt}'

            if not NewsRepository.exists_by_slug(candidate_slug, exclude_id=exclude_id):
                return candidate_slug

        raise DuplicateSlugError(
            'Không thể sinh slug duy nhất cho bài viết này. Vui lòng đặt tiêu đề khác.'
        )

    @staticmethod
    def get_news_by_id(news_id):
        """Lấy thông tin một bài viết theo id.

        Args:
            news_id: Id của bài viết cần lấy.

        Returns:
            News: Đối tượng News tương ứng.

        Raises:
            NewsNotFoundError: Khi không tìm thấy bài viết.
        """

        news = NewsRepository.get_by_id(news_id)

        if news is None:
            raise NewsNotFoundError('Không tìm thấy bài viết với id được cung cấp.')

        return news

    @staticmethod
    def get_published_news_by_slug(slug):
        """Lấy thông tin một bài viết đã xuất bản theo slug, phục vụ
        trang chi tiết tin tức công khai.

        Args:
            slug: Định danh URL của bài viết cần lấy.

        Returns:
            News: Đối tượng News tương ứng.

        Raises:
            NewsNotFoundError: Khi không tìm thấy bài viết, hoặc bài
                viết chưa được xuất bản.
        """

        news = NewsRepository.get_by_slug(slug)

        if news is None or not news.is_published:
            raise NewsNotFoundError('Không tìm thấy bài viết với slug được cung cấp.')

        return news

    @staticmethod
    def get_published_news_paginated(page=1, per_page=10):
        """Lấy danh sách bài viết đã xuất bản, có phân trang.

        Args:
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách News đã
                xuất bản.
        """

        return NewsRepository.get_published_paginated(page=page, per_page=per_page)

    @staticmethod
    def get_recent_news(limit=5):
        """Lấy danh sách bài viết mới xuất bản gần đây nhất.

        Args:
            limit: Số lượng bài viết tối đa cần lấy.

        Returns:
            list[News]: Danh sách bài viết đã xuất bản gần đây nhất.
        """

        return NewsRepository.get_recent_published(limit=limit)

    @staticmethod
    def get_news_for_admin(page=1, per_page=20, is_published=None):
        """Lấy danh sách toàn bộ bài viết có phân trang, phục vụ Admin.

        Args:
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            is_published: Lọc theo trạng thái xuất bản, bỏ qua nếu None.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách News.
        """

        return NewsRepository.get_paginated_for_admin(
            page=page, per_page=per_page, is_published=is_published
        )

    @staticmethod
    def create_news(author_id, title, content, summary=None, thumbnail_url=None, publish_immediately=False):
        """Tạo một bài viết mới trong hệ thống.

        Quy trình nghiệp vụ:
            1. Kiểm tra tác giả tồn tại và có vai trò admin/staff.
            2. Sinh slug tự động và đảm bảo duy nhất dựa trên tiêu đề.
            3. Tạo bài viết mới, mặc định ở trạng thái lưu nháp
               (is_published=False), trừ khi publish_immediately=True.

        Args:
            author_id: Id của người dùng đăng bài (phải là admin/staff).
            title: Tiêu đề bài viết.
            content: Nội dung đầy đủ của bài viết.
            summary: Tóm tắt ngắn, có thể là None.
            thumbnail_url: Đường dẫn ảnh đại diện, có thể là None.
            publish_immediately: Nếu True, xuất bản bài viết ngay khi
                tạo thay vì lưu nháp.

        Returns:
            News: Đối tượng News vừa được tạo.

        Raises:
            InvalidAuthorError: Khi tác giả không tồn tại hoặc không
                có vai trò admin/staff.
            DuplicateSlugError: Khi không thể sinh slug duy nhất.
        """

        author = UserRepository.get_by_id(author_id)

        if author is None or author.role is None or author.role.name not in ALLOWED_AUTHOR_ROLES:
            raise InvalidAuthorError(
                'Chỉ tài khoản quản trị viên hoặc nhân viên mới được phép đăng bài viết.'
            )

        unique_slug = NewsService._generate_unique_slug(title)

        new_news = News(
            author_id=author_id,
            title=title,
            slug=unique_slug,
            content=content,
            summary=summary,
            thumbnail_url=thumbnail_url,
        )

        if publish_immediately:
            new_news.publish()

        return NewsRepository.create(new_news)

    @staticmethod
    def update_news(news_id, title=None, content=None, summary=None, thumbnail_url=None):
        """Cập nhật nội dung một bài viết đã tồn tại.

        Chỉ những trường được truyền vào (khác None) mới được cập nhật.
        Nếu tiêu đề thay đổi, slug sẽ được sinh lại tự động.

        Args:
            news_id: Id của bài viết cần cập nhật.
            title: Tiêu đề mới, bỏ qua nếu None.
            content: Nội dung mới, bỏ qua nếu None.
            summary: Tóm tắt mới, bỏ qua nếu None.
            thumbnail_url: Đường dẫn ảnh đại diện mới, bỏ qua nếu None.

        Returns:
            News: Đối tượng News sau khi được cập nhật.

        Raises:
            NewsNotFoundError: Khi không tìm thấy bài viết.
            DuplicateSlugError: Khi không thể sinh slug duy nhất cho
                tiêu đề mới.
        """

        news = NewsService.get_news_by_id(news_id)

        if title is not None and title != news.title:
            news.title = title
            news.slug = NewsService._generate_unique_slug(title, exclude_id=news_id)

        if content is not None:
            news.content = content

        if summary is not None:
            news.summary = summary

        if thumbnail_url is not None:
            news.thumbnail_url = thumbnail_url

        return NewsRepository.update(news)

    @staticmethod
    def publish_news(news_id):
        """Xuất bản một bài viết, đưa từ trạng thái lưu nháp sang công khai.

        Args:
            news_id: Id của bài viết cần xuất bản.

        Returns:
            News: Đối tượng News sau khi được xuất bản.

        Raises:
            NewsNotFoundError: Khi không tìm thấy bài viết.
        """

        news = NewsService.get_news_by_id(news_id)
        news.publish()

        return NewsRepository.update(news)

    @staticmethod
    def unpublish_news(news_id):
        """Gỡ xuất bản một bài viết, đưa về trạng thái lưu nháp.

        Args:
            news_id: Id của bài viết cần gỡ xuất bản.

        Returns:
            News: Đối tượng News sau khi được gỡ xuất bản.

        Raises:
            NewsNotFoundError: Khi không tìm thấy bài viết.
        """

        news = NewsService.get_news_by_id(news_id)
        news.unpublish()

        return NewsRepository.update(news)

    @staticmethod
    def delete_news(news_id):
        """Xóa một bài viết khỏi hệ thống.

        Args:
            news_id: Id của bài viết cần xóa.

        Raises:
            NewsNotFoundError: Khi không tìm thấy bài viết.
        """

        news = NewsService.get_news_by_id(news_id)

        NewsRepository.delete(news)