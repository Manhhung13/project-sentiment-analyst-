import os
from dataclasses import dataclass
from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class AppConfig:
    db_user: str
    db_password: str
    db_host: str
    db_port: str
    db_name: str
    aws_access_key_id: str
    aws_secret_access_key: str
    aws_region: str
    s3_endpoint_url: str
    s3_bucket_name: str
    user_agent: str
    cafef_related_news_api_template: str
    vn30_tickers: list[str]
    request_delay_seconds: float
    max_pages_per_ticker: int
    cafef_config_id: str
    cafef_page_size: int
    cafef_type: str


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def get_config() -> AppConfig:
    return AppConfig(
        db_user=os.getenv("DB_USER", "postgres"),
        db_password=os.getenv("DB_PASSWORD", "postgres"),
        db_host=os.getenv("DB_HOST", "localhost"),
        db_port=os.getenv("DB_PORT", "5432"),
        db_name=os.getenv("DB_NAME", "vn30_db"),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "test"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "test"),
        aws_region=os.getenv("AWS_REGION", "ap-southeast-1"),
        s3_endpoint_url=os.getenv("S3_ENDPOINT_URL", "http://localhost:4566"),
        s3_bucket_name=os.getenv("S3_BUCKET_NAME", "vn30-sentiment-data"),
        user_agent=os.getenv(
            "USER_AGENT",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        ).strip('"'),
        cafef_related_news_api_template=os.getenv(
            "CAFEF_RELATED_NEWS_API_TEMPLATE",
            "https://cafef.vn/du-lieu/Ajax/Events_RelatedNews_New.aspx?symbol={ticker}&floorID=0&configID={config_id}&PageIndex={page_index}&PageSize={page_size}&Type={type}",
        ),
        vn30_tickers=_split_csv(
            os.getenv(
                "VN30_TICKERS",
                "ACB,BID,BVH,CTG,FPT,GAS,GVR,HDB,HCM,HPG,KDH,LPB,MBB,MSN,MWG,PLX,PNJ,POW,SAB,SSI,STB,TCB,TPB,VHM,VIB,VIC,VJC,VNM,VRE,VPB",
            )
        ),
        request_delay_seconds=float(os.getenv("REQUEST_DELAY_SECONDS", "1.2")),
        max_pages_per_ticker=int(os.getenv("MAX_PAGES_PER_TICKER", "5")),
        cafef_config_id=os.getenv("CAFEF_CONFIG_ID", "0"),
        cafef_page_size=int(os.getenv("CAFEF_PAGE_SIZE", "30")),
        cafef_type=os.getenv("CAFEF_TYPE", "2"),
    )
