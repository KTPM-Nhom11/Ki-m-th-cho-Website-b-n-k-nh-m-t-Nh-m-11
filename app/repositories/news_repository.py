"""Repository xử lý truy vấn dữ liệu cho bảng news.

Repository chỉ chứa các câu truy vấn CRUD thuần túy tới database,
không chứa bất kỳ business logic nào. Mọi quy tắc nghiệp vụ (VD: kiểm
tra quyền tác giả, xử lý xuất bản bài viết) thuộc trách nhiệm của tầng
Service.
"""

from app.extensions import db
from app.models.news_model import News


class NewsRepository:
    """Repository thao tác dữ liệu với Model News."""

    @staticmethod
    def get_by_id(news_id):
        """Lấy một News theo id.

        Args:
            news_id: Id của bài viết cần lấy.

        Returns:
            News hoặc None nếu không tìm thấy.
        """

        return db.session.get(News, news_id)

    @staticmethod
    def get_by_slug(slug):
        """Lấy một News theo slug.

        Args:
            slug: Định danh URL của bài viết cần tìm.

        Returns:
            News hoặc None nếu không tìm thấy.
        """

        return News.query.filter_by(slug=slug.strip().lower()).first()

    @staticmethod
    def exists_by_slug(slug, exclude_id=None):
        """Kiểm tra slug đã tồn tại trong hệ thống hay chưa.

        Args:
            slug: Định danh URL cần kiểm tra.
            exclude_id: Id bài viết cần loại trừ khỏi kiểm tra.

        Returns:
            bool: True nếu slug đã tồn tại, ngược lại False.
        """

        query = News.query.filter(
            db.func.lower(News.slug) == slug.strip().lower()
        )

        if exclude_id is not None:
            query = query.filter(News.id != exclude_id)

        return query.first() is not None

    @staticmethod
    def get_published_paginated(page=1, per_page=10):
        """Lấy danh sách bài viết đã xuất bản, có phân trang.

        Phục vụ trang danh sách tin tức công khai cho khách hàng.

        Args:
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách News đã
                xuất bản, sắp xếp theo thời gian xuất bản mới nhất trước.
        """

        return (
            News.query
            .filter(News.is_published == True)
            .order_by(News.published_at.desc())
            .paginate(page=page, per_page=per_page, error_out=False)
        )

    @staticmethod
    def get_paginated_for_admin(page=1, per_page=20, is_published=None):
        """Lấy danh sách toàn bộ bài viết có phân trang, phục vụ Admin.

        Args:
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            is_published: Lọc theo trạng thái xuất bản, bỏ qua nếu None.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách News khớp
                điều kiện lọc, sắp xếp theo thời gian tạo mới nhất trước.
        """

        query = News.query

        if is_published is not None:
            query = query.filter(News.is_published == is_published)

        query = query.order_by(News.created_at.desc())

        return query.paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def get_recent_published(limit=5):
        """Lấy danh sách bài viết mới xuất bản gần đây nhất.

        Phục vụ hiển thị widget "Tin tức mới nhất" trên trang chủ hoặc
        trang chi tiết sản phẩm.

        Args:
            limit: Số lượng bài viết tối đa cần lấy.

        Returns:
            list[News]: Danh sách bài viết đã xuất bản, sắp xếp theo
                thời gian xuất bản mới nhất trước.
        """

        return (
            News.query
            .filter(News.is_published == True)
            .order_by(News.published_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_by_author_id(author_id):
        """Lấy toàn bộ bài viết do một tác giả viết.

        Args:
            author_id: Id của tác giả cần lấy danh sách bài viết.

        Returns:
            list[News]: Danh sách News của tác giả, sắp xếp theo thời
                gian tạo mới nhất trước.
        """

        return (
            News.query
            .filter_by(author_id=author_id)
            .order_by(News.created_at.desc())
            .all()
        )

    @staticmethod
    def create(news):
        """Thêm một News mới vào database.

        Args:
            news: Đối tượng News đã được khởi tạo, chưa lưu vào database.

        Returns:
            News: Đối tượng News đã được lưu, kèm id được sinh tự động.
        """

        db.session.add(news)
        db.session.commit()

        return news

    @staticmethod
    def update(news):
        """Lưu lại các thay đổi của một News đã tồn tại.

        Args:
            news: Đối tượng News đã được chỉnh sửa thuộc tính.

        Returns:
            News: Đối tượng News sau khi được cập nhật.
        """

        db.session.commit()

        return news

    @staticmethod
    def delete(news):
        """Xóa một News khỏi database.

        Args:
            news: Đối tượng News cần xóa.
        """

        db.session.delete(news)
        db.session.commit()