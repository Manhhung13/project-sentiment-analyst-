# Bảng 1: Quản lý "Danh sách việc cần làm" (URLs)
CREATE_TABLE_NEWS_LINKS = """
CREATE TABLE IF NOT EXISTS vn30_news_links (
    id SERIAL PRIMARY KEY,
    url TEXT UNIQUE NOT NULL,
    ticker VARCHAR(10),
    source_page TEXT,
    is_crawled BOOLEAN DEFAULT FALSE,
    is_extracted BOOLEAN DEFAULT FALSE,
    html_s3_key TEXT,
    crawl_status TEXT DEFAULT 'pending',
    crawl_error TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

# Bảng 2: Quản lý "Kết quả đã xử lý" (Features)
CREATE_TABLE_NEWS_FEATURES = """
CREATE TABLE IF NOT EXISTS vn30_news_features (
    id SERIAL PRIMARY KEY,
    link_id INTEGER UNIQUE REFERENCES vn30_news_links(id) ON DELETE CASCADE,
    ticker VARCHAR(10),
    title TEXT,
    description TEXT,
    content TEXT,
    publish_date TIMESTAMP,
    s3_path TEXT,
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

# Tối ưu hóa: Index giúp Database tìm kiếm cực nhanh khi dữ liệu lên hàng triệu dòng
CREATE_INDEX_CRAWLED = "CREATE INDEX IF NOT EXISTS idx_is_crawled ON vn30_news_links(is_crawled);"
CREATE_INDEX_EXTRACTED = "CREATE INDEX IF NOT EXISTS idx_is_extracted ON vn30_news_links(is_extracted);"
CREATE_INDEX_TICKER = "CREATE INDEX IF NOT EXISTS idx_ticker_features ON vn30_news_features(ticker);"
CREATE_INDEX_LINKS_TICKER = "CREATE INDEX IF NOT EXISTS idx_links_ticker ON vn30_news_links(ticker);"
CREATE_INDEX_LINKS_STATUS = "CREATE INDEX IF NOT EXISTS idx_links_status ON vn30_news_links(crawl_status);"

# Gom tất cả vào 1 danh sách để DBManager khởi tạo tự động
TABLES_SCHEMA = [
    CREATE_TABLE_NEWS_LINKS,
    CREATE_TABLE_NEWS_FEATURES,
    CREATE_INDEX_CRAWLED,
    CREATE_INDEX_EXTRACTED,
    CREATE_INDEX_TICKER,
    CREATE_INDEX_LINKS_TICKER,
    CREATE_INDEX_LINKS_STATUS,
]
