# Atlas Sync

Turns 32 English Zendesk articles into Markdown for an OptiSigns support assistant. The YouTube and pairing guides are always included. Each file keeps its article ID, title, source URL, relative links, headings and code blocks.

### Run locally

Use Python 3.12 and a Gemini API key with File Search access. Run from the repository root. The hidden prompt saves the key in an ignored `.env` ([template](.env.sample)). The uploader creates a store on first use and saves its name in `.gemini-store`. Set `GEMINI_STORE_NAME` to reuse an existing dedicated store in the same project.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python local_config.py
python converter.py
python uploader.py --dry-run
python uploader.py
python assistant.py "How do I add a YouTube video?"
python -m unittest -v
```

**Optional web demo** with Node 24. Run `npm --prefix optibot ci`, then `npm --prefix optibot run build` and `python web.py`. Open http://127.0.0.1:8080. The React UI exported from AI Studio uses the Python assistant and [system prompt](system_prompt.txt). Only retrieved article URLs can appear as citations.

### Indexing and daily sync

Each Markdown chunk repeats the title and citation within 400 whitespace-delimited words. A 40-word overlap keeps context across boundaries. Each part is uploaded separately so we can count successful uploads. The [isolated API check](docs/index-check.txt) verified 32 articles and 155 active application chunks. Gemini does not report internal subdivisions. Use `python verify_index.py` for a full live check in a disposable store (uses API quota).

[GitHub Actions logs](https://github.com/PeterPhan2005/atlas-sync/actions/workflows/daily-sync.yml) · [Successful run](https://github.com/PeterPhan2005/atlas-sync/actions/runs/52919579655/job/163836206489)

At 01:17 UTC daily the workflow runs tests and starts a one-shot container with repository secrets `GEMINI_API_KEY` and `GEMINI_STORE_NAME`. It refreshes the sample and all tracked IDs, compares SHA-256 metadata (seed hashes for the original uploads), and logs added, updated and skipped articles. Missing parts resume before old versions are removed. A 404 retains the indexed copy.

Run `docker compose run --build --rm sync --dry-run` to preview changes. Omit `--dry-run` to sync. The Python equivalent is `python main.py`.

[<img src="docs/assistant-youtube.png" width="360" alt="AI Studio answer with the YouTube article citation">](docs/assistant-youtube.png)
