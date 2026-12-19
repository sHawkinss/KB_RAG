# KB Support Sync & RAG Assistant (Gemini File Search)

Automated pipeline that scrapes Help Center articles via the Zendesk API, cleans them into normalized Markdown, and incrementally syncs deltas into a **Google Gemini File Search Store** on a daily schedule.

## Setup

1. Clone the repo and create a virtual environment:
   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate | macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Copy `.env.sample` to `.env` and set your Gemini API key:
   ```env
   API_KEY=your_gemini_api_key
   FILE_SEARCH_STORE_NAME=
   STORE_DISPLAY_NAME=optibot-kb-store
   ARTICLE_LIMIT=50
   ```

## Run Locally & Tests

```bash
# Run full scrape + delta sync once
python main.py

# Sanity check against the uploaded File Search Store
python main.py --ask "How do I add a YouTube video?"

# Run unit tests
pytest
```

## Run with Docker

```bash
docker build -t kb-sync .
docker run --rm -e API_KEY="YOUR_GEMINI_API_KEY" kb-sync main.py
```

The container runs one sync pass, logs `added`, `updated`, `skipped`, and chunk counts, and exits with code `0`.

## Chunking & Delta Sync Strategy

- **Chunking**: Uses Gemini File Search `white_space_config` with `max_tokens_per_chunk=300` and `max_overlap_tokens=50` so step-by-step instructions stay intact across chunk boundaries while keeping retrieval focused. Each Markdown file includes an `Article URL:` header for accurate citations.
- **Stateless Delta Sync**: Each uploaded document encodes `<article_id>__<sha256[:12]>.md` in its `display_name` (plus `custom_metadata`). On every daily run, `main.py` lists existing documents in the store and only uploads new (`added`) or changed (`updated`, replacing the old document) articles while skipping unchanged ones (`skipped`).

## Daily Job Logs

- **Platform**: GitHub Actions (Dockerized daily workflow in `.github/workflows/daily-sync.yml`)
- **Schedule**: Daily (`0 2 * * *` UTC) + manual `workflow_dispatch`
- **Logs & Last Run Artifact**: https://github.com/sHawkinss/KB_RAG/actions/workflows/daily-sync.yml

## Sanity Check Screenshot

Prompt: *"How do I add a YouTube video?"*

![Assistant Sanity Check](docs/screenshot.png)
