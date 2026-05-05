# VN30 CafeF News Crawler Pipeline

Dự án này là hệ thống crawl tin tức tài chính/chứng khoán từ CafeF cho nhóm mã VN30. Pipeline được thiết kế theo hướng ETL nhỏ: thu thập link bài viết, tải HTML thô, lưu HTML vào S3/LocalStack, sau đó trích xuất nội dung sạch và lưu vào PostgreSQL.

---

## 1. Mục tiêu dự án

Hệ thống dùng để:

- Crawl danh sách tin tức liên quan đến các mã cổ phiếu VN30 từ CafeF.
- Lưu danh sách URL bài viết vào PostgreSQL để quản lý trạng thái crawl.
- Download HTML gốc của từng bài viết và lưu vào S3 hoặc LocalStack.
- Parse HTML thành dữ liệu có cấu trúc gồm `title`, `description`, `content`, `publish_date`, `ticker`.
- Lưu dữ liệu đã xử lý vào PostgreSQL để phục vụ các bước phân tích sentiment, NLP hoặc xây dựng dataset sau này.

---

## 2. Kiến trúc tổng quan

```text
CafeF Ajax API
    ↓
Collect links theo từng ticker VN30
    ↓
PostgreSQL: vn30_news_links
    ↓
Download HTML bài viết
    ↓
S3 / LocalStack: lưu HTML raw
    ↓
Extract features từ HTML
    ↓
PostgreSQL: vn30_news_features
```

Pipeline chính gồm 4 bước:

```text
init → collect → download → extract
```

Ý nghĩa từng bước:

| Bước       | Chức năng                                                               |
| ---------- | ----------------------------------------------------------------------- |
| `init`     | Khởi tạo database schema và S3 bucket                                   |
| `collect`  | Gọi CafeF Ajax API để lấy link bài viết theo từng mã VN30               |
| `download` | Tải HTML bài viết và lưu vào S3/LocalStack                              |
| `extract`  | Parse HTML thành dữ liệu sạch và lưu vào PostgreSQL                     |
| `all`      | Chạy toàn bộ pipeline theo thứ tự `init → collect → download → extract` |

---

## Chạy nhanh

```bash
python main.py init
python main.py collect
python main.py download --limit 100
python main.py extract --limit 100
```

Hoặc chạy full pipeline:

```bash
python main.py
```

Hoặc dùng script một lệnh:

```powershell
.\scripts\run_pipeline.ps1
```

Script này dùng `docker compose run --rm app ...` cho từng bước, nên không phụ thuộc vào việc container `app` có còn chạy nền hay không.

## Dàn ý crawler phân trang

1. Bắt đầu từ URL của từng mã, ví dụ `.../vic/event.chn`
2. Quét các thẻ link trong vùng list tin để lấy URL bài
3. Lưu link với `ticker` ngay từ lúc collect
4. Tìm URL trang kế tiếp bằng selector pagination
5. Lặp tối đa `MAX_PAGES_PER_TICKER`
6. Nếu gặp `429`, dừng nhẹ và retry theo backoff
7. Nếu DOM đổi, chỉ chỉnh các `DOM ANCHOR` trong `src/parser/cafef_parser.py`

## Crawl theo Ajax

Collector hiện gọi trực tiếp endpoint:

`/du-lieu/Ajax/Events_RelatedNews_New.aspx?symbol={ticker}&floorID=0&configID={config_id}&PageIndex={page_index}&PageSize={page_size}&Type={type}`

Nghĩa là:

- `symbol`: mã cổ phiếu
- `configID`: bộ lọc tin của trang CafeF
- `PageIndex`: trang hiện tại, chỉ cần tăng dần để phân trang
- `PageSize`: số dòng mỗi trang
- `Type`: loại dữ liệu theo cơ chế của CafeF
