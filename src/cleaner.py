import hashlib
import re
from bs4 import BeautifulSoup
from markdownify import markdownify as md


def slugify(text: str, max_length: int = 80) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    text = text.strip("-")
    return text[:max_length] or "article"


def html_to_clean_markdown(html: str) -> str:
    if not html:
        return ""

    soup = BeautifulSoup(html, "html.parser")

    # 1. Xóa các thẻ không phải nội dung bài viết
    for tag in soup(["script", "style", "noscript", "nav", "footer", "aside", "button"]):
        tag.decompose()

    # 2. Chuyển sang Markdown, giữ nguyên heading (#), list (-), code blocks và links
    markdown = md(
        str(soup),
        heading_style="ATX",
        bullets="-",
    )

    # 3. Dọn khoảng trắng thừa
    lines = [line.rstrip() for line in markdown.splitlines()]
    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned


def build_article_markdown(article: dict) -> tuple[str, str, str]:
    """
    Trả về: (filename, markdown_content, content_hash)
    """
    article_id = article["id"]
    title = (article.get("title") or "Untitled").strip()
    url = article.get("html_url", "").strip()
    updated_at = article.get("updated_at", "").strip()
    body_md = html_to_clean_markdown(article.get("body", ""))

    # Chèn header metadata để bot luôn biết Article URL khi trích dẫn
    full_md = (
        f"# {title}\n\n"
        f"Article URL: {url}\n"
        f"Updated At: {updated_at}\n\n"
        f"---\n\n"
        f"{body_md}\n"
    )

    filename = f"{article_id}-{slugify(title)}.md"
    content_hash = hashlib.sha256(full_md.encode("utf-8")).hexdigest()
    return filename, full_md, content_hash