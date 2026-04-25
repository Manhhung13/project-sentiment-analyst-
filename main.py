import os
import time
from sqlalchemy import create_engine, text
import boto3
from src.utils.logger import setup_logger # Sử dụng logger đã thiết kế

# 1. Khởi tạo Logger để giám sát
logger = setup_logger("Connection_Test")

def test_connections():
    logger.info("--- BẮT ĐẦU KIỂM TRA KẾT NỐI HỆ THỐNG ---")

    # 2. Kiểm tra kết nối Database (PostgreSQL)
    try:
        db_url = f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
        engine = create_engine(db_url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("✅ KẾT NỐI DATABASE: THÀNH CÔNG!")
    except Exception as e:
        logger.error(f"❌ KẾT NỐI DATABASE: THẤT BẠI. Lỗi: {e}")

    # 3. Kiểm tra kết nối S3 Giả lập (LocalStack)
    try:
        region = os.getenv("AWS_REGION", "ap-southeast-1") # Lấy chuẩn từ .env
        s3_client = boto3.client(
            's3',
            endpoint_url=os.getenv("S3_ENDPOINT_URL"),
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
            region_name=region
        )
        
        bucket_name = os.getenv("S3_BUCKET_NAME")
        # --- ĐOẠN SỬA ĐỂ FIX LỖI REGION ---
        try:
            if region == 'us-east-1':
                s3_client.create_bucket(Bucket=bucket_name)
            else:
                # Bắt buộc có LocationConstraint cho các vùng ngoài Mỹ
                s3_client.create_bucket(
                    Bucket=bucket_name,
                    CreateBucketConfiguration={'LocationConstraint': region}
                )
            logger.info(f"Đã khởi tạo bucket: {bucket_name} tại {region}")
        except s3_client.exceptions.BucketAlreadyOwnedByYou:
            logger.info(f"Bucket {bucket_name} đã tồn tại từ trước.")
        # ----------------------------------
        
        # Thử đẩy một file HTML mẫu lên S3
        test_content = "<html><body>Test Connection</body></html>"
        s3_path = "bronze/test_connection.html"
        s3_client.put_object(Bucket=bucket_name, Key=s3_path, Body=test_content)
        
        logger.info(f"✅ KẾT NỐI S3 GIẢ LẬP: THÀNH CÔNG! (Đã đẩy file mẫu lên {s3_path})")
    except Exception as e:
        logger.error(f"❌ KẾT NỐI S3 GIẢ LẬP: THẤT BẠI. Lỗi: {e}")

    logger.info("--- KẾT THÚC KIỂM TRA ---")

if __name__ == "__main__":
    # Đợi một vài giây để đảm bảo DB và LocalStack đã khởi động xong trong Docker
    time.sleep(20) 
    test_connections()