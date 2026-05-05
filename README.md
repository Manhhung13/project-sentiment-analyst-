# VN30 News Crawler

Pipeline crawl tin tức cho các mã VN30 theo 3 bước:

1. `collect`: gọi hidden Ajax API theo từng mã cổ phiếu và lưu link bài báo vào `vn30_news_links`
2. `download`: tải HTML và đẩy lên S3 mock/LocalStack
3. `extract`: đọc HTML từ S3, bóc tách dữ liệu và lưu vào `vn30_news_features`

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

## Cấu hình

Sửa `.env` nếu cần:

- `CAFEF_TICKER_URL_TEMPLATE`
- `VN30_TICKERS`
- `S3_ENDPOINT_URL`
- `S3_BUCKET_NAME`
- `REQUEST_DELAY_SECONDS`
- `MAX_PAGES_PER_TICKER`

## Ghi chú

Parser hiện dùng CSS selector và meta tag phổ biến của CafeF, nên nếu layout site đổi, chỉ cần tinh chỉnh `src/parser/cafef_parser.py`.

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

Nếu CafeF đổi response HTML fragment, bạn chỉ cần chỉnh selector ở `extract_article_links_from_ajax()` trong `src/parser/cafef_parser.py`.
