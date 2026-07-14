"""Điểm khởi chạy (entry point) của ứng dụng Eyewear Shop.

Chạy ứng dụng bằng lệnh: python run.py
Hoặc thông qua Flask CLI: flask run
"""

import os

from app.app import create_app

config_name = os.environ.get('FLASK_ENV', 'development')
app = create_app(config_name)

if __name__ == '__main__':
    app.run(
        host=os.environ.get('FLASK_RUN_HOST', '127.0.0.1'),
        port=int(os.environ.get('FLASK_RUN_PORT', 5000)),
        debug=app.config.get('DEBUG', False),
    )
