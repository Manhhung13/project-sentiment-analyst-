import re
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


VN30_TICKERS = {
    "ACB","BID","BVH","CTG","FPT","GAS","GVR","HDB","HCM","HPG","KDH","LPB","MBB",
    "MSN","MWG","PLX","PNJ","POW","SAB","SSI","STB","TCB","TPB","VHM","VIB","VIC",
    "VJC","VNM","VRE","VPB"
}


@dataclass
class NewsLink:
    url: str
    ticker: str | None
    source_page: str


def build_session(user_agent: str) -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
            "Connection": "keep-alive",
        }
    )
    retry = Retry(
        total=4,
        backoff_factor=1.2,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "HEAD"),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry, pool_connections=10, pool_maxsize=10)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


def infer_ticker(text: str, fallback: str | None = None) -> str | None:
    tokens = re.findall(r"\b[A-Z]{3,4}\b", text.upper())
    for token in tokens:
        if token in VN30_TICKERS:
            return token
    return fallback


def normalize_url(base_url: str, href: str) -> str:
    return urljoin(base_url, href)


def extract_article_links(list_html: str, list_url: str) -> list[NewsLink]:
    soup = BeautifulSoup(list_html, "lxml")
    results: list[NewsLink] = []
    seen: set[str] = set()

    # DOM ANCHOR 1:
    # Nếu CafeF đổi layout trang danh sách, bạn thường chỉ cần chỉnh selector
    # ở đoạn quét link bên dưới. Ưu tiên tìm các thẻ <a> trong khu vực list tin.
    for a in soup.select("a[href]"):
        href = a.get("href", "").strip()
        if not href:
            continue
        candidate = normalize_url(list_url, href)
        if "cafef.vn" not in urlparse(candidate).netloc and not candidate.startswith("https://cafef.vn"):
            continue
        if candidate in seen:
            continue
        # DOM FILTER:
        # Bộ lọc này giúp loại menu, banner, link phụ.
        # Nếu CafeF đổi pattern URL bài báo, chỗ regex này là nơi đầu tiên cần chỉnh.
        if not re.search(r"\.(chn|html)$|/[^/]+-\d+\.chn", candidate):
            continue
        text = " ".join(a.get_text(" ", strip=True).split())
        ticker = infer_ticker(text)
        results.append(NewsLink(url=candidate, ticker=ticker, source_page=list_url))
        seen.add(candidate)

    return results

def extract_article_links_from_ajax(ajax_html: str, source_url: str, ticker: str) -> list[NewsLink]:
    soup = BeautifulSoup(ajax_html, "lxml")
    results: list[NewsLink] = []
    seen: set[str] = set()

    # DOM ANCHOR 1:
    # Response Ajax chuẩn của CafeF:
    # div#divEvents > ul.News_Title_Link > li > span.timeTitle
    # div#divEvents > ul.News_Title_Link > li > a.docnhanhTitle
    # Nếu CafeF đổi markup, selector dưới đây là nơi cần chỉnh đầu tiên.
    for li in soup.select("div#divEvents ul.News_Title_Link > li"):
        time_node = li.select_one("span.timeTitle")
        a = li.select_one("a.docnhanhTitle[href]")
        if not a:
            continue
        href = a.get("href", "").strip()
        if not href:
            continue
        url = normalize_url("https://cafef.vn", href)
        if url in seen:
            continue
        text = " ".join(a.get_text(" ", strip=True).split())
        time_text = time_node.get_text(" ", strip=True) if time_node else ""
        # DOM NOTE:
        # Nếu sau này bạn muốn lấy thêm publish time ở bước collect,
        # time_text chính là chỗ đã có sẵn timestamp từ fragment.
        inferred = infer_ticker(text, fallback=ticker)
        results.append(NewsLink(url=url, ticker=inferred, source_page=source_url))
        seen.add(url)

    # DOM ANCHOR 1B:
    # Nếu class docnhanhTitle đổi nhưng cấu trúc Ajax vẫn giữ <li><a ...>,
    # bạn chỉ cần cập nhật selector ở đây.
    if not results:
        for a in soup.select("div#divEvents li a[href]"):
            href = a.get("href", "").strip()
            if not href:
                continue
            url = normalize_url("https://cafef.vn", href)
            if url in seen:
                continue
            text = " ".join(a.get_text(" ", strip=True).split())
            inferred = infer_ticker(text, fallback=ticker)
            results.append(NewsLink(url=url, ticker=inferred, source_page=source_url))
            seen.add(url)

    return results


def parse_article_html(html: str) -> dict:
    soup = BeautifulSoup(html, "lxml")

    # DOM ANCHOR 3:
    # Tiêu đề, mô tả và ngày đăng thường có meta tag khá ổn định.
    # Nếu CafeF đổi meta schema, chỉnh danh sách selector ở đây trước.
    title = ""
    meta_title = soup.select_one('meta[property="og:title"]')
    if meta_title and meta_title.get("content"):
        title = meta_title["content"].strip()
    elif soup.title and soup.title.text:
        title = soup.title.text.strip()

    description = ""
    meta_desc = soup.select_one('meta[name="description"]')
    if meta_desc and meta_desc.get("content"):
        description = meta_desc["content"].strip()
    else:
        og_desc = soup.select_one('meta[property="og:description"]')
        if og_desc and og_desc.get("content"):
            description = og_desc["content"].strip()

    publish_date = None
    for selector in [
        'meta[property="article:published_time"]',
        'meta[name="pubdate"]',
        'meta[name="publishdate"]',
    ]:
        node = soup.select_one(selector)
        if node and node.get("content"):
            value = node["content"].strip()
            try:
                publish_date = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                publish_date = value
            break

    # DOM ANCHOR 4:
    # Nội dung bài thường nằm trong article/detail-content/contentdetail.
    # Đây là nơi dễ phải chỉnh nhất nếu layout bài đổi.
    content_parts = []
    for selector in ["article", ".detail-content", "#content", ".contentdetail"]:
        node = soup.select_one(selector)
        if node:
            content_parts = [p.get_text(" ", strip=True) for p in node.select("p")]
            if content_parts:
                break
    if not content_parts:
        content_parts = [p.get_text(" ", strip=True) for p in soup.select("p")]

    content = "\n".join([part for part in content_parts if part])

    return {
        "title": title,
        "description": description,
        "publish_date": publish_date,
        "content": content,
    }
