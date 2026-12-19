import argparse
import os
import sys
from dotenv import load_dotenv
from src.scraper import scrape_to_markdown
from src.vector_store import ask_optibot, sync_articles_to_store


def main() -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(description="OptiBot KB Scraper & Gemini Sync")
    parser.add_argument(
        "--ask",
        type=str,
        default=None,
        help="Optional sanity-check question to ask OptiBot via File Search Store",
    )
    args = parser.parse_args()

    if args.ask:
        answer = ask_optibot(args.ask)
        print(answer)
        return 0

    limit = int(os.getenv("ARTICLE_LIMIT", "50"))
    store_display_name = os.getenv("STORE_DISPLAY_NAME", "optibot-kb-store")

    articles = scrape_to_markdown(output_dir="data/articles", limit=limit)
    sync_articles_to_store(
        articles=articles,
        store_name=os.getenv("FILE_SEARCH_STORE_NAME") or None,
        display_name=store_display_name,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
