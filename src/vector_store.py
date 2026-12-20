import math
import os
import time
from pathlib import Path
from google import genai
from google.genai import types

MAX_TOKENS_PER_CHUNK = 300
MAX_OVERLAP_TOKENS = 50

SYSTEM_PROMPT = """You are OptiBot, the customer-support bot for OptiSigns.com.
• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply."""


def get_gemini_client(api_key: str | None = None) -> genai.Client:
    key = (api_key or os.getenv("API_KEY") or os.getenv("GEMINI_API_KEY") or "").strip()
    if not key:
        raise ValueError("Missing API_KEY (or GEMINI_API_KEY) environment variable.")
    return genai.Client(api_key=key)


def get_or_create_store(
    client: genai.Client,
    store_name: str | None = None,
    display_name: str = "optibot-kb-store",
) -> str:
    clean_store = (store_name or "").strip()
    clean_display = display_name.strip()
    if clean_store:
        return clean_store

    for store in client.file_search_stores.list():
        if getattr(store, "display_name", None) == clean_display:
            print(f"Reusing existing File Search Store: {store.name}")
            return store.name

    created = client.file_search_stores.create(
        config={"display_name": clean_display}
    )
    print(f"Created new File Search Store: {created.name}")
    return created.name


def parse_doc_key(display_name: str | None) -> tuple[str | None, str | None]:
    """Parse '<article_id>__<hash12>.md' -> (article_id, hash12)."""
    if not display_name or "__" not in display_name:
        return None, None
    stem = display_name.removesuffix(".md")
    parts = stem.split("__", 1)
    if len(parts) != 2:
        return None, None
    return parts[0], parts[1]


def list_existing_docs(client: genai.Client, store_name: str) -> dict[str, dict]:
    existing: dict[str, dict] = {}
    for doc in client.file_search_stores.documents.list(parent=store_name):
        article_id, saved_hash = parse_doc_key(getattr(doc, "display_name", None))
        if article_id:
            existing[article_id] = {
                "doc_name": doc.name,
                "hash": saved_hash,
                "display_name": doc.display_name,
            }
    return existing


def estimate_chunks(
    text: str,
    max_tokens: int = MAX_TOKENS_PER_CHUNK,
    overlap: int = MAX_OVERLAP_TOKENS,
) -> int:
    words = text.split()
    if not words:
        return 0
    if len(words) <= max_tokens:
        return 1
    step = max(1, max_tokens - overlap)
    return 1 + math.ceil((len(words) - max_tokens) / step)


def upload_article(
    client: genai.Client,
    store_name: str,
    article: dict,
    poll_interval: float = 2.0,
) -> int:
    file_path = Path(article["path"])
    short_hash = article["hash"][:12]
    display_name = f"{article['id']}__{short_hash}.md"

    operation = client.file_search_stores.upload_to_file_search_store(
        file=str(file_path),
        file_search_store_name=store_name,
        config={
            "display_name": display_name,
            "chunking_config": {
                "white_space_config": {
                    "max_tokens_per_chunk": MAX_TOKENS_PER_CHUNK,
                    "max_overlap_tokens": MAX_OVERLAP_TOKENS,
                }
            },
            "custom_metadata": [
                {"key": "article_id", "string_value": str(article["id"])},
                {"key": "content_hash", "string_value": short_hash},
                {"key": "article_url", "string_value": article.get("url", "")},
            ],
        },
    )

    while not operation.done:
        time.sleep(poll_interval)
        operation = client.operations.get(operation)

    if getattr(operation, "error", None):
        raise RuntimeError(f"Upload failed for {display_name}: {operation.error}")

    content = file_path.read_text(encoding="utf-8")
    return estimate_chunks(content)


def sync_articles_to_store(
    articles: list[dict],
    client: genai.Client | None = None,
    store_name: str | None = None,
    display_name: str = "optibot-kb-store",
) -> dict:
    client = client or get_gemini_client()
    resolved_store = get_or_create_store(
        client=client,
        store_name=store_name or os.getenv("FILE_SEARCH_STORE_NAME") or None,
        display_name=display_name,
    )

    existing = list_existing_docs(client, resolved_store)

    added = 0
    updated = 0
    skipped = 0
    chunks_embedded = 0

    for article in articles:
        article_id = str(article["id"])
        short_hash = article["hash"][:12]

        if article_id not in existing:
            chunks = upload_article(client, resolved_store, article)
            added += 1
            chunks_embedded += chunks
            print(f"[ADDED]   {article['filename']} (~{chunks} chunks)")
        elif existing[article_id]["hash"] != short_hash:
            old_doc_name = existing[article_id]["doc_name"]
            client.file_search_stores.documents.delete(
                name=old_doc_name,
                config={"force": True},
            )
            chunks = upload_article(client, resolved_store, article)
            updated += 1
            chunks_embedded += chunks
            print(f"[UPDATED] {article['filename']} (~{chunks} chunks)")
        else:
            skipped += 1

    summary = {
        "store_name": resolved_store,
        "files_scraped": len(articles),
        "added": added,
        "updated": updated,
        "skipped": skipped,
        "files_embedded": added + updated,
        "chunks_embedded": chunks_embedded,
    }
    print(
        f"\nSync summary | store={resolved_store} | "
        f"added={added} updated={updated} skipped={skipped} | "
        f"files_embedded={added + updated} chunks_embedded={chunks_embedded}"
    )
    return summary


def ask_optibot(
    question: str,
    store_name: str | None = None,
    model: str | None = None,
) -> str:
    client = get_gemini_client()
    resolved_model = (model or os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite").strip()
    resolved_store = get_or_create_store(
        client=client,
        store_name=store_name or os.getenv("FILE_SEARCH_STORE_NAME") or None,
        display_name=(os.getenv("STORE_DISPLAY_NAME") or "optibot-kb-store").strip(),
    )

    response = client.models.generate_content(
        model=resolved_model,
        contents=question,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[
                types.Tool(
                    file_search=types.FileSearch(
                        file_search_store_names=[resolved_store]
                    )
                )
            ],
        ),
    )
    return response.text or ""
