import hashlib
import random
import time
from datetime import datetime

from src.config import get_config
from src.crawler.detail_crawler import extract_features_from_html
from src.parser.cafef_parser import build_session, extract_article_links_from_ajax
from src.storage.db_manager import DBManager
from src.storage.s3_manager import S3Manager
from src.utils.logger import setup_logger


logger = setup_logger("VN30_Pipeline")


class VN30Pipeline:
    def __init__(self):
        self.config = get_config()
        self.db = DBManager()
        self.s3 = S3Manager()
        self.session = build_session(self.config.user_agent)

    def init(self):
        self.db.init_system()
        self.s3.ensure_bucket()

    def collect(self) -> int:
        inserted = 0
        for ticker in self.config.vn30_tickers:
            logger.info(f"Starting collect for ticker={ticker}")
            # FLOW:
            # 1) Call Ajax endpoint by ticker + configID
            # 2) Parse links from returned HTML fragment
            # 3) Persist link rows with ticker already attached
            # 4) Increase PageIndex until empty response or max depth
            # 5) Sleep between requests to reduce block risk
            page_index = 1
            while page_index <= self.config.max_pages_per_ticker:
                api_url = self.config.cafef_related_news_api_template.format(
                    ticker=ticker,
                    config_id=self.config.cafef_config_id,
                    page_index=page_index,
                    page_size=self.config.cafef_page_size,
                    type=self.config.cafef_type,
                )
                response = self._safe_get(api_url)
                if response is None:
                    logger.warning(f"Collect stopped for ticker={ticker}, page_index={page_index}: request failed")
                    break

                links = extract_article_links_from_ajax(response.text, api_url, ticker)
                if not links:
                    logger.info(f"No links found for ticker={ticker}, page_index={page_index}. Stopping pagination.")
                    break

                logger.info(f"Fetched {len(links)} links for ticker={ticker}, page_index={page_index}")

                for item in links:
                    query = """
                    INSERT INTO vn30_news_links(url, ticker, source_page)
                    VALUES (:url, :ticker, :source_page)
                    ON CONFLICT (url) DO NOTHING
                    """
                    rows_affected = self.db.execute_query(
                        query,
                        {
                            "url": item.url,
                            "ticker": item.ticker,
                            "source_page": item.source_page,
                        },
                    )
                    if rows_affected > 0:
                        inserted += 1
                        logger.info(
                            f"Collected link success | ticker={item.ticker or ticker} | page={page_index} | url={item.url}"
                        )
                    else:
                        logger.info(
                            f"Skipped existing link | ticker={item.ticker or ticker} | page={page_index} | url={item.url}"
                        )

                page_index += 1
                self._polite_sleep()

        logger.info(f"Collected {inserted} news links")
        return inserted

    def download(self, limit: int = 100) -> int:
        rows = self.db.fetch_all(
            """
            SELECT id, url, ticker
            FROM vn30_news_links
            WHERE is_crawled = FALSE
            ORDER BY created_at ASC
            LIMIT :limit
            """,
            {"limit": limit},
        )
        logger.info(f"Starting download step for {len(rows)} links")
        count = 0
        for row in rows:
            try:
                logger.info(f"Downloading article | link_id={row['id']} | ticker={row['ticker']} | url={row['url']}")
                response = self._safe_get(row["url"])
                if response is None:
                    raise RuntimeError("fetch failed or rate-limited")
                html = response.text
                key = self._make_s3_key(row["id"], row["url"])
                self.s3.upload_html(key, html)
                self.db.execute_query(
                    """
                    UPDATE vn30_news_links
                    SET is_crawled = TRUE,
                        html_s3_key = :html_s3_key,
                        crawl_status = 'downloaded',
                        crawl_error = NULL,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = :id
                    """,
                    {"id": row["id"], "html_s3_key": key},
                )
                count += 1
                logger.info(
                    f"Download success | link_id={row['id']} | ticker={row['ticker']} | s3_key={key}"
                )
            except Exception as e:
                self.db.execute_query(
                    """
                    UPDATE vn30_news_links
                    SET crawl_status = 'failed',
                        crawl_error = :crawl_error,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = :id
                    """,
                    {"id": row["id"], "crawl_error": str(e)},
                )
                logger.error(
                    f"Download failed | link_id={row['id']} | ticker={row['ticker']} | url={row['url']} | error={e}"
                )
        logger.info(f"Downloaded {count} html pages")
        return count

    def extract(self, limit: int = 100) -> int:
        rows = self.db.fetch_all(
            """
            SELECT id, url, ticker, html_s3_key
            FROM vn30_news_links
            WHERE is_crawled = TRUE AND is_extracted = FALSE AND html_s3_key IS NOT NULL
            ORDER BY created_at ASC
            LIMIT :limit
            """,
            {"limit": limit},
        )
        logger.info(f"Starting extract step for {len(rows)} links")
        count = 0
        for row in rows:
            try:
                logger.info(
                    f"Extracting article | link_id={row['id']} | ticker={row['ticker']} | s3_key={row['html_s3_key']}"
                )
                html = self.s3.get_html(row["html_s3_key"])
                features = extract_features_from_html(html)
                self.db.execute_query(
                    """
                    INSERT INTO vn30_news_features(
                        link_id, ticker, title, description, content, publish_date, s3_path
                    )
                    VALUES (
                        :link_id, :ticker, :title, :description, :content, :publish_date, :s3_path
                    )
                    ON CONFLICT (link_id) DO UPDATE SET
                        ticker = EXCLUDED.ticker,
                        title = EXCLUDED.title,
                        description = EXCLUDED.description,
                        content = EXCLUDED.content,
                        publish_date = EXCLUDED.publish_date,
                        s3_path = EXCLUDED.s3_path,
                        extracted_at = CURRENT_TIMESTAMP
                    """,
                    {
                        "link_id": row["id"],
                        "ticker": row["ticker"],
                        "title": features["title"],
                        "description": features["description"],
                        "content": features["content"],
                        "publish_date": features["publish_date"],
                        "s3_path": row["html_s3_key"],
                    },
                )
                self.db.execute_query(
                    """
                    UPDATE vn30_news_links
                    SET is_extracted = TRUE,
                        crawl_status = 'extracted',
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = :id
                    """,
                    {"id": row["id"]},
                )
                count += 1
                logger.info(
                    f"Extract success | link_id={row['id']} | ticker={row['ticker']} | title={features['title'][:120]}"
                )
            except Exception as e:
                self.db.execute_query(
                    """
                    UPDATE vn30_news_links
                    SET crawl_status = 'extract_failed',
                        crawl_error = :crawl_error,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = :id
                    """,
                    {"id": row["id"], "crawl_error": str(e)},
                )
                logger.error(
                    f"Extract failed | link_id={row['id']} | ticker={row['ticker']} | s3_key={row['html_s3_key']} | error={e}"
                )
        logger.info(f"Extracted {count} articles")
        return count

    def run_all(self):
        self.init()
        collected = self.collect()
        downloaded = self.download()
        extracted = self.extract()
        return {"collected": collected, "downloaded": downloaded, "extracted": extracted}

    def _make_s3_key(self, link_id: int, url: str) -> str:
        digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]
        date_prefix = datetime.utcnow().strftime("%Y/%m/%d")
        return f"bronze/cafef/{date_prefix}/{link_id}_{digest}.html"

    def _safe_get(self, url: str):
        # Anti-block layer:
        # - Retry already enabled at session level
        # - This is the final guardrail for 429 / transient fetch errors
        try:
            response = self.session.get(url, timeout=30)
            if response.status_code == 429:
                self._polite_sleep(multiplier=3)
                return None
            response.raise_for_status()
            return response
        except Exception as e:
            logger.warning(f"Failed to fetch {url}: {e}")
            return None

    def _polite_sleep(self, multiplier: float = 1.0):
        # Small jitter helps avoid a perfectly regular request pattern.
        time.sleep(self.config.request_delay_seconds * multiplier + random.uniform(0, 0.4))
