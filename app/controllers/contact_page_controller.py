"""Controller trả về trang HTML cho trang liên hệ."""

from flask import Blueprint, render_template

contact_page_bp = Blueprint('contact', __name__)


@contact_page_bp.route('/contact', methods=['GET'])
def contact_page():
    """Hiển thị trang liên hệ."""

    return render_template('contact/contact.html')