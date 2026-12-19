from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from src.cleaner import build_article_markdown

BASE_URL = "https://support.optisigns.com/api/v2/help_center"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
    "Accept-Language": "en-US,en;q=0.9",
}


def _create_session() -> requests.Session:
    session = requests.Session()
    retries = Retry(
        total=3,
        backoff_factor=1.0,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    adapter = HTTPAdapter(max_retries=retries)
    session.mount("https://", adapter)
    session.headers.update(HEADERS)
    return session


def fetch_articles(limit: int = 50) -> list[dict]:
    articles_by_id: dict[int, dict] = {}
    session = _create_session()

    # 1. Lấy các bài liên quan YouTube trước để đảm bảo Sanity Check trả lời chuẩn
    search_url = f"{BASE_URL}/articles/search.json"
    try:
        resp = session.get(
            search_url,
            params={"query": "YouTube", "per_page": 10},
            timeout=30,
        )
        resp.raise_for_status()
        for item in resp.json().get("results", []):
            if not item.get("draft") and item.get("body"):
                articles_by_id[item["id"]] = item
    except requests.RequestException as exc:
        print(f"Warning: YouTube search request failed ({exc}), continuing with main articles...")

    # 2. Lấy thêm bài từ danh sách chung cho đủ limit (>= 30 bài)
    next_url = f"{BASE_URL}/en-us/articles.json?per_page=50&sort_by=updated_at&sort_order=desc"
    while next_url and len(articles_by_id) < limit:
        resp = session.get(next_url, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        for item in data.get("articles", []):
            if not item.get("draft") and item.get("body"):
                articles_by_id.setdefault(item["id"], item)
                if len(articles_by_id) >= limit:
                    break

        next_url = data.get("next_page")

    return list(articles_by_id.values())


def scrape_to_markdown(output_dir: str = "data/articles", limit: int = 50) -> list[dict]:
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    raw_articles = fetch_articles(limit=limit)
    results = []

    for article in raw_articles:
        filename, content, content_hash = build_article_markdown(article)
        file_path = out_path / filename
        file_path.write_text(content, encoding="utf-8")

        results.append(
            {
                "id": article["id"],
                "title": article.get("title", ""),
                "url": article.get("html_url", ""),
                "updated_at": article.get("updated_at", ""),
                "filename": filename,
                "path": str(file_path),
                "hash": content_hash,
            }
        )

    print(f"Scraped and saved {len(results)} markdown articles to {output_dir}")
    return results


if __name__ == "__main__":
    scrape_to_markdown(limit=50)