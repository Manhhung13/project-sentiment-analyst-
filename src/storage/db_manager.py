from sqlalchemy import create_engine, text
import os
from src.utils.logger import setup_logger
# Import TABLES_SCHEMA thay vì từng biến lẻ để dễ mở rộng
from src.models.schema import TABLES_SCHEMA 

logger = setup_logger("DB_Manager")

class DBManager:
    def __init__(self):
        # Sử dụng f-string để build URL kết nối từ môi trường
        self.db_url = f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
        # Tăng cường pool_size để tránh nghẽn kết nối khi chạy đa nhiệm (crawler + parser)
        self.engine = create_engine(
            self.db_url, 
            pool_size=10, 
            max_overflow=20
        )

    def execute_query(self, query, params=None):
        """Thực thi câu lệnh SQL với hỗ trợ tham số để chống SQL Injection"""
        try:
            with self.engine.connect() as conn:
                # Thực thi và commit ngay lập tức
                conn.execute(text(query), params or {})
                conn.commit()
            return True
        except Exception as e:
            logger.error(f"❌ Lỗi SQL khi thực thi query: {e}")
            return False

    def init_system(self):
        """Khởi tạo toàn bộ cấu trúc bảng và Index bằng vòng lặp"""
        logger.info("--- Đang khởi tạo/đồng bộ cấu trúc Database ---")
        success_count = 0
        for query in TABLES_SCHEMA:
            if self.execute_query(query):
                success_count += 1
        
        if success_count == len(TABLES_SCHEMA):
            logger.info(f"✅ Hệ thống Database đã sẵn sàng ({success_count}/{len(TABLES_SCHEMA)} bảng & index).")
        else:
            logger.warning(f"⚠️ Khởi tạo hoàn tất nhưng có {len(TABLES_SCHEMA) - success_count} lệnh bị lỗi. Kiểm tra log để biết chi tiết.")