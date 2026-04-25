import logging
import os
from datetime import datetime
import pytz
def setup_logger(name):
    """
    Cấu hình Logger để giám sát hệ thống Data Pipeline.
    In ra Console để xem trực tiếp và lưu vào file để tra cứu lỗi.
    """
    # 1. Tạo thư mục chứa log bên trong folder data nếu chưa có
    log_dir = "data/logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    # 2. Định dạng nội dung log: Thời gian - Tên Module - Mức độ - Thông điệp
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    logger = logging.getLogger(name)
    
    # Tránh việc thêm nhiều handler nếu hàm này được gọi nhiều lần
    if not logger.handlers:
        logger.setLevel(logging.INFO)

        # --- ĐOẠN FIX MÚI GIỜ VIỆT NAM ---
        vn_tz = pytz.timezone('Asia/Ho_Chi_Minh')

        # Hàm này giúp Formatter biết lấy giờ VN thay vì giờ UTC
        def timetz(*args):
            return datetime.now(vn_tz).timetuple()

        formatter = logging.Formatter(log_format)
        formatter.converter = timetz # Ép dùng giờ VN cho các dòng log
        # --------------------------------

        # 3. Handler ghi log ra file (Tên file cũng dùng giờ VN)
        current_date = datetime.now(vn_tz).strftime('%Y%m%d')
        log_filename = f"{log_dir}/crawler_{current_date}.log"
        
        file_handler = logging.FileHandler(log_filename, encoding='utf-8')
        file_handler.setFormatter(formatter)

        # 4. Handler in log ra Console
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

    return logger