from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

from src.cleaner import build_article_markdown, html_to_clean_markdown, slugify
from src.vector_store import estimate_chunks, parse_doc_key, sync_articles_to_store


def test_slugify_basic():
    assert slugify("How to Use YouTube with OptiSigns!") == "how-to-use-youtube-with-optisigns"
    assert slugify("   ") == "article"


def test_html_to_clean_markdown_removes_noise_and_preserves_structure():
    html = """
    <nav>Skip menu</nav>
    <script>alert('x')</script>
    <h2>Setup Steps</h2>
    <p>Visit <a href="/hc/en-us/articles/123">our guide</a>.</p>
    <pre><code>echo "hello"</code></pre>
    <footer>Copyright</footer>
    """
    md = html_to_clean_markdown(html)
    assert "Skip menu" not in md
    assert "alert" not in md
    assert "Copyright" not in md
    assert "## Setup Steps" in md
    assert "[our guide](/hc/en-us/articles/123)" in md
    assert 'echo "hello"' in md


def test_build_article_markdown_includes_url_and_stable_hash():
    article = {
        "id": 12345,
        "title": "Add a YouTube Video",
        "html_url": "https://support.optisigns.com/hc/en-us/articles/12345",
        "updated_at": "2026-01-01T00:00:00Z",
        "body": "<p>Paste your YouTube link.</p>",
    }
    filename, content, h1 = build_article_markdown(article)
    _, _, h2 = build_article_markdown(article)

    assert filename == "12345-add-a-youtube-video.md"
    assert "Article URL: https://support.optisigns.com/hc/en-us/articles/12345" in content
    assert h1 == h2


def test_estimate_chunks_and_parse_doc_key():
    assert estimate_chunks("") == 0
    assert estimate_chunks("word " * 100, max_tokens=300, overlap=50) == 1
    assert estimate_chunks("word " * 560, max_tokens=300, overlap=50) == 3
    assert parse_doc_key("123__abcdef123456.md") == ("123", "abcdef123456")
    assert parse_doc_key("invalid.md") == (None, None)


def test_sync_articles_delta_added_updated_skipped(tmp_path: Path):
    f1 = tmp_path / "1-unchanged.md"
    f2 = tmp_path / "2-updated.md"
    f3 = tmp_path / "3-new.md"
    for f in (f1, f2, f3):
        f.write_text("# Title\n\nSome content here.", encoding="utf-8")

    articles = [
        {"id": 1, "filename": f1.name, "path": str(f1), "url": "https://example.com/1", "hash": "aaaaaaaaaaaa9999"},
        {"id": 2, "filename": f2.name, "path": str(f2), "url": "https://example.com/2", "hash": "bbbbbbbbbbbb9999"},
        {"id": 3, "filename": f3.name, "path": str(f3), "url": "https://example.com/3", "hash": "cccccccccccc9999"},
    ]

    mock_client = MagicMock()
    mock_client.file_search_stores.documents.list.return_value = [
        SimpleNamespace(name="stores/s1/documents/d1", display_name="1__aaaaaaaaaaaa.md"),
        SimpleNamespace(name="stores/s1/documents/d2", display_name="2__oldhash00000.md"),
    ]
    mock_client.file_search_stores.upload_to_file_search_store.return_value = SimpleNamespace(
        done=True, error=None
    )

    summary = sync_articles_to_store(
        articles=articles,
        client=mock_client,
        store_name="fileSearchStores/test-store",
    )

    assert summary["added"] == 1
    assert summary["updated"] == 1
    assert summary["skipped"] == 1
    assert summary["files_embedded"] == 2
    mock_client.file_search_stores.documents.delete.assert_called_once_with(
        name="stores/s1/documents/d2",
        config={"force": True},
    )
    assert mock_client.file_search_stores.upload_to_file_search_store.call_count == 2
